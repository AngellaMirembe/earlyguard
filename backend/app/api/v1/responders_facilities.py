from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, record_audit, require_permissions
from app.core.geo import haversine_km
from app.core.security import utcnow
from app.models import (
    EmergencyIncident, EvacuationCentre, HealthcareFacility,
    Responder, ResponderAssignment, User,
)
from app.schemas.schemas import (
    AssignmentStatusUpdate, FacilityAvailabilityUpdate, ResponderAssignRequest,
)
from app.services.realtime import realtime_hub

responders_router = APIRouter(prefix="/responders", tags=["Responders & Dispatch"])
facilities_router = APIRouter(prefix="/facilities", tags=["Emergency Facilities & Hospitals"])


@responders_router.get("")
def list_responders(
    user: User = Depends(require_permissions("responders:assign")),
    db: Session = Depends(get_db),
):
    rows = db.query(Responder).all()
    return [
        {
            "id": r.id, "call_sign": r.call_sign, "responder_type": r.responder_type,
            "availability_status": r.availability_status, "district_id": r.district_id,
            "current_lat": r.current_lat, "current_lng": r.current_lng, "is_simulated": r.is_simulated,
        }
        for r in rows
    ]


@responders_router.get("/assignments")
def list_assignments(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    role_name = user.role.name if user.role else ""
    if role_name not in ("emergency_responder", "police_officer", "district_admin", "system_admin"):
        raise HTTPException(status_code=403, detail="Only responders and authorized officers can access assignments.")

    q = db.query(ResponderAssignment)
    if role_name == "emergency_responder":
        resp = db.query(Responder).filter(Responder.user_id == user.id).first()
        if not resp:
            return []
        q = q.filter(ResponderAssignment.responder_id == resp.id)

    assignments = q.order_by(ResponderAssignment.assigned_at.desc()).limit(50).all()
    out = []
    for a in assignments:
        inc = db.query(EmergencyIncident).filter(EmergencyIncident.id == a.incident_id).first()
        resp = db.query(Responder).filter(Responder.id == a.responder_id).first()
        requester = db.query(User).filter(User.id == inc.requester_user_id).first() if (inc and inc.requester_user_id) else None
        out.append({
            "id": a.id,
            "status": a.status,
            "eta_minutes": a.eta_minutes,
            "notes": a.notes,
            "assigned_at": a.assigned_at.isoformat(),
            "acknowledged_at": a.acknowledged_at.isoformat() if a.acknowledged_at else None,
            "arrived_at": a.arrived_at.isoformat() if a.arrived_at else None,
            "resolved_at": a.resolved_at.isoformat() if a.resolved_at else None,
            "responder": {"id": resp.id, "call_sign": resp.call_sign, "type": resp.responder_type} if resp else None,
            "incident": {
                "id": inc.id, "incident_code": inc.incident_code, "incident_type": inc.incident_type,
                "severity": inc.severity, "status": inc.status, "lat": inc.lat, "lng": inc.lng,
                "location_label": inc.location_label, "description": inc.description,
                "casualties_estimate": inc.casualties_estimate, "is_simulated": inc.is_simulated,
                "victim_name": requester.profile.full_name if (requester and requester.profile) else "Unknown",
                "victim_phone": requester.phone_number if requester else None,
            } if inc else None,
        })
    return out


@responders_router.post("/assign", status_code=status.HTTP_201_CREATED)
def assign_responder(
    payload: ResponderAssignRequest,
    user: User = Depends(require_permissions("responders:assign")),
    db: Session = Depends(get_db),
):
    inc = db.query(EmergencyIncident).filter(EmergencyIncident.id == payload.incident_id).first()
    if not inc:
        raise HTTPException(status_code=404, detail="Emergency incident not found.")

    if payload.responder_id:
        resp = db.query(Responder).filter(Responder.id == payload.responder_id).first()
    else:
        avail = db.query(Responder).filter(Responder.availability_status == "available").all()
        resp = min(avail, key=lambda r: haversine_km(inc.lat, inc.lng, r.current_lat or inc.lat, r.current_lng or inc.lng)) if avail else None

    if not resp:
        raise HTTPException(status_code=409, detail="No available responder found for assignment.")

    now = utcnow()
    assign = ResponderAssignment(
        incident_id=inc.id, responder_id=resp.id, assigned_by_user_id=user.id,
        status="assigned", eta_minutes=payload.eta_minutes, notes=payload.notes,
    )
    inc.status = "assigned"
    inc.status_timeline = [*(inc.status_timeline or []), {"status": "assigned", "at": now.isoformat(), "call_sign": resp.call_sign}]
    resp.availability_status = "busy"
    db.add(assign)
    record_audit(db, "responder.assigned", "responder_assignment", assign.id, user=user, details={"incident_id": inc.id, "responder": resp.call_sign})
    db.commit()
    db.refresh(assign)

    realtime_hub.broadcast_sync("assignment.updated", {"assignment_id": assign.id, "incident_id": inc.id, "status": "assigned", "call_sign": resp.call_sign})
    return {"id": assign.id, "incident_id": inc.id, "responder_call_sign": resp.call_sign, "status": assign.status}


@responders_router.patch("/assignments/{assignment_id}/status")
def update_assignment_status(
    assignment_id: str,
    payload: AssignmentStatusUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if user.role.name not in ("emergency_responder", "police_officer", "district_admin", "system_admin"):
        raise HTTPException(status_code=403, detail="Not authorized to update assignment status.")

    assign = db.query(ResponderAssignment).filter(ResponderAssignment.id == assignment_id).first()
    if not assign:
        raise HTTPException(status_code=404, detail="Assignment not found.")

    inc = db.query(EmergencyIncident).filter(EmergencyIncident.id == assign.incident_id).first()
    resp = db.query(Responder).filter(Responder.id == assign.responder_id).first()
    now = utcnow()

    assign.status = payload.status
    if payload.notes is not None:
        assign.notes = payload.notes
    if payload.eta_minutes is not None:
        assign.eta_minutes = payload.eta_minutes

    if payload.status == "acknowledged":
        assign.acknowledged_at = now
        if inc:
            inc.status = "acknowledged"
    elif payload.status == "en_route":
        assign.acknowledged_at = assign.acknowledged_at or now
        if inc:
            inc.status = "en_route"
        if resp:
            resp.availability_status = "busy"
    elif payload.status == "on_scene":
        assign.arrived_at = now
        if inc:
            inc.status = "on_scene"
    elif payload.status == "resolved":
        assign.resolved_at = now
        if inc:
            inc.status = "resolved"
            inc.resolved_at = now
        if resp:
            resp.availability_status = "available"
    elif payload.status == "rejected":
        if inc:
            inc.status = "unassigned_escalated"
        if resp:
            resp.availability_status = "available"

    if inc:
        inc.status_timeline = [*(inc.status_timeline or []), {"status": inc.status, "at": now.isoformat(), "notes": payload.notes}]

    record_audit(db, f"assignment.{payload.status}", "responder_assignment", assign.id, user=user)
    db.commit()
    realtime_hub.broadcast_sync("assignment.updated", {"assignment_id": assign.id, "incident_id": assign.incident_id, "status": assign.status})
    return {"id": assign.id, "status": assign.status, "incident_status": inc.status if inc else None}


# ---- Facilities & Hospitals ----

@facilities_router.get("")
def list_facilities(
    facility_type: Optional[str] = None,
    lat: Optional[float] = None,
    lng: Optional[float] = None,
    include_evacuation: bool = Query(default=True),
    db: Session = Depends(get_db),
):
    q = db.query(HealthcareFacility)
    if facility_type and facility_type != "evacuation_centre":
        q = q.filter(HealthcareFacility.facility_type == facility_type)
    facs = q.all() if facility_type != "evacuation_centre" else []

    items = []
    for f in facs:
        dist = round(haversine_km(lat, lng, f.lat, f.lng), 2) if (lat is not None and lng is not None) else None
        items.append({
            "id": f.id, "name": f.name, "facility_type": f.facility_type,
            "lat": f.lat, "lng": f.lng, "address": f.address,
            "contact_phone": f.contact_phone if f.contact_verified else None,
            "contact_verified": f.contact_verified,
            "availability_status": f.availability_status,
            "emergency_beds_available": f.emergency_beds_available,
            "ambulance_available": f.ambulance_available,
            "distance_km": dist, "notes": f.notes, "is_simulated": f.is_simulated,
        })

    if include_evacuation and (facility_type is None or facility_type == "evacuation_centre"):
        for c in db.query(EvacuationCentre).all():
            dist = round(haversine_km(lat, lng, c.lat, c.lng), 2) if (lat is not None and lng is not None) else None
            items.append({
                "id": c.id, "name": c.name, "facility_type": "evacuation_centre",
                "lat": c.lat, "lng": c.lng, "address": c.address,
                "contact_phone": None, "contact_verified": False,
                "availability_status": c.status,
                "capacity": c.capacity, "current_occupancy": c.current_occupancy,
                "amenities": c.amenities, "distance_km": dist, "is_simulated": c.is_simulated,
            })

    if lat is not None and lng is not None:
        items.sort(key=lambda x: x["distance_km"] if x["distance_km"] is not None else 9999.0)
    return items


@facilities_router.patch("/{facility_id}/availability")
def update_facility_availability(
    facility_id: str,
    payload: FacilityAvailabilityUpdate,
    user: User = Depends(require_permissions("facilities:manage")),
    db: Session = Depends(get_db),
):
    fac = db.query(HealthcareFacility).filter(HealthcareFacility.id == facility_id).first()
    if not fac:
        raise HTTPException(status_code=404, detail="Facility not found.")
    fac.availability_status = payload.availability_status
    if payload.emergency_beds_available is not None:
        fac.emergency_beds_available = payload.emergency_beds_available
    if payload.ambulance_available is not None:
        fac.ambulance_available = payload.ambulance_available
    if payload.notes is not None:
        fac.notes = payload.notes
    record_audit(db, "facility.availability_updated", "healthcare_facility", fac.id, user=user, details={"status": fac.availability_status, "beds": fac.emergency_beds_available})
    db.commit()
    return {
        "id": fac.id, "name": fac.name, "availability_status": fac.availability_status,
        "emergency_beds_available": fac.emergency_beds_available, "ambulance_available": fac.ambulance_available,
    }


@facilities_router.get("/pre-alerts")
def hospital_pre_alerts(
    user: User = Depends(require_permissions("hospitals:pre_alerts")),
    db: Session = Depends(get_db),
):
    # EarlyGuard Healthcare responsibility is strictly scoped to Flood, Landslide & Motorcycle/Road Crash emergencies
    incidents = (
        db.query(EmergencyIncident)
        .filter(
            EmergencyIncident.incident_type.in_(["sos_flood", "sos_landslide", "sos_road_crash", "crash_auto"]),
            EmergencyIncident.status.in_(["submitted", "acknowledged", "assigned", "en_route", "on_scene"]),
        )
        .order_by(EmergencyIncident.created_at.desc())
        .limit(30)
        .all()
    )
    out = []
    for i in incidents:
        fac = db.query(HealthcareFacility).filter(HealthcareFacility.id == i.receiving_facility_id).first() if i.receiving_facility_id else None
        out.append({
            "incident_id": i.id, "incident_code": i.incident_code, "incident_type": i.incident_type,
            "severity": i.severity, "status": i.status, "casualties_estimate": i.casualties_estimate,
            "location_label": i.location_label, "description": i.description,
            "receiving_facility": fac.name if fac else "Unassigned",
            "is_simulated": i.is_simulated, "created_at": i.created_at.isoformat(),
        })
    return out
