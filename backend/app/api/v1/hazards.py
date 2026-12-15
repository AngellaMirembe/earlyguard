from datetime import datetime, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from pydantic import BaseModel, Field
from app.ai.engine import TRAINED_BUNDLE, check_freshness, flood_forecaster, landslide_classifier
from app.core.config import get_settings
from app.core.database import get_db
from app.core.deps import get_optional_user
from app.core.geo import haversine_km
from app.models import (
    AIModel, District, EmergencyAlert, EmergencyIncident, EvacuationCentre,
    HazardEvent, HazardPrediction, HealthcareFacility, IncidentReport,
    RoadBlackSpot, Sensor, SensorReading, SensorStation, User,
)
from app.schemas.schemas import FloodPredictRequest

hazards_router = APIRouter(prefix="/hazards", tags=["Hazards & Map"])
floods_router = APIRouter(prefix="/floods", tags=["Flood Monitoring"])
landslides_router = APIRouter(prefix="/landslides", tags=["Landslide Monitoring"])
settings = get_settings()

RISK_ORDER = {"unknown": 0, "low": 1, "moderate": 2, "high": 3, "critical": 4}


def _compute_data_status(freshness: str, is_simulated: bool) -> str:
    """Standardized status required by EarlyGuard spec: LIVE | SIMULATED | CACHED | STALE | UNAVAILABLE."""
    if freshness == "missing":
        return "UNAVAILABLE"
    if freshness == "stale":
        return "STALE"
    return "SIMULATED" if is_simulated else "LIVE"


def _latest_station_metrics(db: Session, station: SensorStation) -> dict:
    metrics = {}
    sensors = db.query(Sensor).filter(Sensor.station_id == station.id).all()
    latest_ts = station.last_reading_at
    for s in sensors:
        r = (
            db.query(SensorReading)
            .filter(SensorReading.sensor_id == s.id)
            .order_by(SensorReading.recorded_at.desc())
            .first()
        )
        if r:
            metrics[s.sensor_type] = {
                "value": r.value,
                "unit": r.unit,
                "recorded_at": r.recorded_at.isoformat(),
                "is_simulated": r.is_simulated,
                "data_source": r.data_source,
            }
            if latest_ts is None or r.recorded_at > latest_ts:
                latest_ts = r.recorded_at
    freshness = check_freshness(latest_ts, settings.SENSOR_STALE_MINUTES)
    data_status = _compute_data_status(freshness, station.is_simulated)
    return {
        "id": station.id,
        "code": station.code,
        "name": station.name,
        "station_type": station.station_type,
        "sector": station.sector,
        "district_id": station.district_id,
        "river_or_slope_name": station.river_or_slope_name,
        "lat": station.lat,
        "lng": station.lng,
        "elevation_m": station.elevation_m,
        "status": "stale" if freshness == "stale" else ("offline" if freshness == "missing" else station.status),
        "connection_status": "disconnected" if freshness == "missing" else ("degraded" if freshness == "stale" else "connected"),
        "data_freshness_status": freshness,
        "data_status": data_status,
        "thresholds": station.thresholds,
        "is_simulated": station.is_simulated,
        "last_reading_at": latest_ts.isoformat() if latest_ts else None,
        "latest_metrics": metrics,
    }


def _serialize_prediction(p: HazardPrediction) -> dict:
    return {
        "id": p.id,
        "hazard_type": p.hazard_type,
        "district_id": p.district_id,
        "station_id": p.station_id,
        "location_name": p.location_name,
        "lat": p.lat,
        "lng": p.lng,
        "risk_level": p.risk_level,
        "probability": p.probability,
        "confidence_interval": [p.confidence_low, p.confidence_high] if p.confidence_low is not None else None,
        "forecast_horizon_hours": p.forecast_horizon_hours,
        "predicted_peak_value": p.predicted_peak_value,
        "predicted_peak_unit": p.predicted_peak_unit,
        "threshold_crossing_eta_minutes": p.threshold_crossing_eta_minutes,
        "contributing_factors": p.contributing_factors,
        "affected_communities": p.affected_communities,
        "model_type": p.model_type,
        "model_version": "0.9.0",
        "data_source": p.data_source,
        "data_freshness_status": p.data_freshness_status,
        "data_status": _compute_data_status(p.data_freshness_status, p.is_simulated),
        "conflict_detected": p.conflict_detected,
        "requires_human_verification": p.requires_human_verification,
        "is_simulated": p.is_simulated,
        "prediction_disclaimer": "AI risk estimate with confidence range — not a guaranteed outcome. Follow authorized instructions.",
        "predicted_at": p.predicted_at.isoformat(),
    }


