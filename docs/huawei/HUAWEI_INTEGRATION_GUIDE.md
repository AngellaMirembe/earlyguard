# Huawei Ecosystem Integration Guide

EarlyGuard is architected end-to-end for the **Huawei AI & Cloud Ecosystem** while keeping every Huawei integration cleanly abstracted behind interfaces (`earlyguard/backend/app/integrations/huawei/adapters.py`) so development, testing, and competition demonstrations run reliably even without live cloud credentials or attached hardware.

> **Honesty Guarantee:** When Huawei credentials or hardware are absent, every adapter explicitly reports `connected: false` and `mode: "development_stub"` on `/api/v1/admin/health` and the Admin Portal.

---

## 1. Component Integration Matrix

| Huawei Technology | Role in EarlyGuard | Implementation Location | Development Fallback |
|---|---|---|---|
| **MindSpore / MindSpore Lite** | Hybrid flood forecaster, landslide classifier, 2-stage crash confirmation, shared edge encoder + sector adapters | `backend/app/integrations/huawei/adapters.py`, `ai/` | Calibrated Python hybrid physics-ML & rule-based engine (`backend/app/ai/engine.py`) |
| **Huawei Ascend 310B / Orange Pi AIPro** | Field edge gateway executing offline inference & triggering community sirens during internet outages | `edge/gateway/edge_daemon.py` | Local SQLite store-and-forward + simulated GPIO siren logger |
| **Huawei ModelArts** | Cloud training, hyperparameter tuning, `.mindir` export & model version publishing | `ModelArtsAdapter` + `ai/model_registry/registry.json` | Local Model Registry in PostgreSQL/SQLite with rollback support |
| **Huawei Cloud IoTDA** | Device provisioning, MQTT shadow state, telemetry routing, OTA edge model distribution | `HuaweiIoTDAAdapter` + `backend/app/mqtt/ingestor.py` | Eclipse Mosquitto MQTT broker / HTTP batch ingest |
| **Huawei Cloud OBS** | Historical hydrograph datasets, incident photos, encrypted DB backups | Configured via env vars | Local volume (`./uploads`) |

---

## 2. Enabling Live Huawei Services

Populate the corresponding variables in `earlyguard/.env`:

```env
HUAWEI_MINDSPORE_MODEL_DIR=/opt/earlyguard/models
HUAWEI_ASCEND_GATEWAY_URL=https://gw-nyamwamba.local:8443
HUAWEI_MODELARTS_ENDPOINT=https://modelarts.af-south-1.myhuaweicloud.com
HUAWEI_IOTDA_ENDPOINT=https://iotda.af-south-1.myhuaweicloud.com
HUAWEI_CLOUD_AK=<your-access-key>
HUAWEI_CLOUD_SK=<your-secret-key>
HUAWEI_PROJECT_ID=<your-project-id>
```

Deploy `earlyguard/edge/gateway/edge_daemon.py` directly on the **Orange Pi AIPro (Ascend 310B)** running CANN + MindSpore Lite so critical flood/landslide thresholds trigger local community sirens even during cellular/backhaul outages.
