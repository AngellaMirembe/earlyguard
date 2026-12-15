from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Index, Integer, JSON, String, Text

from app.core.database import Base
from app.models.identity import new_uuid, utcnow


class IncidentReport(Base):
    __tablename__ = "incident_reports"

    id = Column(String(36), primary_key=True, default=new_uuid)
    reporter_user_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    district_id = Column(String(36), ForeignKey("districts.id", ondelete="SET NULL"), nullable=True, index=True)
    category = Column(String(48), nullable=False, index=True)
    # flooding | rising_river | landslide_signs | road_accident | fallen_tree | blocked_road | damaged_bridge | dangerous_infrastructure | other
    severity = Column(String(20), default="moderate", nullable=False)
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=False)
    lat = Column(Float, nullable=False, index=True)
    lng = Column(Float, nullable=False, index=True)
    location_label = Column(String(180), nullable=True)
    photo_url = Column(String(512), nullable=True)
    moderation_status = Column(String(32), default="pending", nullable=False, index=True)  # pending | verified | duplicate | rejected
    duplicate_of_id = Column(String(36), ForeignKey("incident_reports.id", ondelete="SET NULL"), nullable=True)
    moderated_by_user_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    moderation_notes = Column(Text, nullable=True)
    client_mutation_id = Column(String(64), unique=True, nullable=True, index=True)
    is_simulated = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class EmergencyIncident(Base):
    __tablename__ = "emergency_incidents"
    __table_args__ = (Index("ix_emergency_incidents_status_created", "status", "created_at"),)

    id = Column(String(36), primary_key=True, default=new_uuid)
    incident_code = Column(String(32), unique=True, nullable=False, index=True)
    requester_user_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    district_id = Column(String(36), ForeignKey("districts.id", ondelete="SET NULL"), nullable=True, index=True)
    incident_type = Column(String(48), nullable=False)  # sos_medical | sos_flood | sos_landslide | sos_road_crash | sos_security | crash_auto
    source_type = Column(String(40), default="phone_sos", nullable=False)  # phone_sos | hardware_crash_device | simulated_crash | authority_created
    severity = Column(String(20), default="high", nullable=False)  # low | moderate | high | critical
    status = Column(String(32), default="submitted", nullable=False, index=True)
    # created | submitted | acknowledged | assigned | en_route | on_scene | resolved | cancelled | unassigned_escalated
    lat = Column(Float, nullable=False, index=True)
    lng = Column(Float, nullable=False, index=True)
    location_accuracy_m = Column(Float, nullable=True)
    location_label = Column(String(200), nullable=True)
    description = Column(Text, nullable=True)
    casualties_estimate = Column(Integer, default=1, nullable=False)
    emergency_contacts_notified = Column(Boolean, default=False, nullable=False)
    receiving_facility_id = Column(String(36), ForeignKey("healthcare_facilities.id", ondelete="SET NULL"), nullable=True)
    status_timeline = Column(JSON, default=list, nullable=False)
    client_mutation_id = Column(String(64), unique=True, nullable=True, index=True)
    is_simulated = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)
    resolved_at = Column(DateTime(timezone=True), nullable=True)


class CrashEvent(Base):
    __tablename__ = "crash_events"

    id = Column(String(36), primary_key=True, default=new_uuid)
    rider_user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    device_id = Column(String(80), nullable=True)
    source_type = Column(String(40), nullable=False)  # hardware_device | simulated_crash | phone_assisted
    lat = Column(Float, nullable=False)
    lng = Column(Float, nullable=False)
    peak_g_force = Column(Float, nullable=False)
    tilt_angle_deg = Column(Float, nullable=False)
    speed_drop_kmh = Column(Float, nullable=True)
    stage1_anomaly_score = Column(Float, nullable=False)
    stage2_confidence = Column(Float, nullable=True)
    estimated_severity = Column(String(20), nullable=False)  # low | moderate | high | critical
    cancel_window_seconds = Column(Integer, default=30, nullable=False)
    status = Column(String(32), default="pending_rider_confirmation", nullable=False, index=True)
    # pending_rider_confirmation | cancelled_by_rider | escalated | duplicate_suppressed | resolved
    emergency_incident_id = Column(String(36), ForeignKey("emergency_incidents.id", ondelete="SET NULL"), nullable=True)
    is_simulated = Column(Boolean, default=True, nullable=False)
    detected_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    resolved_at = Column(DateTime(timezone=True), nullable=True)


