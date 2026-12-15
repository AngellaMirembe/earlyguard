from datetime import timedelta
import secrets
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from pydantic import BaseModel, Field
from app.ai.engine import TRAINED_BUNDLE, crash_detector
from app.core.config import get_settings
from app.core.database import get_db
from app.core.deps import get_current_user, record_audit, require_permissions
from app.core.geo import haversine_km, validate_coordinates
from app.core.security import utcnow
from app.models import (
    CrashEvent, EmergencyIncident, HealthcareFacility, IncidentReport,
    Responder, ResponderAssignment, RoadBlackSpot, Role, User,
)
from app.schemas.schemas import CrashSuspectRequest
from app.services.realtime import realtime_hub
from app.workers.autonomous_monitor import notify_specific_users

router = APIRouter(prefix="/crashes", tags=["Road Safety & Crash Detection"])
settings = get_settings()


def _serialize_crash(c: CrashEvent) -> dict:
    return {
        "id": c.id,
        "rider_user_id": c.rider_user_id,
        "device_id": c.device_id,
        "source_type": c.source_type,
        "lat": c.lat,
        "lng": c.lng,
        "peak_g_force": c.peak_g_force,
        "tilt_angle_deg": c.tilt_angle_deg,
        "speed_drop_kmh": c.speed_drop_kmh,
        "stage1_anomaly_score": c.stage1_anomaly_score,
        "stage2_confidence": c.stage2_confidence,
        "estimated_severity": c.estimated_severity,
        "cancel_window_seconds": c.cancel_window_seconds,
        "status": c.status,
        "emergency_incident_id": c.emergency_incident_id,
        "is_simulated": c.is_simulated,
        "detected_at": c.detected_at.isoformat(),
        "resolved_at": c.resolved_at.isoformat() if c.resolved_at else None,
    }


class CrashPredictRequest(BaseModel):
    peak_g_force: float = Field(..., ge=0.0, le=30.0)
    tilt_angle_deg: float = Field(..., ge=0.0, le=120.0)
    speed_drop_kmh: float = Field(default=0.0, ge=0.0, le=180.0)
    source_type: str = Field(default="hardware_device")


@router.post("/predict")
def run_crash_ai_prediction(payload: CrashPredictRequest):
    """Run 2-stage AI motorcycle crash anomaly & severity classifier without creating an incident."""
    res = crash_detector.evaluate(
        peak_g_force=payload.peak_g_force,
        tilt_angle_deg=payload.tilt_angle_deg,
        speed_drop_kmh=payload.speed_drop_kmh,
        source_type=payload.source_type,
    )
    res["model_version"] = TRAINED_BUNDLE.get("version", "1.2.0-calibrated-3hazard")
    return res


@router.get("/black-spots")
def list_black_spots(db: Session = Depends(get_db)):
    spots = db.query(RoadBlackSpot).all()
    return [
        {
            "id": b.id, "name": b.name, "corridor": b.corridor,
            "lat": b.lat, "lng": b.lng, "risk_level": b.risk_level,
            "hazard_factors": b.hazard_factors, "road_status": b.road_status,
            "recent_incidents_count": b.recent_incidents_count, "is_simulated": b.is_simulated,
        }
        for b in spots
    ]


