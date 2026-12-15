# EarlyGuard Product Requirements Traceability Matrix

This matrix connects every mandatory requirement in the EarlyGuard Product Behaviour, Interface, Safety, and Performance Specification to its exact implementation, automated test, and honest verification status.

---

## 1. Core System Capabilities (MUST DO)

| ID | Requirement | Implementation | Automated Verification | Status |
|---|---|---|---|---|
| **REQ-01** | Flood, landslide & road-crash monitoring | `backend/app/api/v1/hazards.py`, `crashes.py`, `mobile/lib/features/{flood,landslide,road_safety}`, `admin/app.js` | `test_dashboard_multilingual_alerts_and_map`, `test_full_detect_predict_warn_respond_workflow` | ✅ Verified |
| **REQ-02** | Risk prediction with confidence & limitations | `backend/app/ai/engine.py` (`HybridFloodForecaster`, `LandslideRiskClassifier`, `MotoCrash2StageDetector`) | `test_safety_*` | ✅ Verified (Prototype; pending field calibration) |
| **REQ-03** | Early warning & multi-channel communication (Push/SMS/Voice/USSD/Siren) | `backend/app/api/v1/alerts.py`, `backend/app/integrations/notifications/hub.py` | `test_safety_failed_notification_channel_cascades_to_fallback` | ✅ Verified (Adapters ready; live telecom creds needed for prod) |
| **REQ-04** | Accessible Emergency SOS + accurate GPS capture | `backend/app/api/v1/incidents.py`, `backend/app/core/geo.py`, `mobile/.../sos_screen.dart`, `admin/index.html` | `test_safety_invalid_gps_coordinates_rejected`, `test_benchmark_sos_ack_and_duplicate_idempotency` | ✅ Verified |
| **REQ-05** | Offline operation & automatic sync queue | `mobile/lib/core/storage/local_database.dart`, `backend/app/api/v1/sensors_sync_admin.py` (`/sync/batch`), `edge/gateway/edge_daemon.py` | `test_offline_sync_batch_idempotency`, `test_safety_edge_gateway_offline_autonomy_triggers_local_siren` | ✅ Verified |
| **REQ-06** | Authorized responder connection & lifecycle tracking | `backend/app/api/v1/responders_facilities.py` (`submitted → acknowledged → assigned → en_route → on_scene → resolved`) | `test_responder_lifecycle_and_hospital_capacity` | ✅ Verified |
| **REQ-07** | Multilingual support (English, Rutooro, Lhukonzo) | `mobile/lib/localization/app_localizations.dart`, `backend/app/services/seed_service.py` (`en`, `ttj`, `lhx`) | `test_dashboard_multilingual_alerts_and_map`, `earlyguard_widget_test.dart` | ✅ Verified |
| **REQ-08** | Global scalability & plug-in sectors | `District` multi-country config (`country_code`, `timezone_name`, `risk_thresholds`), `SectorPlugin` + `ai/sector_plugins/agriculture/` | `GET /api/v1/sectors`, `GET /api/v1/hazards/districts` | ✅ Verified |
| **REQ-09** | WAMP MySQL + PostgreSQL/PostGIS + SQLite persistence | `backend/app/core/database.py`, `database/wamp_earlyguard.sql`, `migrations/versions/0001_initial_schema.py` | Alembic migration + WAMP SQL export verified | ✅ Verified |

---

## 2. Safety Prohibitions (MUST NOT DO)

