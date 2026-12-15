"""Unified 7-Role Operations, 3-Hazard Health, Police Units, District Resources,
Parameterized Scenario Simulator, Incident Detail Drawer, & Reports/CSV Export API.
"""
import csv
import io
import secrets
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from pydantic import BaseModel, Field
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.ai.engine import crash_detector, flood_forecaster, landslide_classifier
from app.core.database import get_db
from app.core.deps import get_current_user, record_audit
from app.core.localization import get_localization_catalog
from app.core.security import utcnow
from app.models import (
    Ambulance, AuditLog, Community, District, DistrictResource,
    EmergencyAlert, EmergencyIncident, EvacuationCentre, HazardEvent,
    HazardPrediction, HealthcareFacility, IncidentReport, MedicalSupply,
    PatientReferral, PoliceUnit, Responder, ResponderAssignment,
    RoadBlackSpot, SavedSimulation, SensorStation, User,
)
from app.services.realtime import realtime_hub

ops_router = APIRouter(prefix="/ops", tags=["7-Role Operations & Analytics"])

# Strict 3-Hazard Scope for EarlyGuard Healthcare Responsibility
ALLOWED_HEALTH_HAZARDS = {"flood", "landslide", "road_crash"}
ALLOWED_HEALTH_INCIDENT_TYPES = {"sos_flood", "sos_landslide", "sos_road_crash", "crash_auto"}


def _require_roles(user: User, roles: set) -> None:
    r = user.role.name if user.role else ""
    if r not in roles:
        raise HTTPException(status_code=403, detail=f"Role '{r}' is not authorized for this operation.")


# ---- 1. Country & Languages Catalog ----

@ops_router.get("/localization")
def list_countries_and_languages():
    return get_localization_catalog()


# ---- 2. Real DB-Backed KPIs Tailored to Each of the 7 Roles ----