@router.post("/events/suspect", status_code=status.HTTP_201_CREATED)
def submit_suspected_crash(
    payload: CrashSuspectRequest,
    user: User = Depends(require_permissions("crash:manage")),
    db: Session = Depends(get_db),
):
    ok, msg = validate_coordinates(payload.lat, payload.lng)
    if not ok:
        raise HTTPException(status_code=422, detail=msg)

    now = utcnow()
    # Duplicate crash protection: same rider within 120 seconds and 150 meters
    cutoff = now - timedelta(seconds=120)
    recent_events = (
        db.query(CrashEvent)
        .filter(
            CrashEvent.rider_user_id == user.id,
            CrashEvent.status.in_(["pending_rider_confirmation", "escalated"]),
            CrashEvent.detected_at >= cutoff,
        )
        .all()
    )
    for prev in recent_events:
        if haversine_km(payload.lat, payload.lng, prev.lat, prev.lng) <= 0.15:
            return {
                "duplicate_suppressed": True,
                "message": "Duplicate crash signal suppressed; linked to existing active crash event.",
                "event": _serialize_crash(prev),
            }

    eval_res = crash_detector.evaluate(
        peak_g_force=payload.peak_g_force,
        tilt_angle_deg=payload.tilt_angle_deg,
        speed_drop_kmh=payload.speed_drop_kmh,
        source_type=payload.source_type,
    )
    if not eval_res["is_suspected_crash"]:
        return {
            "duplicate_suppressed": False,
            "crash_triggered": False,
            "evaluation": eval_res,
            "message": "Movement classified below crash threshold (false-alarm protection).",
        }

    cancel_window = (
        payload.cancel_window_seconds
        or (user.motorcycle.cancel_window_seconds if user.motorcycle else settings.CRASH_CANCEL_WINDOW_SECONDS)
    )
    is_sim = payload.is_simulated if payload.is_simulated is not None else (payload.source_type == "simulated_crash")
    ce = CrashEvent(
        rider_user_id=user.id,
        device_id=payload.device_id or (user.motorcycle.crash_device_id if user.motorcycle else None),
        source_type=payload.source_type,
        lat=payload.lat,
        lng=payload.lng,
        peak_g_force=payload.peak_g_force,
        tilt_angle_deg=payload.tilt_angle_deg,
        speed_drop_kmh=payload.speed_drop_kmh,
        stage1_anomaly_score=eval_res["stage1_anomaly_score"],
        stage2_confidence=eval_res["stage2_confidence"],
        estimated_severity=eval_res["estimated_severity"],
        cancel_window_seconds=cancel_window,
        status="pending_rider_confirmation",
        is_simulated=is_sim,
    )
    db.add(ce)
    record_audit(db, "crash.suspected", "crash_event", ce.id, user=user, details={"source_type": payload.source_type, "severity": ce.estimated_severity})
    db.commit()
    db.refresh(ce)

    realtime_hub.broadcast_sync("crash.detected", _serialize_crash(ce))
    return {
        "duplicate_suppressed": False,
        "crash_triggered": True,
        "evaluation": eval_res,
        "event": _serialize_crash(ce),
        "next_action": f"Display prominent alert with {cancel_window}s cancellation countdown. Call /cancel if rider is safe or /confirm when countdown expires.",
    }


