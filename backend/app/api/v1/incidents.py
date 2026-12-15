from datetime import timedelta
import os
import secrets
from typing import Optional
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.deps import enforce_rate_limit, get_current_user, get_user_permissions, record_audit, require_permissions
from app.core.geo import haversine_km, validate_coordinates
from app.core.security import utcnow
from app.models import (
    EmergencyIncident, HealthcareFacility, IncidentReport,
    Responder, ResponderAssignment, Role, User,
)
from app.schemas.schemas import IncidentReportCreate, ReportModerateRequest, SosCreateRequest
from app.services.realtime import realtime_hub
from app.workers.autonomous_monitor import notify_specific_users

router = APIRouter(prefix="/incidents", tags=["SOS & Community Incident Reports"])
settings = get_settings()

ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp"}


def _serialize_sos(inc: EmergencyIncident, include_victim_details: bool = False, db: Optional[Session] = None) -> dict:
    data = {
        "id": inc.id,
        "incident_code": inc.incident_code,
        "incident_type": inc.incident_type,
        "source_type": inc.source_type,
        "severity": inc.severity,
        "status": inc.status,
        "lat": inc.lat,
        "lng": inc.lng,
        "location_accuracy_m": inc.location_accuracy_m,
        "location_label": inc.location_label,
        "description": inc.description,
        "casualties_estimate": inc.casualties_estimate,
        "emergency_contacts_notified": inc.emergency_contacts_notified,
        "receiving_facility_id": inc.receiving_facility_id,
        "status_timeline": inc.status_timeline,
        "is_simulated": inc.is_simulated,
        "created_at": inc.created_at.isoformat(),
        "updated_at": inc.updated_at.isoformat(),
        "resolved_at": inc.resolved_at.isoformat() if inc.resolved_at else None,
        "response_disclaimer": "Submission recorded by EarlyGuard. Pressing SOS does not guarantee physical arrival; monitor status for responder acknowledgement.",
    }
    if include_victim_details and db and inc.requester_user_id:
        u = db.query(User).filter(User.id == inc.requester_user_id).first()
        if u:
            data["requester"] = {
                "id": u.id,
                "full_name": u.profile.full_name if u.profile else "Unknown",
                "phone_number": u.phone_number,
            }
    return data


def _serialize_report(r: IncidentReport) -> dict:
    return {
        "id": r.id,
        "category": r.category,
        "severity": r.severity,
        "title": r.title,
        "description": r.description,
        "lat": r.lat,
        "lng": r.lng,
        "location_label": r.location_label,
        "photo_url": r.photo_url,
        "moderation_status": r.moderation_status,
        "duplicate_of_id": r.duplicate_of_id,
        "moderation_notes": r.moderation_notes,
        "is_simulated": r.is_simulated,
        "created_at": r.created_at.isoformat(),
    }


