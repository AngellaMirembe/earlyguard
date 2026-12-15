# EarlyGuard System Architecture

> **Tagline:** Warn Early. Get Help Fast.  
> **Operating Principle:** `DETECT → PREDICT → WARN → RESPOND`  
> **Initial Deployment Focus:** Fort Portal City, Kasese District, Bundibugyo District (Rwenzori Sub-region, Western Uganda)  
> **Global Readiness:** Multi-country, multi-timezone, localized, configurable hazard thresholds and plug-in sector architecture.

---

## 1. High-Level Architecture

EarlyGuard uses an **Edge-First, Offline-Capable, Modular Monolith** architecture designed to evolve into microservices as regional scale grows.

```mermaid
flowchart TB
    subgraph Field["1. DETECT — Field Sensors & Mobile Sources"]
        S1["River Level & Rain Stations<br/>(Nyamwamba / Mpanga)"]
        S2["Slope Stations<br/>(Soil Moisture + Ground Tilt)"]
        S3["Boda-Boda Crash Devices<br/>(IMU + GPS + TinyML Stage 1)"]
        S4["Community & Rider Mobile App<br/>(Flutter, Offline-First SQLite)"]
    end

    subgraph Edge["2. PREDICT (Edge) — Ascend 310B / Orange Pi AIPro Gateway"]
        GW["EarlyGuard Edge Gateway<br/>(Local MQTT Broker + Offline Queue)"]
        MS["MindSpore Lite / CANN Inference<br/>(Flood, Landslide, Crash Stage 2)"]
        SIREN["Local Warning Trigger<br/>(Community Sirens / LoRa / GSM)"]
    end

    subgraph Cloud["3. WARN & RESPOND — Backend Modular Monolith (FastAPI)"]
        API["REST API (/api/v1/*) + WebSockets"]
        AUTH["Auth & RBAC<br/>(Argon2id + Rotating JWT + 7 Roles)"]
        AI["AI & Risk Engine<br/>(Hybrid Flood, Landslide, Crash, Sector Plugins)"]
        DISP["Dispatch & Coordination Engine<br/>(Incidents, SOS, Responders, Hospitals)"]
        NOTIF["Multichannel Alert Hub<br/>(Push / SMS / Voice / USSD / Siren Adapters)"]
        DEMO["Demo Simulation Engine<br/>(Explicitly Labelled DEMO MODE)"]
        HW["Huawei Ecosystem Adapters<br/>(MindSpore, ModelArts, IoTDA, OBS)"]
    end

    subgraph Data["Data & Messaging Layer"]
        PG["PostgreSQL + PostGIS<br/>(Spatial Queries & Audit Logs)"]
        RD["Redis<br/>(Cache, Rate Limits, Pub/Sub)"]
        MQTT["Eclipse Mosquitto MQTT<br/>(IoT Telemetry Ingestion)"]
    end

    subgraph Clients["User & Authority Interfaces"]
        APP["Flutter Mobile App<br/>(Android 10+ / iOS · EN / Rutooro / Lhukonzo)"]
        ADMIN["Responsive Web Operations & Admin Portal<br/>(District Authority, Police, Hospital, SysAdmin)"]
    end

    S1 & S2 & S3 -->|"LoRa / Cellular / MQTT"| GW
    GW --> MS
    MS -->|"Internet Outage Fallback"| SIREN
    GW <-->|"TLS MQTT / Sync API"| MQTT
    MQTT --> API
    S4 <-->|"HTTPS + Offline Sync Queue"| API
    API --> AUTH & AI & DISP & NOTIF & DEMO & HW
    API <--> PG & RD
    NOTIF -->|"FCM / SMS / Voice / USSD"| APP
    API <-->|"REST + WebSockets"| APP & ADMIN
```

---

## 2. Core Operating Flow: DETECT → PREDICT → WARN → RESPOND

```mermaid
sequenceDiagram
    participant Sensor as Field Sensor / Mobile
    participant Edge as Ascend 310B Edge Gateway
    participant Backend as FastAPI Core & AI Engine
    participant Alerts as Multi-Channel Alert Hub
    participant Community as Community / Boda-Boda App
    participant Responders as Responders / Hospital / Police

    Sensor->>Edge: Telemetry (river level, rain, tilt, or IMU impact)
    Edge->>Edge: Local validation & Stage 1/2 inference
    alt Network Offline
        Edge->>Community: Trigger local community siren / local GSM SMS
        Edge->>Edge: Queue telemetry & events in SQLite store-and-forward
    else Network Online
        Edge->>Backend: Publish MQTT / HTTPS telemetry
        Backend->>Backend: Run Hybrid AI / Risk Rules + Provenance Audit
        Backend->>Alerts: Evaluate thresholds & human-approved templates
        Alerts->>Community: Push + SMS + Voice + USSD (EN / Rutooro / Lhukonzo)
        Backend->>Responders: WebSocket dispatch + Hospital pre-alert
        Responders->>Backend: Accept -> En Route -> On Scene -> Resolved
        Backend->>Community: Live status updates & safety guidance
    end
```

