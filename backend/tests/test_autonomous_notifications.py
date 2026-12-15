"""Verify Autonomous Early-Warning Engine & All-Account-Holder Notification Fan-Out."""
from tests.conftest import auth_headers


def test_autonomous_engine_automatically_warns_all_account_holders(client):
    admin_h = auth_headers(client, "admin@earlyguard")
    comm_h = auth_headers(client, "community@earlyguard")
    rider_h = auth_headers(client, "rider@earlyguard")
    hosp_h = auth_headers(client, "hospital@earlyguard")

    # Trigger an autonomous monitoring cycle with force_alert=true (simulating threshold crossing)
    res = client.post("/api/v1/admin/automation/run-now?force_alert=true", headers=admin_h)
    assert res.status_code == 200
    cycle = res.json()["cycle_result"]
    assert cycle["stations_evaluated"] >= 4
    assert cycle["auto_alerts_issued"] >= 1
    assert cycle["notifications_fanned_out"] >= 7  # All 7 role accounts notified automatically!

    # Verify EVERY role account received the system-generated notification in their inbox
    for hdr in (comm_h, rider_h, hosp_h, admin_h):
        inbox = client.get("/api/v1/notifications", headers=hdr).json()
        assert inbox["unread_count"] >= 1
        assert len(inbox["items"]) >= 1
        assert inbox["items"][0]["payload"]["issuing_authority"] == "EarlyGuard Automated Early-Warning Engine"

    # Community member marks all notifications read
    read_res = client.post("/api/v1/notifications/read-all", headers=comm_h)
    assert read_res.status_code == 200
    assert client.get("/api/v1/notifications", headers=comm_h).json()["unread_count"] == 0


def test_admin_can_provision_staff_and_toggle_automation_and_override_alerts(client):
    admin_h = auth_headers(client, "admin@earlyguard")

    # Provision a new Police Officer account from Admin Portal
    created = client.post("/api/v1/admin/users/create-staff", json={
        "username": "officer2@earlyguard",
        "email": "officer2@earlyguard.org",
        "phone_number": "+256700222333",
        "password": "officer2123",
        "full_name": "Sgt. Katushabe Ruth",
        "role_name": "police_officer",
    }, headers=admin_h)
    assert created.status_code == 201

    # Pause & resume autonomous engine
    p = client.post("/api/v1/admin/automation/toggle?enabled=false", headers=admin_h)
    assert p.status_code == 200 and p.json()["enabled"] is False
    r = client.post("/api/v1/admin/automation/toggle?enabled=true", headers=admin_h)
    assert r.status_code == 200 and r.json()["enabled"] is True

    # Rollback and re-activate an AI model
    models = client.get("/api/v1/admin/ai-models", headers=admin_h).json()
    mid = models[0]["id"]
    assert client.post(f"/api/v1/admin/ai-models/{mid}/rollback", headers=admin_h).json()["deployment_status"] == "rolled_back"
    assert client.post(f"/api/v1/admin/ai-models/{mid}/activate", headers=admin_h).json()["deployment_status"] == "active"

    # Expire an active alert (human authority override)
    alerts = client.get("/api/v1/alerts?status=active", headers=admin_h).json()
    aid = alerts[0]["id"]
    ov = client.patch(f"/api/v1/admin/alerts/{aid}/status", json={"status": "expired"}, headers=admin_h)
    assert ov.status_code == 200 and ov.json()["status"] == "expired"


def test_all_users_can_send_emergency_messages_and_receive_responder_replies(client):
    comm_h = auth_headers(client, "community@earlyguard")
    resp_h = auth_headers(client, "responder@earlyguard")

    sent = client.post("/api/v1/messages", json={
        "recipient_group": "responders",
        "hazard_type": "flood",
        "urgency": "emergency",
        "message": "Water entering our house near Kilembe bridge, need evacuation boat.",
    }, headers=comm_h)
    assert sent.status_code == 201
    mid = sent.json()["id"]

    # Responder sees the incoming help message and replies
    inbox = client.get("/api/v1/messages", headers=resp_h).json()
    assert any(m["id"] == mid for m in inbox)

    rep = client.post(f"/api/v1/messages/{mid}/reply", json={
        "reply_text": "RWENZORI-RESCUE-01 dispatched to Kilembe Bridge. Move to high veranda now.",
    }, headers=resp_h)
    assert rep.status_code == 200

    # Community user receives push notification of the reply
    notifs = client.get("/api/v1/notifications", headers=comm_h).json()
    assert any(n["notification_type"] == "message_reply" for n in notifs["items"])