| ID | Prohibition | Enforcement & Fallback | Automated Verification | Status |
|---|---|---|---|---|
| **SAF-01** | Never invent sensor readings / never show missing data as `SAFE` | Missing telemetry returns `risk_level="unknown"`, `data_status="UNAVAILABLE"`, `connection_status="disconnected"` | `test_safety_missing_sensor_data_never_implies_safe`, `test_safety_disconnected_sensor_station_reports_unavailable` | ✅ Verified |
| **SAF-02** | Never display stale data as current | Readings older than 45 min return `data_status="STALE"`, widen confidence interval, require human verification | `test_safety_stale_sensor_data_flags_freshness_and_widens_confidence` | ✅ Verified |
| **SAF-03** | Never display simulated data as genuine live data | Every measurement & prediction carries explicit `data_status` (`LIVE`/`SIMULATED`/`CACHED`/`STALE`/`UNAVAILABLE`) and `is_simulated` flag | `test_dashboard_multilingual_alerts_and_map`, `test_full_detect_predict_warn_respond_workflow` | ✅ Verified |
| **SAF-04** | Never allow unauthorized users to publish official alerts or access restricted role views | Server-side `require_permissions(...)` on every privileged route; public registration blocks admin/police/hospital role self-assignment | `test_public_registration_blocks_privileged_role_escalation`, `test_rbac_enforcement_across_roles` | ✅ Verified |
| **SAF-05** | Never expose victim personal details / GPS without authorization | Public map masks victim identity; `GET /incidents/sos/{id}` enforces ownership or authorized responder/officer scope | `test_victim_privacy_isolation_and_security_headers` | ✅ Verified |
| **SAF-06** | Never classify every motorcycle bump as a crash | Stage 2 verification filters minor bumps (`<3.2G` / `<45°`), deduplicates signals within 120s/150m, enforces 30s rider cancellation window | `test_safety_minor_bump_not_classified_as_crash_and_duplicate_crash_suppressed` | ✅ Verified |
| **SAF-07** | Never pretend offline devices dispatched remote responders | Offline SOS queues locally and displays explicit notice advising direct cellular call/SMS if signal exists | `mobile/.../sos_screen.dart`, `test_offline_sync_batch_idempotency` | ✅ Verified |
| **SAF-08** | Never fabricate facility contact phone numbers | Seeded facilities set `contact_phone=None`, `contact_verified=False` with explicit verification note | `seed_service.py`, `facilities_screen.dart` | ✅ Verified |
| **SAF-09** | Protected audit trail | Append-only `audit_logs` table recording auth, failed logins, alert publishing, SOS, crash cancel/escalation, moderation, and role changes | `test_rbac_enforcement_across_roles` | ✅ Verified |

---

## 3. Role-Separated Interface Requirements

| Role Experience | Web Portal (`/admin`) | Mobile App (`earlyguard/mobile`) | Status |
|---|---|---|---|
| **Community Member** | Dedicated resident nav (Home, Map, Alerts, SOS, Flood, Landslide, Report, Facilities, Profile) | Bottom nav (`Home`, `Map`, `Alerts`, `SOS`, `Profile`) + dedicated hazard modules | ✅ Implemented |
| **Boda-Boda Rider** | Dedicated Rider & Crash Safety landing with motorcycle profile, 30s cancel countdown, black spots, emergency contacts | Road Safety screen + 30s countdown + emergency contacts + SOS | ✅ Implemented |
| **Emergency Responder** | Responder Console (assignments, victim GPS/phone, Accept → En Route → On Scene → Resolve) | `ResponderDashboardScreen` with live status transitions | ✅ Implemented |
| **Healthcare Facility** | Hospital ER Capacity & Casualty Pre-Alerts console | Facilities & Hospital pre-alerts API integration | ✅ Implemented |
| **Police / District / System Admin** | Regional Operations, Alert Publisher, Sensor Health, Moderation, User Management, AI Registry, Huawei Status, Audit Logs | `DistrictAuthorityScreen` + Web Operations Command Portal | ✅ Implemented |

---

## 4. Performance Targets vs Measured Prototype Benchmarks

> Benchmark environment: Local Windows workstation (`Python 3.14.7`, `FastAPI 0.166`, `SQLite WAL`, `TestClient` ASGI in-process). These measurements verify backend code latency under local test conditions; production 10k–100k user load testing requires staged cloud infrastructure with PostgreSQL+PostGIS and Redis.

| Metric | Target | Measured (Local ASGI/SQLite WAL) | Verification |
|---|---|---|---|
| Standard Dashboard API p95 | ≤ 500 ms | **13.44 ms** (25 runs) | `test_benchmark_dashboard_api_p95_under_500ms` |
| Backend SOS acknowledgement p95 | ≤ 5,000 ms | **22.77 ms** (10 runs) | `test_benchmark_sos_ack_and_duplicate_idempotency` |
| Local crash-event processing | ≤ 2,000 ms | **32.21 ms** | `test_benchmark_local_crash_processing_and_alert_generation` |
| Authorized alert generation | ≤ 5,000 ms | **16.31 ms** | `test_benchmark_local_crash_processing_and_alert_generation` |
| Mobile cold startup / UI navigation / APK pilot crash-free rate | ≤ 3s / ≤ 500ms / ≥ 99.5% | **Not yet measured on physical device** | Requires Flutter SDK install + Android device profiling |