@router.post("/sos", status_code=status.HTTP_201_CREATED, dependencies=[Depends(enforce_rate_limit("sos", 20))])
def create_sos(
    payload: SosCreateRequest,
    user: User = Depends(require_permissions("sos:create")),
    db: Session = Depends(get_db),
):
    ok, msg = validate_coordinates(payload.lat, payload.lng)
    if not ok:
        raise HTTPException(status_code=422, detail=msg)

    # Idempotency for offline-queued SOS retries
    if payload.client_mutation_id:
        existing = db.query(EmergencyIncident).filter(
            EmergencyIncident.client_mutation_id == payload.client_mutation_id
        ).first()
        if existing:
            return _serialize_sos(existing, include_victim_details=True, db=db)

    now = utcnow()
    hospitals = db.query(HealthcareFacility).filter(HealthcareFacility.facility_type.in_(["hospital", "health_centre"])).all()
    nearest_hosp = min(hospitals, key=lambda h: haversine_km(payload.lat, payload.lng, h.lat, h.lng)) if hospitals else None

    inc = EmergencyIncident(
        incident_code=f"EG-SOS-{secrets.token_hex(3).upper()}",
        requester_user_id=user.id,
        district_id=user.profile.district_id if user.profile else None,
        incident_type=payload.incident_type,
        source_type="phone_sos",
        severity=payload.severity,
        status="submitted",
        lat=payload.lat,
        lng=payload.lng,
        location_accuracy_m=payload.location_accuracy_m,
        location_label=payload.location_label or f"GPS ({payload.lat:.4f}, {payload.lng:.4f})",
        description=payload.description,
        casualties_estimate=payload.casualties_estimate,
        emergency_contacts_notified=payload.notify_emergency_contacts,
        receiving_facility_id=nearest_hosp.id if nearest_hosp else None,
        status_timeline=[
            {"status": "created", "at": now.isoformat()},
            {"status": "submitted", "at": now.isoformat()},
        ],
        client_mutation_id=payload.client_mutation_id,
        is_simulated=settings.SIMULATION_ENABLED and user.is_seeded_account,
    )
    db.add(inc)
    db.flush()

    # Check responder availability; graceful escalation if none available
    available_responders = db.query(Responder).filter(Responder.availability_status == "available").all()
    if available_responders:
        chosen = min(
            available_responders,
            key=lambda r: haversine_km(payload.lat, payload.lng, r.current_lat or payload.lat, r.current_lng or payload.lng),
        )
        db.add(ResponderAssignment(
            incident_id=inc.id,
            responder_id=chosen.id,
            status="assigned",
            eta_minutes=12,
            notes="Auto-routed nearest available responder.",
        ))
        inc.status = "assigned"
        inc.status_timeline = [*inc.status_timeline, {"status": "assigned", "at": now.isoformat(), "call_sign": chosen.call_sign}]
    else:
        inc.status = "unassigned_escalated"
        inc.status_timeline = [
            *inc.status_timeline,
            {
                "status": "unassigned_escalated",
                "at": now.isoformat(),
                "note": "No responders currently available in queue; escalated to District Disaster Officer.",
            },
        ]

    # Automatically notify responders, police, hospital staff, district admin, and the requester
    target_roles = ["emergency_responder", "police_officer", "healthcare_facility", "district_admin"]
    authority_ids = [
        u[0] for u in db.query(User.id).join(Role, User.role_id == Role.id).filter(Role.name.in_(target_roles)).all()
    ]
    notify_specific_users(
        db,
        authority_ids + [user.id],
        title=f"AUTOMATIC SOS ALERT: {inc.incident_code} ({inc.severity.upper()})",
        body=f"{inc.incident_type.replace('_', ' ').title()} at {inc.location_label}. Status: {inc.status.replace('_', ' ').upper()}.",
        notification_type="sos_alert",
        payload={"incident_id": inc.id, "incident_code": inc.incident_code, "risk_level": inc.severity},
    )

    record_audit(db, "sos.created", "emergency_incident", inc.id, user=user, details={"code": inc.incident_code, "status": inc.status})
    db.commit()
    db.refresh(inc)

    realtime_hub.broadcast_sync("incident.created", {"incident_id": inc.id, "incident_code": inc.incident_code, "severity": inc.severity, "status": inc.status})
    return _serialize_sos(inc, include_victim_details=True, db=db)


