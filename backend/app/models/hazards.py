from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Index, Integer, JSON, String, Text

from app.core.database import Base
from app.models.identity import new_uuid, utcnow


class AIModel(Base):
    __tablename__ = "ai_models"

    id = Column(String(36), primary_key=True, default=new_uuid)
    name = Column(String(120), nullable=False, index=True)
    hazard_type = Column(String(40), nullable=False)  # flood | landslide | crash | incident_severity | agriculture
    version = Column(String(40), nullable=False)
    engine_type = Column(String(40), nullable=False)  # hybrid_physics_ml | rule_based | trained_ml | simulated
    framework = Column(String(60), default="MindSpore / Python Hybrid Adapter", nullable=False)
    training_status = Column(String(32), default="prototype_calibrated", nullable=False)
    deployment_status = Column(String(32), default="active", nullable=False)  # active | staging | rolled_back | archived
    evaluation_metrics = Column(JSON, default=dict, nullable=False)
    provenance_notes = Column(Text, nullable=False)
    is_scientifically_validated = Column(Boolean, default=False, nullable=False)
    deployed_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class HazardPrediction(Base):
    __tablename__ = "hazard_predictions"
    __table_args__ = (Index("ix_hazard_predictions_type_time", "hazard_type", "predicted_at"),)

    id = Column(String(36), primary_key=True, default=new_uuid)
    hazard_type = Column(String(40), nullable=False, index=True)  # flood | landslide | road_crash
    district_id = Column(String(36), ForeignKey("districts.id", ondelete="SET NULL"), nullable=True, index=True)
    station_id = Column(String(36), ForeignKey("sensor_stations.id", ondelete="SET NULL"), nullable=True, index=True)
    ai_model_id = Column(String(36), ForeignKey("ai_models.id", ondelete="SET NULL"), nullable=True)
    location_name = Column(String(160), nullable=False)
    lat = Column(Float, nullable=False)
    lng = Column(Float, nullable=False)
    risk_level = Column(String(20), nullable=False)  # unknown | low | moderate | high | critical
    probability = Column(Float, nullable=True)  # 0.0 - 1.0
    confidence_low = Column(Float, nullable=True)
    confidence_high = Column(Float, nullable=True)
    forecast_horizon_hours = Column(Float, nullable=True)
    predicted_peak_value = Column(Float, nullable=True)
    predicted_peak_unit = Column(String(24), nullable=True)
    threshold_crossing_eta_minutes = Column(Integer, nullable=True)
    contributing_factors = Column(JSON, default=list, nullable=False)
    affected_communities = Column(JSON, default=list, nullable=False)
    model_type = Column(String(40), default="rule_based", nullable=False)
    data_source = Column(String(100), nullable=False)
    data_freshness_status = Column(String(24), default="fresh", nullable=False)  # fresh | stale | missing
    conflict_detected = Column(Boolean, default=False, nullable=False)
    requires_human_verification = Column(Boolean, default=False, nullable=False)
    is_simulated = Column(Boolean, default=True, nullable=False)
    predicted_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class HazardEvent(Base):
    __tablename__ = "hazard_events"

    id = Column(String(36), primary_key=True, default=new_uuid)
    hazard_type = Column(String(40), nullable=False, index=True)
    district_id = Column(String(36), ForeignKey("districts.id", ondelete="SET NULL"), nullable=True, index=True)
    title = Column(String(200), nullable=False)
    severity = Column(String(20), nullable=False)  # low | moderate | high | critical
    status = Column(String(32), default="active", nullable=False)  # active | monitoring | resolved
    lat = Column(Float, nullable=False)
    lng = Column(Float, nullable=False)
    radius_km = Column(Float, default=3.0, nullable=False)
    affected_population_estimate = Column(Integer, nullable=True)
    is_simulated = Column(Boolean, default=True, nullable=False)
    started_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    resolved_at = Column(DateTime(timezone=True), nullable=True)


class AlertTemplate(Base):
    __tablename__ = "alert_templates"

    id = Column(String(36), primary_key=True, default=new_uuid)
    code = Column(String(64), unique=True, nullable=False, index=True)
    hazard_type = Column(String(40), nullable=False)
    severity = Column(String(20), nullable=False)
    titles_i18n = Column(JSON, nullable=False)  # {"en": "...", "ttj": "...", "lhx": "..."}
    messages_i18n = Column(JSON, nullable=False)
    instructions_i18n = Column(JSON, nullable=False)
    is_human_approved = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class EmergencyAlert(Base):
    __tablename__ = "emergency_alerts"

    id = Column(String(36), primary_key=True, default=new_uuid)
    hazard_event_id = Column(String(36), ForeignKey("hazard_events.id", ondelete="SET NULL"), nullable=True)
    district_id = Column(String(36), ForeignKey("districts.id", ondelete="SET NULL"), nullable=True, index=True)
    issued_by_user_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    issuing_authority = Column(String(160), nullable=False)
    category = Column(String(40), nullable=False, index=True)  # flood | landslide | road_safety | weather | health | agriculture
    risk_level = Column(String(20), nullable=False)  # low | moderate | high | critical
    title = Column(String(200), nullable=False)
    message = Column(Text, nullable=False)
    instructions = Column(Text, nullable=False)
    translations = Column(JSON, default=dict, nullable=False)  # {"en": {...}, "ttj": {...}, "lhx": {...}}
    affected_locations = Column(JSON, default=list, nullable=False)
    channels = Column(JSON, default=list, nullable=False)  # ["push", "sms", "voice", "ussd", "siren"]
    channel_delivery_report = Column(JSON, default=dict, nullable=False)
    status = Column(String(24), default="active", nullable=False, index=True)  # active | expired | cancelled
    is_simulated = Column(Boolean, default=True, nullable=False)
    issued_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False)


class AlertRecipient(Base):
    __tablename__ = "alert_recipients"

    id = Column(String(36), primary_key=True, default=new_uuid)
    alert_id = Column(String(36), ForeignKey("emergency_alerts.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    channel = Column(String(24), nullable=False)
    delivery_status = Column(String(32), default="queued", nullable=False)  # queued | sent | delivered | failed | simulated_sent
    attempts = Column(Integer, default=1, nullable=False)
    last_error = Column(Text, nullable=True)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class AlertAcknowledgement(Base):
    __tablename__ = "alert_acknowledgements"

    id = Column(String(36), primary_key=True, default=new_uuid)
    alert_id = Column(String(36), ForeignKey("emergency_alerts.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    status = Column(String(32), default="acknowledged", nullable=False)  # acknowledged | safe | needs_help
    acknowledged_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(String(36), primary_key=True, default=new_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(200), nullable=False)
    body = Column(Text, nullable=False)
    notification_type = Column(String(40), nullable=False)
    channel = Column(String(24), default="push", nullable=False)
    is_read = Column(Boolean, default=False, nullable=False)
    payload = Column(JSON, default=dict, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class SectorPlugin(Base):
    __tablename__ = "sector_plugins"

    id = Column(String(36), primary_key=True, default=new_uuid)
    slug = Column(String(50), unique=True, nullable=False, index=True)
    name = Column(String(120), nullable=False)
    version = Column(String(24), default="1.0.0", nullable=False)
    description = Column(Text, nullable=False)
    status = Column(String(32), default="active", nullable=False)
    sensor_schema = Column(JSON, default=dict, nullable=False)
    model_adapter = Column(String(120), nullable=False)
    alert_rules = Column(JSON, default=dict, nullable=False)
    is_demo_proof = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
