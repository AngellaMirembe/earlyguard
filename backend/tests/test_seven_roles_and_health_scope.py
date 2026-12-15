"""End-to-end verification of 7-Role Workspaces, Country Languages, and 3-Hazard Health Scope."""
from tests.conftest import auth_headers


def test_country_languages_catalog_includes_uganda_common_languages(client):
    res = client.get("/api/v1/ops/localization")
    assert res.status_code == 200
    body = res.json()
    countries = {c["code"]: c for c in body["countries"]}
    assert {"UG", "KE", "RW", "TZ", "CD", "GLOBAL"}.issubset(countries.keys())
    ug_langs = {l["code"] for l in countries["UG"]["languages"]}
    assert {"en", "lg", "ttj", "lhx", "nyn", "sw", "ach", "teo", "xog", "lgg"}.issubset(ug_langs)


def test_all_seven_roles_get_real_tailored_kpis_and_strict_isolation(client):
    accounts = [
        ("admin@earlyguard", "system_admin", 6),
        ("police@earlyguard", "police_officer", 6),
        ("district@earlyguard", "district_admin", 6),
        ("hospital@earlyguard", "healthcare_facility", 6),
        ("responder@earlyguard", "emergency_responder", 4),
        ("rider@earlyguard", "boda_rider", 4),
        ("community@earlyguard", "community_member", 4),
    ]
    for ident, expected_role, expected_count in accounts:
        h = auth_headers(client, ident)
        r = client.get("/api/v1/ops/role-summary", headers=h)
        assert r.status_code == 200
        assert r.json()["role"] == expected_role
        assert len(r.json()["kpis"]) == expected_count

    # Cross-role isolation check: community cannot access police units, district resources, health ops, or CSV export
    comm_h = auth_headers(client, "community@earlyguard")
    assert client.get("/api/v1/ops/police/units", headers=comm_h).status_code == 403
    assert client.get("/api/v1/ops/district/overview", headers=comm_h).status_code == 403
    assert client.get("/api/v1/ops/health/workspace", headers=comm_h).status_code == 403
    assert client.get("/api/v1/ops/reports/export.csv", headers=comm_h).status_code == 403


def test_health_strictly_scoped_to_flood_landslide_and_moto_crash_only(client):
    hosp_h = auth_headers(client, "hospital@earlyguard")
    ws = client.get("/api/v1/ops/health/workspace", headers=hosp_h)
    assert ws.status_code == 200
    assert ws.json()["allowed_hazards"] == ["flood", "landslide", "road_crash"]

    # Valid 3-hazard referral succeeds
    ok_ref = client.post("/api/v1/ops/health/referrals", json={
        "patient_ref": "PT-TEST-01", "hazard_type": "road_crash",
        "referring_facility": "Rwimi HC III", "receiving_facility": "Fort Portal Referral ER",
        "medical_requirement": "Boda-boda fracture stabilization",
    }, headers=hosp_h)
    assert ok_ref.status_code == 201
    assert ok_ref.json()["hazard_type"] == "road_crash"

    # Non-3-hazard referral MUST be rejected (400)
    bad_ref = client.post("/api/v1/ops/health/referrals", json={
        "patient_ref": "PT-TEST-02", "hazard_type": "routine_fever",
        "referring_facility": "Clinic A", "receiving_facility": "Hospital B",
        "medical_requirement": "Routine outpatient visit",
    }, headers=hosp_h)
    assert bad_ref.status_code == 400


def test_unified_incidents_drawer_simulator_and_csv_export(client):
    admin_h = auth_headers(client, "admin@earlyguard")
    incs = client.get("/api/v1/ops/incidents", headers=admin_h)
    assert incs.status_code == 200
    assert len(incs.json()) >= 1
    first = incs.json()[0]
    det = client.get(f"/api/v1/ops/incidents/{first['record_kind']}/{first['id']}", headers=admin_h)
    assert det.status_code == 200
    assert "audit_history" in det.json()

    sim = client.post("/api/v1/ops/simulations/run", json={
        "title": "Nyamwamba Custom Flood Drill", "hazard_type": "flood",
        "location_name": "Kilembe Valley", "river_level_m": 3.5, "rainfall_mm_h": 55.0,
    }, headers=admin_h)
    assert sim.status_code == 200
    assert sim.json()["results"]["color_band"] == "red"

    csv_res = client.get("/api/v1/ops/reports/export.csv", headers=admin_h)
    assert csv_res.status_code == 200
    assert "text/csv" in csv_res.headers["content-type"]
    assert "Code,Type,Hazard" in csv_res.text