@router.post("/events/{event_id}/cancel")
def cancel_crash_event(
    event_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ce = db.query(CrashEvent).filter(CrashEvent.id == event_id).first()
    if not ce:
        raise HTTPException(status_code=404, detail="Crash event not found.")
    if ce.rider_user_id != user.id and (user.role.name not in ("police_officer", "district_admin", "system_admin")):
        raise HTTPException(status_code=403, detail="Not authorized to cancel this crash event.")
    if ce.status == "escalated":
        raise HTTPException(status_code=409, detail="Crash already escalated to emergency dispatch. Cancel the linked SOS incident instead.")

    ce.status = "cancelled_by_rider"
    ce.resolved_at = utcnow()
    record_audit(db, "crash.cancelled_safe", "crash_event", ce.id, user=user)
    db.commit()
    return {"status": "cancelled_by_rider", "message": "Rider confirmed safe. No emergency dispatch sent.", "event": _serialize_crash(ce)}


@router.post("/events/{event_id}/confirm")
def confirm_and_escalate_crash(
    event_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ce = db.query(CrashEvent).filter(CrashEvent.id == event_id).first()
    if not ce:
        raise HTTPException(status_code=404, detail="Crash event not found.")
    if ce.rider_user_id != user.id and (user.role.name not in ("police_officer", "district_admin", "system_admin")):
        raise HTTPException(status_code=403, detail="Not authorized to escalate this crash event.")
    if ce.status == "cancelled_by_rider":
        raise HTTPException(status_code=409, detail="Crash event was already cancelled by rider.")
    if ce.status == "escalated" and ce.emergency_incident_id:
        inc = db.query(EmergencyIncident).filter(EmergencyIncident.id == ce.emergency_incident_id).first()
        return {"status": "already_escalated", "event": _serialize_crash(ce), "incident_id": ce.emergency_incident_id, "incident_code": inc.incident_code if inc else None}

    now = utcnow()
    # Select nearest hospital for pre-alert
    hospitals = db.query(HealthcareFacility).filter(HealthcareFacility.facility_type.in_(["hospital", "health_centre"])).all()
    nearest_hosp = min(hospitals, key=lambda h: haversine_km(ce.lat, ce.lng, h.lat, h.lng)) if hospitals else None

    inc = EmergencyIncident(
        incident_code=f"EG-CRH-{secrets.token_hex(3).upper()}",
        requester_user_id=ce.rider_user_id,
        district_id=user.profile.district_id if user.profile else None,
        incident_type="crash_auto",
        source_type="hardware_crash_device" if ce.source_type == "hardware_device" else "simulated_crash",
        severity=ce.estimated_severity,
        status="submitted",
        lat=ce.lat,
        lng=ce.lng,
        location_label=f"Crash GPS ({ce.lat:.4f}, {ce.lng:.4f})",
        description=f"Automated crash escalation ({ce.source_type}): {ce.peak_g_force:.1f}G impact, {ce.tilt_angle_deg:.0f} deg tilt. Rider did not cancel within {ce.cancel_window_seconds}s.",
        casualties_estimate=1,
        emergency_contacts_notified=True,
        receiving_facility_id=nearest_hosp.id if nearest_hosp else None,
        status_timeline=[{"status": "created", "at": now.isoformat()}, {"status": "submitted", "at": now.isoformat()}],
        is_simulated=ce.is_simulated,
    )
    db.add(inc)
    db.flush()

    # Auto-assign closest available responder, or escalate cleanly if none available
    responders = db.query(Responder).filter(Responder.availability_status == "available").all()
    assigned_call_sign = None
    if responders:
        chosen = min(responders, key=lambda r: haversine_km(ce.lat, ce.lng, r.current_lat or ce.lat, r.current_lng or ce.lng))
        db.add(ResponderAssignment(incident_id=inc.id, responder_id=chosen.id, status="assigned", eta_minutes=10, notes="Auto-assigned from confirmed motorcycle crash event."))
        inc.status = "assigned"
        inc.status_timeline = [*inc.status_timeline, {"status": "assigned", "at": now.isoformat(), "call_sign": chosen.call_sign}]
        assigned_call_sign = chosen.call_sign
    else:
        inc.status = "unassigned_escalated"
        inc.status_timeline = [*inc.status_timeline, {"status": "unassigned_escalated", "at": now.isoformat(), "note": "No responders currently available; escalated to District Officer."}]

    ce.status = "escalated"
    ce.emergency_incident_id = inc.id

    # Automatically log verified road-crash IncidentReport & notify responders, police, and hospitals
    auto_rep = IncidentReport(
        reporter_user_id=ce.rider_user_id,
        district_id=inc.district_id,
        category="road_accident",
        severity=ce.estimated_severity,
        title=f"AUTO-REPORT: Motorcycle Crash ({inc.incident_code})",
        description=inc.description,
        lat=ce.lat,
        lng=ce.lng,
        location_label=inc.location_label,
        moderation_status="verified",
        is_simulated=ce.is_simulated,
    )
    db.add(auto_rep)

    authority_users = (
        db.query(User.id)
        .join(Role, User.role_id == Role.id)
        .filter(Role.name.in_(["emergency_responder", "police_officer", "healthcare_facility", "district_admin"]))
        .all()
    )
    notify_specific_users(
        db,
        [u[0] for u in authority_users],
        title=f"AUTOMATIC CRASH ALERT: {inc.incident_code} ({ce.estimated_severity.upper()})",
        body=f"Motorcycle crash detected ({ce.peak_g_force:.1f}G, {ce.tilt_angle_deg:.0f}°). Unit: {assigned_call_sign or 'Escalated'}. Hospital: {nearest_hosp.name if nearest_hosp else 'Pending'}.",
        notification_type="crash_escalated",
        payload={"incident_id": inc.id, "incident_code": inc.incident_code, "risk_level": ce.estimated_severity},
    )

    record_audit(db, "crash.escalated", "emergency_incident", inc.id, user=user, details={"crash_event_id": ce.id, "assigned": assigned_call_sign})
    db.commit()
    db.refresh(ce)

    realtime_hub.broadcast_sync("incident.created", {"incident_id": inc.id, "incident_code": inc.incident_code, "severity": inc.severity, "status": inc.status, "is_simulated": inc.is_simulated})
    return {
        "status": "escalated",
        "event": _serialize_crash(ce),
        "incident_id": inc.id,
        "incident_code": inc.incident_code,
        "incident_status": inc.status,
        "assigned_responder": assigned_call_sign,
        "receiving_hospital": nearest_hosp.name if nearest_hosp else None,
        "dispatch_disclaimer": "Emergency submission logged. Delivery and physical response depend on responder availability and active communications.",
    }


@router.get("/events")
def list_crash_events(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    q = db.query(CrashEvent)
    if user.role.name not in ("police_officer", "district_admin", "system_admin", "emergency_responder"):
        q = q.filter(CrashEvent.rider_user_id == user.id)
    events = q.order_by(CrashEvent.detected_at.desc()).limit(50).all()
    return [_serialize_crash(e) for e in events]
