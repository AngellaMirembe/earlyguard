from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, EmailStr, Field, field_validator


# ---- Auth & Identity ----

class RegisterRequest(BaseModel):
    username: Optional[str] = Field(default=None, min_length=3, max_length=120)
    email: EmailStr
    phone_number: str = Field(..., min_length=8, max_length=32)
    password: str = Field(..., min_length=8, max_length=128)
    full_name: str = Field(..., min_length=2, max_length=150)
    role: str = Field(default="community_member")
    preferred_language: str = Field(default="en")
    district_code: Optional[str] = Field(default="UG-KSE")
    country_code: str = Field(default="UG")
    privacy_accepted: bool = Field(default=True)
    location_consent: bool = Field(default=False)

    @field_validator("role")
    @classmethod
    def validate_self_registration_role(cls, v: str) -> str:
        # Privileged roles cannot be self-assigned during public registration!
        allowed = {"community_member", "boda_rider"}
        if v not in allowed:
            raise ValueError(f"Public registration only permits roles {sorted(allowed)}. Privileged roles require administrator provisioning.")
        return v

    @field_validator("preferred_language")
    @classmethod
    def validate_lang(cls, v: str) -> str:
        allowed = {"en", "lg", "ttj", "lhx", "nyn", "sw", "ach", "teo", "xog", "lgg", "ki", "luo", "rw", "fr", "ln", "es", "ar", "zh"}
        if v not in allowed:
            return "en"
        return v


class LoginRequest(BaseModel):
    identifier: str = Field(..., description="Email address or E.164 phone number")
    password: str = Field(..., min_length=1)


class RefreshRequest(BaseModel):
    refresh_token: str


class OtpRequest(BaseModel):
    phone_number: str = Field(..., min_length=8, max_length=32)
    purpose: str = Field(default="phone_verify")


class OtpVerifyRequest(BaseModel):
    phone_number: str
    code: str = Field(..., min_length=6, max_length=6)
    purpose: str = Field(default="phone_verify")


class PasswordForgotRequest(BaseModel):
    identifier: str


class PasswordResetRequest(BaseModel):
    phone_number: str
    code: str
    new_password: str = Field(..., min_length=8, max_length=128)


class ProfileUpdateRequest(BaseModel):
    full_name: Optional[str] = Field(None, min_length=2, max_length=150)
    preferred_language: Optional[str] = None
    country_code: Optional[str] = None
    timezone_name: Optional[str] = None
    measurement_units: Optional[str] = None
    district_id: Optional[str] = None
    community_name: Optional[str] = None
    home_lat: Optional[float] = None
    home_lng: Optional[float] = None
    location_consent: Optional[bool] = None
    high_contrast_mode: Optional[bool] = None


class EmergencyContactCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    relationship_label: str = Field(..., min_length=2, max_length=60)
    phone_number: str = Field(..., min_length=8, max_length=32)
    notify_on_sos: bool = True
    notify_on_crash: bool = True


class MotorcycleUpsertRequest(BaseModel):
    plate_number: str = Field(..., min_length=3, max_length=32)
    make_model: str = Field(..., min_length=2, max_length=100)
    color: Optional[str] = None
    sacco_stage: Optional[str] = None
    crash_device_id: Optional[str] = None
    crash_detection_enabled: bool = True
    cancel_window_seconds: int = Field(default=30, ge=10, le=120)


class DeviceRegistrationRequest(BaseModel):
    platform: str = Field(..., pattern="^(android|ios|web)$")
    push_token: str = Field(..., min_length=8, max_length=512)
    device_model: Optional[str] = None
    app_version: Optional[str] = None


# ---- Sensors & Predictions ----

class SensorReadingIngestItem(BaseModel):
    station_code: str
    metric: str
    value: float
    unit: str
    recorded_at: Optional[datetime] = None
    is_simulated: bool = False
    data_source: str = "edge_gateway"


class SensorBatchIngestRequest(BaseModel):
    gateway_code: Optional[str] = None
    readings: List[SensorReadingIngestItem] = Field(..., min_length=1, max_length=500)


class FloodPredictRequest(BaseModel):
    station_id: Optional[str] = None
    river_level_m: Optional[float] = None
    rainfall_mm_h: Optional[float] = None
    soil_moisture_pct: Optional[float] = None
    downstream_river_level_m: Optional[float] = None
    is_simulated: bool = True


# ---- Crashes, SOS & Incident Reports ----

