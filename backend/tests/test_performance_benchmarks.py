"""Measured Performance & Concurrency Benchmark Tests (EarlyGuard Product Spec Section 4)."""
import time
from tests.conftest import auth_headers


def _p95(samples_ms: list[float]) -> float:
    s = sorted(samples_ms)
    idx = min(len(s) - 1, max(0, int(len(s) * 0.95) - 1))
    return round(s[idx], 2)


def test_benchmark_dashboard_api_p95_under_500ms(client):
    latencies = []
    for _ in range(25):
        t0 = time.perf_counter()
        r = client.get("/api/v1/hazards/dashboard?lang=en")
        dt_ms = (time.perf_counter() - t0) * 1000.0
        assert r.status_code == 200
        latencies.append(dt_ms)
    p95 = _p95(latencies)
    print(f"\n[BENCHMARK] Dashboard API (25 runs): p95={p95} ms (target <= 500 ms)")
    assert p95 <= 500.0


def test_benchmark_sos_ack_and_duplicate_idempotency(client):
    comm_h = auth_headers(client, "community@earlyguard")
    latencies = []
    # Submit 10 distinct SOS requests and verify p95 <= 5000 ms (spec target)
    for i in range(10):
        t0 = time.perf_counter()
        r = client.post("/api/v1/incidents/sos", json={
            "incident_type": "sos_medical",
            "severity": "high",
            "lat": 0.1833 + (i * 0.001),
            "lng": 30.0833,
            "description": f"Concurrent test emergency #{i}",
            "client_mutation_id": f"bench-sos-{i}",
        }, headers=comm_h)
        dt_ms = (time.perf_counter() - t0) * 1000.0
        assert r.status_code == 201
        latencies.append(dt_ms)

    # Re-sending identical client_mutation_id must NOT duplicate the incident
    dup = client.post("/api/v1/incidents/sos", json={
        "incident_type": "sos_medical",
        "severity": "high",
        "lat": 0.1833,
        "lng": 30.0833,
        "client_mutation_id": "bench-sos-0",
    }, headers=comm_h)
    assert dup.status_code == 201
    sos_list = client.get("/api/v1/incidents/sos", headers=comm_h).json()
    codes = [x["incident_code"] for x in sos_list]
    assert len(codes) == len(set(codes)) == 10

    p95 = _p95(latencies)
    print(f"\n[BENCHMARK] SOS Acknowledgement (10 runs): p95={p95} ms (target <= 5000 ms)")
    assert p95 <= 5000.0


def test_benchmark_local_crash_processing_and_alert_generation(client):
    rider_h = auth_headers(client, "rider@earlyguard")
    police_h = auth_headers(client, "police@earlyguard")

    t0 = time.perf_counter()
    c = client.post("/api/v1/crashes/events/suspect", json={
        "source_type": "simulated_crash",
        "lat": 0.3910, "lng": 30.2050,
        "peak_g_force": 6.6, "tilt_angle_deg": 78.0, "speed_drop_kmh": 41.0,
    }, headers=rider_h)
    crash_ms = (time.perf_counter() - t0) * 1000.0
    assert c.status_code == 201
    print(f"\n[BENCHMARK] Crash event processing: {crash_ms:.2f} ms (target <= 2000 ms)")
    assert crash_ms <= 2000.0

    t1 = time.perf_counter()
    al = client.post("/api/v1/alerts/publish", json={
        "category": "flood",
        "risk_level": "critical",
        "title": "Benchmark Flood Warning",
        "message": "Benchmark alert latency test.",
        "instructions": "Move to higher ground.",
        "channels": ["push", "sms", "voice", "ussd", "siren"],
        "is_simulated": True,
    }, headers=police_h)
    alert_ms = (time.perf_counter() - t1) * 1000.0
    assert al.status_code == 201
    print(f"\n[BENCHMARK] Authorized alert generation & multichannel dispatch: {alert_ms:.2f} ms (target <= 5000 ms)")
    assert alert_ms <= 5000.0
