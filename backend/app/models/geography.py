from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import relationship

from app.core.database import Base
from app.models.identity import new_uuid, utcnow


class District(Base):
    __tablename__ = "districts"

    id = Column(String(36), primary_key=True, default=new_uuid)
    code = Column(String(24), unique=True, nullable=False, index=True)  # e.g., UG-KSE, UG-FPT, UG-BND
    name = Column(String(120), nullable=False)
    region = Column(String(120), nullable=False)
    country_code = Column(String(8), default="UG", nullable=False, index=True)
    timezone_name = Column(String(64), default="Africa/Kampala", nullable=False)
    currency_code = Column(String(8), default="UGX", nullable=False)
    center_lat = Column(Float, nullable=False)
    center_lng = Column(Float, nullable=False)
    population_estimate = Column(Integer, nullable=True)
    risk_thresholds = Column(JSON, default=dict, nullable=False)  # Configurable per district/country
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    sub_counties = relationship("SubCounty", back_populates="district", cascade="all, delete-orphan")


class SubCounty(Base):
    __tablename__ = "sub_counties"

    id = Column(String(36), primary_key=True, default=new_uuid)
    district_id = Column(String(36), ForeignKey("districts.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(120), nullable=False)
    center_lat = Column(Float, nullable=False)
    center_lng = Column(Float, nullable=False)

    district = relationship("District", back_populates="sub_counties")
    communities = relationship("Community", back_populates="sub_county", cascade="all, delete-orphan")


class Community(Base):
    __tablename__ = "communities"

    id = Column(String(36), primary_key=True, default=new_uuid)
    sub_county_id = Column(String(36), ForeignKey("sub_counties.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(120), nullable=False)
    lat = Column(Float, nullable=False)
    lng = Column(Float, nullable=False)
    estimated_households = Column(Integer, nullable=True)
    primary_language = Column(String(10), default="en", nullable=False)

    sub_county = relationship("SubCounty", back_populates="communities")


class HealthcareFacility(Base):
    __tablename__ = "healthcare_facilities"

    id = Column(String(36), primary_key=True, default=new_uuid)
    district_id = Column(String(36), ForeignKey("districts.id", ondelete="SET NULL"), nullable=True, index=True)
    organization_id = Column(String(36), ForeignKey("organizations.id", ondelete="SET NULL"), nullable=True)
    name = Column(String(160), nullable=False)
    facility_type = Column(String(40), nullable=False)  # hospital | health_centre | police | fire_rescue | red_cross
    lat = Column(Float, nullable=False, index=True)
    lng = Column(Float, nullable=False, index=True)
    address = Column(String(255), nullable=True)
    contact_phone = Column(String(40), nullable=True)
    contact_verified = Column(Boolean, default=False, nullable=False)
    availability_status = Column(String(32), default="unknown", nullable=False)  # operational | limited | full | offline | unknown
    emergency_beds_available = Column(Integer, nullable=True)
    ambulance_available = Column(Boolean, nullable=True)
    notes = Column(Text, nullable=True)
    is_simulated = Column(Boolean, default=True, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class EvacuationCentre(Base):
    __tablename__ = "evacuation_centres"

    id = Column(String(36), primary_key=True, default=new_uuid)
    district_id = Column(String(36), ForeignKey("districts.id", ondelete="SET NULL"), nullable=True, index=True)
    name = Column(String(160), nullable=False)
    lat = Column(Float, nullable=False, index=True)
    lng = Column(Float, nullable=False, index=True)
    capacity = Column(Integer, nullable=True)
    current_occupancy = Column(Integer, default=0, nullable=False)
    status = Column(String(32), default="standby", nullable=False)  # open | standby | full | closed
    amenities = Column(JSON, default=list, nullable=False)
    address = Column(String(255), nullable=True)
    is_simulated = Column(Boolean, default=True, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class RoadBlackSpot(Base):
    __tablename__ = "road_black_spots"

    id = Column(String(36), primary_key=True, default=new_uuid)
    district_id = Column(String(36), ForeignKey("districts.id", ondelete="SET NULL"), nullable=True, index=True)
    name = Column(String(160), nullable=False)
    corridor = Column(String(160), nullable=False)  # e.g., Fort Portal - Kasese Highway
    lat = Column(Float, nullable=False, index=True)
    lng = Column(Float, nullable=False, index=True)
    risk_level = Column(String(20), default="high", nullable=False)
    hazard_factors = Column(JSON, default=list, nullable=False)
    road_status = Column(String(32), default="open_caution", nullable=False)  # open | open_caution | closed
    recent_incidents_count = Column(Integer, default=0, nullable=False)
    is_simulated = Column(Boolean, default=True, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)
