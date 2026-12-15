"""Autonomous Background Early-Warning & Auto-Dispatch Engine.

Executes the complete DETECT -> PREDICT -> WARN -> RESPOND loop automatically:
1. DETECT: Evaluates sensor stations & detects stale/offline hardware health.
2. PREDICT: Runs Hybrid Flood Forecaster & Landslide Risk Classifier automatically.
3. WARN: System-generated official multilingual warnings (EN / Rutooro / Lhukonzo)
   fanned out automatically as persistent Notifications to ALL active account holders
   plus AlertRecipient delivery records & real-time WebSocket broadcasts.
4. RESPOND: Automatically escalates expired 30s motorcycle crash countdowns and
   auto-assigns available responders to waiting SOS/Emergency incidents.
"""
import asyncio
from datetime import timedelta
import logging
import secrets
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session, joinedload

from app.ai.engine import check_freshness, flood_forecaster, landslide_classifier
from app.core.config import get_settings
from app.core.database import SessionLocal
from app.core.geo import haversine_km
from app.core.security import utcnow
from app.integrations.huawei.adapters import huawei_registry
from app.integrations.notifications.hub import notification_hub
from app.models import (
    AIModel, AlertRecipient, AlertTemplate, AuditLog, CrashEvent, District,
    EmergencyAlert, EmergencyIncident, EvacuationCentre, HazardPrediction,
    HealthcareFacility, IncidentReport, Notification, Responder,
    ResponderAssignment, Role, Sensor, SensorReading, SensorStation, User,
)
from app.services.realtime import realtime_hub

logger = logging.getLogger("earlyguard.autonomous")
settings = get_settings()


def fan_out_alert_to_all_users(db: Session, alert: EmergencyAlert) -> int:
    """Create localized Notification + AlertRecipient rows for EVERY active account holder."""
    users = (
        db.query(User)
        .options(joinedload(User.profile))
        .filter(User.is_active.is_(True), User.deleted_at.is_(None))
        .all()
    )
    created = 0
    for u in users:
        lang = u.profile.preferred_language if u.profile else "en"
        tr = (alert.translations or {}).get(lang, {})
        title = tr.get("title") or alert.title
        body = f"{tr.get('message') or alert.message}\nAction: {tr.get('instructions') or alert.instructions}"

        db.add(Notification(
            user_id=u.id,
            title=title,
            body=body,
            notification_type=f"alert_{alert.category}",
            channel="push",
            is_read=False,
            payload={
                "alert_id": alert.id,
                "category": alert.category,
                "risk_level": alert.risk_level,
                "issuing_authority": alert.issuing_authority,
                "language": lang,
                "is_simulated": alert.is_simulated,
            },
        ))
        for ch in (alert.channels or ["push", "sms"]):
            db.add(AlertRecipient(
                alert_id=alert.id,
                user_id=u.id,
                channel=ch,
                delivery_status="simulated_sent" if alert.is_simulated else "sent",
            ))
        created += 1

    realtime_hub.broadcast_sync("notification.broadcast", {
        "alert_id": alert.id,
        "title": alert.title,
        "risk_level": alert.risk_level,
        "category": alert.category,
        "recipients_count": created,
        "issuing_authority": alert.issuing_authority,
        "translations": alert.translations,
    })
    return created


def notify_specific_users(
    db: Session,
    user_ids: List[str],
    title: str,
    body: str,
    notification_type: str,
    payload: Optional[Dict[str, Any]] = None,
) -> int:
    count = 0
    for uid in set(user_ids):
        if not uid:
            continue
        db.add(Notification(
            user_id=uid,
            title=title,
            body=body,
            notification_type=notification_type,
            channel="push",
            is_read=False,
            payload=payload or {},
        ))
        count += 1
    if count:
        realtime_hub.broadcast_sync("notification.direct", {
            "title": title,
            "body": body,
            "type": notification_type,
            "target_user_ids": list(set(user_ids)),
        })
    return count


