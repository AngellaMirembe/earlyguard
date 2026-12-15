# EarlyGuard REST & WebSocket API Contracts (`/api/v1`)

Interactive OpenAPI 3.1 documentation is automatically served by the running FastAPI backend at:
- Swagger UI: `GET /docs`
- ReDoc: `GET /redoc`
- OpenAPI JSON: `GET /openapi.json`

---

## 1. Conventions

- **Base URL:** `/api/v1`
- **Authentication:** `Authorization: Bearer <short-lived-JWT>` (15-minute access token; 7-day rotating refresh token stored in `refresh_tokens` with family revocation on reuse).
- **Provenance Transparency:** Every prediction, sensor reading, and simulated incident explicitly includes:
  - `is_simulated: bool`
  - `data_source: str` (e.g., `simulated_nyamwamba_station`, `rule_based_hydrology`, `community_report`)
  - `model_type: str` (`trained_ml` | `hybrid_physics_ml` | `rule_based` | `simulated`)
  - `data_freshness_status: str` (`fresh` | `stale` | `missing`)
- **Idempotency for Offline Sync:** Clients pass `client_mutation_id` (UUID) so retried offline requests never create duplicate incidents or SOS events.

---

## 2. Endpoint Map

### Authentication (`/api/v1/auth`)
- `POST /register` — Register new account (defaults to `community_member` or `boda_rider`; privileged roles require admin provisioning)
- `POST /login` — Email/phone + password login returning access & refresh tokens
- `POST /refresh` — Rotate refresh token (revokes previous token; detects replay)
- `POST /logout` — Revoke active refresh token / session
- `POST /otp/request` — Request development-mode phone verification OTP
- `POST /otp/verify` — Verify OTP code
- `POST /password/forgot` — Request password reset token (dev provider)
- `POST /password/reset` — Reset password using valid token
- `GET /me` — Get current authenticated user, profile, permissions, and motorcycle/responder profiles

### Users & Profiles (`/api/v1/users`)
- `PATCH /me/profile` — Update name, preferred language (`en`, `ttj`, `lhx`), home district, location consent, units
- `GET /me/emergency-contacts` / `POST /me/emergency-contacts` / `DELETE /me/emergency-contacts/{id}`
- `PUT /me/motorcycle` — Register/update boda-boda motorcycle & crash device pairing (role: `boda_rider` / `system_admin`)
- `POST /me/devices` — Register FCM / push notification device token

### Hazards & Dashboard (`/api/v1/hazards`)
- `GET /dashboard` — Consolidated local risk summary (overall, flood, landslide, road), active alerts, nearby facilities, recent incidents, freshness metadata
- `GET /map` — GeoJSON/structured markers for stations, active hazard zones, incidents, evacuation centres, hospitals, police stations, road closures (supports `lat`, `lng`, `radius_km`, `layers` filters)
- `GET /districts` — Supported districts and country configuration

### Flood Monitoring (`/api/v1/floods`)
- `GET /stations` — Flood monitoring stations with latest river level, rainfall, status, trend, and data freshness
- `GET /stations/{id}/readings` — Historical time-series measurements
- `GET /predictions` — Active 1–6h flood forecasts with confidence intervals, threshold crossing time, and model provenance
- `POST /predict` — Run flood prediction engine against current or supplied telemetry

### Landslide Monitoring (`/api/v1/landslides`)
- `GET /stations` — Slope monitoring stations (soil moisture, ground tilt, rainfall, slope angle)
- `GET /stations/{id}/readings` — Historical slope sensor readings
- `GET /predictions` — Landslide risk classifications with explicit contributing factors and freshness

### Road Safety & Crash Detection (`/api/v1/crashes`)
- `GET /black-spots` — High-risk road corridors & historical accident black spots
- `POST /events/suspect` — Submit suspected crash (explicit `source_type`: `hardware_device` | `simulated_crash` | `phone_assisted`), starts 30-second rider cancellation window
- `POST /events/{id}/cancel` — Rider confirms safety within window (cancels escalation, records false-alarm audit)
- `POST /events/{id}/confirm` — Escalate uncancelled crash into `EmergencyIncident`, notify responders & hospitals
- `GET /events` — Rider's crash event history (or regional events for authorities)

