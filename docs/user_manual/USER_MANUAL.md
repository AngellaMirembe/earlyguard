# EarlyGuard User Manual & Operations Guide

> **Tagline:** Warn Early. Get Help Fast.  
> **Languages Supported:** English (`en`), Rutooro (`ttj`), Lhukonzo (`lhx`)

---

## 1. Accounts & Role-Based Sign-In

Users can **Create a New Account** directly from the Sign In screen (Community Member or Boda-Boda Rider), or sign in using the pre-configured institutional accounts below:

| Role | Username | Email | Password | Dedicated Experience |
|---|---|---|---|---|
| Community Member | `community@earlyguard` | `community@earlyguard.org` | `community123` | Local Risk Dashboard, Map, Flood/Landslide, SOS, Incident Reporting, Alerts, Evacuation Centres |
| Boda-Boda Rider | `rider@earlyguard` | `rider@earlyguard.org` | `rider123` | Rider Dashboard, Motorcycle Profile, 30-Second Crash Cancellation Countdown, Black-Spot Map, SOS |
| Emergency Responder | `responder@earlyguard` | `responder@earlyguard.org` | `responder123` | Responder Dispatch Console (Accept → En Route → On Scene → Resolve), Victim GPS & Contact |
| Healthcare Facility | `hospital@earlyguard` | `hospital@earlyguard.org` | `hospital123` | Hospital ER Capacity & Ambulance Manager, Incoming Casualty Pre-Alerts |
| Police / Disaster Officer | `police@earlyguard` | `police@earlyguard.org` | `police123` | Regional Operations, Dispatch Coordination, Report Moderation, Official Alert Publishing |
| District Administrator | `district@earlyguard` | `district@earlyguard.org` | `district123` | District Command, Sensor Station Health, Flood/Landslide Monitoring, Official Warnings |
| System Administrator | `admin@earlyguard` | `admin@earlyguard.org` | `admin123` | Global Governance, User/Role Management, AI Model Registry, Huawei Status, Protected Audit Logs |

---

## 2. Data Source Status Badges

Every sensor reading and risk forecast displays a transparent status indicator:
- **`LIVE`**: Fresh telemetry from a connected physical sensor station.
- **`SIMULATED`**: Synthetic telemetry from the built-in readiness simulator (never presented as live field measurements).
- **`CACHED`**: Locally stored data displayed while offline.
- **`STALE`**: Last sensor reading exceeded the 45-minute freshness window; confidence is downgraded.
- **`UNAVAILABLE`**: Sensor disconnected or no readings available — risk displays **`UNKNOWN`**, never `SAFE`.

---

## 3. Running with WAMP MySQL

See [WAMP_SETUP_GUIDE.md](../../database/WAMP_SETUP_GUIDE.md) to import `earlyguard/database/wamp_earlyguard.sql` into WAMP phpMyAdmin and start the application on MySQL 8.4.
