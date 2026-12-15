"""Operational Domain Models for Police, District, Health (3-Hazard Scoped), & Simulator."""
from datetime import datetime
from typing import Optional
import uuid

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.core.security import utcnow


def new_uuid() -> str:
    return str(uuid.uuid4())


class PoliceUnit(Base):
    __tablename__ = "police_units"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    unit_code: Mapped[str] = mapped_column(String(40), unique=True, nullable=False, index=True)
    unit_type: Mapped[str] = mapped_column(String(40), nullable=False)  # traffic | patrol | rapid_response
    officers_count: Mapped[int] = mapped_column(Integer, default=4, nullable=False)
    district_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("districts.id"), nullable=True)
    availability_status: Mapped[str] = mapped_column(String(32), default="available", nullable=False)  # available | standby | deployed | offline
    current_lat: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    current_lng: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    equipment: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    current_incident_code: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    shift_notes: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class DistrictResource(Base):
    __tablename__ = "district_resources"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    district_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("districts.id"), nullable=True)
    resource_type: Mapped[str] = mapped_column(String(50), nullable=False)  # rescue_equipment | vehicles | shelter_materials | water_food | medical_supplies
    name: Mapped[str] = mapped_column(String(140), nullable=False)
    available_qty: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    allocated_qty: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    unit: Mapped[str] = mapped_column(String(30), default="units", nullable=False)
    location: Mapped[str] = mapped_column(String(140), nullable=False)
    responsible_institution: Mapped[str] = mapped_column(String(140), nullable=False)
    condition: Mapped[str] = mapped_column(String(32), default="operational", nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class Ambulance(Base):
    """Hospital ambulances strictly dispatched for Flood, Landslide & Motorcycle/Road Crash emergencies."""
    __tablename__ = "ambulances"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    vehicle_reg: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    facility_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("healthcare_facilities.id"), nullable=True)
    facility_name: Mapped[str] = mapped_column(String(140), nullable=False)
    crew_lead: Mapped[str] = mapped_column(String(100), nullable=False)
    availability_status: Mapped[str] = mapped_column(String(32), default="available", nullable=False)  # available | dispatched | en_route | on_scene | returning
    current_hazard_type: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)  # flood | landslide | road_crash ONLY
    current_incident_code: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    equipment_status: Mapped[str] = mapped_column(String(60), default="Trauma & Resuscitation Ready", nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class MedicalSupply(Base):
    """3-Hazard Emergency Medical Supplies (Flood water-borne kits, Landslide crush trauma, Road crash kits)."""
    __tablename__ = "medical_supplies"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    facility_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("healthcare_facilities.id"), nullable=True)
    item_name: Mapped[str] = mapped_column(String(140), nullable=False)
    category: Mapped[str] = mapped_column(String(50), nullable=False)  # trauma_kit | emergency_medicine | oxygen | blood_iv | flood_kit
    supported_hazard: Mapped[str] = mapped_column(String(32), default="all_three", nullable=False)  # flood | landslide | road_crash | all_three
    quantity: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    unit: Mapped[str] = mapped_column(String(30), default="packs", nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="adequate", nullable=False)  # adequate | low | critical_shortage
    expiry_date: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class PatientReferral(Base):
    """Hospital emergency referral strictly scoped to Flood, Landslide, and Motorcycle/Road Crash casualties."""
    __tablename__ = "patient_referrals"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    referral_code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    patient_ref: Mapped[str] = mapped_column(String(60), nullable=False)  # Privacy-protected code (no public name exposure)
    hazard_type: Mapped[str] = mapped_column(String(32), nullable=False)  # STRICTLY flood | landslide | road_crash
    incident_code: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    referring_facility: Mapped[str] = mapped_column(String(140), nullable=False)
    receiving_facility: Mapped[str] = mapped_column(String(140), nullable=False)
    medical_requirement: Mapped[str] = mapped_column(String(255), nullable=False)
    priority: Mapped[str] = mapped_column(String(20), default="critical", nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="in_transit", nullable=False)  # pending | in_transit | handed_over | completed
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class SavedSimulation(Base):
    __tablename__ = "saved_simulations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    created_by_user_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    hazard_type: Mapped[str] = mapped_column(String(32), nullable=False)  # flood | landslide | road_crash | severe_weather
    location_name: Mapped[str] = mapped_column(String(140), nullable=False)
    parameters: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    results: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
