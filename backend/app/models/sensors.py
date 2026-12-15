from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Index, Integer, JSON, String
from sqlalchemy.orm import relationship

from app.core.database import Base
from app.models.identity import new_uuid, utcnow


class Gateway(Base):
    __tablename__ = "gateways"

    id = Column(String(36), primary_key=True, default=new_uuid)
    code = Column(String(64), unique=True, nullable=False, index=True)
    name = Column(String(140), nullable=False)
    hardware_model = Column(String(100), default="Orange Pi AIPro (Huawei Ascend 310B)", nullable=False)
    district_id = Column(String(36), ForeignKey("districts.id", ondelete="SET NULL"), nullable=True)
    lat = Column(Float, nullable=False)
    lng = Column(Float, nullable=False)
    connectivity_mode = Column(String(32), default="cellular_lora_hybrid", nullable=False)
    status = Column(String(32), default="online", nullable=False)  # online | offline_autonomous | degraded | maintenance
    siren_connected = Column(Boolean, default=True, nullable=False)
    local_inference_active = Column(Boolean, default=True, nullable=False)
    firmware_version = Column(String(32), default="1.0.0-demo", nullable=False)
    huawei_iotda_device_id = Column(String(120), nullable=True)
    is_simulated = Column(Boolean, default=True, nullable=False)
    last_heartbeat_at = Column(DateTime(timezone=True), default=utcnow, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    stations = relationship("SensorStation", back_populates="gateway")


class SensorStation(Base):
    __tablename__ = "sensor_stations"

    id = Column(String(36), primary_key=True, default=new_uuid)
    code = Column(String(64), unique=True, nullable=False, index=True)
    name = Column(String(150), nullable=False)
    station_type = Column(String(32), nullable=False, index=True)  # flood | landslide | weather | road | agriculture
    sector = Column(String(40), default="disaster_management", nullable=False)
    district_id = Column(String(36), ForeignKey("districts.id", ondelete="SET NULL"), nullable=True, index=True)
    gateway_id = Column(String(36), ForeignKey("gateways.id", ondelete="SET NULL"), nullable=True)
    river_or_slope_name = Column(String(140), nullable=True)
    lat = Column(Float, nullable=False, index=True)
    lng = Column(Float, nullable=False, index=True)
    elevation_m = Column(Float, nullable=True)
    status = Column(String(32), default="active", nullable=False)  # active | stale | offline | maintenance
    thresholds = Column(JSON, default=dict, nullable=False)
    is_simulated = Column(Boolean, default=True, nullable=False)
    last_reading_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    deleted_at = Column(DateTime(timezone=True), nullable=True)

    gateway = relationship("Gateway", back_populates="stations")
    sensors = relationship("Sensor", back_populates="station", cascade="all, delete-orphan")


class Sensor(Base):
    __tablename__ = "sensors"

    id = Column(String(36), primary_key=True, default=new_uuid)
    station_id = Column(String(36), ForeignKey("sensor_stations.id", ondelete="CASCADE"), nullable=False, index=True)
    sensor_type = Column(String(50), nullable=False)  # river_level | rainfall | soil_moisture | ground_tilt | temperature | humidity
    unit = Column(String(24), nullable=False)
    calibration_offset = Column(Float, default=0.0, nullable=False)
    status = Column(String(32), default="active", nullable=False)
    is_simulated = Column(Boolean, default=True, nullable=False)

    station = relationship("SensorStation", back_populates="sensors")
    readings = relationship("SensorReading", back_populates="sensor", cascade="all, delete-orphan")


class SensorReading(Base):
    __tablename__ = "sensor_readings"
    __table_args__ = (
        Index("ix_sensor_readings_sensor_time", "sensor_id", "recorded_at"),
        Index("ix_sensor_readings_station_time", "station_id", "recorded_at"),
    )

    id = Column(String(36), primary_key=True, default=new_uuid)
    station_id = Column(String(36), ForeignKey("sensor_stations.id", ondelete="CASCADE"), nullable=False)
    sensor_id = Column(String(36), ForeignKey("sensors.id", ondelete="CASCADE"), nullable=False)
    metric = Column(String(50), nullable=False)
    value = Column(Float, nullable=False)
    unit = Column(String(24), nullable=False)
    quality_flag = Column(String(24), default="valid", nullable=False)  # valid | suspect | conflict | simulated
    is_simulated = Column(Boolean, default=True, nullable=False)
    data_source = Column(String(80), default="simulated_sensor_engine", nullable=False)
    recorded_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    sensor = relationship("Sensor", back_populates="readings")
