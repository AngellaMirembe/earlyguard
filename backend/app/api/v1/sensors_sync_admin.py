from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.ai.engine import TRAINED_BUNDLE, agriculture_adapter
from app.api.v1.hazards import _latest_station_metrics, get_dashboard
from app.core.config import get_settings
from app.core.database import get_db
from app.core.deps import get_current_user, record_audit, require_permissions
from app.core.geo import validate_coordinates
from app.core.security import utcnow
from app.integrations.huawei.adapters import huawei_registry
from app.integrations.notifications.hub import notification_hub
from app.models import (
    AIModel, AlertAcknowledgement, AuditLog, District, EmergencyAlert,
    EmergencyIncident, EvacuationCentre, Gateway, HazardPrediction,
    IncidentReport, OfflineSyncMutation, Role, SectorPlugin, Sensor,
    SensorReading, SensorStation, User,
)
from app.schemas.schemas import (
    AdminRoleUpdateRequest, OfflineSyncBatchRequest, SensorBatchIngestRequest,
)
from app.services.demo_simulator import run_demo_scenario
from app.services.realtime import realtime_hub

sensors_router = APIRouter(prefix="/sensors", tags=["IoT Sensors & Gateways"])
sync_router = APIRouter(prefix="/sync", tags=["Offline Synchronization"])
admin_router = APIRouter(prefix="/admin", tags=["Administration & Governance"])
sectors_router = APIRouter(prefix="/sectors", tags=["Plug-In Sectors"])
demo_router = APIRouter(prefix="/demo", tags=["Demo Simulation Engine"])
settings = get_settings()


# ---- Sensors & Gateways ----

@sensors_router.get("/stations")
def list_all_stations(db: Session = Depends(get_db)):
    stns = db.query(SensorStation).filter(SensorStation.deleted_at.is_(None)).all()
    gws = db.query(Gateway).all()
    return {
        "gateways": [
            {
                "id": g.id, "code": g.code, "name": g.name, "hardware_model": g.hardware_model,
                "status": g.status, "siren_connected": g.siren_connected,
                "local_inference_active": g.local_inference_active,
                "huawei_iotda_device_id": g.huawei_iotda_device_id,
                "is_simulated": g.is_simulated,
                "last_heartbeat_at": g.last_heartbeat_at.isoformat() if g.last_heartbeat_at else None,
            }
            for g in gws
        ],
        "stations": [_latest_station_metrics(db, s) for s in stns],
    }


@sensors_router.post("/ingest", status_code=status.HTTP_201_CREATED)
def ingest_sensor_batch(
    payload: SensorBatchIngestRequest,
    user: User = Depends(require_permissions("sensors:manage")),
    db: Session = Depends(get_db),
):
    now = utcnow()
    ingested = 0
    for item in payload.readings:
        stn = db.query(SensorStation).filter(SensorStation.code == item.station_code).first()
        if not stn:
            continue
        sensor = db.query(Sensor).filter(Sensor.station_id == stn.id, Sensor.sensor_type == item.metric).first()
        if not sensor:
            sensor = Sensor(station_id=stn.id, sensor_type=item.metric, unit=item.unit, is_simulated=item.is_simulated)
            db.add(sensor)
            db.flush()
        ts = item.recorded_at or now
        db.add(SensorReading(
            station_id=stn.id, sensor_id=sensor.id, metric=item.metric, value=item.value, unit=item.unit,
            quality_flag="simulated" if item.is_simulated else "valid",
            is_simulated=item.is_simulated, data_source=item.data_source, recorded_at=ts,
        ))
        stn.last_reading_at = ts
        ingested += 1
    if payload.gateway_code:
        gw = db.query(Gateway).filter(Gateway.code == payload.gateway_code).first()
        if gw:
            gw.last_heartbeat_at = now
            gw.status = "online"
    db.commit()
    from app.workers.autonomous_monitor import autonomous_monitor
    auto_cycle = autonomous_monitor.run_cycle(db) if autonomous_monitor.enabled else None
    realtime_hub.broadcast_sync("sensor.updated", {"ingested": ingested, "gateway_code": payload.gateway_code})
    return {"ingested": ingested, "synced_at": now.isoformat(), "autonomous_evaluation": auto_cycle}


