# EarlyGuard Database Architecture & ER Diagram

EarlyGuard uses a normalized relational schema targeting **PostgreSQL 16 + PostGIS 3.4** in production (with seamless SQLAlchemy portability to SQLite for local offline testing and CI without requiring Docker).

## 1. Entity-Relationship Diagram

```mermaid
erDiagram
    ROLES ||--o{ USERS : assigns
    ROLES ||--o{ ROLE_PERMISSIONS : grants
    PERMISSIONS ||--o{ ROLE_PERMISSIONS : defines
    ORGANIZATIONS ||--o{ USERS : employs
    DISTRICTS ||--o{ SUB_COUNTIES : contains
    SUB_COUNTIES ||--o{ COMMUNITIES : contains
    DISTRICTS ||--o{ SENSOR_STATIONS : hosts
    USERS ||--|| USER_PROFILES : has
    USERS ||--o{ EMERGENCY_CONTACTS : configures
    USERS ||--o{ DEVICE_REGISTRATIONS : owns
    USERS ||--o{ REFRESH_TOKENS : holds
    USERS ||--o{ MOTORCYCLE_PROFILES : rides
    GATEWAYS ||--o{ SENSOR_STATIONS : bridges
    SENSOR_STATIONS ||--o{ SENSORS : houses
    SENSORS ||--o{ SENSOR_READINGS : records
    AI_MODELS ||--o{ HAZARD_PREDICTIONS : produces
    SENSOR_STATIONS ||--o{ HAZARD_PREDICTIONS : informs
    DISTRICTS ||--o{ HAZARD_EVENTS : experiences
    HAZARD_EVENTS ||--o{ EMERGENCY_ALERTS : triggers
    USERS ||--o{ EMERGENCY_ALERTS : issues
    EMERGENCY_ALERTS ||--o{ ALERT_ACKNOWLEDGEMENTS : tracks
    USERS ||--o{ INCIDENT_REPORTS : submits
    USERS ||--o{ EMERGENCY_INCIDENTS : triggers
    EMERGENCY_INCIDENTS ||--o{ RESPONDER_ASSIGNMENTS : dispatches
    RESPONDERS ||--o{ RESPONDER_ASSIGNMENTS : accepts
    USERS ||--o| RESPONDERS : acts_as
    DISTRICTS ||--o{ HEALTHCARE_FACILITIES : contains
    DISTRICTS ||--o{ EVACUATION_CENTRES : contains
    USERS ||--o{ NOTIFICATIONS : receives
    USERS ||--o{ AUDIT_LOGS : generates
```

---

## 2. Core Tables & Design Principles

| Domain | Tables | Key Fields & Constraints |
|---|---|---|
| **Identity & RBAC** | `roles`, `permissions`, `role_permissions`, `users`, `user_profiles`, `refresh_tokens`, `otp_verifications`, `device_registrations`, `emergency_contacts`, `motorcycle_profiles` | UUID PKs, Argon2id password hashes, token family revocation, soft delete (`deleted_at`), E.164 phone numbers, consent timestamps |
| **Geography & Orgs** | `organizations`, `districts`, `sub_counties`, `communities` | Country ISO code (`UG`, `KE`, `RW`, etc.), timezone, bounding boxes, lat/lng + PostGIS `GEOGRAPHY(Point, 4326)` columns |
| **IoT & Telemetry** | `gateways`, `sensor_stations`, `sensors`, `sensor_readings` | Sensor status (`active`, `stale`, `offline`, `maintenance`), `is_simulated` provenance flag, calibration metadata, indexed `(sensor_id, recorded_at DESC)` |
| **AI & Hazards** | `ai_models`, `hazard_predictions`, `hazard_events`, `sector_plugins` | Model version, `engine_type` (`trained_ml`, `hybrid_physics_ml`, `rule_based`, `simulated`), confidence interval `[low, high]`, contributing factors JSON, provenance audit |
| **Alerts & Comms** | `alert_templates`, `emergency_alerts`, `alert_recipients`, `alert_acknowledgements`, `notifications` | Multilingual JSON templates (`en`, `ttj` Rutooro, `lhx` Lhukonzo), severity (`low`, `moderate`, `high`, `critical`), channels (`push`, `sms`, `voice`, `ussd`, `siren`), delivery status |
| **Incidents & Dispatch** | `incident_reports`, `emergency_incidents`, `crash_events`, `responders`, `responder_assignments`, `healthcare_facilities`, `evacuation_centres` | Full lifecycle states (`created`, `submitted`, `acknowledged`, `assigned`, `en_route`, `on_scene`, `resolved`, `cancelled`), duplicate detection hashes, `source_type` (`hardware_device`, `phone_sos`, `simulated_crash`) |
| **Governance & Sync** | `audit_logs`, `offline_sync_batches` | Append-only audit trail (actor, action, entity, IP, correlation ID, metadata), idempotent client sync keys |

---

## 3. Indexing, Spatial Queries & Retention

- **Spatial Indexes:** PostGIS `GIST` indexes on `sensor_stations.geom`, `healthcare_facilities.geom`, `evacuation_centres.geom`, `emergency_incidents.geom`, and `incident_reports.geom` (generated via Alembic migration for PostgreSQL). In SQLite test/dev mode, bounding-box + Haversine distance queries provide identical API results.
- **Time-Series Indexes:** Composite B-tree indexes on `(sensor_id, recorded_at)` and `(station_id, predicted_at)` for rapid 24h/7d trend charts.
- **Soft Deletion & Retention:** User accounts, incident records, and sensor stations support `deleted_at` soft deletion; configurable retention policies per country (`UG` default: 365 days raw telemetry rollup, 5 years audit/incident archives, anonymization on erasure request).