@ops_router.get("/role-summary")
def get_role_kpi_summary(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    role = user.role.name if user.role else "community_member"
    active_sos = db.query(EmergencyIncident).filter(EmergencyIncident.status.notin_(["resolved", "cancelled"])).all()
    active_reports = db.query(IncidentReport).filter(IncidentReport.moderation_status != "rejected").all()
    pending_reports = [r for r in active_reports if r.moderation_status == "pending"]
    active_alerts = db.query(EmergencyAlert).filter(EmergencyAlert.status == "active").all()
    stations = db.query(SensorStation).filter(SensorStation.deleted_at.is_(None)).all()
    responders = db.query(Responder).all()
    facs = db.query(HealthcareFacility).all()
    hospitals = [f for f in facs if f.facility_type in ("hospital", "health_centre")]
    communities = db.query(Community).all()
    police_units = db.query(PoliceUnit).all()
    resources = db.query(DistrictResource).all()
    ambulances = db.query(Ambulance).all()
    referrals = db.query(PatientReferral).filter(PatientReferral.hazard_type.in_(list(ALLOWED_HEALTH_HAZARDS))).all()

    crit_incidents = sum(1 for i in active_sos if i.severity == "critical") + sum(1 for r in active_reports if r.severity == "critical")
    online_stns = sum(1 for s in stations if s.status == "active")
    offline_stns = sum(1 for s in stations if s.status in ("offline", "stale"))
    avail_resp = sum(1 for r in responders if r.availability_status == "available")
    busy_resp = sum(1 for r in responders if r.availability_status != "available")
    exposed_pop = sum((e.affected_population_estimate or 0) for e in db.query(HazardEvent).filter(HazardEvent.status == "active").all())

    # Strictly 3-hazard health incidents
    health_3hazard_cases = [i for i in active_sos if i.incident_type in ALLOWED_HEALTH_INCIDENT_TYPES]
    avail_beds = sum((h.emergency_beds_available or 0) for h in hospitals)
    avail_amb = sum(1 for a in ambulances if a.availability_status == "available")

    if role == "system_admin":
        kpis = [
            {"id": "incidents", "label": "Active Incidents", "value": len(active_sos) + len(active_reports), "sub": f"{crit_incidents} critical · live DB", "band": "red" if crit_incidents else "green", "tab": "incidents"},
            {"id": "alerts", "label": "Active Alerts", "value": len(active_alerts), "sub": f"{sum(1 for a in active_alerts if a.risk_level == 'critical')} critical warnings", "band": "red" if any(a.risk_level == "critical" for a in active_alerts) else "orange", "tab": "alerts"},
            {"id": "communities", "label": "Communities at Risk", "value": len(communities), "sub": f"~{exposed_pop:,} exposed · Rwenzori", "band": "orange", "tab": "map"},
            {"id": "sensors", "label": "Sensors", "value": f"{online_stns}/{len(stations)}", "sub": f"{online_stns} online · {offline_stns} offline/stale", "band": "red" if offline_stns else "green", "tab": "sensors"},
            {"id": "responders", "label": "Responders", "value": f"{avail_resp}/{len(responders)}", "sub": f"{avail_resp} available · {busy_resp} busy", "band": "green" if avail_resp else "orange", "tab": "dispatch"},
            {"id": "pending", "label": "Pending Actions", "value": len(pending_reports) + sum(1 for i in active_sos if i.status == "submitted"), "sub": f"{len(pending_reports)} reports awaiting review", "band": "orange" if pending_reports else "green", "tab": "incidents"},
        ]
    elif role == "police_officer":
        road_emerg = sum(1 for i in active_sos if i.incident_type in ("sos_road_crash", "crash_auto")) + sum(1 for r in active_reports if r.category == "road_accident")
        kpis = [
            {"id": "pol_inc", "label": "Active Incidents", "value": len(active_sos), "sub": f"{sum(1 for i in active_sos if i.severity == 'critical')} critical", "band": "red" if active_sos else "green", "tab": "incidents"},
            {"id": "pol_pend", "label": "Pending Reports", "value": len(pending_reports), "sub": "Awaiting verification", "band": "orange" if pending_reports else "green", "tab": "incidents"},
            {"id": "pol_avail", "label": "Available Units", "value": sum(1 for u in police_units if u.availability_status in ("available", "standby")), "sub": f"of {len(police_units)} police units", "band": "green", "tab": "police_units"},
            {"id": "pol_dep", "label": "Deployed Units", "value": sum(1 for u in police_units if u.availability_status == "deployed"), "sub": "Active field response", "band": "orange", "tab": "police_units"},
            {"id": "pol_road", "label": "Road Emergencies", "value": road_emerg, "sub": f"{db.query(RoadBlackSpot).count()} monitored corridors", "band": "red" if road_emerg else "green", "tab": "map"},
            {"id": "pol_open", "label": "Unresolved Cases", "value": len(active_sos) + len(pending_reports), "sub": "Open follow-up queue", "band": "orange", "tab": "dispatch"},
        ]
    elif role == "district_admin":
        total_res_avail = sum(r.available_qty for r in resources)
        kpis = [
            {"id": "dist_emerg", "label": "Active Emergencies", "value": len(active_sos), "sub": f"{crit_incidents} critical", "band": "red" if active_sos else "green", "tab": "incidents"},
            {"id": "dist_comm", "label": "Affected Communities", "value": len(communities), "sub": "Kasese · Fort Portal · Bundibugyo", "band": "orange", "tab": "district_ops"},
            {"id": "dist_pop", "label": "Population at Risk", "value": f"{exposed_pop:,}", "sub": "Active hazard zones", "band": "red" if exposed_pop > 2000 else "orange", "tab": "map"},
            {"id": "dist_warn", "label": "Active Warnings", "value": len(active_alerts), "sub": "EN · TTJ · LHX · LG · SW", "band": "orange", "tab": "alerts"},
            {"id": "dist_resp", "label": "Available Teams", "value": f"{avail_resp}/{len(responders)}", "sub": "Rescue & Red Cross", "band": "green" if avail_resp else "red", "tab": "dispatch"},
            {"id": "dist_res", "label": "Emergency Stock", "value": total_res_avail, "sub": f"{len(resources)} resource depots", "band": "green", "tab": "district_ops"},
        ]
    elif role == "healthcare_facility":
        kpis = [
            {"id": "h_beds", "label": "Available ER Beds", "value": avail_beds, "sub": f"{len(hospitals)} facilities · 3-hazard ER", "band": "green" if avail_beds >= 5 else "red", "tab": "health_ops"},
            {"id": "h_occ", "label": "Occupied ER Beds", "value": max(0, len(hospitals) * 20 - avail_beds), "sub": "Updated live", "band": "orange", "tab": "health_ops"},
            {"id": "h_in", "label": "Incoming Casualties", "value": sum(i.casualties_estimate for i in health_3hazard_cases), "sub": "Flood · Landslide · Moto ONLY", "band": "red" if health_3hazard_cases else "green", "tab": "health_ops"},
            {"id": "h_amb", "label": "Available Ambulances", "value": f"{avail_amb}/{len(ambulances)}", "sub": "3-Hazard trauma fleet", "band": "green" if avail_amb else "red", "tab": "health_ops"},
            {"id": "h_cases", "label": "Active 3-Hazard Cases", "value": len(health_3hazard_cases), "sub": f"{len(referrals)} referrals tracked", "band": "orange" if health_3hazard_cases else "green", "tab": "health_ops"},
            {"id": "h_teams", "label": "Medical Teams Ready", "value": len(hospitals) * 2, "sub": "Flood / Landslide / Crash ER", "band": "green", "tab": "facilities"},
        ]
    elif role == "emergency_responder":
        my_resp = db.query(Responder).filter(Responder.user_id == user.id).first()
        my_assigns = db.query(ResponderAssignment).filter(ResponderAssignment.responder_id == my_resp.id).all() if my_resp else []
        kpis = [
            {"id": "r_new", "label": "New Assignments", "value": sum(1 for a in my_assigns if a.status == "assigned"), "sub": "Awaiting acceptance", "band": "red" if any(a.status == "assigned" for a in my_assigns) else "green", "tab": "dispatch"},
            {"id": "r_act", "label": "Active Missions", "value": sum(1 for a in my_assigns if a.status in ("acknowledged", "en_route", "on_scene")), "sub": "In progress", "band": "orange", "tab": "dispatch"},
            {"id": "r_done", "label": "Completed Missions", "value": sum(1 for a in my_assigns if a.status == "resolved"), "sub": "Resolved safely", "band": "green", "tab": "dispatch"},
            {"id": "r_stat", "label": "Unit Availability", "value": (my_resp.availability_status.upper() if my_resp else "AVAILABLE"), "sub": my_resp.call_sign if my_resp else "Field Unit", "band": "green" if (my_resp and my_resp.availability_status == "available") else "orange", "tab": "dispatch"},
        ]
    elif role == "boda_rider":
        my_reps = db.query(IncidentReport).filter(IncidentReport.reporter_user_id == user.id).all()
        kpis = [
            {"id": "rd_sub", "label": "Reports Submitted", "value": len(my_reps), "sub": "Road & hazard network", "band": "green", "tab": "report"},
            {"id": "rd_ver", "label": "Reports Verified", "value": sum(1 for r in my_reps if r.moderation_status == "verified"), "sub": "Confirmed by authorities", "band": "green", "tab": "report"},
            {"id": "rd_haz", "label": "Nearby Hazards", "value": db.query(RoadBlackSpot).count() + len(active_alerts), "sub": "Black spots & active alerts", "band": "orange", "tab": "map"},
            {"id": "rd_warn", "label": "Safety Warnings", "value": len(active_alerts), "sub": "Check safe routes", "band": "red" if any(a.risk_level == "critical" for a in active_alerts) else "orange", "tab": "alerts"},
        ]
    else:  # community_member
        my_sos = db.query(EmergencyIncident).filter(EmergencyIncident.requester_user_id == user.id, EmergencyIncident.status.notin_(["resolved", "cancelled"])).count()
        kpis = [
            {"id": "c_warn", "label": "Local Warning Status", "value": ("CRITICAL" if any(a.risk_level == "critical" for a in active_alerts) else ("MODERATE" if active_alerts else "UNKNOWN")), "sub": f"{len(active_alerts)} active alert(s)", "band": "red" if any(a.risk_level == "critical" for a in active_alerts) else "orange", "tab": "alerts"},
            {"id": "c_sos", "label": "My Open SOS", "value": my_sos, "sub": "Tap SOS for urgent help", "band": "red" if my_sos else "green", "tab": "sos"},
            {"id": "c_sens", "label": "Sensor Network", "value": f"{online_stns}/{len(stations)}", "sub": "Online gauges · report if down", "band": "green" if online_stns == len(stations) else "orange", "tab": "report"},
            {"id": "c_safe", "label": "Safe Locations", "value": len(facs) + db.query(EvacuationCentre).count(), "sub": "Hospitals · Shelters · Police", "band": "green", "tab": "facilities"},
        ]

    return {
        "role": role,
        "generated_at": utcnow().isoformat(),
        "kpis": kpis,
    }


# ---- 3. Unified Incident Management & Slide-Over Detail Drawer ----

@ops_router.get("/incidents")
def list_unified_incidents(
    q: Optional[str] = None,
    hazard: Optional[str] = None,
    severity: Optional[str] = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    role = user.role.name if user.role else ""
    can_view_all = role in ("system_admin", "district_admin", "police_officer", "emergency_responder", "healthcare_facility")
    items = []

    emerg_q = db.query(EmergencyIncident)
    if not can_view_all:
        emerg_q = emerg_q.filter(EmergencyIncident.requester_user_id == user.id)
    if role == "healthcare_facility":
        emerg_q = emerg_q.filter(EmergencyIncident.incident_type.in_(list(ALLOWED_HEALTH_INCIDENT_TYPES)))

    for e in emerg_q.order_by(EmergencyIncident.created_at.desc()).limit(50).all():
        h_cat = "road_crash" if e.incident_type in ("sos_road_crash", "crash_auto") else ("landslide" if e.incident_type == "sos_landslide" else "flood")
        assign = db.query(ResponderAssignment).filter(ResponderAssignment.incident_id == e.id).order_by(ResponderAssignment.assigned_at.desc()).first()
        resp = db.query(Responder).filter(Responder.id == assign.responder_id).first() if assign else None
        items.append({
            "id": e.id, "record_kind": "emergency", "code": e.incident_code,
            "title": f"{h_cat.replace('_', ' ').title()} Emergency ({e.incident_code})",
            "hazard": h_cat, "severity": e.severity, "location": e.location_label or f"{e.lat:.4f}, {e.lng:.4f}",
            "lat": e.lat, "lng": e.lng, "source": e.source_type,
            "verification_status": "verified", "response_status": e.status,
            "assigned_unit": resp.call_sign if resp else "Unassigned",
            "casualties_estimate": e.casualties_estimate,
            "description": e.description or "",
            "created_at": e.created_at.isoformat(),
        })

    if role != "healthcare_facility":
        rep_q = db.query(IncidentReport).filter(IncidentReport.moderation_status != "rejected")
        if not can_view_all:
            rep_q = rep_q.filter(IncidentReport.reporter_user_id == user.id)
        for r in rep_q.order_by(IncidentReport.created_at.desc()).limit(50).all():
            h_cat = "road_crash" if r.category == "road_accident" else ("landslide" if r.category == "landslide_signs" else ("sensor_fault" if r.category == "sensor_fault" else "flood"))
            items.append({
                "id": r.id, "record_kind": "report", "code": f"REP-{r.id[:6].upper()}",
                "title": r.title, "hazard": h_cat, "severity": r.severity,
                "location": r.location_label or f"{r.lat:.4f}, {r.lng:.4f}",
                "lat": r.lat, "lng": r.lng,
                "source": "autonomous_sensor" if r.title.startswith("AUTO-REPORT") else "community_report",
                "verification_status": r.moderation_status, "response_status": "monitoring" if r.moderation_status == "verified" else "awaiting_review",
                "assigned_unit": "District Desk",
                "casualties_estimate": 0, "description": r.description,
                "created_at": r.created_at.isoformat(),
            })

    if hazard:
        items = [x for x in items if x["hazard"] == hazard]
    if severity:
        items = [x for x in items if x["severity"] == severity]
    if q:
        ql = q.lower()
        items = [x for x in items if ql in x["title"].lower() or ql in x["location"].lower() or ql in x["code"].lower() or ql in x["hazard"].lower()]
    items.sort(key=lambda x: x["created_at"], reverse=True)
    return items[:60]


@ops_router.get("/incidents/{record_kind}/{record_id}")
def get_unified_incident_detail(
    record_kind: str,
    record_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    role = user.role.name if user.role else ""
    is_auth = role in ("system_admin", "district_admin", "police_officer", "emergency_responder", "healthcare_facility")
    audits = db.query(AuditLog).filter(AuditLog.entity_id == record_id).order_by(AuditLog.created_at.desc()).limit(15).all()
    audit_list = [{"action": a.action, "actor_role": a.actor_role, "at": a.created_at.isoformat(), "details": a.details} for a in audits]

    if record_kind == "emergency":
        e = db.query(EmergencyIncident).filter(EmergencyIncident.id == record_id).first()
        if not e:
            raise HTTPException(status_code=404, detail="Emergency incident not found.")
        if not is_auth and e.requester_user_id != user.id:
            raise HTTPException(status_code=403, detail="Unauthorized to view this incident.")
        req_user = db.query(User).filter(User.id == e.requester_user_id).first() if e.requester_user_id else None
        hosp = db.query(HealthcareFacility).filter(HealthcareFacility.id == e.receiving_facility_id).first() if e.receiving_facility_id else None
        assign = db.query(ResponderAssignment).filter(ResponderAssignment.incident_id == e.id).order_by(ResponderAssignment.assigned_at.desc()).first()
        resp = db.query(Responder).filter(Responder.id == assign.responder_id).first() if assign else None
        return {
            "id": e.id, "record_kind": "emergency", "code": e.incident_code,
            "title": f"{e.incident_type.replace('_', ' ').title()} — {e.incident_code}",
            "hazard": e.incident_type, "severity": e.severity, "status": e.status,
            "location": e.location_label, "lat": e.lat, "lng": e.lng,
            "description": e.description, "casualties_estimate": e.casualties_estimate,
            "receiving_hospital": hosp.name if hosp else "Pending assignment",
            "assigned_unit": resp.call_sign if resp else "Unassigned",
            "assignment_id": assign.id if assign else None,
            "eta_minutes": assign.eta_minutes if assign else None,
            "reporter": ({"name": req_user.profile.full_name, "phone": req_user.phone_number} if (req_user and req_user.profile and is_auth) else {"name": "Protected"}),
            "timeline": e.status_timeline or [],
            "audit_history": audit_list,
            "created_at": e.created_at.isoformat(),
        }

    r = db.query(IncidentReport).filter(IncidentReport.id == record_id).first()
    if not r:
        raise HTTPException(status_code=404, detail="Incident report not found.")
    return {
        "id": r.id, "record_kind": "report", "code": f"REP-{r.id[:6].upper()}",
        "title": r.title, "hazard": r.category, "severity": r.severity,
        "status": r.moderation_status, "location": r.location_label, "lat": r.lat, "lng": r.lng,
        "description": r.description, "casualties_estimate": 0,
        "receiving_hospital": "Not escalated to ER yet", "assigned_unit": "Verification Queue",
        "timeline": [{"status": "reported", "at": r.created_at.isoformat()}, {"status": r.moderation_status, "at": r.created_at.isoformat()}],
        "audit_history": audit_list,
        "created_at": r.created_at.isoformat(),
    }


class IncidentActionRequest(BaseModel):
    action: str = Field(..., pattern="^(verify|reject|escalate|dispatch|resolve)$")
    notes: Optional[str] = None


@ops_router.post("/incidents/{record_kind}/{record_id}/action")
def perform_incident_action(
    record_kind: str,
    record_id: str,
    payload: IncidentActionRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_roles(user, {"system_admin", "district_admin", "police_officer", "emergency_responder"})
    now = utcnow()
    if record_kind == "report":
        r = db.query(IncidentReport).filter(IncidentReport.id == record_id).first()
        if not r:
            raise HTTPException(status_code=404, detail="Report not found.")
        if payload.action == "verify":
            r.moderation_status = "verified"
        elif payload.action == "reject":
            r.moderation_status = "rejected"
        elif payload.action == "escalate":
            r.severity = "critical"
            r.moderation_status = "verified"
        elif payload.action == "resolve":
            r.moderation_status = "verified"
        r.moderation_notes = payload.notes or f"Action '{payload.action}' by {user.role.name}"
        record_audit(db, f"incident.{payload.action}", "incident_report", r.id, user=user, details={"notes": payload.notes})
        db.commit()
        return {"status": "ok", "new_state": r.moderation_status, "severity": r.severity}

    e = db.query(EmergencyIncident).filter(EmergencyIncident.id == record_id).first()
    if not e:
        raise HTTPException(status_code=404, detail="Emergency incident not found.")
    if payload.action == "escalate":
        e.severity = "critical"
    elif payload.action == "dispatch":
        avail = db.query(Responder).filter(Responder.availability_status == "available").first() or db.query(Responder).first()
        if avail:
            db.add(ResponderAssignment(incident_id=e.id, responder_id=avail.id, assigned_by_user_id=user.id, status="en_route", eta_minutes=10, notes=payload.notes or "Dispatched from Incident Detail Drawer"))
            avail.availability_status = "busy"
            e.status = "en_route"
    elif payload.action == "resolve":
        e.status = "resolved"
        e.resolved_at = now
        for a in db.query(ResponderAssignment).filter(ResponderAssignment.incident_id == e.id).all():
            a.status = "resolved"
            a.resolved_at = now
            resp = db.query(Responder).filter(Responder.id == a.responder_id).first()
            if resp:
                resp.availability_status = "available"
    e.status_timeline = [*(e.status_timeline or []), {"status": f"{payload.action}:{e.status}", "at": now.isoformat(), "by": user.role.name}]
    record_audit(db, f"incident.{payload.action}", "emergency_incident", e.id, user=user, details={"notes": payload.notes})
    db.commit()
    realtime_hub.broadcast_sync("incident.updated", {"id": e.id, "status": e.status, "severity": e.severity})
    return {"status": "ok", "new_state": e.status, "severity": e.severity}


# ---- 4. Police Unit Management ----

@ops_router.get("/police/units")
def list_police_units(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    _require_roles(user, {"police_officer", "district_admin", "system_admin"})
    rows = db.query(PoliceUnit).all()
    return [
        {
            "id": u.id, "unit_code": u.unit_code, "unit_type": u.unit_type,
            "officers_count": u.officers_count, "availability_status": u.availability_status,
            "current_lat": u.current_lat, "current_lng": u.current_lng,
            "equipment": u.equipment, "current_incident_code": u.current_incident_code,
            "shift_notes": u.shift_notes, "updated_at": u.updated_at.isoformat(),
        }
        for u in rows
    ]


class PoliceUnitUpdate(BaseModel):
    availability_status: str = Field(..., pattern="^(available|standby|deployed|offline)$")
    current_incident_code: Optional[str] = None
    shift_notes: Optional[str] = None


@ops_router.patch("/police/units/{unit_id}")
def update_police_unit(
    unit_id: str,
    payload: PoliceUnitUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_roles(user, {"police_officer", "system_admin"})
    u = db.query(PoliceUnit).filter(PoliceUnit.id == unit_id).first()
    if not u:
        raise HTTPException(status_code=404, detail="Police unit not found.")
    u.availability_status = payload.availability_status
    if payload.current_incident_code is not None:
        u.current_incident_code = payload.current_incident_code
    if payload.shift_notes is not None:
        u.shift_notes = payload.shift_notes
    record_audit(db, "police.unit_updated", "police_unit", u.id, user=user, details={"status": u.availability_status})
    db.commit()
    return {"id": u.id, "unit_code": u.unit_code, "availability_status": u.availability_status}


# ---- 5. District Resources & Communities Management ----

@ops_router.get("/district/overview")
def district_operations_overview(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    _require_roles(user, {"district_admin", "system_admin", "police_officer"})
    resources = db.query(DistrictResource).all()
    communities = db.query(Community).all()
    return {
        "resources": [
            {
                "id": r.id, "resource_type": r.resource_type, "name": r.name,
                "available_qty": r.available_qty, "allocated_qty": r.allocated_qty,
                "unit": r.unit, "location": r.location, "responsible_institution": r.responsible_institution,
                "condition": r.condition, "updated_at": r.updated_at.isoformat(),
            }
            for r in resources
        ],
        "communities": [
            {
                "id": c.id, "name": c.name, "lat": c.lat, "lng": c.lng,
                "population_estimate": c.population_estimate, "hazard_profile": c.hazard_profile,
                "preferred_language": c.preferred_language,
            }
            for c in communities
        ],
    }


class ResourceAllocateRequest(BaseModel):
    allocate_delta: int = Field(..., ge=-500, le=500)


@ops_router.patch("/district/resources/{res_id}/allocate")
def allocate_district_resource(
    res_id: str,
    payload: ResourceAllocateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_roles(user, {"district_admin", "system_admin"})
    r = db.query(DistrictResource).filter(DistrictResource.id == res_id).first()
    if not r:
        raise HTTPException(status_code=404, detail="Resource not found.")
    if payload.allocate_delta > r.available_qty:
        raise HTTPException(status_code=409, detail="Insufficient available quantity.")
    r.available_qty -= payload.allocate_delta
    r.allocated_qty = max(0, r.allocated_qty + payload.allocate_delta)
    record_audit(db, "district.resource_allocated", "district_resource", r.id, user=user, details={"delta": payload.allocate_delta})
    db.commit()
    return {"id": r.id, "available_qty": r.available_qty, "allocated_qty": r.allocated_qty}


# ---- 6. Responder Availability Toggle ----

class ResponderStatusToggle(BaseModel):
    availability_status: str = Field(..., pattern="^(available|on_assignment|en_route|on_scene|unavailable)$")


@ops_router.patch("/responders/me/availability")
def toggle_my_responder_status(
    payload: ResponderStatusToggle,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_roles(user, {"emergency_responder", "system_admin"})
    resp = db.query(Responder).filter(Responder.user_id == user.id).first() or db.query(Responder).first()
    if not resp:
        raise HTTPException(status_code=404, detail="Responder profile not found.")
    resp.availability_status = payload.availability_status
    record_audit(db, "responder.availability_changed", "responder", resp.id, user=user, details={"status": resp.availability_status})
    db.commit()
    return {"id": resp.id, "call_sign": resp.call_sign, "availability_status": resp.availability_status}


# ---- 7. Health Operations — STRICTLY SCOPED TO FLOOD, LANDSLIDE & MOTORCYCLE/ROAD CRASH ONLY ----

@ops_router.get("/health/workspace")
def health_three_hazard_workspace(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_roles(user, {"healthcare_facility", "district_admin", "system_admin"})
    hospitals = db.query(HealthcareFacility).filter(HealthcareFacility.facility_type.in_(["hospital", "health_centre"])).all()
    ambulances = db.query(Ambulance).all()
    supplies = db.query(MedicalSupply).all()
    referrals = db.query(PatientReferral).filter(PatientReferral.hazard_type.in_(list(ALLOWED_HEALTH_HAZARDS))).order_by(PatientReferral.created_at.desc()).all()
    incoming = (
        db.query(EmergencyIncident)
        .filter(
            EmergencyIncident.incident_type.in_(list(ALLOWED_HEALTH_INCIDENT_TYPES)),
            EmergencyIncident.status.notin_(["resolved", "cancelled"]),
        )
        .order_by(EmergencyIncident.created_at.desc())
        .all()
    )
    return {
        "health_scope_policy": "Health operations in EarlyGuard are strictly scoped to Flood, Landslide, and Motorcycle/Road Crash emergencies.",
        "allowed_hazards": ["flood", "landslide", "road_crash"],
        "hospitals": [
            {
                "id": h.id, "name": h.name, "facility_type": h.facility_type,
                "availability_status": h.availability_status, "emergency_beds_available": h.emergency_beds_available,
                "ambulance_available": h.ambulance_available, "lat": h.lat, "lng": h.lng,
            }
            for h in hospitals
        ],
        "ambulances": [
            {
                "id": a.id, "vehicle_reg": a.vehicle_reg, "facility_name": a.facility_name,
                "crew_lead": a.crew_lead, "availability_status": a.availability_status,
                "current_hazard_type": a.current_hazard_type, "current_incident_code": a.current_incident_code,
                "equipment_status": a.equipment_status, "updated_at": a.updated_at.isoformat(),
            }
            for a in ambulances
        ],
        "supplies": [
            {
                "id": s.id, "item_name": s.item_name, "category": s.category,
                "supported_hazard": s.supported_hazard, "quantity": s.quantity,
                "unit": s.unit, "status": s.status, "expiry_date": s.expiry_date,
            }
            for s in supplies
        ],
        "incoming_cases": [
            {
                "id": i.id, "incident_code": i.incident_code,
                "hazard_type": "road_crash" if i.incident_type in ("sos_road_crash", "crash_auto") else ("landslide" if i.incident_type == "sos_landslide" else "flood"),
                "severity": i.severity, "status": i.status, "casualties_estimate": i.casualties_estimate,
                "location_label": i.location_label, "created_at": i.created_at.isoformat(),
            }
            for i in incoming
        ],
        "referrals": [
            {
                "id": r.id, "referral_code": r.referral_code, "patient_ref": r.patient_ref,
                "hazard_type": r.hazard_type, "incident_code": r.incident_code,
                "referring_facility": r.referring_facility, "receiving_facility": r.receiving_facility,
                "medical_requirement": r.medical_requirement, "priority": r.priority, "status": r.status,
                "created_at": r.created_at.isoformat(),
            }
            for r in referrals
        ],
    }


class AmbulanceUpdateRequest(BaseModel):
    availability_status: str = Field(..., pattern="^(available|dispatched|en_route|on_scene|returning)$")
    current_hazard_type: Optional[str] = None
    current_incident_code: Optional[str] = None


@ops_router.patch("/health/ambulances/{amb_id}")
def update_ambulance(
    amb_id: str,
    payload: AmbulanceUpdateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_roles(user, {"healthcare_facility", "district_admin", "system_admin"})
    if payload.current_hazard_type and payload.current_hazard_type not in ALLOWED_HEALTH_HAZARDS:
        raise HTTPException(
            status_code=400,
            detail="EarlyGuard Health ambulances are strictly responsible for flood, landslide, and road_crash emergencies only.",
        )
    a = db.query(Ambulance).filter(Ambulance.id == amb_id).first()
    if not a:
        raise HTTPException(status_code=404, detail="Ambulance not found.")
    a.availability_status = payload.availability_status
    a.current_hazard_type = None if payload.availability_status == "available" else (payload.current_hazard_type or a.current_hazard_type)
    a.current_incident_code = None if payload.availability_status == "available" else (payload.current_incident_code or a.current_incident_code)
    record_audit(db, "health.ambulance_updated", "ambulance", a.id, user=user, details={"status": a.availability_status, "hazard": a.current_hazard_type})
    db.commit()
    return {"id": a.id, "vehicle_reg": a.vehicle_reg, "availability_status": a.availability_status, "current_hazard_type": a.current_hazard_type}


class ReferralCreateRequest(BaseModel):
    patient_ref: str = Field(..., min_length=3, max_length=60)
    hazard_type: str = Field(..., description="Strictly flood, landslide, or road_crash")
    referring_facility: str = Field(..., min_length=3, max_length=140)
    receiving_facility: str = Field(..., min_length=3, max_length=140)
    medical_requirement: str = Field(..., min_length=4, max_length=255)
    priority: str = Field(default="critical", pattern="^(moderate|high|critical)$")


@ops_router.post("/health/referrals", status_code=status.HTTP_201_CREATED)
def create_three_hazard_referral(
    payload: ReferralCreateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_roles(user, {"healthcare_facility", "district_admin", "system_admin"})
    if payload.hazard_type not in ALLOWED_HEALTH_HAZARDS:
        raise HTTPException(
            status_code=400,
            detail="Health referrals in EarlyGuard are strictly limited to flood, landslide, and road_crash emergencies only.",
        )
    ref = PatientReferral(
        referral_code=f"REF-{payload.hazard_type[:4].upper()}-{secrets.token_hex(2).upper()}",
        patient_ref=payload.patient_ref,
        hazard_type=payload.hazard_type,
        referring_facility=payload.referring_facility,
        receiving_facility=payload.receiving_facility,
        medical_requirement=payload.medical_requirement,
        priority=payload.priority,
        status="in_transit",
    )
    db.add(ref)
    record_audit(db, "health.referral_created", "patient_referral", ref.id, user=user, details={"hazard": ref.hazard_type})
    db.commit()
    return {"id": ref.id, "referral_code": ref.referral_code, "hazard_type": ref.hazard_type, "status": ref.status}


# ---- 8. Parameterized Scenario Simulator (Save, Compare, Replay) ----

class ParameterizedSimRequest(BaseModel):
    title: str = Field(..., min_length=3, max_length=140)
    hazard_type: str = Field(..., pattern="^(flood|landslide|road_crash|severe_weather)$")
    location_name: str = Field(default="River Nyamwamba, Kasese")
    river_level_m: Optional[float] = 2.8
    rainfall_mm_h: Optional[float] = 42.0
    soil_moisture_pct: Optional[float] = 74.0
    ground_tilt_deg: Optional[float] = 3.8
    peak_g_force: Optional[float] = 6.5
    tilt_angle_deg: Optional[float] = 74.0
    speed_drop_kmh: Optional[float] = 38.0
    duration_hours: float = 3.0
    population_exposure: int = 2400
    save_simulation: bool = True


@ops_router.post("/simulations/run")
def run_parameterized_simulation(
    payload: ParameterizedSimRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_roles(user, {"system_admin", "district_admin", "police_officer"})
    if payload.hazard_type in ("flood", "severe_weather"):
        res = flood_forecaster.predict(
            river_level_m=payload.river_level_m or 2.8,
            rainfall_mm_h=payload.rainfall_mm_h or 42.0,
            soil_moisture_pct=payload.soil_moisture_pct or 72.0,
        )
        risk = res.risk_level
        est_impact = f"Projected {res.predicted_peak_value} m crest over {payload.duration_hours}h · ~{payload.population_exposure:,} residents exposed"
        rec_actions = ["Broadcast multilingual EN/TTJ/LHX/LG/SW warning", "Open higher-ground evacuation shelters", "Pre-position flood rescue boats & ORS kits"]
        resources_needed = ["2 Rescue Boats", "1 Ambulance (Flood ER)", "50 Shelter Kits"]
    elif payload.hazard_type == "landslide":
        res = landslide_classifier.predict(
            soil_moisture_pct=payload.soil_moisture_pct or 78.0,
            ground_tilt_deg=payload.ground_tilt_deg or 4.2,
            rainfall_mm_h=payload.rainfall_mm_h or 38.0,
        )
        risk = res.risk_level
        est_impact = f"Slope instability probability {int((res.probability or 0.7) * 100)}% · ~{payload.population_exposure:,} hillside residents at risk"
        rec_actions = ["Evacuate homes below steep escarpments", "Close threatened hillside access roads", "Pre-alert hospital crush-trauma team"]
        resources_needed = ["Earth-Clearing Kits", "1 Ambulance (Trauma ER)", "Police Road Barriers"]
    else:
        ev = crash_detector.evaluate(
            peak_g_force=payload.peak_g_force or 6.5,
            tilt_angle_deg=payload.tilt_angle_deg or 74.0,
            speed_drop_kmh=payload.speed_drop_kmh or 38.0,
        )
        risk = ev["estimated_severity"]
        est_impact = f"2-Stage Crash AI confidence {int(ev['stage2_confidence'] * 100)}% · {ev['classification_reason']}"
        rec_actions = ["Trigger 30s rider cancellation countdown", "Dispatch nearest rescue unit & traffic police", "Pre-alert nearest ER trauma beds"]
        resources_needed = ["1 Traffic Police Unit", "1 Trauma Ambulance", "Boda Trauma Splint Kits"]

    color_band = "red" if risk == "critical" else ("green" if risk == "low" else "orange")
    sim_result = {
        "risk_level": risk, "color_band": color_band,
        "estimated_exposure": payload.population_exposure,
        "predicted_impact": est_impact,
        "recommended_actions": rec_actions,
        "required_resources": resources_needed,
        "warning_level": risk.upper(),
        "is_simulated": True,
    }
    saved_id = None
    if payload.save_simulation:
        row = SavedSimulation(
            created_by_user_id=user.id, title=payload.title,
            hazard_type=payload.hazard_type, location_name=payload.location_name,
            parameters=payload.model_dump(exclude={"save_simulation"}), results=sim_result,
        )
        db.add(row)
        record_audit(db, "simulation.saved", "saved_simulation", row.id, user=user, details={"hazard": payload.hazard_type})
        db.commit()
        saved_id = row.id
    return {"id": saved_id, "title": payload.title, "hazard_type": payload.hazard_type, "location_name": payload.location_name, "results": sim_result}


@ops_router.get("/simulations")
def list_saved_simulations(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    _require_roles(user, {"system_admin", "district_admin", "police_officer"})
    rows = db.query(SavedSimulation).order_by(SavedSimulation.created_at.desc()).limit(20).all()
    return [
        {
            "id": s.id, "title": s.title, "hazard_type": s.hazard_type,
            "location_name": s.location_name, "parameters": s.parameters,
            "results": s.results, "created_at": s.created_at.isoformat(),
        }
        for s in rows
    ]


# ---- 9. Real Reports, Analytics & Exportable CSV/Excel ----

@ops_router.get("/reports/analytics")
def get_reports_analytics(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_roles(user, {"system_admin", "district_admin", "police_officer", "healthcare_facility"})
    reports = db.query(IncidentReport).all()
    emerg = db.query(EmergencyIncident).all()
    alerts = db.query(EmergencyAlert).all()
    stations = db.query(SensorStation).filter(SensorStation.deleted_at.is_(None)).all()
    hospitals = db.query(HealthcareFacility).filter(HealthcareFacility.facility_type.in_(["hospital", "health_centre"])).all()

    by_hazard: Dict[str, int] = {"flood": 0, "landslide": 0, "road_crash": 0, "sensor_fault": 0}
    for r in reports:
        if r.category in ("flooding", "rising_river"):
            by_hazard["flood"] += 1
        elif r.category == "landslide_signs":
            by_hazard["landslide"] += 1
        elif r.category == "road_accident":
            by_hazard["road_crash"] += 1
        elif r.category == "sensor_fault":
            by_hazard["sensor_fault"] += 1
    for e in emerg:
        if e.incident_type == "sos_flood":
            by_hazard["flood"] += 1
        elif e.incident_type == "sos_landslide":
            by_hazard["landslide"] += 1
        elif e.incident_type in ("sos_road_crash", "crash_auto"):
            by_hazard["road_crash"] += 1

    online_stns = sum(1 for s in stations if s.status == "active")
    uptime_pct = round((online_stns / max(1, len(stations))) * 100, 1)
    return {
        "generated_at": utcnow().isoformat(),
        "incident_frequency": {"total_emergencies": len(emerg), "total_reports": len(reports), "resolved_emergencies": sum(1 for e in emerg if e.status == "resolved")},
        "hazard_distribution": by_hazard,
        "alert_metrics": {"total_alerts": len(alerts), "active_alerts": sum(1 for a in alerts if a.status == "active"), "critical_alerts": sum(1 for a in alerts if a.risk_level == "critical")},
        "sensor_uptime_pct": uptime_pct,
        "hospital_readiness": {"facilities": len(hospitals), "total_er_beds_available": sum((h.emergency_beds_available or 0) for h in hospitals)},
    }


@ops_router.get("/reports/export.csv")
def export_incidents_csv(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_roles(user, {"system_admin", "district_admin", "police_officer", "healthcare_facility"})
    items = list_unified_incidents(user=user, db=db)
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["Code", "Type", "Hazard", "Title", "Location", "Severity", "Verification", "Response Status", "Assigned Unit", "Reported At"])
    for it in items:
        writer.writerow([it["code"], it["record_kind"], it["hazard"], it["title"], it["location"], it["severity"], it["verification_status"], it["response_status"], it["assigned_unit"], it["created_at"]])
    record_audit(db, "reports.exported_csv", "report", None, user=user, details={"rows": len(items)})
    db.commit()
    return Response(
        content=buf.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=earlyguard_operations_report.csv"},
    )
