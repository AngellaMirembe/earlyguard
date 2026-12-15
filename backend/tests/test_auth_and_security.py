from tests.conftest import ACCOUNT_PASSWORDS, auth_headers, login_as


def test_all_seven_role_accounts_login_cleanly(client):
    expected_roles = {
        "community@earlyguard": "community_member",
        "rider@earlyguard": "boda_rider",
        "responder@earlyguard": "emergency_responder",
        "hospital@earlyguard": "healthcare_facility",
        "police@earlyguard": "police_officer",
        "district@earlyguard": "district_admin",
        "admin@earlyguard": "system_admin",
    }
    for ident, role in expected_roles.items():
        data = login_as(client, ident, ACCOUNT_PASSWORDS[ident])
        assert data["user"]["role"] == role
        assert data["access_token"]

    # Also verify short handle and @earlyguar tolerance
    assert login_as(client, "police@earlyguar", "police123")["user"]["role"] == "police_officer"
    assert login_as(client, "district@earlyguar", "district123")["user"]["role"] == "district_admin"


def test_public_registration_blocks_privileged_role_escalation(client):
    r = client.post("/api/v1/auth/register", json={
        "email": "attacker@example.com",
        "phone_number": "+256700999999",
        "password": "StrongPassword#123",
        "full_name": "Attempted Admin",
        "role": "system_admin",
        "privacy_accepted": True,
    })
    assert r.status_code == 422


def test_register_otp_refresh_rotation_and_reuse_detection(client):
    reg = client.post("/api/v1/auth/register", json={
        "username": "grace@earlyguard",
        "email": "grace@example.com",
        "phone_number": "+256700888111",
        "password": "gracepassword123",
        "full_name": "Rwenzori Resident",
        "role": "community_member",
        "preferred_language": "lhx",
        "privacy_accepted": True,
        "location_consent": True,
    })
    assert reg.status_code == 201
    data = reg.json()
    assert data["user"]["role"] == "community_member"
    rt1 = data["refresh_token"]

    # OTP verification flow
    otp_req = client.post("/api/v1/auth/otp/request", json={"phone_number": "+256700888111"})
    assert otp_req.status_code == 200
    code = otp_req.json()["dev_otp_code"]
    otp_ver = client.post("/api/v1/auth/otp/verify", json={"phone_number": "+256700888111", "code": code})
    assert otp_ver.status_code == 200

    # Refresh token rotation (device restart / session persistence)
    ref1 = client.post("/api/v1/auth/refresh", json={"refresh_token": rt1})
    assert ref1.status_code == 200
    rt2 = ref1.json()["refresh_token"]
    assert rt2 != rt1

    # Replay attack with rotated rt1 revokes entire session family
    replay = client.post("/api/v1/auth/refresh", json={"refresh_token": rt1})
    assert replay.status_code == 401
    assert "reuse detected" in replay.json()["detail"].lower()

    revoked_rt2 = client.post("/api/v1/auth/refresh", json={"refresh_token": rt2})
    assert revoked_rt2.status_code == 401


def test_rbac_enforcement_across_roles(client):
    comm_h = auth_headers(client, "community@earlyguard")
    rider_h = auth_headers(client, "rider@earlyguard")
    hosp_h = auth_headers(client, "hospital@earlyguard")
    police_h = auth_headers(client, "police@earlyguard")
    admin_h = auth_headers(client, "admin@earlyguard")

    for url in ("/api/v1/admin/users", "/api/v1/admin/audit-logs", "/api/v1/responders/assignments"):
        assert client.get(url, headers=comm_h).status_code == 403

    pub_payload = {
        "category": "flood",
        "risk_level": "high",
        "title": "River Nyamwamba Alert",
        "message": "Water level crossing warning threshold.",
        "instructions": "Move to higher ground.",
        "is_simulated": True,
    }
    assert client.post("/api/v1/alerts/publish", json=pub_payload, headers=comm_h).status_code == 403
    assert client.post("/api/v1/alerts/publish", json=pub_payload, headers=police_h).status_code == 201

    moto_payload = {"plate_number": "UFE 123A", "make_model": "Bajaj Boxer 150"}
    assert client.put("/api/v1/users/me/motorcycle", json=moto_payload, headers=comm_h).status_code == 403
    assert client.put("/api/v1/users/me/motorcycle", json=moto_payload, headers=rider_h).status_code == 200
    # Community members cannot submit motorcycle crash telemetry, only Boda-Boda Riders can
    crash_payload = {"source_type": "simulated_crash", "lat": 0.391, "lng": 30.205, "peak_g_force": 6.2, "tilt_angle_deg": 74.0, "speed_drop_kmh": 38.0}
    assert client.post("/api/v1/crashes/events/suspect", json=crash_payload, headers=comm_h).status_code == 403
    # Community members CAN report a crashed/offline sensor and authorities are notified automatically
    fault_res = client.post("/api/v1/incidents/reports", json={
        "category": "sensor_fault", "severity": "high",
        "title": "Nyamwamba sensor knocked down", "description": "River gauge mast damaged by flood debris.",
        "lat": 0.212, "lng": 30.008, "location_label": "Nyamwamba Upstream",
    }, headers=comm_h)
    assert fault_res.status_code == 201
    assert fault_res.json()["category"] == "sensor_fault"

    assert client.get("/api/v1/facilities/pre-alerts", headers=comm_h).status_code == 403
    assert client.get("/api/v1/facilities/pre-alerts", headers=hosp_h).status_code == 200

    assert client.get("/api/v1/admin/users", headers=admin_h).status_code == 200
    assert client.get("/api/v1/admin/audit-logs", headers=admin_h).status_code == 200


def test_victim_privacy_isolation_and_security_headers(client):
    comm_h = auth_headers(client, "community@earlyguard")
    rider_h = auth_headers(client, "rider@earlyguard")

    sos = client.post("/api/v1/incidents/sos", json={
        "incident_type": "sos_road_crash",
        "severity": "critical",
        "lat": 0.391,
        "lng": 30.205,
        "description": "Private medical detail",
    }, headers=rider_h)
    assert sos.status_code == 201
    assert sos.headers.get("X-Content-Type-Options") == "nosniff"
    inc_id = sos.json()["id"]

    denied = client.get(f"/api/v1/incidents/sos/{inc_id}", headers=comm_h)
    assert denied.status_code == 403


def test_upload_rejects_malicious_mime_type(client):
    comm_h = auth_headers(client, "community@earlyguard")
    resp = client.post(
        "/api/v1/incidents/reports/upload-photo",
        files={"file": ("exploit.sh", b"#!/bin/sh\necho bad", "application/x-sh")},
        headers=comm_h,
    )
    assert resp.status_code == 400