### Emergency SOS & Incidents (`/api/v1/incidents`)
- `POST /sos` — Create emergency SOS with category, GPS, optional description, emergency contact notification flag
- `GET /sos` — List user's SOS history (or all regional SOS for responders/officers)
- `GET /sos/{id}` — Detailed SOS tracking with status timeline
- `POST /sos/{id}/cancel` — Cancel active SOS (if not yet resolved)
- `POST /reports` — Submit community incident report (flooding, landslide signs, road accident, damaged bridge, etc.) with duplicate detection check and optional photo upload
- `GET /reports` — List community incident reports (filtered by category, district, status)
- `PATCH /reports/{id}/moderate` — Verify/reject/flag community report (role: `police_officer`, `district_admin`, `system_admin`)

### Alerts & Multilingual Templates (`/api/v1/alerts`)
- `GET /` — Active and historical alerts (supports `status`, `district_id`, `lang`)
- `POST /publish` — Publish authorized warning (role: `police_officer`, `district_admin`, `system_admin`) across configured channels (Push, SMS, Voice, USSD, Siren adapters)
- `POST /{id}/acknowledge` — User acknowledges receipt of alert
- `GET /templates` — Approved multilingual alert templates (`en`, `ttj`, `lhx`)

### Responders & Facilities (`/api/v1/responders`, `/api/v1/facilities`)
- `GET /responders/assignments` — Assigned incidents for logged-in responder (or all for officers)
- `POST /responders/assign` — Assign responder to an incident (role: `police_officer`, `district_admin`, `system_admin`)
- `PATCH /responders/assignments/{id}/status` — Update status (`acknowledged`, `en_route`, `on_scene`, `resolved`, `rejected`)
- `GET /facilities` — Nearby hospitals, health centres, police stations, Red Cross, evacuation centres (sorted by distance when `lat`/`lng` provided)
- `PATCH /facilities/{id}/availability` — Update hospital beds/ER status (role: `healthcare_facility`, `district_admin`, `system_admin`)
- `GET /facilities/pre-alerts` — Incoming casualty pre-alerts for hospitals

### Sensors, Telemetry & Edge Sync (`/api/v1/sensors`, `/api/v1/sync`)
- `GET /sensors/stations` — All monitoring stations + gateway status
- `POST /sensors/ingest` — Ingest sensor readings (supports batch edge store-and-forward)
- `POST /sync/batch` — Mobile offline-first sync endpoint (accepts queued reports/SOS/acks with `client_mutation_id`, returns conflict/sync statuses + fresh cache snapshot)

### Administration, AI Models, Huawei & Demo (`/api/v1/admin`, `/api/v1/demo`, `/api/v1/sectors`)
- `GET /admin/health` — Service health, DB status, Huawei adapter status (`development_stub` vs `connected`), edge gateway status
- `GET /admin/users` / `PATCH /admin/users/{id}/role` — Manage users & roles (`system_admin`)
- `GET /admin/audit-logs` — Security and operational audit trail
- `GET /admin/ai-models` / `POST /admin/ai-models/{id}/rollback` — AI model registry & rollback
- `GET /admin/analytics` — District & national incident statistics and response performance
- `GET /sectors` — Registered plug-in sectors (including Agriculture proof-of-concept)
- `POST /demo/simulate/{scenario}` — Trigger end-to-end demo scenarios (`rising_river`, `flood_escalation`, `community_warning`, `evacuation_response`, `motorcycle_crash`, `sos_request`, `responder_assignment`, `incident_resolution`, `full_workflow`, `reset`)

### Real-Time WebSockets (`/ws/events`)
- Authenticated or scoped broadcast channel pushing live `alert.published`, `sensor.updated`, `prediction.updated`, `incident.created`, `assignment.updated`, and `crash.detected` events.
