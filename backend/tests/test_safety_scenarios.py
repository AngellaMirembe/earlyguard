"""Safety-Critical Failure Mode & Fallback Verification Tests."""
from datetime import datetime, timedelta, timezone

from app.ai.engine import flood_forecaster, landslide_classifier
from app.models import Responder, SensorReading, SensorStation
from edge.gateway.edge_daemon import AscendEdgeGateway, EdgeReading
from tests.conftest import auth_headers


def test_safety_missing_sensor_data_never_implies_safe():
    f_res = flood_forecaster.predict(river_level_m=None, rainfall_mm_h=None)
    assert f_res.risk_level == "unknown"
    assert f_res.data_freshness_status == "missing"
    assert f_res.requires_human_verification is True

    l_res = landslide_classifier.predict(soil_moisture_pct=None, ground_tilt_deg=None, rainfall_mm_h=None)
    assert l_res.risk_level == "unknown"
    assert l_res.data_freshness_status == "missing"


def test_safety_disconnected_sensor_station_reports_unavailable(client, db_session):
    stn = db_session.query(SensorStation).filter(SensorStation.code == "STN-MPANGA-03").first()
    db_session.query(SensorReading).filter(SensorReading.station_id == stn.id).delete()
    stn.last_reading_at = None
    db_session.commit()

    stations = client.get("/api/v1/floods/stations").json()
    mpanga = next(s for s in stations if s["code"] == "STN-MPANGA-03")
    assert mpanga["data_status"] == "UNAVAILABLE"
    assert mpanga["connection_status"] == "disconnected"


def test_safety_stale_sensor_data_flags_freshness_and_widens_confidence():
    old_ts = datetime.now(timezone.utc) - timedelta(hours=3)
    fresh_res = flood_forecaster.predict(river_level_m=2.8, rainfall_mm_h=30.0, last_reading_at=datetime.now(timezone.utc))
    stale_res = flood_forecaster.predict(river_level_m=2.8, rainfall_mm_h=30.0, last_reading_at=old_ts)
    assert stale_res.data_freshness_status == "stale"
    assert stale_res.requires_human_verification is True
    assert (stale_res.confidence_high - stale_res.confidence_low) > (fresh_res.confidence_high - fresh_res.confidence_low)


def test_safety_conflicting_sensor_readings_require_human_verification():
    res = flood_forecaster.predict(river_level_m=3.9, rainfall_mm_h=0.0, downstream_level_m=1.1)
    assert res.conflict_detected is True
    assert res.requires_human_verification is True


def test_safety_invalid_gps_coordinates_rejected(client):
    comm_h = auth_headers(client, "community@earlyguard")
    assert client.post("/api/v1/incidents/sos", json={"lat": 0.0, "lng": 0.0}, headers=comm_h).status_code == 422
    assert client.post("/api/v1/incidents/sos", json={"lat": 120.5, "lng": 30.0}, headers=comm_h).status_code == 422


def test_safety_minor_bump_not_classified_as_crash_and_duplicate_crash_suppressed(client):
    rider_h = auth_headers(client, "rider@earlyguard")

    bump = client.post("/api/v1/crashes/events/suspect", json={
        "source_type": "simulated_crash",
        "lat": 0.3910, "lng": 30.2050,
        "peak_g_force": 2.1, "tilt_angle_deg": 20.0, "speed_drop_kmh": 5.0,
    }, headers=rider_h)
    assert bump.status_code == 201
    assert bump.json()["crash_triggered"] is False

    crash1 = client.post("/api/v1/crashes/events/suspect", json={
        "source_type": "simulated_crash",
        "lat": 0.3910, "lng": 30.2050,
        "peak_g_force": 6.5, "tilt_angle_deg": 75.0, "speed_drop_kmh": 38.0,
    }, headers=rider_h)
    assert crash1.status_code == 201
    assert crash1.json()["crash_triggered"] is True
    cid = crash1.json()["event"]["id"]

    crash2 = client.post("/api/v1/crashes/events/suspect", json={
        "source_type": "simulated_crash",
        "lat": 0.3911, "lng": 30.2051,
        "peak_g_force": 6.7, "tilt_angle_deg": 77.0, "speed_drop_kmh": 40.0,
    }, headers=rider_h)
    assert crash2.status_code == 201
    assert crash2.json()["duplicate_suppressed"] is True
    assert crash2.json()["event"]["id"] == cid

    cancel = client.post(f"/api/v1/crashes/events/{cid}/cancel", headers=rider_h)
    assert cancel.status_code == 200
    assert cancel.json()["status"] == "cancelled_by_rider"


def test_safety_accidental_sos_cancellation_and_unavailable_responders(client, db_session):
    comm_h = auth_headers(client, "community@earlyguard")
    db_session.query(Responder).update({"availability_status": "off_duty"})
    db_session.commit()

    sos = client.post("/api/v1/incidents/sos", json={
        "incident_type": "sos_flood",
        "severity": "critical",
        "lat": 0.185, "lng": 30.080,
        "description": "Accidental trigger test",
    }, headers=comm_h)
    assert sos.status_code == 201
    assert sos.json()["status"] == "unassigned_escalated"

    cancel = client.post(f"/api/v1/incidents/sos/{sos.json()['id']}/cancel", headers=comm_h)
    assert cancel.status_code == 200
    assert cancel.json()["status"] == "cancelled"


def test_safety_failed_notification_channel_cascades_to_fallback(client):
    police_h = auth_headers(client, "police@earlyguard")
    res = client.post("/api/v1/alerts/publish", json={
        "category": "flood",
        "risk_level": "critical",
        "title": "Fallback Channel Test Alert",
        "message": "Testing SMS fallback when Push delivery fails.",
        "instructions": "Move to evacuation centre immediately.",
        "channels": ["push"],
        "is_simulated": True,
        "simulate_channel_failure": "push",
    }, headers=police_h)
    assert res.status_code == 201
    report = res.json()["channel_delivery_report"]
    assert report["channels"]["push"]["status"] == "failed"
    assert "sms" in report["fallback_triggered"]
    assert report["any_channel_succeeded"] is True


def test_safety_edge_gateway_offline_autonomy_triggers_local_siren():
    gw = AscendEdgeGateway("GW-KSE-NYAMWAMBA-01", db_path=":memory:", wan_online=False)
    res = gw.process_reading(EdgeReading(
        station_code="STN-NYAM-UP-01",
        metric="river_level",
        value=3.62,
        unit="m",
        recorded_at=datetime.now(timezone.utc).isoformat(),
        is_simulated=True,
    ))
    assert res["wan_online"] is False
    assert res["local_risk"] == "critical"
    assert res["local_siren_triggered"] is True
    assert len(gw.buffer.pending()) == 1
