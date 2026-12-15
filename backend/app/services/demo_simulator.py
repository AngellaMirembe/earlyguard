"""Authorized 3-Hazard Readiness Scenario Engine for EarlyGuard.

Exercises the complete DETECT -> PREDICT -> WARN -> RESPOND workflow across
all 3 core hazards (Floods, Landslides, Boda-Boda Road Crashes) in Fort Portal,
Kasese, Bundibugyo, and River Nyamwamba.
Every generated record is tagged `is_simulated=True` so data provenance stays transparent.
"""
from datetime import timedelta
import secrets
from sqlalchemy.orm import Session

from app.ai.engine import crash_detector, flood_forecaster, landslide_classifier
from app.core.security import utcnow
from app.integrations.huawei.adapters import huawei_registry
from app.integrations.notifications.hub import notification_hub
from app.models import (
    AIModel, CrashEvent, District, EmergencyAlert, EmergencyIncident,
    EvacuationCentre, HazardEvent, HazardPrediction, HealthcareFacility,
    IncidentReport, Responder, ResponderAssignment, Sensor, SensorReading,
    SensorStation, User,
)
from app.services.realtime import realtime_hub


def run_demo_scenario(db: Session, scenario: str, actor: User) -> dict:
    now = utcnow()
    kasese = db.query(District).filter(District.code == "UG-KSE").first()
    bundibugyo = db.query(District).filter(District.code == "UG-BND").first()
    nyam_up = db.query(SensorStation).filter(SensorStation.code == "STN-NYAM-UP-01").first()
    slope_bnd = db.query(SensorStation).filter(SensorStation.station_type == "landslide").first()

    if scenario == "rising_river":
        if not nyam_up:
            return {"error": "Nyamwamba station missing"}
        level_sensor = db.query(Sensor).filter(Sensor.station_id == nyam_up.id, Sensor.sensor_type == "river_level").first()
        rain_sensor = db.query(Sensor).filter(Sensor.station_id == nyam_up.id, Sensor.sensor_type == "rainfall").first()
        latest = db.query(SensorReading).filter(SensorReading.sensor_id == level_sensor.id).order_by(SensorReading.recorded_at.desc()).first()
        new_level = round(min(4.2, max(3.1, (latest.value if latest else 2.2) + 0.55)), 2)
        new_rain = 46.5
        db.add(SensorReading(station_id=nyam_up.id, sensor_id=level_sensor.id, metric="river_level", value=new_level, unit="m", quality_flag="simulated", is_simulated=True, data_source="simulation_engine", recorded_at=now))
        db.add(SensorReading(station_id=nyam_up.id, sensor_id=rain_sensor.id, metric="rainfall", value=new_rain, unit="mm/h", quality_flag="simulated", is_simulated=True, data_source="simulation_engine", recorded_at=now))
        nyam_up.last_reading_at = now
        nyam_up.status = "active"
        db.commit()
        payload = {
            "scenario": scenario, "stage": "DETECT",
            "headline": "River Nyamwamba Storm Surge Detected",
            "what_happened": f"Kilembe upstream gauge recorded water rising to {new_level} m with {new_rain} mm/h heavy rainfall.",
            "location": "Kilembe Upstream Gauge, Kasese (0.2120°N, 30.0080°E)",
            "system_impact": "Flood curve updated · Telemetry ready for AI forecast",
            "river_level_m": new_level, "rainfall_mm_h": new_rain,
            "data_status": "SIMULATED", "is_simulated": True,
        }
        realtime_hub.broadcast_sync("sensor.updated", payload)
        return payload

    if scenario == "flood_escalation":
        if not nyam_up:
            return {"error": "Nyamwamba station missing"}
        level_sensor = db.query(Sensor).filter(Sensor.station_id == nyam_up.id, Sensor.sensor_type == "river_level").first()
        rain_sensor = db.query(Sensor).filter(Sensor.station_id == nyam_up.id, Sensor.sensor_type == "rainfall").first()
        new_level, new_rain = 3.25, 58.0
        db.add(SensorReading(station_id=nyam_up.id, sensor_id=level_sensor.id, metric="river_level", value=new_level, unit="m", quality_flag="simulated", is_simulated=True, data_source="simulation_engine", recorded_at=now))
        db.add(SensorReading(station_id=nyam_up.id, sensor_id=rain_sensor.id, metric="rainfall", value=new_rain, unit="mm/h", quality_flag="simulated", is_simulated=True, data_source="simulation_engine", recorded_at=now))
        nyam_up.last_reading_at = now
        nyam_up.status = "active"
        pred_res = flood_forecaster.predict(river_level_m=new_level, rainfall_mm_h=new_rain, soil_moisture_pct=78.0, thresholds=nyam_up.thresholds, last_reading_at=now)
        flood_model = db.query(AIModel).filter(AIModel.hazard_type == "flood", AIModel.deployment_status == "active").first()
        hp = HazardPrediction(
            hazard_type="flood", district_id=kasese.id if kasese else None, station_id=nyam_up.id,
            ai_model_id=flood_model.id if flood_model else None,
            location_name="River Nyamwamba — Kilembe Valley & Kasese Lower Ward",
            lat=nyam_up.lat, lng=nyam_up.lng, risk_level=pred_res.risk_level, probability=pred_res.probability,
            confidence_low=pred_res.confidence_low, confidence_high=pred_res.confidence_high,
            forecast_horizon_hours=pred_res.forecast_horizon_hours, predicted_peak_value=pred_res.predicted_peak_value,
            predicted_peak_unit="m", threshold_crossing_eta_minutes=pred_res.threshold_crossing_eta_minutes,
            contributing_factors=pred_res.contributing_factors,
            affected_communities=["Kilembe Valley", "Nyamwamba Bridge", "Kasese Lower Ward"],
            model_type=pred_res.model_type, data_source="simulation_engine",
            data_freshness_status="fresh", is_simulated=True,
        )
        db.add(hp)
        db.add(HazardEvent(
            hazard_type="flood", district_id=kasese.id if kasese else None,
            title="Critical Flood Risk — River Nyamwamba", severity=pred_res.risk_level,
            status="active", lat=0.1975, lng=30.0420, radius_km=4.2, affected_population_estimate=4200, is_simulated=True,
        ))
        db.add(IncidentReport(
            district_id=kasese.id if kasese else None, category="flooding", severity=pred_res.risk_level,
            title=f"AUTO-REPORT: River Nyamwamba Forecast Peak {pred_res.predicted_peak_value} m",
            description=f"Trained Flood AI predicts {pred_res.predicted_peak_value} m peak within 3 hours across Kilembe Valley and Nyamwamba Bridge.",
            lat=0.1975, lng=30.0420, location_label="River Nyamwamba, Kasese",
            moderation_status="verified", is_simulated=True,
        ))
        db.commit()
        payload = {
            "scenario": scenario, "stage": "PREDICT", "prediction_id": hp.id,
            "headline": f"Flood AI Forecast: {hp.predicted_peak_value} m Peak ({hp.risk_level.upper()})",
            "what_happened": f"Hybrid Flood AI predicted a {hp.predicted_peak_value} m crest ({int((hp.probability or 0.9) * 100)}% probability), endangering ~4,200 valley residents.",
            "location": "Kilembe Valley & Nyamwamba Bridge, Kasese",
            "system_impact": "Map flood zone → RED · Automatic verified flood report logged",
            "risk_level": hp.risk_level, "predicted_peak_m": hp.predicted_peak_value,
            "probability": f"{int((hp.probability or 0.9) * 100)}%",
            "data_status": "SIMULATED", "is_simulated": True,
        }
        realtime_hub.broadcast_sync("prediction.updated", payload)
        return payload

    if scenario == "community_warning":
        delivery = notification_hub.dispatch_multichannel(
            title="CRITICAL FLOOD WARNING — River Nyamwamba",
            message="Evacuate low-lying Nyamwamba riverbanks immediately. Peak flow forecast within 60 minutes.",
            channels=["push", "in_app", "siren"],
            languages=["en", "ttj", "lhx"],
        )
        siren = huawei_registry.ascend_edge.trigger_local_siren("GW-KSE-NYAMWAMBA-01", "critical", "lhx")
        alert = EmergencyAlert(
            district_id=kasese.id if kasese else None, issued_by_user_id=actor.id,
            issuing_authority="EarlyGuard Automated Warning Engine",
            category="flood", risk_level="critical",
            title="CRITICAL FLOOD WARNING: Evacuate River Nyamwamba Banks",
            message="Upstream river gauges crossed 3.25 m with heavy rain. Move to Kasese Higher-Ground Shelter immediately.",
            instructions="Move immediately to Kasese Higher-Ground Shelter or Kilembe Hill Hall. Do NOT cross flooded bridges.",
            translations={
                "en": {"title": "CRITICAL FLOOD WARNING: Evacuate River Nyamwamba", "message": "River Nyamwamba rising rapidly (3.25 m). Evacuate low-lying riverbanks now.", "instructions": "Move to Kasese Higher-Ground Shelter immediately."},
                "ttj": {"title": "OKWEGENDEREZA KW'AMAANI: Omugera Nyamwamba", "message": "Amaazi g'omugera Nyamwamba geyongiire (3.25 m). Muruge haihi n'omugera hati.", "instructions": "Mugende omu kiikaro ky'okwehungiraho ekiri ruguru."},
                "lhx": {"title": "ERILHABUKYA LINENE: Olhusi Nyamwamba", "message": "Amaghetsi w'olhusi Nyamwamba abiri yongera kutsibu (3.25 m). Mulhwe hakuhi n'olhusi lino.", "instructions": "Mughende lhuba oko mwanya w'eribisama e Kasese."},
            },
            affected_locations=["Kilembe Valley", "Nyamwamba Bridge", "Kasese Lower Ward"],
            channels=["push", "in_app", "siren"],
            channel_delivery_report={**delivery, "edge_siren": siren},
            status="active", is_simulated=True, issued_at=now, expires_at=now + timedelta(hours=6),
        )
        db.add(alert)
        shelters = db.query(EvacuationCentre).filter(EvacuationCentre.district_id == (kasese.id if kasese else None)).all()
        for sh in shelters:
            sh.status = "open"
        db.flush()
        from app.workers.autonomous_monitor import fan_out_alert_to_all_users
        recipients = fan_out_alert_to_all_users(db, alert)
        db.commit()
        payload = {
            "scenario": scenario, "stage": "WARN", "alert_id": alert.id,
            "headline": "Multilingual Flood Warning & Edge Siren Activated",
            "what_happened": f"Broadcasted Critical Flood Warning in English, Rutooro & Lhukonzo to {recipients} active accounts, fired Kilembe Edge Siren, and opened {len(shelters)} Kasese shelter(s).",
            "location": "Kilembe Valley, Nyamwamba Bridge & Kasese Lower Ward",
            "system_impact": f"{recipients} Alerts Sent · Edge Siren ON · Shelters OPEN",
            "channels": alert.channels, "notified_users": recipients, "shelters_opened": len(shelters),
            "data_status": "SIMULATED", "is_simulated": True,
        }
        realtime_hub.broadcast_sync("alert.published", payload)
        return payload

    if scenario == "landslide_escalation":
        sm_val, tilt_val, rain_val = 84.5, 5.2, 44.0
        stn_lat = slope_bnd.lat if slope_bnd else 0.7042
        stn_lng = slope_bnd.lng if slope_bnd else 30.0495
        if slope_bnd:
            for s in db.query(Sensor).filter(Sensor.station_id == slope_bnd.id).all():
                val = sm_val if s.sensor_type == "soil_moisture" else (tilt_val if s.sensor_type == "ground_tilt" else rain_val)
                unit = "%" if s.sensor_type == "soil_moisture" else ("deg" if s.sensor_type == "ground_tilt" else "mm/h")
                db.add(SensorReading(station_id=slope_bnd.id, sensor_id=s.id, metric=s.sensor_type, value=val, unit=unit, quality_flag="simulated", is_simulated=True, data_source="simulation_engine", recorded_at=now))
            slope_bnd.last_reading_at = now
            slope_bnd.status = "active"
        pred = landslide_classifier.predict(soil_moisture_pct=sm_val, ground_tilt_deg=tilt_val, rainfall_mm_h=rain_val, last_reading_at=now)
        ls_model = db.query(AIModel).filter(AIModel.hazard_type == "landslide", AIModel.deployment_status == "active").first()
        hp = HazardPrediction(
            hazard_type="landslide", district_id=bundibugyo.id if bundibugyo else None,
            station_id=slope_bnd.id if slope_bnd else None, ai_model_id=ls_model.id if ls_model else None,
            location_name="Bubukwanga Ridge — Bundibugyo Escarpment",
            lat=stn_lat, lng=stn_lng, risk_level=pred.risk_level, probability=pred.probability,
            confidence_low=pred.confidence_low, confidence_high=pred.confidence_high,
            forecast_horizon_hours=4.0, predicted_peak_value=tilt_val, predicted_peak_unit="deg",
            contributing_factors=pred.contributing_factors, affected_communities=["Bubukwanga Hillside", "Bundibugyo Valley"],
            model_type=pred.model_type, data_source="simulation_engine", data_freshness_status="fresh", is_simulated=True,
        )
        db.add(hp)
        db.add(HazardEvent(
            hazard_type="landslide", district_id=bundibugyo.id if bundibugyo else None,
            title="Critical Landslide Risk — Bubukwanga Ridge", severity=pred.risk_level,
            status="active", lat=stn_lat, lng=stn_lng, radius_km=3.2, affected_population_estimate=1850, is_simulated=True,
        ))
        db.add(IncidentReport(
            district_id=bundibugyo.id if bundibugyo else None, category="landslide_signs", severity=pred.risk_level,
            title="AUTO-REPORT: Bubukwanga Hillside Saturation & Ground Tilt",
            description=f"Slope AI detected {sm_val}% soil moisture and {tilt_val}° ground tilt under {rain_val} mm/h rain.",
            lat=stn_lat, lng=stn_lng, location_label="Bubukwanga Ridge, Bundibugyo",
            moderation_status="verified", is_simulated=True,
        ))
        alert = EmergencyAlert(
            district_id=bundibugyo.id if bundibugyo else None, issued_by_user_id=actor.id,
            issuing_authority="EarlyGuard Automated Landslide Engine",
            category="landslide", risk_level=pred.risk_level,
            title="CRITICAL LANDSLIDE ALERT: Bubukwanga Ridge Slope Movement",
            message=f"Slope sensors recorded {sm_val}% saturated soil and {tilt_val}° tilt. Evacuate steep hillsides immediately.",
            instructions="Move away from steep slopes and valleys to Bundibugyo Safe Assembly Ground.",
            translations={
                "en": {"title": "CRITICAL LANDSLIDE ALERT: Bubukwanga Ridge", "message": f"Saturated soil ({sm_val}%) and {tilt_val}° tilt detected. Leave steep slopes now.", "instructions": "Move to Bundibugyo Safe Assembly Ground."},
                "ttj": {"title": "OKULABURA KW'OKUGWA KW'ENSOZI: Bubukwanga", "message": "Eitaka libairemu amaazi maingi (84.5%) n'ensozi zikuhinduka. Muruge ha busozi hati.", "instructions": "Mugende omu kiikaro ky'oburinzi e Bundibugyo."},
                "lhx": {"title": "ERILHABUKYA LY'ERITWIKA LY'EBITWA: Bubukwanga", "message": "Ekithaka kyasulire amaghetsi (84.5%) kandi ebitwa bikasengera. Mulhwe okwa bitwa lino.", "instructions": "Mughende oko mwanya w'eribisama e Bundibugyo."},
            },
            affected_locations=["Bubukwanga Hillside", "Bundibugyo Town Fringe"],
            channels=["push", "in_app", "siren"], status="active", is_simulated=True,
            issued_at=now, expires_at=now + timedelta(hours=6),
        )
        db.add(alert)
        db.flush()
        from app.workers.autonomous_monitor import fan_out_alert_to_all_users
        recipients = fan_out_alert_to_all_users(db, alert)
        db.commit()
        payload = {
            "scenario": scenario, "stage": "PREDICT", "prediction_id": hp.id,
            "headline": f"Bubukwanga Landslide Alert ({pred.risk_level.upper()})",
            "what_happened": f"Landslide AI evaluated {sm_val}% soil moisture & {tilt_val}° tilt ({int((pred.probability or 0.9) * 100)}% risk), logged an automatic report, and warned {recipients} accounts.",
            "location": "Bubukwanga Ridge, Bundibugyo (0.7042°N, 30.0495°E)",
            "system_impact": f"Map slope zone → RED · {recipients} Multilingual Alerts Sent",
            "soil_moisture": f"{sm_val}%", "ground_tilt": f"{tilt_val}°", "notified_users": recipients,
            "data_status": "SIMULATED", "is_simulated": True,
        }
        realtime_hub.broadcast_sync("prediction.updated", payload)
        return payload

    if scenario == "evacuation_response":
        shelters = db.query(EvacuationCentre).filter(EvacuationCentre.district_id == (kasese.id if kasese else None)).all()
        updated = []
        for s in shelters:
            s.status = "open"
            s.current_occupancy = min(s.capacity or 300, (s.current_occupancy or 0) + 65)
            updated.append({"name": s.name, "status": s.status, "occupancy": s.current_occupancy, "capacity": s.capacity})
        db.commit()
        payload = {
            "scenario": scenario, "stage": "RESPOND",
            "headline": "Evacuation Shelters Opened for Displaced Families",
            "what_happened": f"Activated {len(updated)} Kasese higher-ground shelter(s) and updated live occupancy tracking.",
            "location": "Kasese Higher-Ground Shelters",
            "system_impact": "Shelter status → OPEN · Community guidance live",
            "evacuation_centres": updated, "data_status": "SIMULATED", "is_simulated": True,
        }
        realtime_hub.broadcast_sync("evacuation.updated", payload)
        return payload

    if scenario == "motorcycle_crash":
        rider = db.query(User).filter(User.email == "rider@earlyguard.org").first() or actor
        eval_res = crash_detector.evaluate(peak_g_force=6.8, tilt_angle_deg=78.0, speed_drop_kmh=42.0, source_type="simulated_crash")
        ce = CrashEvent(
            rider_user_id=rider.id, device_id="EG-IMU-01", source_type="simulated_crash",
            lat=0.3910, lng=30.2050, peak_g_force=6.8, tilt_angle_deg=78.0, speed_drop_kmh=42.0,
            stage1_anomaly_score=eval_res["stage1_anomaly_score"], stage2_confidence=eval_res["stage2_confidence"],
            estimated_severity=eval_res["estimated_severity"], cancel_window_seconds=30,
            status="pending_rider_confirmation", is_simulated=True,
        )
        db.add(ce)
        db.commit()
        payload = {
            "scenario": scenario, "stage": "DETECT", "crash_event_id": ce.id,
            "headline": "Severe Boda-Boda Crash Verified by 2-Stage AI",
            "what_happened": "Motorcycle IMU reported 6.8G impact, 78° tilt & 42 km/h speed drop at Rwimi Steep Curve. Rider given 30s safety cancel window.",
            "location": "Rwimi Steep Curve, Fort Portal–Kasese Rd (0.3910°N, 30.2050°E)",
            "system_impact": "Stage-2 AI → CRITICAL (Red) · 30s countdown started",
            "peak_g_force": 6.8, "tilt_angle_deg": 78, "severity": ce.estimated_severity,
            "data_status": "SIMULATED", "is_simulated": True,
        }
        realtime_hub.broadcast_sync("crash.detected", payload)
        return payload

    if scenario == "sos_request":
        hosp = db.query(HealthcareFacility).filter(HealthcareFacility.facility_type == "hospital").first()
        inc = EmergencyIncident(
            incident_code=f"EG-INC-{secrets.token_hex(3).upper()}",
            requester_user_id=actor.id, district_id=kasese.id if kasese else None,
            incident_type="sos_road_crash", source_type="simulated_crash", severity="critical",
            status="submitted", lat=0.3910, lng=30.2050, location_label="Rwimi Curve, Fort Portal–Kasese Road",
            description="Uncancelled boda-boda crash escalated automatically after 30s safety timer expired.",
            casualties_estimate=2, emergency_contacts_notified=True,
            receiving_facility_id=hosp.id if hosp else None,
            status_timeline=[{"status": "created", "at": now.isoformat()}, {"status": "submitted", "at": now.isoformat()}],
            is_simulated=True,
        )
        db.add(inc)
        db.add(IncidentReport(
            district_id=kasese.id if kasese else None, category="road_accident", severity="critical",
            title=f"AUTO-REPORT: Critical Boda Crash at Rwimi ({inc.incident_code})",
            description="Automatically logged from uncancelled 30s crash SOS. Nearest hospital pre-alerted.",
            lat=0.3910, lng=30.2050, location_label="Rwimi Curve, Fort Portal–Kasese Road",
            moderation_status="verified", is_simulated=True,
        ))
        db.commit()
        payload = {
            "scenario": scenario, "stage": "WARN", "incident_id": inc.id,
            "headline": f"Emergency SOS Escalated & Hospital Pre-Alerted ({inc.incident_code})",
            "what_happened": f"Created critical incident {inc.incident_code} (2 casualties), pre-alerted {hosp.name if hosp else 'Kasese Referral ER'}, and logged an automatic map report.",
            "location": "Rwimi Curve, Fort Portal–Kasese Rd (0.3910°N, 30.2050°E)",
            "system_impact": "Map crash pin → RED · Hospital ER pre-alerted",
            "incident_code": inc.incident_code, "hospital": hosp.name if hosp else "Kasese ER", "status": inc.status,
            "data_status": "SIMULATED", "is_simulated": True,
        }
        realtime_hub.broadcast_sync("incident.created", payload)
        return payload

    if scenario == "responder_assignment":
        inc = db.query(EmergencyIncident).filter(EmergencyIncident.status.in_(["submitted", "acknowledged", "unassigned_escalated"])).order_by(EmergencyIncident.created_at.desc()).first()
        if not inc:
            res = run_demo_scenario(db, "sos_request", actor)
            inc = db.query(EmergencyIncident).filter(EmergencyIncident.id == res["incident_id"]).first()
        resp = db.query(Responder).first()
        if not resp:
            return {"error": "No responder configured"}
        assign = ResponderAssignment(
            incident_id=inc.id, responder_id=resp.id, assigned_by_user_id=actor.id,
            status="en_route", eta_minutes=9, notes="Rapid response ambulance & Red Cross unit dispatched.",
            acknowledged_at=now,
        )
        inc.status = "en_route"
        inc.status_timeline = [*(inc.status_timeline or []), {"status": "assigned", "at": now.isoformat()}, {"status": "en_route", "at": now.isoformat(), "call_sign": resp.call_sign}]
        resp.availability_status = "busy"
        db.add(assign)
        db.commit()
        payload = {
            "scenario": scenario, "stage": "RESPOND", "assignment_id": assign.id,
            "headline": f"Nearest Rescue Unit Dispatched ({resp.call_sign})",
            "what_happened": f"Automatically matched and routed rescue unit {resp.call_sign} to {inc.location_label or 'crash GPS'} with 9-minute ETA.",
            "location": inc.location_label or "Rwimi Curve, Fort Portal–Kasese Rd",
            "system_impact": "Responder status → EN ROUTE · Victim notified",
            "incident_code": inc.incident_code, "responder": resp.call_sign, "status": "en_route", "eta_minutes": 9,
            "data_status": "SIMULATED", "is_simulated": True,
        }
        realtime_hub.broadcast_sync("assignment.updated", payload)
        return payload

    if scenario == "incident_resolution":
        assign = db.query(ResponderAssignment).filter(ResponderAssignment.status != "resolved").order_by(ResponderAssignment.assigned_at.desc()).first()
        if not assign:
            return {
                "scenario": scenario, "stage": "RESPOND",
                "headline": "No Open Dispatch — Run Step 7 First",
                "what_happened": "All rescue units are currently available and no active dispatch is waiting for closure.",
                "location": "Rwenzori Operations Centre",
                "system_impact": "All rescue units → AVAILABLE",
                "status": "no_active_assignment_to_resolve",
                "data_status": "SIMULATED", "is_simulated": True,
            }
        inc = db.query(EmergencyIncident).filter(EmergencyIncident.id == assign.incident_id).first()
        resp = db.query(Responder).filter(Responder.id == assign.responder_id).first()
        assign.status = "resolved"
        assign.arrived_at = assign.arrived_at or now
        assign.resolved_at = now
        if inc:
            inc.status = "resolved"
            inc.resolved_at = now
            inc.status_timeline = [*(inc.status_timeline or []), {"status": "on_scene", "at": now.isoformat()}, {"status": "resolved", "at": now.isoformat()}]
        if resp:
            resp.availability_status = "available"
        db.commit()
        payload = {
            "scenario": scenario, "stage": "RESPOND",
            "headline": f"Casualty Handed Over & Incident Closed ({inc.incident_code if inc else 'OK'})",
            "what_happened": f"Rescue unit {resp.call_sign if resp else 'RWENZORI-RESCUE-01'} completed hospital handover, closed the incident, and returned to standby.",
            "location": "Kasese Referral Emergency Unit",
            "system_impact": "Incident → RESOLVED · Rescue unit → AVAILABLE · Audit logged",
            "incident_code": inc.incident_code if inc else None, "responder": resp.call_sign if resp else "Available", "status": "resolved",
            "data_status": "SIMULATED", "is_simulated": True,
        }
        realtime_hub.broadcast_sync("assignment.updated", payload)
        return payload

    if scenario == "full_workflow":
        steps = []
        for s in ["rising_river", "flood_escalation", "community_warning", "landslide_escalation", "motorcycle_crash", "sos_request", "responder_assignment", "incident_resolution"]:
            steps.append(run_demo_scenario(db, s, actor))
        return {"scenario": "full_workflow", "workflow": "DETECT -> PREDICT -> WARN -> RESPOND", "steps": steps, "data_status": "SIMULATED", "is_simulated": True}

    return {"error": f"Unknown scenario: {scenario}"}
