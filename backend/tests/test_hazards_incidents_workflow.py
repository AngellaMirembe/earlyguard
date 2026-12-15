from tests.conftest import auth_headers


def test_dashboard_multilingual_alerts_and_map(client):
    for lang in ("en", "ttj", "lhx"):
        d = client.get(f"/api/v1/hazards/dashboard?lang={lang}")
        assert d.status_code == 200
        body = d.json()
        assert body["data_status"] in ("LIVE", "SIMULATED", "CACHED", "STALE", "UNAVAILABLE")
        assert body["overall_risk"]["risk_level"] in ("low", "moderate", "high", "critical", "unknown")
        assert len(body["active_alerts"]) >= 1

    m = client.get("/api/v1/hazards/map?lat=0.1833&lng=30.0833&radius_km=60")
    assert m.status_code == 200
    layers = m.json()["layers"]
    assert len(layers["floods"]) >= 1
    assert len(layers["crashes"]) >= 1
    assert "fire" not in layers
    assert "facilities" not in layers


def test_full_detect_predict_warn_respond_workflow(client):
    admin_h = auth_headers(client, "admin@earlyguard")
    res = client.post("/api/v1/demo/simulate/full_workflow", headers=admin_h)
    assert res.status_code == 200
    data = res.json()
    assert data["is_simulated"] is True
    assert data["data_status"] == "SIMULATED"
    assert len(data["steps"]) == 8
    stages = [s.get("stage") for s in data["steps"]]
    assert "DETECT" in stages and "PREDICT" in stages and "WARN" in stages and "RESPOND" in stages


def test_responder_lifecycle_and_hospital_capacity(client):
    rider_h = auth_headers(client, "rider@earlyguard")
    resp_h = auth_headers(client, "responder@earlyguard")
    hosp_h = auth_headers(client, "hospital@earlyguard")

    sos = client.post("/api/v1/incidents/sos", json={
        "incident_type": "sos_medical",
        "severity": "high",
        "lat": 0.1840,
        "lng": 30.0820,
        "description": "Injury near Kasese bridge",
    }, headers=rider_h)
    assert sos.status_code == 201
    assert sos.json()["status"] == "assigned"

    assigns = client.get("/api/v1/responders/assignments", headers=resp_h).json()
    assert len(assigns) >= 1
    aid = assigns[0]["id"]
    for st in ("acknowledged", "en_route", "on_scene", "resolved"):
        upd = client.patch(f"/api/v1/responders/assignments/{aid}/status", json={"status": st}, headers=resp_h)
        assert upd.status_code == 200
        assert upd.json()["incident_status"] == st

    facs = client.get("/api/v1/facilities?facility_type=hospital").json()
    hid = facs[0]["id"]
    hupd = client.patch(
        f"/api/v1/facilities/{hid}/availability",
        json={"availability_status": "limited", "emergency_beds_available": 4, "ambulance_available": True},
        headers=hosp_h,
    )
    assert hupd.status_code == 200
    assert hupd.json()["emergency_beds_available"] == 4


def test_offline_sync_batch_idempotency(client):
    comm_h = auth_headers(client, "community@earlyguard")
    batch = {
        "mutations": [
            {
                "client_mutation_id": "offline-mut-001",
                "mutation_type": "incident_report",
                "payload": {
                    "category": "damaged_bridge",
                    "severity": "high",
                    "title": "Cracked culvert after heavy storm",
                    "description": "Footbridge support partially washed away.",
                    "lat": 0.2015,
                    "lng": 30.0210,
                },
            }
        ]
    }
    first = client.post("/api/v1/sync/batch", json=batch, headers=comm_h)
    assert first.status_code == 200
    assert first.json()["mutation_results"][0]["status"] == "applied"
    assert "cache_snapshot" in first.json()

    second = client.post("/api/v1/sync/batch", json=batch, headers=comm_h)
    assert second.status_code == 200
    assert second.json()["mutation_results"][0]["status"] == "already_synced"


def test_websocket_connection_and_huawei_honest_status(client):
    health = client.get("/api/v1/admin/health").json()
    assert health["status"] == "healthy"
    for hw in health["huawei_integrations"]:
        assert hw["connected"] is False

    with client.websocket_connect("/ws/events") as ws:
        hello = ws.receive_json()
        assert hello["event"] == "connected"
        ws.send_text("ping")
        assert ws.receive_text() == "pong"


def test_three_hazard_map_exact_locations_proximity_and_no_fire(client):
    # Fire endpoint is intentionally excluded for now
    assert client.get("/api/v1/hazards/fire").status_code == 404

    prox = client.get("/api/v1/hazards/proximity?lat=0.1833&lng=30.0833")
    assert prox.status_code == 200
    assert prox.json()["nearest_police"]["distance_km"] >= 0
    assert prox.json()["nearest_health_centre"]["distance_km"] >= 0

    m = client.get("/api/v1/hazards/map")
    assert m.status_code == 200
    body = m.json()
    assert body["active_hazards"] == ["flood", "landslide", "road_crash"]
    layers = body["layers"]
    assert "fire" not in layers
    assert "facilities" not in layers
    all_pts = layers.get("floods", []) + layers.get("landslides", []) + layers.get("crashes", [])
    assert len(all_pts) >= 4
    for pt in all_pts:
        assert pt["color_band"] in ("green", "orange", "red")
        assert "exact_location" in pt and "°" in pt["exact_location"]
        assert "disaster_tag" in pt


def test_live_three_hazard_trained_ai_endpoints(client):
    st = client.get("/api/v1/hazards/ai-status")
    assert st.status_code == 200
    assert set(st.json()["models"].keys()) == {"flood", "landslide", "motorcycle_crash"}

    fl = client.post("/api/v1/floods/predict", json={"river_level_m": 3.3, "rainfall_mm_h": 42.0, "soil_moisture_pct": 85.0})
    assert fl.status_code == 200
    assert fl.json()["color_band"] == "red"
    assert fl.json()["predicted_peak_value"] >= 3.4

    ls = client.post("/api/v1/landslides/predict", json={"soil_moisture_pct": 84.0, "ground_tilt_deg": 5.1, "rainfall_mm_h": 45.0})
    assert ls.status_code == 200
    assert ls.json()["color_band"] == "red"

    cr_bump = client.post("/api/v1/crashes/predict", json={"peak_g_force": 2.1, "tilt_angle_deg": 20.0, "speed_drop_kmh": 5.0})
    assert cr_bump.status_code == 200
    assert cr_bump.json()["is_suspected_crash"] is False
    assert cr_bump.json()["color_band"] == "green"

    cr_crit = client.post("/api/v1/crashes/predict", json={"peak_g_force": 7.6, "tilt_angle_deg": 80.0, "speed_drop_kmh": 45.0})
    assert cr_crit.status_code == 200
    assert cr_crit.json()["is_suspected_crash"] is True
    assert cr_crit.json()["color_band"] == "red"
