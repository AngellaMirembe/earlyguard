# EarlyGuard Setup, Deployment & Android APK/AAB Build Guide

---

## 1. Local Quickstart (FastAPI Backend + Admin & Operations Web UI)

Requires **Python 3.11+**.

```powershell
cd earlyguard\backend
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt
# On Windows environments with strict App Control policies on SQLAlchemy C-extensions:
$env:DISABLE_SQLALCHEMY_CEXT = "1"
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Open in your browser:
- **Operations & Admin Web Portal:** `http://localhost:8000/admin`
- **Interactive Swagger OpenAPI Docs:** `http://localhost:8000/docs`
- **Health & Huawei Integration Status:** `http://localhost:8000/api/v1/admin/health`

---

## 2. Production Docker Deployment (PostgreSQL + PostGIS + Redis + MQTT + FastAPI)

```bash
cd earlyguard
cp .env.example .env
# Edit .env: set strong SECRET_KEY, POSTGRES_PASSWORD, DEMO_MODE=false for live ops
docker compose up -d --build
```

The backend container automatically runs `alembic upgrade head` (enabling the PostGIS extension and spatial GIST indexes on PostgreSQL) before starting Uvicorn.

### Backup & Restoration (PostgreSQL + PostGIS)
```bash
# Encrypted daily backup
docker exec earlyguard-postgis pg_dump -U earlyguard -Fc earlyguard > earlyguard_$(date +%F).dump

# Restore from backup
docker exec -i earlyguard-postgis pg_restore -U earlyguard -d earlyguard --clean < earlyguard_2026-12-10.dump
```

---

## 3. Reproducible Android APK & Play Store App Bundle (AAB) Build

The Flutter mobile project (`earlyguard/mobile`) is pre-configured for **Android 10 (API 29) through Android 15 (API 35)** (`compileSdk 35`, `minSdk 29`, `targetSdk 35`), targeting affordable Android smartphones.

### Prerequisites
1. Install **Flutter SDK (3.24+)** and add `flutter/bin` to your system `PATH`.
2. Ensure Android SDK (`platforms/android-35`, `build-tools/36.0.0`) is installed (already present on this workstation at `C:\Users\DELL\AppData\Local\Android\Sdk`).
3. Verify with `flutter doctor`.

### Build Debug & Release APK (Installable on Any Android 10+ Phone)
```powershell
cd earlyguard\mobile
flutter pub get
flutter test

# Point APK to your backend LAN IP (e.g. http://192.168.1.50:8000/api/v1) or deployed HTTPS URL:
flutter build apk --release --dart-define=API_BASE_URL=https://api.earlyguard.org/api/v1 --dart-define=DEMO_MODE=true
```
Output APK: `earlyguard/mobile/build/app/outputs/flutter-apk/app-release.apk`

### Build Google Play App Bundle (AAB)
1. Generate a release keystore (`keytool -genkey -v -keystore upload-keystore.jks -keyalg RSA -keysize 2048 -validity 10000 -alias upload`).
2. Create `earlyguard/mobile/android/key.properties` (never commit this file!):
   ```properties
   storePassword=<YOUR_STORE_PASSWORD>
   keyPassword=<YOUR_KEY_PASSWORD>
   keyAlias=upload
   storeFile=upload-keystore.jks
   ```
3. Build the AAB:
   ```powershell
   flutter build appbundle --release --dart-define=API_BASE_URL=https://api.earlyguard.org/api/v1 --dart-define=DEMO_MODE=false
   ```
Output AAB: `earlyguard/mobile/build/app/outputs/bundle/release/app-release.aab`