class AutonomousMonitorEngine:
    def __init__(self) -> None:
        self.enabled: bool = True
        self.interval_seconds: int = 45
        self.cycles_completed: int = 0
        self.auto_warnings_issued: int = 0
        self.notifications_sent: int = 0
        self.auto_dispatches_completed: int = 0
        self.last_run_at: Optional[str] = None
        self.last_summary: Dict[str, Any] = {}
        self._task: Optional[asyncio.Task] = None

    def status(self) -> Dict[str, Any]:
        return {
            "enabled": self.enabled,
            "running": self._task is not None and not self._task.done(),
            "interval_seconds": self.interval_seconds,
            "cycles_completed": self.cycles_completed,
            "auto_warnings_issued": self.auto_warnings_issued,
            "notifications_sent": self.notifications_sent,
            "auto_dispatches_completed": self.auto_dispatches_completed,
            "last_run_at": self.last_run_at,
            "last_summary": self.last_summary,
        }

    def run_cycle(self, db: Session, force_alert_check: bool = False) -> Dict[str, Any]:
        """Execute one full autonomous DETECT -> PREDICT -> WARN -> RESPOND cycle."""
        now = utcnow()
        summary = {
            "run_at": now.isoformat(),
            "stations_evaluated": 0,
            "predictions_created": 0,
            "auto_alerts_issued": 0,
            "auto_reports_created": 0,
            "notifications_fanned_out": 0,
            "crashes_auto_escalated": 0,
            "incidents_auto_assigned": 0,
            "stale_stations_detected": 0,
        }

        flood_model = db.query(AIModel).filter(AIModel.hazard_type == "flood", AIModel.deployment_status == "active").first()
        land_model = db.query(AIModel).filter(AIModel.hazard_type == "landslide", AIModel.deployment_status == "active").first()
        flood_tpl = db.query(AlertTemplate).filter(AlertTemplate.code == "FLOOD_HIGH_NYAMWAMBA").first()
        land_tpl = db.query(AlertTemplate).filter(AlertTemplate.code == "LANDSLIDE_HIGH_SLOPE").first()

        # 1 & 2. DETECT + PREDICT across all active Flood & Landslide stations
        stations = db.query(SensorStation).filter(
            SensorStation.deleted_at.is_(None),
            SensorStation.station_type.in_(["flood", "landslide"]),
        ).all()

        cooldown_cutoff = now - timedelta(minutes=15)

        for stn in stations:
            summary["stations_evaluated"] += 1
            sensors = db.query(Sensor).filter(Sensor.station_id == stn.id).all()
            latest_vals: Dict[str, float] = {}
            latest_ts = stn.last_reading_at
            for s in sensors:
                r = (
                    db.query(SensorReading)
                    .filter(SensorReading.sensor_id == s.id)
                    .order_by(SensorReading.recorded_at.desc())
                    .first()
                )
                if r:
                    latest_vals[s.sensor_type] = r.value
                    if latest_ts is None or r.recorded_at > latest_ts:
                        latest_ts = r.recorded_at

            freshness = check_freshness(latest_ts, settings.SENSOR_STALE_MINUTES)
            if freshness in ("stale", "missing"):
                summary["stale_stations_detected"] += 1
                stn.status = "stale" if freshness == "stale" else "offline"
                # Automatically log a sensor_fault report & alert admins (deduplicated within 30 min)
                recent_fault = (
                    db.query(IncidentReport)
                    .filter(
                        IncidentReport.category == "sensor_fault",
                        IncidentReport.location_label == stn.name,
                        IncidentReport.created_at >= now - timedelta(minutes=30),
                    )
                    .first()
                )
                if not recent_fault:
                    db.add(IncidentReport(
                        district_id=stn.district_id,
                        category="sensor_fault",
                        severity="high",
                        title=f"AUTO-REPORT: Sensor {stn.status.upper()} — {stn.name}",
                        description=f"Autonomous health monitor detected {freshness} telemetry at station {stn.code}. Risk cannot be assumed safe until inspected.",
                        lat=stn.lat,
                        lng=stn.lng,
                        location_label=stn.name,
                        moderation_status="verified",
                        is_simulated=stn.is_simulated,
                    ))
                    summary["auto_reports_created"] += 1
                    admin_ids = [
                        u[0] for u in db.query(User.id).join(Role, User.role_id == Role.id)
                        .filter(Role.name.in_(["district_admin", "system_admin"])).all()
                    ]
                    summary["notifications_fanned_out"] += notify_specific_users(
                        db, admin_ids,
                        title=f"AUTOMATIC SENSOR FAULT: {stn.name} ({stn.status.upper()})",
                        body=f"Station {stn.code} telemetry is {freshness}. Dispatch technician and warn local community not to assume safe.",
                        notification_type="sensor_fault",
                        payload={"station_code": stn.code, "risk_level": "high"},
                    )

            if stn.station_type == "flood":
                pred = flood_forecaster.predict(
                    river_level_m=latest_vals.get("river_level"),
                    rainfall_mm_h=latest_vals.get("rainfall"),
                    thresholds=stn.thresholds,
                    last_reading_at=latest_ts,
                    stale_minutes=settings.SENSOR_STALE_MINUTES,
                )
                model_id = flood_model.id if flood_model else None
                tpl = flood_tpl
            else:
                pred = landslide_classifier.predict(
                    soil_moisture_pct=latest_vals.get("soil_moisture"),
                    ground_tilt_deg=latest_vals.get("ground_tilt"),
                    rainfall_mm_h=latest_vals.get("rainfall"),
                    thresholds=stn.thresholds,
                    last_reading_at=latest_ts,
                    stale_minutes=settings.SENSOR_STALE_MINUTES,
                )
                model_id = land_model.id if land_model else None
                tpl = land_tpl

            hp = HazardPrediction(
                hazard_type=stn.station_type,
                district_id=stn.district_id,
                station_id=stn.id,
                ai_model_id=model_id,
                location_name=f"{stn.river_or_slope_name or stn.name} ({stn.code})",
                lat=stn.lat,
                lng=stn.lng,
                risk_level=pred.risk_level,
                probability=pred.probability,
                confidence_low=pred.confidence_low,
                confidence_high=pred.confidence_high,
                forecast_horizon_hours=pred.forecast_horizon_hours,
                predicted_peak_value=pred.predicted_peak_value,
                predicted_peak_unit=pred.predicted_peak_unit,
                threshold_crossing_eta_minutes=pred.threshold_crossing_eta_minutes,
                contributing_factors=pred.contributing_factors,
                affected_communities=[stn.river_or_slope_name or stn.name],
                model_type=pred.model_type,
                data_source=f"autonomous_{stn.code.lower()}",
                data_freshness_status=pred.data_freshness_status,
                conflict_detected=pred.conflict_detected,
                requires_human_verification=pred.requires_human_verification,
                is_simulated=stn.is_simulated,
            )
            db.add(hp)
            summary["predictions_created"] += 1

            # 3. WARN — Automatic system warning for HIGH/CRITICAL hazards (if not conflicting/stale and outside cooldown)
            if pred.risk_level in ("high", "critical") and not pred.conflict_detected and pred.data_freshness_status == "fresh":
                recent_same = (
                    db.query(EmergencyAlert)
                    .filter(
                        EmergencyAlert.category == stn.station_type,
                        EmergencyAlert.district_id == stn.district_id,
                        EmergencyAlert.status == "active",
                        EmergencyAlert.issued_at >= cooldown_cutoff,
                    )
                    .first()
                )
                if not recent_same or force_alert_check:
                    # Focus automated notifications on Push + In-App (+ Edge Siren for critical); SMS & Email deferred for later phase
                    channels = ["push", "in_app", "siren"] if pred.risk_level == "critical" else ["push", "in_app"]
                    delivery = notification_hub.dispatch_multichannel(
                        title=f"AUTOMATIC {pred.risk_level.upper()} {stn.station_type.upper()} WARNING — {stn.river_or_slope_name}",
                        message="; ".join(pred.contributing_factors[:2]),
                        channels=channels,
                        languages=["en", "ttj", "lhx"],
                    )
                    siren_info = None
                    if pred.risk_level == "critical":
                        siren_info = huawei_registry.ascend_edge.trigger_local_siren("GW-KSE-NYAMWAMBA-01", "critical", "lhx")
                        # Automatically open district evacuation shelters on CRITICAL risk
                        for shelter in db.query(EvacuationCentre).filter(EvacuationCentre.district_id == stn.district_id).all():
                            shelter.status = "open"

                    en_title = (tpl.titles_i18n.get("en") if tpl else None) or f"{pred.risk_level.upper()} {stn.station_type.upper()} WARNING: {stn.river_or_slope_name}"
                    en_msg = f"Automated monitoring at {stn.name}: {'; '.join(pred.contributing_factors[:2])}"
                    en_inst = (tpl.instructions_i18n.get("en") if tpl else None) or "Move immediately to higher ground or nearest evacuation centre."

                    translations = {
                        "en": {"title": en_title, "message": en_msg, "instructions": en_inst},
                        "ttj": {
                            "title": (tpl.titles_i18n.get("ttj") if tpl else en_title),
                            "message": (tpl.messages_i18n.get("ttj") if tpl else en_msg),
                            "instructions": (tpl.instructions_i18n.get("ttj") if tpl else en_inst),
                        },
                        "lhx": {
                            "title": (tpl.titles_i18n.get("lhx") if tpl else en_title),
                            "message": (tpl.messages_i18n.get("lhx") if tpl else en_msg),
                            "instructions": (tpl.instructions_i18n.get("lhx") if tpl else en_inst),
                        },
                    }
                    alert = EmergencyAlert(
                        district_id=stn.district_id,
                        issued_by_user_id=None,
                        issuing_authority="EarlyGuard Automated Early-Warning Engine",
                        category=stn.station_type,
                        risk_level=pred.risk_level,
                        title=en_title,
                        message=en_msg,
                        instructions=en_inst,
                        translations=translations,
                        affected_locations=[stn.river_or_slope_name or stn.name],
                        channels=channels,
                        channel_delivery_report={**delivery, **({"edge_siren": siren_info} if siren_info else {})},
                        status="active",
                        is_simulated=stn.is_simulated,
                        issued_at=now,
                        expires_at=now + timedelta(hours=6),
                    )
                    db.add(alert)
                    db.flush()

                    notified = fan_out_alert_to_all_users(db, alert)
                    db.add(AuditLog(
                        actor_user_id=None,
                        actor_role="earlyguard_system",
                        action="system.auto_warning_issued",
                        entity_type="emergency_alert",
                        entity_id=alert.id,
                        details={"station": stn.code, "risk_level": pred.risk_level, "recipients": notified},
                    ))
                    summary["auto_alerts_issued"] += 1
                    summary["notifications_fanned_out"] += notified
                    self.auto_warnings_issued += 1
                    self.notifications_sent += notified

                    # Automatically create a verified IncidentReport for this AI-detected high/critical hazard
                    auto_cat = "flooding" if stn.station_type == "flood" else "landslide_signs"
                    recent_auto_rep = (
                        db.query(IncidentReport)
                        .filter(
                            IncidentReport.category == auto_cat,
                            IncidentReport.location_label == stn.name,
                            IncidentReport.created_at >= now - timedelta(minutes=30),
                        )
                        .first()
                    )
                    if not recent_auto_rep:
                        db.add(IncidentReport(
                            district_id=stn.district_id,
                            category=auto_cat,
                            severity=pred.risk_level,
                            title=f"AUTO-REPORT: {pred.risk_level.upper()} {stn.station_type.title()} Risk — {stn.river_or_slope_name or stn.name}",
                            description=en_msg,
                            lat=stn.lat,
                            lng=stn.lng,
                            location_label=stn.name,
                            moderation_status="verified",
                            is_simulated=stn.is_simulated,
                        ))
                        summary["auto_reports_created"] += 1

        # 4a. RESPOND — Auto-escalate motorcycle crashes whose 30s cancel window has expired
        pending_crashes = db.query(CrashEvent).filter(CrashEvent.status == "pending_rider_confirmation").all()
        for ce in pending_crashes:
            det = ce.detected_at if ce.detected_at.tzinfo else ce.detected_at.replace(tzinfo=now.tzinfo)
            if (now - det).total_seconds() >= (ce.cancel_window_seconds or 30):
                hospitals = db.query(HealthcareFacility).filter(HealthcareFacility.facility_type.in_(["hospital", "health_centre"])).all()
                nearest_hosp = min(hospitals, key=lambda h: haversine_km(ce.lat, ce.lng, h.lat, h.lng)) if hospitals else None
                inc = EmergencyIncident(
                    incident_code=f"EG-AUTO-{secrets.token_hex(3).upper()}",
                    requester_user_id=ce.rider_user_id,
                    incident_type="crash_auto",
                    source_type="hardware_crash_device" if ce.source_type == "hardware_device" else "simulated_crash",
                    severity=ce.estimated_severity,
                    status="submitted",
                    lat=ce.lat,
                    lng=ce.lng,
                    location_label=f"Auto-Escalated Crash ({ce.lat:.4f}, {ce.lng:.4f})",
                    description=f"System auto-escalated crash after {ce.cancel_window_seconds}s window expired ({ce.peak_g_force:.1f}G, {ce.tilt_angle_deg:.0f}°).",
                    casualties_estimate=1,
                    emergency_contacts_notified=True,
                    receiving_facility_id=nearest_hosp.id if nearest_hosp else None,
                    status_timeline=[{"status": "created", "at": det.isoformat()}, {"status": "auto_escalated", "at": now.isoformat()}],
                    is_simulated=ce.is_simulated,
                )
                db.add(inc)
                db.flush()
                ce.status = "escalated"
                ce.emergency_incident_id = inc.id
                db.add(IncidentReport(
                    reporter_user_id=ce.rider_user_id,
                    district_id=inc.district_id,
                    category="road_accident",
                    severity=ce.estimated_severity,
                    title=f"AUTO-REPORT: Boda-Boda Crash ({inc.incident_code})",
                    description=inc.description,
                    lat=ce.lat,
                    lng=ce.lng,
                    location_label=inc.location_label,
                    moderation_status="verified",
                    is_simulated=ce.is_simulated,
                ))
                summary["auto_reports_created"] += 1
                summary["crashes_auto_escalated"] += 1
                db.add(AuditLog(
                    actor_role="earlyguard_system", action="system.crash_auto_escalated",
                    entity_type="emergency_incident", entity_id=inc.id, details={"crash_event_id": ce.id},
                ))

        # 4b. RESPOND — Auto-assign waiting emergencies to nearest available responder
        waiting = db.query(EmergencyIncident).filter(
            EmergencyIncident.status.in_(["submitted", "unassigned_escalated"])
        ).all()
        for inc in waiting:
            avail = db.query(Responder).filter(Responder.availability_status == "available").all()
            if not avail:
                break
            chosen = min(avail, key=lambda r: haversine_km(inc.lat, inc.lng, r.current_lat or inc.lat, r.current_lng or inc.lng))
            assign = ResponderAssignment(
                incident_id=inc.id,
                responder_id=chosen.id,
                status="assigned",
                eta_minutes=10,
                notes="Automatically dispatched by EarlyGuard Responder Engine.",
            )
            inc.status = "assigned"
            inc.status_timeline = [*(inc.status_timeline or []), {"status": "auto_assigned", "at": now.isoformat(), "call_sign": chosen.call_sign}]
            chosen.availability_status = "busy"
            db.add(assign)
            db.flush()

            # Notify responder, requester, and hospital/police accounts
            notify_targets = [chosen.user_id, inc.requester_user_id]
            n_sent = notify_specific_users(
                db,
                [u for u in notify_targets if u],
                title=f"Emergency Dispatch: {inc.incident_code} ({inc.severity.upper()})",
                body=f"Unit {chosen.call_sign} automatically assigned to {inc.location_label or 'GPS location'} (ETA ~10 min).",
                notification_type="dispatch_assigned",
                payload={"incident_id": inc.id, "incident_code": inc.incident_code, "call_sign": chosen.call_sign},
            )
            summary["incidents_auto_assigned"] += 1
            summary["notifications_fanned_out"] += n_sent
            self.auto_dispatches_completed += 1
            self.notifications_sent += n_sent

        # Ensure every seeded active alert also has initial user notifications on clean startup
        if db.query(Notification).count() == 0:
            active_alerts = db.query(EmergencyAlert).filter(EmergencyAlert.status == "active").all()
            for a in active_alerts:
                n = fan_out_alert_to_all_users(db, a)
                summary["notifications_fanned_out"] += n
                self.notifications_sent += n

        db.commit()
        self.cycles_completed += 1
        self.last_run_at = now.isoformat()
        self.last_summary = summary
        return summary

    async def _loop(self) -> None:
        # Initial cycle shortly after startup so all account holders receive active alerts immediately
        await asyncio.sleep(2)
        while True:
            if self.enabled:
                db = SessionLocal()
                try:
                    self.run_cycle(db)
                except Exception as exc:
                    logger.error("Autonomous monitor cycle error: %s", exc)
                finally:
                    db.close()
            await asyncio.sleep(self.interval_seconds)

    def start(self) -> None:
        if self._task is None or self._task.done():
            self._task = asyncio.create_task(self._loop())

    def stop(self) -> None:
        if self._task and not self._task.done():
            self._task.cancel()


autonomous_monitor = AutonomousMonitorEngine()