class Responder(Base):
    __tablename__ = "responders"

    id = Column(String(36), primary_key=True, default=new_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    organization_id = Column(String(36), ForeignKey("organizations.id", ondelete="SET NULL"), nullable=True)
    district_id = Column(String(36), ForeignKey("districts.id", ondelete="SET NULL"), nullable=True, index=True)
    responder_type = Column(String(40), nullable=False)  # ambulance | red_cross | police_traffic | fire_rescue | community_volunteer
    call_sign = Column(String(40), nullable=False)
    availability_status = Column(String(32), default="available", nullable=False)  # available | busy | off_duty
    current_lat = Column(Float, nullable=True)
    current_lng = Column(Float, nullable=True)
    is_simulated = Column(Boolean, default=True, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class ResponderAssignment(Base):
    __tablename__ = "responder_assignments"

    id = Column(String(36), primary_key=True, default=new_uuid)
    incident_id = Column(String(36), ForeignKey("emergency_incidents.id", ondelete="CASCADE"), nullable=False, index=True)
    responder_id = Column(String(36), ForeignKey("responders.id", ondelete="CASCADE"), nullable=False, index=True)
    assigned_by_user_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    status = Column(String(32), default="assigned", nullable=False)  # assigned | acknowledged | en_route | on_scene | resolved | rejected
    notes = Column(Text, nullable=True)
    eta_minutes = Column(Integer, nullable=True)
    assigned_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    acknowledged_at = Column(DateTime(timezone=True), nullable=True)
    arrived_at = Column(DateTime(timezone=True), nullable=True)
    resolved_at = Column(DateTime(timezone=True), nullable=True)


class AuditLog(Base):
    __tablename__ = "audit_logs"
    __table_args__ = (Index("ix_audit_logs_created_action", "created_at", "action"),)

    id = Column(String(36), primary_key=True, default=new_uuid)
    actor_user_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    actor_role = Column(String(50), nullable=True)
    action = Column(String(100), nullable=False, index=True)
    entity_type = Column(String(60), nullable=False)
    entity_id = Column(String(64), nullable=True)
    ip_address = Column(String(64), nullable=True)
    details = Column(JSON, default=dict, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class OfflineSyncMutation(Base):
    __tablename__ = "offline_sync_mutations"

    id = Column(String(36), primary_key=True, default=new_uuid)
    client_mutation_id = Column(String(64), unique=True, nullable=False, index=True)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    mutation_type = Column(String(48), nullable=False)
    status = Column(String(32), default="applied", nullable=False)
    server_entity_id = Column(String(36), nullable=True)
    processed_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class EmergencyMessage(Base):
    __tablename__ = "emergency_messages"

    id = Column(String(36), primary_key=True, default=new_uuid)
    sender_user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    sender_name = Column(String(150), nullable=False)
    sender_role = Column(String(50), nullable=False)
    recipient_group = Column(String(40), default="all_authorities", nullable=False)  # responders | police | hospital | all_authorities
    hazard_type = Column(String(32), default="flood", nullable=False)  # flood | landslide | motorcycle_crash | general_help
    urgency = Column(String(20), default="urgent", nullable=False)  # normal | urgent | emergency
    message = Column(Text, nullable=False)
    lat = Column(Float, nullable=True)
    lng = Column(Float, nullable=True)
    reply_text = Column(Text, nullable=True)
    replied_by_name = Column(String(150), nullable=True)
    replied_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