class CrashSuspectRequest(BaseModel):
    source_type: str = Field(..., pattern="^(hardware_device|simulated_crash|phone_assisted)$")
    device_id: Optional[str] = None
    lat: float
    lng: float
    peak_g_force: float = Field(..., ge=0.0, le=50.0)
    tilt_angle_deg: float = Field(..., ge=0.0, le=180.0)
    speed_drop_kmh: Optional[float] = Field(default=None, ge=0.0, le=250.0)
    cancel_window_seconds: Optional[int] = Field(default=None, ge=10, le=120)
    is_simulated: Optional[bool] = None


class SosCreateRequest(BaseModel):
    incident_type: str = Field(default="sos_medical")
    severity: str = Field(default="critical", pattern="^(low|moderate|high|critical)$")
    lat: float
    lng: float
    location_accuracy_m: Optional[float] = None
    location_label: Optional[str] = None
    description: Optional[str] = Field(default=None, max_length=1000)
    casualties_estimate: int = Field(default=1, ge=1, le=500)
    notify_emergency_contacts: bool = True
    client_mutation_id: Optional[str] = Field(default=None, max_length=64)


class IncidentReportCreate(BaseModel):
    category: str = Field(
        ...,
        pattern="^(flooding|rising_river|landslide_signs|road_accident|sensor_fault|fallen_tree|blocked_road|damaged_bridge|dangerous_infrastructure|other)$",
    )
    severity: str = Field(default="moderate", pattern="^(low|moderate|high|critical)$")
    title: str = Field(..., min_length=4, max_length=200)
    description: str = Field(..., min_length=5, max_length=2000)
    lat: float
    lng: float
    location_label: Optional[str] = None
    photo_url: Optional[str] = None
    client_mutation_id: Optional[str] = Field(default=None, max_length=64)


class ReportModerateRequest(BaseModel):
    moderation_status: str = Field(..., pattern="^(verified|duplicate|rejected|pending)$")
    moderation_notes: Optional[str] = None
    duplicate_of_id: Optional[str] = None


# ---- Alerts ----

class AlertPublishRequest(BaseModel):
    district_id: Optional[str] = None
    category: str = Field(..., pattern="^(flood|landslide|road_safety|weather|health|agriculture|other)$")
    risk_level: str = Field(..., pattern="^(low|moderate|high|critical)$")
    title: str = Field(..., min_length=4, max_length=200)
    message: str = Field(..., min_length=8, max_length=2000)
    instructions: str = Field(..., min_length=5, max_length=2000)
    translations: Optional[Dict[str, Dict[str, str]]] = None
    affected_locations: List[str] = Field(default_factory=list)
    channels: List[str] = Field(default_factory=lambda: ["push", "sms", "voice", "ussd"])
    expires_in_hours: int = Field(default=6, ge=1, le=72)
    is_simulated: bool = False
    simulate_channel_failure: Optional[str] = None  # For safety testing failed delivery fallback


class AlertAckRequest(BaseModel):
    status: str = Field(default="acknowledged", pattern="^(acknowledged|safe|needs_help)$")


# ---- Responders & Facilities ----

class ResponderAssignRequest(BaseModel):
    incident_id: str
    responder_id: Optional[str] = None
    notes: Optional[str] = None
    eta_minutes: Optional[int] = Field(default=15, ge=1, le=300)


class AssignmentStatusUpdate(BaseModel):
    status: str = Field(..., pattern="^(acknowledged|en_route|on_scene|resolved|rejected)$")
    notes: Optional[str] = None
    eta_minutes: Optional[int] = Field(default=None, ge=1, le=300)


class FacilityAvailabilityUpdate(BaseModel):
    availability_status: str = Field(..., pattern="^(operational|limited|full|offline|unknown)$")
    emergency_beds_available: Optional[int] = Field(default=None, ge=0, le=5000)
    ambulance_available: Optional[bool] = None
    notes: Optional[str] = None


# ---- Offline Sync ----

class OfflineMutationItem(BaseModel):
    client_mutation_id: str = Field(..., min_length=4, max_length=64)
    mutation_type: str = Field(..., pattern="^(incident_report|sos_create|alert_ack)$")
    payload: Dict[str, Any]
    created_at: Optional[datetime] = None


class OfflineSyncBatchRequest(BaseModel):
    mutations: List[OfflineMutationItem] = Field(default_factory=list, max_length=100)
    district_id: Optional[str] = None


# ---- Admin ----

class AdminRoleUpdateRequest(BaseModel):
    role_name: str
    is_active: Optional[bool] = None