@router.get("/sos")
def list_sos(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    perms = get_user_permissions(user)
    can_view_all = "incidents:view_victim_details" in perms or "system:all" in perms
    q = db.query(EmergencyIncident)
    if not can_view_all:
        q = q.filter(EmergencyIncident.requester_user_id == user.id)
    rows = q.order_by(EmergencyIncident.created_at.desc()).limit(50).all()
    return [_serialize_sos(i, include_victim_details=can_view_all, db=db) for i in rows]


@router.get("/sos/{incident_id}")
def get_sos(incident_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    inc = db.query(EmergencyIncident).filter(EmergencyIncident.id == incident_id).first()
    if not inc:
        raise HTTPException(status_code=404, detail="Emergency incident not found.")
    perms = get_user_permissions(user)
    can_view_victim = ("incidents:view_victim_details" in perms or "system:all" in perms or inc.requester_user_id == user.id)
    if not can_view_victim:
        raise HTTPException(status_code=403, detail="You do not have permission to view this victim's SOS record.")
    return _serialize_sos(inc, include_victim_details=True, db=db)


@router.post("/sos/{incident_id}/cancel")
def cancel_sos(incident_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    inc = db.query(EmergencyIncident).filter(EmergencyIncident.id == incident_id).first()
    if not inc:
        raise HTTPException(status_code=404, detail="Emergency incident not found.")
    if inc.requester_user_id != user.id and user.role.name not in ("police_officer", "district_admin", "system_admin"):
        raise HTTPException(status_code=403, detail="Not authorized to cancel this SOS.")
    if inc.status == "resolved":
        raise HTTPException(status_code=409, detail="Cannot cancel a resolved incident.")
    now = utcnow()
    inc.status = "cancelled"
    inc.resolved_at = now
    inc.status_timeline = [*(inc.status_timeline or []), {"status": "cancelled", "at": now.isoformat(), "by": user.role.name}]
    # Free any assigned responder
    assignments = db.query(ResponderAssignment).filter(ResponderAssignment.incident_id == inc.id, ResponderAssignment.status != "resolved").all()
    for a in assignments:
        a.status = "rejected"
        a.notes = "Cancelled by requester (false alarm / safe)."
        resp = db.query(Responder).filter(Responder.id == a.responder_id).first()
        if resp:
            resp.availability_status = "available"
    record_audit(db, "sos.cancelled", "emergency_incident", inc.id, user=user)
    db.commit()
    return _serialize_sos(inc, include_victim_details=True, db=db)


@router.post("/reports", status_code=status.HTTP_201_CREATED, dependencies=[Depends(enforce_rate_limit("reports", 30))])
def submit_incident_report(
    payload: IncidentReportCreate,
    user: User = Depends(require_permissions("incidents:report")),
    db: Session = Depends(get_db),
):
    ok, msg = validate_coordinates(payload.lat, payload.lng)
    if not ok:
        raise HTTPException(status_code=422, detail=msg)

    if payload.client_mutation_id:
        existing = db.query(IncidentReport).filter(IncidentReport.client_mutation_id == payload.client_mutation_id).first()
        if existing:
            return {**_serialize_report(existing), "possible_duplicate_of": existing.duplicate_of_id}

    # Duplicate detection assistance: same category within 500m in the past 2 hours
    cutoff = utcnow() - timedelta(hours=2)
    recent_same = (
        db.query(IncidentReport)
        .filter(IncidentReport.category == payload.category, IncidentReport.created_at >= cutoff)
        .all()
    )
    possible_dup = None
    for prev in recent_same:
        if haversine_km(payload.lat, payload.lng, prev.lat, prev.lng) <= 0.5:
            possible_dup = prev.id
            break

    rep = IncidentReport(
        reporter_user_id=user.id,
        district_id=user.profile.district_id if user.profile else None,
        category=payload.category,
        severity=payload.severity,
        title=payload.title,
        description=payload.description,
        lat=payload.lat,
        lng=payload.lng,
        location_label=payload.location_label,
        photo_url=payload.photo_url,
        duplicate_of_id=possible_dup,
        moderation_status="pending",
        client_mutation_id=payload.client_mutation_id,
        is_simulated=settings.SIMULATION_ENABLED and user.is_seeded_account,
    )
    db.add(rep)
    db.flush()

    # Automatically notify relevant authorities on every fallback hazard or sensor-fault report
    notify_roles = (
        ["district_admin", "system_admin", "police_officer"]
        if rep.category == "sensor_fault"
        else ["emergency_responder", "police_officer", "district_admin", "system_admin"]
    )
    notify_ids = [
        u[0] for u in db.query(User.id).join(Role, User.role_id == Role.id).filter(Role.name.in_(notify_roles)).all()
    ]
    alert_prefix = "SENSOR CRASH / FAULT REPORTED" if rep.category == "sensor_fault" else f"HAZARD REPORT ({rep.category.replace('_', ' ').upper()})"
    notify_specific_users(
        db,
        notify_ids,
        title=f"{alert_prefix}: {rep.title}",
        body=f"{rep.location_label or 'GPS location'} — {rep.description}",
        notification_type="sensor_fault" if rep.category == "sensor_fault" else "community_report",
        payload={"report_id": rep.id, "category": rep.category, "risk_level": rep.severity},
    )

    record_audit(db, "report.submitted", "incident_report", rep.id, user=user, details={"category": rep.category, "possible_dup": possible_dup})
    db.commit()
    db.refresh(rep)

    realtime_hub.broadcast_sync("report.created", _serialize_report(rep))
    # Compute nearest Police Station and nearest Health Centre/Hospital for proximity guidance
    all_facs = db.query(HealthcareFacility).all()
    pol_list = [f for f in all_facs if f.facility_type == "police"]
    med_list = [f for f in all_facs if f.facility_type in ("hospital", "health_centre")]
    nearest_pol = min(pol_list, key=lambda f: haversine_km(rep.lat, rep.lng, f.lat, f.lng)) if pol_list else None
    nearest_med = min(med_list, key=lambda f: haversine_km(rep.lat, rep.lng, f.lat, f.lng)) if med_list else None
    return {
        **_serialize_report(rep),
        "possible_duplicate_of": possible_dup,
        "proximity": {
            "nearest_police": {
                "name": nearest_pol.name, "distance_km": round(haversine_km(rep.lat, rep.lng, nearest_pol.lat, nearest_pol.lng), 2),
            } if nearest_pol else None,
            "nearest_health_centre": {
                "name": nearest_med.name, "distance_km": round(haversine_km(rep.lat, rep.lng, nearest_med.lat, nearest_med.lng), 2),
            } if nearest_med else None,
        },
    }


@router.get("/reports")
def list_incident_reports(
    category: Optional[str] = None,
    moderation_status: Optional[str] = None,
    limit: int = Query(default=50, le=200),
    db: Session = Depends(get_db),
):
    q = db.query(IncidentReport)
    if category:
        q = q.filter(IncidentReport.category == category)
    if moderation_status:
        q = q.filter(IncidentReport.moderation_status == moderation_status)
    rows = q.order_by(IncidentReport.created_at.desc()).limit(limit).all()
    return [_serialize_report(r) for r in rows]


@router.patch("/reports/{report_id}/moderate")
def moderate_incident_report(
    report_id: str,
    payload: ReportModerateRequest,
    user: User = Depends(require_permissions("incidents:moderate")),
    db: Session = Depends(get_db),
):
    rep = db.query(IncidentReport).filter(IncidentReport.id == report_id).first()
    if not rep:
        raise HTTPException(status_code=404, detail="Incident report not found.")
    rep.moderation_status = payload.moderation_status
    rep.moderation_notes = payload.moderation_notes
    rep.duplicate_of_id = payload.duplicate_of_id or rep.duplicate_of_id
    rep.moderated_by_user_id = user.id
    record_audit(db, "report.moderated", "incident_report", rep.id, user=user, details={"status": rep.moderation_status})
    db.commit()
    return _serialize_report(rep)


@router.post("/reports/upload-photo")
async def upload_report_photo(
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
):
    if file.content_type not in ALLOWED_IMAGE_TYPES:
        raise HTTPException(status_code=400, detail=f"Unsupported file type '{file.content_type}'. Allowed: JPEG, PNG, WebP.")
    content = await file.read()
    if len(content) > settings.MAX_UPLOAD_SIZE_BYTES:
        raise HTTPException(status_code=413, detail="Image exceeds 5 MB maximum upload size.")
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    ext = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}[file.content_type]
    safe_name = f"rep_{secrets.token_hex(12)}{ext}"
    dest = os.path.join(settings.UPLOAD_DIR, safe_name)
    with open(dest, "wb") as f:
        f.write(content)
    return {"photo_url": f"/uploads/{safe_name}", "size_bytes": len(content)}