# ---- Mobile Offline Synchronization ----

@sync_router.post("/batch")
def sync_offline_batch(
    payload: OfflineSyncBatchRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Idempotent offline-first sync endpoint.

    Processes queued client mutations (reports, SOS, alert acknowledgements),
    prevents duplicate creation via client_mutation_id, and returns a fresh offline cache snapshot.
    """
    results = []
    now = utcnow()
    for m in payload.mutations:
        prev = db.query(OfflineSyncMutation).filter(OfflineSyncMutation.client_mutation_id == m.client_mutation_id).first()
        if prev:
            results.append({"client_mutation_id": m.client_mutation_id, "status": "already_synced", "server_entity_id": prev.server_entity_id})
            continue

        try:
            entity_id = None
            if m.mutation_type == "incident_report":
                p = m.payload
                ok, err = validate_coordinates(float(p["lat"]), float(p["lng"]))
                if not ok:
                    results.append({"client_mutation_id": m.client_mutation_id, "status": "rejected_invalid_gps", "error": err})
                    continue
                rep = IncidentReport(
                    reporter_user_id=user.id,
                    district_id=user.profile.district_id if user.profile else None,
                    category=p.get("category", "other"),
                    severity=p.get("severity", "moderate"),
                    title=p["title"],
                    description=p["description"],
                    lat=float(p["lat"]),
                    lng=float(p["lng"]),
                    location_label=p.get("location_label"),
                    client_mutation_id=m.client_mutation_id,
                    is_simulated=settings.SIMULATION_ENABLED and user.is_seeded_account,
                )
                db.add(rep)
                db.flush()
                entity_id = rep.id
            elif m.mutation_type == "sos_create":
                p = m.payload
                ok, err = validate_coordinates(float(p["lat"]), float(p["lng"]))
                if not ok:
                    results.append({"client_mutation_id": m.client_mutation_id, "status": "rejected_invalid_gps", "error": err})
                    continue
                import secrets
                inc = EmergencyIncident(
                    incident_code=f"EG-OFF-{secrets.token_hex(3).upper()}",
                    requester_user_id=user.id,
                    district_id=user.profile.district_id if user.profile else None,
                    incident_type=p.get("incident_type", "sos_medical"),
                    source_type="phone_sos",
                    severity=p.get("severity", "critical"),
                    status="submitted",
                    lat=float(p["lat"]),
                    lng=float(p["lng"]),
                    description=p.get("description", "Synced offline SOS request"),
                    status_timeline=[{"status": "created_offline", "at": (m.created_at or now).isoformat()}, {"status": "submitted", "at": now.isoformat()}],
                    client_mutation_id=m.client_mutation_id,
                    is_simulated=settings.SIMULATION_ENABLED and user.is_seeded_account,
                )
                db.add(inc)
                db.flush()
                entity_id = inc.id
            elif m.mutation_type == "alert_ack":
                aid = m.payload["alert_id"]
                db.add(AlertAcknowledgement(alert_id=aid, user_id=user.id, status=m.payload.get("status", "acknowledged")))
                entity_id = aid

            db.add(OfflineSyncMutation(
                client_mutation_id=m.client_mutation_id,
                user_id=user.id,
                mutation_type=m.mutation_type,
                status="applied",
                server_entity_id=entity_id,
            ))
            results.append({"client_mutation_id": m.client_mutation_id, "status": "applied", "server_entity_id": entity_id})
        except Exception as exc:
            results.append({"client_mutation_id": m.client_mutation_id, "status": "error", "error": str(exc)})

    db.commit()

    # Build fresh cache snapshot for mobile SQLite store
    evac = db.query(EvacuationCentre).all()
    dash = get_dashboard(district_id=payload.district_id, user=user, db=db)
    return {
        "synced_at": now.isoformat(),
        "mutation_results": results,
        "cache_snapshot": {
            "dashboard": dash,
            "evacuation_centres": [
                {"id": c.id, "name": c.name, "lat": c.lat, "lng": c.lng, "status": c.status, "capacity": c.capacity, "current_occupancy": c.current_occupancy}
                for c in evac
            ],
        },
    }


# ---- Administration & Governance ----

@admin_router.get("/health")
def system_health(db: Session = Depends(get_db)):
    user_count = db.query(func.count(User.id)).scalar()
    station_count = db.query(func.count(SensorStation.id)).scalar()
    return {
        "status": "healthy",
        "version": settings.APP_VERSION,
        "environment": settings.ENVIRONMENT,
        "database_dialect": settings.database_dialect_label,
        "metrics": {
            "users": user_count,
            "sensor_stations": station_count,
            "active_websocket_clients": realtime_hub.active_connections,
        },
        "huawei_integrations": huawei_registry.all_statuses(),
        "notification_channels": notification_hub.channel_statuses(),
    }


@admin_router.get("/users")
def admin_list_users(
    user: User = Depends(require_permissions("users:manage")),
    db: Session = Depends(get_db),
):
    rows = db.query(User).filter(User.deleted_at.is_(None)).order_by(User.created_at.desc()).limit(100).all()
    return [
        {
            "id": u.id, "username": u.username, "email": u.email, "phone_number": u.phone_number,
            "role": u.role.name if u.role else None,
            "full_name": u.profile.full_name if u.profile else "",
            "is_active": u.is_active,
            "last_login_at": u.last_login_at.isoformat() if u.last_login_at else None,
        }
        for u in rows
    ]


@admin_router.patch("/users/{target_user_id}/role")
def admin_update_user_role(
    target_user_id: str,
    payload: AdminRoleUpdateRequest,
    user: User = Depends(require_permissions("users:manage")),
    db: Session = Depends(get_db),
):
    target = db.query(User).filter(User.id == target_user_id).first()
    if not target:
        raise HTTPException(status_code=404, detail="User not found.")
    role = db.query(Role).filter(Role.name == payload.role_name).first()
    if not role:
        raise HTTPException(status_code=400, detail=f"Unknown role: {payload.role_name}")
    target.role_id = role.id
    if payload.is_active is not None:
        target.is_active = payload.is_active
    record_audit(db, "admin.user_role_updated", "user", target.id, user=user, details={"new_role": role.name, "is_active": target.is_active})
    db.commit()
    return {"id": target.id, "role": role.name, "is_active": target.is_active}


@admin_router.get("/audit-logs")
def admin_audit_logs(
    limit: int = Query(default=60, le=200),
    user: User = Depends(require_permissions("audit:read")),
    db: Session = Depends(get_db),
):
    rows = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit).all()
    return [
        {
            "id": l.id, "actor_user_id": l.actor_user_id, "actor_role": l.actor_role,
            "action": l.action, "entity_type": l.entity_type, "entity_id": l.entity_id,
            "ip_address": l.ip_address, "details": l.details, "created_at": l.created_at.isoformat(),
        }
        for l in rows
    ]


@admin_router.get("/ai-models")
def list_ai_models(
    user: User = Depends(require_permissions("analytics:read")),
    db: Session = Depends(get_db),
):
    models = db.query(AIModel).order_by(AIModel.created_at.desc()).all()
    trained = TRAINED_BUNDLE.get("models", {})
    key_map = {"flood": "flood", "landslide": "landslide", "crash_detection": "motorcycle_crash", "road_crash": "motorcycle_crash"}
    out = []
    for m in models:
        t_info = trained.get(key_map.get(m.hazard_type, ""), {})
        merged_metrics = {**(m.evaluation_metrics or {}), **{k: v for k, v in t_info.items() if k not in ("weights", "bias", "features")}}
        out.append({
            "id": m.id, "name": m.name, "hazard_type": m.hazard_type,
            "version": TRAINED_BUNDLE.get("version", m.version) if t_info else m.version,
            "engine_type": "hybrid_physics_ml" if t_info else m.engine_type, "framework": m.framework,
            "training_status": "trained_calibrated" if t_info else m.training_status,
            "deployment_status": m.deployment_status,
            "evaluation_metrics": merged_metrics,
            "features": t_info.get("features", []),
            "provenance_notes": TRAINED_BUNDLE.get("dataset_provenance", m.provenance_notes),
            "is_scientifically_validated": m.is_scientifically_validated,
            "deployed_at": m.deployed_at.isoformat(),
        })
    return out


@admin_router.post("/ai-models/{model_id}/rollback")
def rollback_ai_model(
    model_id: str,
    user: User = Depends(require_permissions("ai:manage")),
    db: Session = Depends(get_db),
):
    m = db.query(AIModel).filter(AIModel.id == model_id).first()
    if not m:
        raise HTTPException(status_code=404, detail="AI model not found.")
    m.deployment_status = "rolled_back"
    record_audit(db, "ai.model_rolled_back", "ai_model", m.id, user=user, details={"name": m.name, "version": m.version})
    db.commit()
    return {"id": m.id, "name": m.name, "deployment_status": m.deployment_status}


@admin_router.get("/analytics")
def district_analytics(
    user: User = Depends(require_permissions("analytics:read")),
    db: Session = Depends(get_db),
):
    return {
        "database_dialect": settings.database_dialect_label,
        "summary": {
            "districts_monitored": db.query(func.count(District.id)).scalar(),
            "active_alerts": db.query(func.count(EmergencyAlert.id)).filter(EmergencyAlert.status == "active").scalar(),
            "total_emergency_incidents": db.query(func.count(EmergencyIncident.id)).scalar(),
            "open_emergencies": db.query(func.count(EmergencyIncident.id)).filter(EmergencyIncident.status.notin_(["resolved", "cancelled"])).scalar(),
            "community_reports": db.query(func.count(IncidentReport.id)).scalar(),
            "pending_reports": db.query(func.count(IncidentReport.id)).filter(IncidentReport.moderation_status == "pending").scalar(),
            "active_stations": db.query(func.count(SensorStation.id)).filter(SensorStation.status == "active").scalar(),
            "predictions_logged": db.query(func.count(HazardPrediction.id)).scalar(),
        },
        "huawei_integrations": huawei_registry.all_statuses(),
    }


# ---- Plug-In Sectors ----

@sectors_router.get("")
def list_sector_plugins(db: Session = Depends(get_db)):
    plugins = db.query(SectorPlugin).all()
    agri_sample = agriculture_adapter.evaluate(soil_moisture_pct=48.2, temperature_c=21.2, humidity_pct=82.0)
    return {
        "plugins": [
            {
                "id": p.id, "slug": p.slug, "name": p.name, "version": p.version,
                "description": p.description, "status": p.status, "sensor_schema": p.sensor_schema,
                "model_adapter": p.model_adapter, "alert_rules": p.alert_rules,
            }
            for p in plugins
        ],
        "agriculture_live_proof": agri_sample,
    }


# ---- Authorized Scenario Simulation Engine ----

@demo_router.post("/simulate/{scenario}")
def trigger_scenario_simulation(
    scenario: str,
    user: User = Depends(require_permissions("scenarios:simulate")),
    db: Session = Depends(get_db),
):
    if not settings.SIMULATION_ENABLED:
        raise HTTPException(status_code=403, detail="Scenario simulation engine is disabled.")
    result = run_demo_scenario(db, scenario, user)
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    record_audit(db, f"scenario.simulate.{scenario}", "simulation", None, user=user, details={"scenario": scenario})
    db.commit()
    return result
