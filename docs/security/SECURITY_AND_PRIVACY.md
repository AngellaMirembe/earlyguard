# EarlyGuard Cybersecurity, Privacy & Safety Architecture

> **Compliance Disclaimer:** This document outlines EarlyGuard's security-by-design and privacy-by-design controls aligned with Uganda's **Data Protection and Privacy Act, 2019 (DPPA)**, **GDPR** principles, **OWASP API Security Top 10**, and **OWASP MASVS**. EarlyGuard is a competition prototype and **does not claim formal legal certification, regulatory compliance approval, or life-safety certification** without independent penetration testing, legal audit, and field validation.

---

## 1. Security Controls Implemented

| Control Area | Implementation in EarlyGuard |
|---|---|
| **Password Security** | Argon2id (`argon2-cffi`, fallback to PBKDF2-HMAC-SHA256 only if unavailable) with per-user cryptographic salts; plaintext passwords never logged or stored. |
| **Token Security** | Short-lived JWT access tokens (15 min, HS256/RS256 configurable) + opaque rotating refresh tokens stored hashed (SHA-256) in `refresh_tokens`. Reuse of a rotated token revokes the entire token family. |
| **Authorization (RBAC)** | Every protected route verifies both authentication AND explicit role/permission dependencies on the backend. Victim phone/personal details are masked from unauthorized community members. |
| **Rate Limiting & Abuse Protection** | Sliding-window in-memory / Redis rate limiter on authentication, OTP, SOS, and report submission endpoints (`429 Too Many Requests` with `Retry-After`). |
| **Input Validation & Injection Safety** | Strict Pydantic v2 schemas, coordinate bounds validation (`-90..90`, `-180..180`), parameterized SQLAlchemy ORM queries (zero raw SQL string interpolation), safe filename/MIME/size checks on photo uploads. |
| **Security Headers & CORS** | `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, strict CORS origin list, HSTS in production TLS reverse proxy. |
| **Mobile Secure Storage** | Auth tokens stored via `flutter_secure_storage` (Android Keystore / iOS Keychain), never in `SharedPreferences` or plaintext logs. |
| **Audit Logging** | Immutable `audit_logs` records for logins, failed logins, role changes, alert publishing, SOS triggers, crash cancellations, responder assignments, and model rollbacks. |
| **Secrets Management** | All keys loaded via environment variables (`.env` excluded from Git); `.env.example` provides safe placeholders only. |

---

## 2. Privacy by Design (Uganda DPPA 2019 & GDPR Alignment)

1. **Explicit Consent:** Onboarding captures timestamped consent (`location_consent_at`, `privacy_consent_at`) explaining why location is collected and with whom it is shared.
2. **Purpose Limitation:** GPS coordinates are only transmitted when the user actively queries nearby hazards, submits a report, triggers SOS, or confirms a crash event. Continuous background tracking is off by default.
3. **Data Minimization & Victim Privacy:** Public map markers and community feeds expose **approximate hazard coordinates and incident category**—never victim names, phone numbers, or medical notes. Full details are accessible only to assigned responders, receiving hospitals, and authorized officers.
4. **User Rights:** Users can view/update their profile, revoke emergency contacts, revoke device sessions, and request account deactivation/soft deletion.

---

## 3. Safety-Critical Failure & Fallback Matrix

| Failure Scenario | System Detection | Defined Fallback Behaviour |
|---|---|---|
| **Missing Sensor Data** | No readings recorded for station | Risk status explicitly reports `UNKNOWN / DATA UNAVAILABLE`—never displays "SAFE / LOW". |
| **Stale Sensor Data** | Reading age > configurable threshold (default 45 min) | Marks `data_freshness_status="stale"`, downgrades confidence, surfaces stale warning banner on mobile & admin dashboards. |
| **Conflicting Sensor Readings** | Upstream vs downstream or multi-sensor divergence > threshold | Flags anomaly (`conflict_detected=true`), widens confidence interval, requires human authority verification before critical broadcast. |
| **False Flood Warning Risk** | Single uncorroborated sensor spike | Applies temporal smoothing + hybrid physics plausibility check; marks prediction as `advisory` pending multi-sensor or officer confirmation. |
| **Incorrect / Null GPS Coordinates** | Lat/Lng out of bounds or `(0.0, 0.0)` | Rejects invalid coordinates (`422`), prompts manual pin placement on map or fallback to registered community/sub-county centroid. |
| **Network Outage (Mobile)** | Connectivity loss / timeout | Serves cached hazards & evacuation centres from local SQLite, queues reports/SOS with idempotency key, shows explicit offline notice + direct dial/SMS fallback. |
| **Network Outage (Field Site)** | Edge gateway WAN heartbeat loss | Ascend 310B edge gateway continues local MindSpore inference and activates local community sirens / local GSM fallback, buffering telemetry for later sync. |
| **Duplicate Crash Reports** | Same rider/device within 120s and 150m radius | Deduplicates into existing active crash event rather than spawning duplicate dispatches. |
| **Accidental SOS / False Crash Alarm** | Rider cancels within 30s window or user cancels SOS | Cancels dispatch immediately, logs `cancelled` status, notifies responders if already alerted so resources aren't wasted. |
| **Failed Notification Delivery** | Push/SMS provider error | Records failed delivery channel, automatically retries with exponential backoff, cascades to fallback channels (SMS → Voice → USSD → Siren). |
| **Unavailable Responders** | Zero active responders in primary district | Escalates incident to `unassigned_escalated`, alerts District Disaster Officer & neighboring district responders, informs user that dispatch is pending acknowledgement. |