---

## 3. Role-Based Access Control (RBAC) Matrix

All authorization is **strictly enforced on the backend** using permission scopes attached to each of the 7 roles; UI visibility is only a convenience layer.

| Capability / Endpoint Scope | `community_member` | `boda_rider` | `emergency_responder` | `healthcare_facility` | `police_officer` | `district_admin` | `system_admin` |
|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| View hazards, flood, landslide, map, facilities | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Submit incident report & trigger SOS | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Manage motorcycle profile & crash device | ❌ | ✅ | ❌ | ❌ | ❌ | ❌ | ✅ |
| View & accept/update responder assignments | ❌ | ❌ | ✅ | ❌ | ✅ | ✅ | ✅ |
| Manage hospital capacity & casualty pre-alerts | ❌ | ❌ | ❌ | ✅ | ❌ | ✅ | ✅ |
| Assign responders & moderate incident reports | ❌ | ❌ | ❌ | ❌ | ✅ | ✅ | ✅ |
| Publish authorized public alerts | ❌ | ❌ | ❌ | ❌ | ✅ | ✅ | ✅ |
| Manage district sensor stations & reports | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ | ✅ |
| Manage global users, roles, gateways, AI models, audit logs | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ |
| Trigger Demo Control Panel simulations | ❌* | ❌* | ❌* | ❌* | ✅ | ✅ | ✅ |

*\*In explicitly enabled `DEMO_MODE`, authenticated demo showcase accounts can also trigger scoped demo scenarios for competition/evaluation purposes, clearly marked `is_simulated=true`.*

---

## 4. Mobile Application Navigation Architecture

```mermaid
flowchart LR
    Splash["Splash Screen"] --> Lang{"First Launch?"}
    Lang -->|Yes| Onboard["Onboarding Slides + Language (EN/Rutooro/Lhukonzo) + Privacy Consent"]
    Lang -->|No| AuthCheck{"Authenticated?"}
    Onboard --> Login["Login / Register / Phone OTP / Role Setup"]
    AuthCheck -->|No| Login
    AuthCheck -->|Yes| Shell["Role-Aware App Shell (GoRouter)"]

    subgraph Shell["Main Navigation Shell"]
        Home["Home Dashboard"]
        Map["Interactive Hazard Map (OSM)"]
        SOS["Emergency SOS (Prominent FAB / Tab)"]
        Alerts["Alerts Centre"]
        More["Modules & Role Hub"]
    end

    More --> Flood["Flood Monitoring (Nyamwamba)"]
    More --> Landslide["Landslide Monitoring"]
    More --> Road["Road Safety & 30s Crash Detection"]
    More --> Report["Community Incident Reporting"]
    More --> Facilities["Emergency Facilities & Evacuation"]
    More --> Responder["Responder Dispatch Console"]
    More --> District["District & Admin Overview"]
    More --> Demo["Demo Simulation Panel"]
    More --> Profile["Profile, Emergency Contacts & Settings"]
```

---

## 5. Offline-First & Low-Connectivity Strategy

1. **Local Persistence (Mobile):** Drift/SQLite stores cached hazard summaries, evacuation centres, emergency contacts, preparedness guides, recent alerts, and an **Outbound Sync Queue** for offline incident reports, SOS payloads, and acknowledgements.
2. **Explicit Honesty on Connectivity:** The UI displays a persistent connectivity banner (`Online` / `Offline — Cached data` / `Syncing N queued items`) and last-sync timestamp. Offline SOS explicitly clarifies that remote dispatch requires network/SMS delivery and offers direct cellular call/SMS fallback prompts rather than falsely claiming cloud dispatch succeeded.
3. **Edge-First Autonomy:** The Ascend 310B / Orange Pi AIPro gateway runs local inference and triggers local community sirens even when WAN connectivity drops, syncing buffered telemetry once restored.

---

## 6. Global Readiness & Plug-In Sector Extensibility

- **Country & Region Config:** Country code, ISO timezone, phone prefix validation (E.164), measurement unit preferences (`metric`/`imperial`), locale bundles, and configurable risk thresholds stored in configuration and database tables (`countries`, `districts`), never hardcoded to Uganda.
- **Plug-In Sector SDK:** Following the EarlyGuard proposal, new domains (Agriculture, Healthcare surveillance, Transport, Tourism, Education, Industrial Safety) plug in via a declarative `SectorManifest` + `SensorCard` + `ModelAdapter`, demonstrated via the included **Agriculture Coffee/Cocoa Micro-Climate Plug-In**.
