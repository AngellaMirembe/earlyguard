# EarlyGuard — Warn Early. Get Help Fast.

**AI-Powered Multi-Hazard Early Warning, Disaster Management & Emergency Response Platform**  
*Operating Principle:* `DETECT → PREDICT → WARN → RESPOND`  
*Initial Deployment Focus:* Fort Portal City, Kasese District, Bundibugyo District (Rwenzori Sub-Region, Western Uganda) · *Architected for East Africa & Global Expansion.*

---

## Monorepo Layout

```text
earlyguard/
├── mobile/          # Flutter (Android 10–15 / iOS) Clean Architecture + Riverpod + GoRouter + SQLite Offline Sync
├── backend/         # FastAPI + SQLAlchemy (PostgreSQL/PostGIS & SQLite) + Alembic + Argon2id/JWT + WebSockets
├── admin/           # Responsive Operations & Administration Web Portal (served at /admin with Leaflet OSM map)
├── ai/              # Hybrid Flood, Landslide, 2-Stage Crash & Agriculture Plug-In Sector modules + Model Registry
├── edge/            # Autonomous Edge Gateway Daemon (Orange Pi AIPro / Huawei Ascend 310B) + Local Siren & Buffer
├── infrastructure/  # Dockerfiles, Mosquitto MQTT config, backup & deployment guides
├── docs/            # Architecture, Database ERD, API Contracts, Security/Privacy, Huawei, AI/ML, Testing & User Manual
├── docker-compose.yml
└── .env.example
```

---

## Honest Implementation & Readiness Matrix

| Capability | Status | Details & Boundaries |
|---|---|---|
| **FastAPI Backend, 31-Table Schema & Alembic Migrations** | ✅ Implemented & Verified | Runs on PostgreSQL+PostGIS (Docker) and SQLite (local); 18/18 automated pytest tests pass |
| **Authentication, Argon2id, Rotating JWT & 7-Role RBAC** | ✅ Implemented & Verified | Replay-attack family revocation, backend-enforced permissions, victim privacy isolation, audit logs |
| **Responsive Operations & Admin Web Portal (`/admin`)** | ✅ Implemented & Verified | Live Leaflet OSM map, WebSockets, multilingual alert publisher, dispatch console, 8-step Demo Panel |
| **Flutter Mobile App (14 Feature Modules + Android Gradle)** | ✅ Implemented | Complete Dart/Flutter source + `minSdk 29` / `targetSdk 35` APK/AAB build config; compile APK with `flutter build apk` once Flutter SDK is installed |
| **Offline-First Storage & Idempotent Sync Queue** | ✅ Implemented & Verified | Local SQLite cache + `/api/v1/sync/batch` deduplication + autonomous Edge Gateway SQLite store-and-forward |
| **Sensors, River Nyamwamba, Facilities & Demo Engine** | 🟡 Clearly Labelled Simulated (`DEMO MODE`) | Realistic Rwenzori demo stations, shelters, hospitals (no invented real phone numbers), and 8-step simulation engine |
| **AI Models (Flood, Landslide, 2-Stage Crash, Agriculture)** | 🟡 Prototype / Hybrid Rule-ML | Calibrated prototypes with strict provenance & safety fallbacks; **not scientifically field-validated** yet |
| **Huawei Ecosystem (MindSpore, Ascend 310B, ModelArts, IoTDA)** | 🔌 Interface Adapters Ready (`development_stub`) | Clean adapters reporting honest `connected: false` until Huawei Cloud credentials & Ascend hardware are connected |
| **SMS / Voice / USSD / Push / Live Weather Providers** | 🔌 Adapter Interfaces Ready (`development_stub`) | Automatic multi-channel fallback cascade implemented; requires live telecom/FCM/UNMA API credentials |

> **Important Notice:** EarlyGuard is a competition-grade functional software prototype. It is **not** claiming formal regulatory certification, legal compliance sign-off, or scientific life-safety validation until independent field pilots, hydrological calibration, and security audits are completed.

---

## Quick Start

See [DEPLOYMENT_AND_BUILD_GUIDE.md](docs/deployment/DEPLOYMENT_AND_BUILD_GUIDE.md) and [USER_MANUAL.md](docs/user_manual/USER_MANUAL.md) for full run, Docker, and Android APK/AAB build instructions.