def _color_band(risk_level: str) -> str:
    """Strict 3-tier visual color coding: green (normal/low), orange (moderate/non-critical), red (critical/high)."""
    r = (risk_level or "").lower()
    if r == "critical":
        return "red"
    if r in ("high", "moderate"):
        return "orange"
    if r == "low":
        return "green"
    return "orange"


def _fmt_gps(lat: float, lng: float) -> str:
    ns = "N" if lat >= 0 else "S"
    ew = "E" if lng >= 0 else "W"
    return f"{abs(lat):.4f}°{ns}, {abs(lng):.4f}°{ew}"


class LandslidePredictRequest(BaseModel):
    soil_moisture_pct: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    ground_tilt_deg: Optional[float] = Field(default=None, ge=0.0, le=45.0)
    rainfall_mm_h: Optional[float] = Field(default=None, ge=0.0, le=300.0)


@hazards_router.get("/ai-status")
def get_trained_ai_status():
    """Live summary of EarlyGuard's 3 trained hazard AI models, feature weights, and held-out validation metrics."""
    return {
        "version": TRAINED_BUNDLE.get("version", "1.2.0-calibrated-3hazard"),
        "trained_at": TRAINED_BUNDLE.get("trained_at"),
        "active_hazards": TRAINED_BUNDLE.get("active_hazards", ["flood", "landslide", "road_crash"]),
        "dataset_provenance": TRAINED_BUNDLE.get("dataset_provenance", "Synthetic Rwenzori calibration corpus"),
        "is_scientifically_validated": bool(TRAINED_BUNDLE.get("is_scientifically_validated", False)),
        "models": TRAINED_BUNDLE.get("models", {}),
    }


@hazards_router.get("/proximity")
def nearest_proximity_services(
    lat: float = Query(default=0.1833),
    lng: float = Query(default=30.0833),
    db: Session = Depends(get_db),
):
    facs = db.query(HealthcareFacility).all()
    pol = [f for f in facs if f.facility_type == "police"]
    med = [f for f in facs if f.facility_type in ("hospital", "health_centre")]
    nearest_pol = min(pol, key=lambda f: haversine_km(lat, lng, f.lat, f.lng)) if pol else None
    nearest_med = min(med, key=lambda f: haversine_km(lat, lng, f.lat, f.lng)) if med else None
    return {
        "nearest_police": {
            "id": nearest_pol.id, "name": nearest_pol.name, "lat": nearest_pol.lat, "lng": nearest_pol.lng,
            "distance_km": round(haversine_km(lat, lng, nearest_pol.lat, nearest_pol.lng), 2),
        } if nearest_pol else None,
        "nearest_health_centre": {
            "id": nearest_med.id, "name": nearest_med.name, "lat": nearest_med.lat, "lng": nearest_med.lng,
            "distance_km": round(haversine_km(lat, lng, nearest_med.lat, nearest_med.lng), 2),
            "beds": nearest_med.emergency_beds_available,
        } if nearest_med else None,
    }


@hazards_router.get("/districts")
def list_districts(db: Session = Depends(get_db)):
    districts = db.query(District).filter(District.is_active.is_(True)).all()
    return [
        {
            "id": d.id,
            "code": d.code,
            "name": d.name,
            "region": d.region,
            "country_code": d.country_code,
            "timezone_name": d.timezone_name,
            "currency_code": d.currency_code,
            "center_lat": d.center_lat,
            "center_lng": d.center_lng,
            "population_estimate": d.population_estimate,
            "risk_thresholds": d.risk_thresholds,
        }
        for d in districts
    ]


