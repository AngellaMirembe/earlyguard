from contextlib import asynccontextmanager
import os
from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from app.api.v1.alerts import router as alerts_router
from app.api.v1.auth import router as auth_router
from app.api.v1.crashes import router as crashes_router
from app.api.v1.hazards import floods_router, hazards_router, landslides_router
from app.api.v1.incidents import router as incidents_router
from app.api.v1.notifications_automation import automation_router, messages_router, notifications_router
from app.api.v1.operations import ops_router
from app.api.v1.responders_facilities import facilities_router, responders_router
from app.api.v1.sensors_sync_admin import (
    admin_router, demo_router, sectors_router, sensors_router, sync_router,
)
from app.api.v1.users import router as users_router
from app.core.config import get_settings
from app.core.database import Base, SessionLocal, engine
from app.services.realtime import realtime_hub
from app.services.seed_service import seed_database
from app.workers.autonomous_monitor import autonomous_monitor

settings = get_settings()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    autonomous_monitor.start()
    yield
    autonomous_monitor.stop()


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "EarlyGuard — AI-Powered Multi-Hazard Early Warning, Disaster Management & "
        "Emergency Response Platform (DETECT -> PREDICT -> WARN -> RESPOND)."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "SAMEORIGIN"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    if request.url.path.startswith("/admin"):
        response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
        response.headers["Pragma"] = "no-cache"
    return response


# Register versioned API routers
prefix = settings.API_V1_PREFIX
for r in (
    auth_router,
    users_router,
    hazards_router,
    floods_router,
    landslides_router,
    crashes_router,
    incidents_router,
    alerts_router,
    notifications_router,
    messages_router,
    responders_router,
    facilities_router,
    sensors_router,
    sync_router,
    admin_router,
    automation_router,
    ops_router,
    sectors_router,
    demo_router,
):
    app.include_router(r, prefix=prefix)


@app.websocket("/ws/events")
async def websocket_events(websocket: WebSocket):
    await realtime_hub.connect(websocket)
    try:
        await websocket.send_json({
            "event": "connected",
            "data": {"service": "EarlyGuard Realtime Hub"},
        })
        while True:
            msg = await websocket.receive_text()
            if msg == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        realtime_hub.disconnect(websocket)


# Serve uploaded photos safely
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=settings.UPLOAD_DIR), name="uploads")

# Serve Responsive Operations & Role Portal
ADMIN_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "admin"))
if os.path.isdir(ADMIN_DIR):
    app.mount("/admin-assets", StaticFiles(directory=ADMIN_DIR), name="admin-assets")


@app.get("/", include_in_schema=False)
def root_redirect():
    return RedirectResponse(url="/admin")


@app.get("/admin", include_in_schema=False)
def serve_admin_portal():
    index_path = os.path.join(ADMIN_DIR, "index.html")
    if os.path.isfile(index_path):
        return FileResponse(index_path)
    return {"service": settings.APP_NAME, "docs": "/docs"}


@app.get("/download/earlyguard.apk", include_in_schema=False)
def download_android_apk():
    apk_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "releases", "EarlyGuard-v1.0.0-android.apk"))
    if os.path.isfile(apk_path):
        return FileResponse(
            apk_path,
            media_type="application/vnd.android.package-archive",
            filename="EarlyGuard-v1.0.0-android.apk",
        )
    return {"error": "APK not built yet"}


@app.get("/health", tags=["Health"])
def quick_health():
    return {"status": "ok", "version": settings.APP_VERSION, "database": settings.database_dialect_label}