@hazards_router.get("/dashboard")
def get_dashboard(
    district_id: Optional[str] = None,
    lat: Optional[float] = None,
    lng: Optional[float] = None,
    lang: str = Query(default="en"),
    user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    effective_district_id = district_id or (user.profile.district_id if (user and user.profile) else None)
    district = (
        db.query(District).filter(District.id == effective_district_id).first()
        if effective_district_id
        else db.query(District).filter(District.code == "UG-KSE").first()
    )

    # Latest flood and landslide predictions
    flood_q = db.query(HazardPrediction).filter(HazardPrediction.hazard_type == "flood")
    land_q = db.query(HazardPrediction).filter(HazardPrediction.hazard_type == "landslide")
    if district:
        flood_pred = flood_q.filter(HazardPrediction.district_id == district.id).order_by(HazardPrediction.predicted_at.desc()).first()
        land_pred = land_q.filter(HazardPrediction.district_id == district.id).order_by(HazardPrediction.predicted_at.desc()).first()
    else:
        flood_pred = None
        land_pred = None
    if not flood_pred:
        flood_pred = flood_q.order_by(HazardPrediction.predicted_at.desc()).first()
    if not land_pred:
        land_pred = land_q.order_by(HazardPrediction.predicted_at.desc()).first()

    # Road safety risk from black spots
    black_spots = db.query(RoadBlackSpot).all()
    road_risk = "unknown"
    if black_spots:
        highest_bs = max(black_spots, key=lambda b: RISK_ORDER.get(b.risk_level, 0))
        road_risk = highest_bs.risk_level

    flood_risk = flood_pred.risk_level if flood_pred else "unknown"
    land_risk = land_pred.risk_level if land_pred else "unknown"

    candidates = [r for r in (flood_risk, land_risk, road_risk) if r != "unknown"]
    overall_risk = max(candidates, key=lambda r: RISK_ORDER.get(r, 0)) if candidates else "unknown"

    alerts = (
        db.query(EmergencyAlert)
        .filter(EmergencyAlert.status == "active")
        .order_by(EmergencyAlert.issued_at.desc())
        .limit(6)
        .all()
    )
    reports = (
        db.query(IncidentReport)
        .filter(IncidentReport.moderation_status != "rejected")
        .order_by(IncidentReport.created_at.desc())
        .limit(6)
        .all()
    )
    ref_lat = lat if lat is not None else (district.center_lat if district else 0.1833)
    ref_lng = lng if lng is not None else (district.center_lng if district else 30.0833)

    facilities = db.query(HealthcareFacility).all()
    nearby_facilities = sorted(
        [
            {
                "id": f.id,
                "name": f.name,
                "facility_type": f.facility_type,
                "availability_status": f.availability_status,
                "distance_km": round(haversine_km(ref_lat, ref_lng, f.lat, f.lng), 2),
                "lat": f.lat,
                "lng": f.lng,
                "is_simulated": f.is_simulated,
            }
            for f in facilities
        ],
        key=lambda x: x["distance_km"],
    )[:5]

    # Motorcycle accident snapshot for Community & Rider dashboards
    moto_reports = (
        db.query(IncidentReport)
        .filter(IncidentReport.category == "road_accident", IncidentReport.moderation_status != "rejected")
        .order_by(IncidentReport.created_at.desc())
        .limit(6)
        .all()
    )
    moto_emergencies = (
        db.query(EmergencyIncident)
        .filter(EmergencyIncident.incident_type.in_(["sos_road_crash", "crash_auto"]), EmergencyIncident.status.notin_(["cancelled"]))
        .order_by(EmergencyIncident.created_at.desc())
        .limit(6)
        .all()
    )
    has_crit_moto = any(e.severity == "critical" for e in moto_emergencies) or any(r.severity == "critical" for r in moto_reports)
    has_mod_moto = bool(moto_reports or moto_emergencies)
    moto_color = "red" if has_crit_moto else ("orange" if has_mod_moto else "green")
    moto_label = "Critical Accident" if has_crit_moto else ("Non-Critical Accident" if has_mod_moto else "Normal")

    return {
        "data_status": "SIMULATED" if overall_risk != "unknown" else "UNAVAILABLE",
        "ai_model_version": TRAINED_BUNDLE.get("version", "1.2.0-calibrated-3hazard"),
        "location": {
            "district_id": district.id if district else None,
            "district_name": district.name if district else "Rwenzori Sub-Region",
            "region": district.region if district else "Western Uganda",
            "country_code": district.country_code if district else "UG",
            "lat": ref_lat,
            "lng": ref_lng,
        },
        "overall_risk": {
            "risk_level": overall_risk,
            "color_band": _color_band(overall_risk),
            "data_source": "aggregated_multi_hazard_engine",
            "data_status": "UNAVAILABLE" if overall_risk == "unknown" else "SIMULATED",
            "is_simulated": True,
            "updated_at": datetime.now(timezone.utc).isoformat(),
            "safety_note": (
                "Risk data unavailable — do NOT assume safe."
                if overall_risk == "unknown"
                else "Automated risk monitoring active."
            ),
        },
        "weather": {
            "connected": False,
            "status": "not_connected_to_live_weather_provider",
        },
        "hazards": {
            "flood": {
                **(_serialize_prediction(flood_pred) if flood_pred else {"risk_level": "unknown", "data_freshness_status": "missing", "data_source": "unavailable", "location_name": "Unavailable"}),
                "color_band": _color_band(flood_risk),
            },
            "landslide": {
                **(_serialize_prediction(land_pred) if land_pred else {"risk_level": "unknown", "data_freshness_status": "missing", "data_source": "unavailable", "location_name": "Unavailable"}),
                "color_band": _color_band(land_risk),
            },
            "road_safety": {
                "risk_level": "critical" if has_crit_moto else ("moderate" if has_mod_moto else "low"),
                "color_band": moto_color,
                "status_label": moto_label,
                "active_crashes": len(moto_reports) + len(moto_emergencies),
                "monitored_black_spots": len(black_spots),
                "recent_crashes": [
                    {
                        "id": e.id, "title": e.incident_code, "location": e.location_label or _fmt_gps(e.lat, e.lng),
                        "exact_location": f"{e.location_label or 'Road Corridor'} · {_fmt_gps(e.lat, e.lng)}",
                        "lat": e.lat, "lng": e.lng, "severity": e.severity,
                        "color_band": "red" if e.severity == "critical" else "orange", "status": e.status,
                    }
                    for e in moto_emergencies[:3]
                ] + [
                    {
                        "id": r.id, "title": r.title, "location": r.location_label or _fmt_gps(r.lat, r.lng),
                        "exact_location": f"{r.location_label or 'Road Corridor'} · {_fmt_gps(r.lat, r.lng)}",
                        "lat": r.lat, "lng": r.lng, "severity": r.severity,
                        "color_band": "red" if r.severity == "critical" else ("green" if r.severity == "low" else "orange"),
                        "status": r.moderation_status,
                    }
                    for r in moto_reports[:3]
                ],
                "data_source": "corridor_crash_monitor",
                "is_simulated": True,
                "updated_at": datetime.now(timezone.utc).isoformat(),
            },
        },
        "active_alerts": [
            {
                "id": a.id,
                "category": a.category,
                "risk_level": a.risk_level,
                "title": (a.translations.get(lang, {}).get("title") if a.translations else None) or a.title,
                "message": (a.translations.get(lang, {}).get("message") if a.translations else None) or a.message,
                "instructions": (a.translations.get(lang, {}).get("instructions") if a.translations else None) or a.instructions,
                "issuing_authority": a.issuing_authority,
                "affected_locations": a.affected_locations,
                "issued_at": a.issued_at.isoformat(),
                "expires_at": a.expires_at.isoformat(),
                "is_simulated": a.is_simulated,
            }
            for a in alerts
        ],
        "nearby_facilities": nearby_facilities,
        "recent_incidents": [
            {
                "id": r.id,
                "category": r.category,
                "severity": r.severity,
                "title": r.title,
                "location_label": r.location_label,
                "moderation_status": r.moderation_status,
                "lat": r.lat,
                "lng": r.lng,
                "is_simulated": r.is_simulated,
                "created_at": r.created_at.isoformat(),
            }
            for r in reports
        ],
    }


@hazards_router.get("/map")
def get_interactive_map(
    lat: Optional[float] = None,
    lng: Optional[float] = None,
    radius_km: float = Query(default=120.0, ge=1.0, le=500.0),
    layers: Optional[str] = Query(default=None, description="Comma-separated: floods,landslides,crashes,zones,incidents,black_spots"),
    db: Session = Depends(get_db),
):
    wanted = set(layers.split(",")) if layers else {"floods", "landslides", "crashes", "zones", "incidents", "black_spots"}

    def _in_radius(plat: float, plng: float) -> bool:
        if lat is None or lng is None:
            return True
        return haversine_km(lat, lng, plat, plng) <= radius_km

    result = {
        "data_status": "SIMULATED",
        "map_provider": "openstreetmap_abstracted",
        "active_hazards": ["flood", "landslide", "road_crash"],
        "color_policy": {"green": "normal", "orange": "moderate_or_non_critical", "red": "critical"},
        "layers": {},
    }

    # Build unified Flood & Landslide risk markers with exact location & strict red/orange/green color bands
    if wanted & {"floods", "landslides", "zones"}:
        events = db.query(HazardEvent).filter(
            HazardEvent.status == "active",
            HazardEvent.hazard_type.in_(["flood", "landslide"]),
        ).all()
        preds = db.query(HazardPrediction).filter(
            HazardPrediction.hazard_type.in_(["flood", "landslide"]),
        ).order_by(HazardPrediction.predicted_at.desc()).limit(12).all()

        seen_keys = set()
        zone_items = []
        for p in preds:
            if not _in_radius(p.lat, p.lng):
                continue
            key = (p.hazard_type, round(p.lat, 3), round(p.lng, 3))
            if key in seen_keys:
                continue
            seen_keys.add(key)
            band = _color_band(p.risk_level)
            band_word = "CRITICAL" if band == "red" else ("MODERATE" if band == "orange" else "NORMAL")
            zone_items.append({
                "id": p.id,
                "hazard_type": p.hazard_type,
                "title": p.location_name,
                "exact_location": f"{p.location_name} · {_fmt_gps(p.lat, p.lng)}",
                "severity": p.risk_level,
                "color_band": band,
                "disaster_tag": f"{p.hazard_type.upper()} · {band_word}",
                "metric_summary": f"{p.predicted_peak_value}{p.predicted_peak_unit or ''}" if p.predicted_peak_value is not None else f"{int((p.probability or 0.3) * 100)}%",
                "magnitude": int((p.probability or 0.3) * 100),
                "lat": p.lat,
                "lng": p.lng,
                "radius_km": 3.8 if band == "red" else (2.4 if band == "orange" else 1.3),
                "probability": p.probability,
                "is_simulated": p.is_simulated,
            })
        for e in events:
            if not _in_radius(e.lat, e.lng):
                continue
            key = (e.hazard_type, round(e.lat, 3), round(e.lng, 3))
            if key in seen_keys:
                continue
            seen_keys.add(key)
            band = _color_band(e.severity)
            band_word = "CRITICAL" if band == "red" else ("MODERATE" if band == "orange" else "NORMAL")
            zone_items.append({
                "id": e.id,
                "hazard_type": e.hazard_type,
                "title": e.title,
                "exact_location": f"{e.title} · {_fmt_gps(e.lat, e.lng)}",
                "severity": e.severity,
                "color_band": band,
                "disaster_tag": f"{e.hazard_type.upper()} · {band_word}",
                "metric_summary": f"{e.radius_km} km zone",
                "magnitude": 90 if band == "red" else (60 if band == "orange" else 22),
                "lat": e.lat,
                "lng": e.lng,
                "radius_km": e.radius_km,
                "affected_population_estimate": e.affected_population_estimate,
                "is_simulated": e.is_simulated,
            })
        # Also include flood/landslide station measurements as exact location dots (green/orange/red only)
        stns = db.query(SensorStation).filter(
            SensorStation.deleted_at.is_(None),
            SensorStation.station_type.in_(["flood", "landslide"]),
        ).all()
        for s in stns:
            if not _in_radius(s.lat, s.lng):
                continue
            key = (s.station_type, round(s.lat, 3), round(s.lng, 3))
            if key in seen_keys:
                continue
            seen_keys.add(key)
            info = _latest_station_metrics(db, s)
            if s.station_type == "flood":
                lvl = info["latest_metrics"].get("river_level", {}).get("value")
                band = "red" if (lvl is not None and lvl >= 3.4) else ("orange" if (lvl is not None and lvl >= 2.0) else "green")
                msum = f"{lvl:.2f} m" if lvl is not None else "Telemetry check"
                mag = 88 if band == "red" else (58 if band == "orange" else 24)
            else:
                sm = info["latest_metrics"].get("soil_moisture", {}).get("value")
                band = "red" if (sm is not None and sm >= 80) else ("orange" if (sm is not None and sm >= 60) else "green")
                msum = f"{sm:.0f}% soil" if sm is not None else "Telemetry check"
                mag = 86 if band == "red" else (62 if band == "orange" else 20)
            band_word = "CRITICAL" if band == "red" else ("MODERATE" if band == "orange" else "NORMAL")
            zone_items.append({
                "id": s.id,
                "hazard_type": s.station_type,
                "title": s.name,
                "exact_location": f"{s.name} · {_fmt_gps(s.lat, s.lng)}",
                "severity": "critical" if band == "red" else ("moderate" if band == "orange" else "low"),
                "color_band": band,
                "disaster_tag": f"{s.station_type.upper()} · {band_word}",
                "metric_summary": msum,
                "magnitude": mag,
                "lat": s.lat,
                "lng": s.lng,
                "radius_km": 3.0 if band == "red" else (2.0 if band == "orange" else 1.2),
                "is_simulated": s.is_simulated,
            })

        result["layers"]["floods"] = [z for z in zone_items if z["hazard_type"] == "flood"]
        result["layers"]["landslides"] = [z for z in zone_items if z["hazard_type"] == "landslide"]
        if "zones" in wanted:
            result["layers"]["zones"] = zone_items

    # Strictly 3-hazard community reports & emergencies (NO fire, NO unrelated categories)
    allowed_report_cats = {"flooding", "rising_river", "landslide_signs", "road_accident"}
    allowed_emerg_types = {"sos_flood", "sos_landslide", "sos_road_crash", "crash_auto"}

    if wanted & {"incidents", "crashes", "floods", "landslides"}:
        reps = (
            db.query(IncidentReport)
            .filter(
                IncidentReport.moderation_status != "rejected",
                IncidentReport.category.in_(list(allowed_report_cats)),
            )
            .order_by(IncidentReport.created_at.desc())
            .limit(40)
            .all()
        )
        emerg = (
            db.query(EmergencyIncident)
            .filter(
                EmergencyIncident.status.notin_(["cancelled"]),
                EmergencyIncident.incident_type.in_(list(allowed_emerg_types)),
            )
            .order_by(EmergencyIncident.created_at.desc())
            .limit(40)
            .all()
        )
        inc_items = []
        for r in reps:
            if not _in_radius(r.lat, r.lng):
                continue
            band = _color_band(r.severity)
            is_crash = r.category == "road_accident"
            htype = "road_crash" if is_crash else ("landslide" if r.category == "landslide_signs" else "flood")
            lbl = ("CRITICAL" if band == "red" else ("NON-CRITICAL" if band == "orange" else "NORMAL")) if is_crash else ("CRITICAL" if band == "red" else ("MODERATE" if band == "orange" else "NORMAL"))
            inc_items.append({
                "id": r.id, "kind": "community_report", "category": r.category, "hazard_type": htype,
                "severity": r.severity, "color_band": band,
                "disaster_tag": f"{'CRASH' if is_crash else htype.upper()} · {lbl}",
                "title": r.title, "location_label": r.location_label or r.title,
                "exact_location": f"{r.location_label or r.title} · {_fmt_gps(r.lat, r.lng)}",
                "lat": r.lat, "lng": r.lng, "status": r.moderation_status,
                "is_simulated": r.is_simulated, "created_at": r.created_at.isoformat(),
            })
        for e in emerg:
            if not _in_radius(e.lat, e.lng):
                continue
            band = _color_band(e.severity)
            is_crash = e.incident_type in ("sos_road_crash", "crash_auto")
            htype = "road_crash" if is_crash else ("landslide" if e.incident_type == "sos_landslide" else "flood")
            lbl = ("CRITICAL" if band == "red" else ("NON-CRITICAL" if band == "orange" else "NORMAL")) if is_crash else ("CRITICAL" if band == "red" else ("MODERATE" if band == "orange" else "NORMAL"))
            inc_items.append({
                "id": e.id, "kind": "emergency", "category": e.incident_type, "hazard_type": htype,
                "severity": e.severity, "color_band": band,
                "disaster_tag": f"{'CRASH' if is_crash else htype.upper()} · {lbl}",
                "title": f"{e.incident_code} ({e.location_label or htype})",
                "location_label": e.location_label or e.incident_code,
                "exact_location": f"{e.location_label or e.incident_code} · {_fmt_gps(e.lat, e.lng)}",
                "lat": e.lat, "lng": e.lng, "status": e.status,
                "is_simulated": e.is_simulated, "created_at": e.created_at.isoformat(),
            })
        result["layers"]["incidents"] = inc_items
        result["layers"]["crashes"] = [i for i in inc_items if i["hazard_type"] == "road_crash"]

    if wanted & {"black_spots", "crashes"}:
        spots = db.query(RoadBlackSpot).all()
        bs_items = []
        for b in spots:
            if not _in_radius(b.lat, b.lng):
                continue
            band = _color_band(b.risk_level)
            lbl = "CRITICAL" if band == "red" else ("NON-CRITICAL" if band == "orange" else "NORMAL")
            bs_items.append({
                "id": b.id, "hazard_type": "road_crash", "name": b.name, "corridor": b.corridor,
                "exact_location": f"{b.name} ({b.corridor}) · {_fmt_gps(b.lat, b.lng)}",
                "lat": b.lat, "lng": b.lng, "risk_level": b.risk_level, "color_band": band,
                "disaster_tag": f"BODA CORRIDOR · {lbl}",
                "road_status": b.road_status, "hazard_factors": b.hazard_factors, "is_simulated": b.is_simulated,
            })
        result["layers"]["black_spots"] = bs_items
        result["layers"]["crashes"] = result["layers"].get("crashes", []) + bs_items

    if "stations" in wanted:
        stns = db.query(SensorStation).filter(SensorStation.deleted_at.is_(None)).all()
        result["layers"]["stations"] = [
            _latest_station_metrics(db, s) for s in stns if _in_radius(s.lat, s.lng)
        ]

    return result


# ---- Flood Module ----

@floods_router.get("/stations")
def list_flood_stations(db: Session = Depends(get_db)):
    stns = db.query(SensorStation).filter(SensorStation.station_type == "flood", SensorStation.deleted_at.is_(None)).all()
    return [_latest_station_metrics(db, s) for s in stns]


@floods_router.get("/stations/{station_id}/readings")
def flood_station_readings(station_id: str, limit: int = Query(default=48, le=200), db: Session = Depends(get_db)):
    stn = db.query(SensorStation).filter(SensorStation.id == station_id).first()
    if not stn:
        raise HTTPException(status_code=404, detail="Flood station not found.")
    rows = (
        db.query(SensorReading)
        .filter(SensorReading.station_id == station_id)
        .order_by(SensorReading.recorded_at.desc())
        .limit(limit)
        .all()
    )
    return {
        "station": _latest_station_metrics(db, stn),
        "readings": [
            {
                "id": r.id, "metric": r.metric, "value": r.value, "unit": r.unit,
                "quality_flag": r.quality_flag, "is_simulated": r.is_simulated,
                "data_source": r.data_source, "recorded_at": r.recorded_at.isoformat(),
            }
            for r in reversed(rows)
        ],
    }


@floods_router.get("/predictions")
def list_flood_predictions(db: Session = Depends(get_db)):
    preds = (
        db.query(HazardPrediction)
        .filter(HazardPrediction.hazard_type == "flood")
        .order_by(HazardPrediction.predicted_at.desc())
        .limit(15)
        .all()
    )
    return [_serialize_prediction(p) for p in preds]


@floods_router.post("/predict")
def run_flood_prediction(payload: FloodPredictRequest, db: Session = Depends(get_db)):
    stn = db.query(SensorStation).filter(SensorStation.id == payload.station_id).first() if payload.station_id else None
    river_level = payload.river_level_m
    rainfall = payload.rainfall_mm_h
    last_ts = stn.last_reading_at if stn else None

    if stn and river_level is None:
        info = _latest_station_metrics(db, stn)
        rl = info["latest_metrics"].get("river_level")
        rf = info["latest_metrics"].get("rainfall")
        river_level = rl["value"] if rl else None
        if rainfall is None:
            rainfall = rf["value"] if rf else None

    res = flood_forecaster.predict(
        river_level_m=river_level,
        rainfall_mm_h=rainfall,
        soil_moisture_pct=payload.soil_moisture_pct,
        downstream_level_m=payload.downstream_river_level_m,
        thresholds=stn.thresholds if stn else None,
        last_reading_at=last_ts,
        stale_minutes=settings.SENSOR_STALE_MINUTES,
    )
    return {
        "hazard_type": res.hazard_type,
        "risk_level": res.risk_level,
        "color_band": _color_band(res.risk_level) if res.risk_level != "unknown" else "gray",
        "probability": res.probability,
        "confidence_interval": [res.confidence_low, res.confidence_high] if res.confidence_low is not None else None,
        "forecast_horizon_hours": res.forecast_horizon_hours,
        "predicted_peak_value": res.predicted_peak_value,
        "predicted_peak_unit": res.predicted_peak_unit,
        "threshold_crossing_eta_minutes": res.threshold_crossing_eta_minutes,
        "contributing_factors": res.contributing_factors,
        "model_type": res.model_type,
        "model_version": TRAINED_BUNDLE.get("version", "1.2.0-calibrated-3hazard"),
        "data_freshness_status": res.data_freshness_status,
        "conflict_detected": res.conflict_detected,
        "requires_human_verification": res.requires_human_verification,
        "provenance_disclaimer": res.provenance_disclaimer,
        "is_simulated": payload.is_simulated,
    }


@landslides_router.post("/predict")
def run_landslide_prediction(payload: LandslidePredictRequest):
    res = landslide_classifier.predict(
        soil_moisture_pct=payload.soil_moisture_pct,
        ground_tilt_deg=payload.ground_tilt_deg,
        rainfall_mm_h=payload.rainfall_mm_h,
    )
    return {
        "hazard_type": res.hazard_type,
        "risk_level": res.risk_level,
        "color_band": _color_band(res.risk_level) if res.risk_level != "unknown" else "gray",
        "probability": res.probability,
        "confidence_interval": [res.confidence_low, res.confidence_high] if res.confidence_low is not None else None,
        "forecast_horizon_hours": res.forecast_horizon_hours,
        "predicted_peak_value": res.predicted_peak_value,
        "predicted_peak_unit": res.predicted_peak_unit,
        "threshold_crossing_eta_minutes": res.threshold_crossing_eta_minutes,
        "contributing_factors": res.contributing_factors,
        "model_type": res.model_type,
        "model_version": TRAINED_BUNDLE.get("version", "1.2.0-calibrated-3hazard"),
        "data_freshness_status": res.data_freshness_status,
        "requires_human_verification": res.requires_human_verification,
        "provenance_disclaimer": res.provenance_disclaimer,
    }


# ---- Landslide Module ----

@landslides_router.get("/stations")
def list_landslide_stations(db: Session = Depends(get_db)):
    stns = db.query(SensorStation).filter(SensorStation.station_type == "landslide", SensorStation.deleted_at.is_(None)).all()
    out = []
    for s in stns:
        info = _latest_station_metrics(db, s)
        sm = info["latest_metrics"].get("soil_moisture", {}).get("value")
        tilt = info["latest_metrics"].get("ground_tilt", {}).get("value")
        rain = info["latest_metrics"].get("rainfall", {}).get("value")
        eval_res = landslide_classifier.predict(
            soil_moisture_pct=sm, ground_tilt_deg=tilt, rainfall_mm_h=rain,
            thresholds=s.thresholds, last_reading_at=s.last_reading_at,
            stale_minutes=settings.SENSOR_STALE_MINUTES,
        )
        info["risk_assessment"] = {
            "risk_level": eval_res.risk_level,
            "probability": eval_res.probability,
            "confidence_interval": [eval_res.confidence_low, eval_res.confidence_high] if eval_res.confidence_low is not None else None,
            "contributing_factors": eval_res.contributing_factors,
            "model_type": eval_res.model_type,
            "data_freshness_status": eval_res.data_freshness_status,
            "requires_human_verification": eval_res.requires_human_verification,
        }
        out.append(info)
    return out


@landslides_router.get("/stations/{station_id}/readings")
def landslide_station_readings(station_id: str, limit: int = Query(default=48, le=200), db: Session = Depends(get_db)):
    return flood_station_readings(station_id=station_id, limit=limit, db=db)


@landslides_router.get("/predictions")
def list_landslide_predictions(db: Session = Depends(get_db)):
    preds = (
        db.query(HazardPrediction)
        .filter(HazardPrediction.hazard_type == "landslide")
        .order_by(HazardPrediction.predicted_at.desc())
        .limit(15)
        .all()
    )
    return [_serialize_prediction(p) for p in preds]
