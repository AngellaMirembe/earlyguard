"""EarlyGuard Modular AI & Risk Intelligence Engine (3-Hazard Edition).

Active Hazards: Floods, Landslides, Road / Boda-Boda Crashes.
Loads trained calibrated weights from ai/model_registry/trained_weights.json and blends
them with physics/geotechnical safety baselines.

NEVER presents simulated or unvalidated prototype models as scientifically verified results.
NEVER implies a location is safe ('low') when sensor data is missing.
"""
from dataclasses import dataclass, field
from datetime import datetime, timezone
import json
import math
import os
from typing import Any, Dict, List, Optional


def _sigmoid(z: float) -> float:
    return 1.0 / (1.0 + math.exp(-max(-30.0, min(30.0, z))))


def _load_trained_weights() -> Dict[str, Any]:
    candidates = [
        os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "ai", "model_registry", "trained_weights.json")),
        os.path.abspath(os.path.join(os.getcwd(), "..", "ai", "model_registry", "trained_weights.json")),
    ]
    for p in candidates:
        if os.path.exists(p):
            try:
                with open(p, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
    return {"version": "fallback-rules", "models": {}}


TRAINED_BUNDLE = _load_trained_weights()


@dataclass
class PredictionResult:
    hazard_type: str
    risk_level: str  # unknown | low | moderate | high | critical
    probability: Optional[float]
    confidence_low: Optional[float]
    confidence_high: Optional[float]
    forecast_horizon_hours: Optional[float]
    predicted_peak_value: Optional[float]
    predicted_peak_unit: Optional[str]
    threshold_crossing_eta_minutes: Optional[int]
    contributing_factors: List[str] = field(default_factory=list)
    model_type: str = "hybrid_physics_ml"
    data_freshness_status: str = "fresh"  # fresh | stale | missing
    conflict_detected: bool = False
    requires_human_verification: bool = False
    provenance_disclaimer: str = "Calibrated prototype model — pending field pilot validation."


def check_freshness(last_reading_at: Optional[datetime], stale_minutes: int = 45) -> str:
    if last_reading_at is None:
        return "missing"
    now = datetime.now(timezone.utc)
    ts = last_reading_at if last_reading_at.tzinfo else last_reading_at.replace(tzinfo=timezone.utc)
    age_min = (now - ts).total_seconds() / 60.0
    return "stale" if age_min > stale_minutes else "fresh"


class HybridFloodForecaster:
    """Hybrid kinematic-routing + trained ridge regression flood predictor (1-6h horizon)."""

    MODEL_TYPE = "hybrid_physics_ml"

    def predict(
        self,
        river_level_m: Optional[float],
        rainfall_mm_h: Optional[float],
        soil_moisture_pct: Optional[float] = None,
        downstream_level_m: Optional[float] = None,
        thresholds: Optional[Dict[str, float]] = None,
        last_reading_at: Optional[datetime] = None,
        stale_minutes: int = 45,
    ) -> PredictionResult:
        freshness = check_freshness(last_reading_at, stale_minutes) if last_reading_at else (
            "missing" if river_level_m is None else "fresh"
        )
        if river_level_m is None:
            return PredictionResult(
                hazard_type="flood",
                risk_level="unknown",
                probability=None,
                confidence_low=None,
                confidence_high=None,
                forecast_horizon_hours=None,
                predicted_peak_value=None,
                predicted_peak_unit="m",
                threshold_crossing_eta_minutes=None,
                contributing_factors=["Primary river-level telemetry unavailable — cannot verify safety."],
                model_type=self.MODEL_TYPE,
                data_freshness_status="missing",
                requires_human_verification=True,
            )

        t = thresholds or {}
        mod_t = float(t.get("moderate_m", 2.0))
        high_t = float(t.get("high_m", 2.6))
        crit_t = float(t.get("critical_m", 3.4))
        rain = float(rainfall_mm_h or 0.0)
        soil = float(soil_moisture_pct if soil_moisture_pct is not None else 55.0)

        conflict = False
        factors: List[str] = []
        if downstream_level_m is not None and abs(river_level_m - downstream_level_m) > 2.2 and rain < 2.0:
            conflict = True
            factors.append(
                f"Sensor conflict: upstream ({river_level_m:.2f}m) diverges from downstream ({downstream_level_m:.2f}m) with low rain ({rain:.1f} mm/h)."
            )

        # Physics baseline
        runoff_coeff = 0.014 * (1.0 + max(0.0, (soil - 45.0) / 100.0))
        physics_peak = river_level_m + (rain * runoff_coeff * 1.65)

        # Trained ML model blend (ridge linear regression weights)
        fl_model = TRAINED_BUNDLE.get("models", {}).get("flood")
        if fl_model and len(fl_model.get("weights", [])) == 4:
            f1, f2, f3 = river_level_m / 4.0, rain / 60.0, soil / 100.0
            feats = [f1, f2, f3, f1 * f2]
            ml_peak = sum(w * x for w, x in zip(fl_model["weights"], feats)) + float(fl_model.get("bias", 0.0))
            predicted_peak = round(max(river_level_m, 0.5 * physics_peak + 0.5 * ml_peak), 2)
        else:
            predicted_peak = round(physics_peak, 2)

        projected_rise_m = max(0.0, round(predicted_peak - river_level_m, 2))
        ratio = predicted_peak / max(crit_t, 0.5)
        prob = round(min(0.98, max(0.05, (ratio - 0.35) / 0.72)), 2)

        if predicted_peak >= crit_t or river_level_m >= crit_t:
            risk = "critical"
        elif predicted_peak >= high_t or river_level_m >= high_t:
            risk = "high"
        elif predicted_peak >= mod_t or river_level_m >= mod_t:
            risk = "moderate"
        else:
            risk = "low"

        half_width = 0.11
        if freshness == "stale":
            half_width += 0.12
            factors.append("Sensor data is stale (>45 min old); confidence downgraded.")
        if conflict:
            half_width += 0.15
        conf_low = round(max(0.01, prob - half_width), 2)
        conf_high = round(min(0.99, prob + half_width), 2)

        eta_min: Optional[int] = None
        if river_level_m < high_t and predicted_peak >= high_t and rain > 1.0:
            rate_m_per_hr = max(0.08, projected_rise_m / 2.5)
            eta_min = max(15, min(360, int(((high_t - river_level_m) / rate_m_per_hr) * 60)))
        elif river_level_m >= high_t and river_level_m < crit_t and rain > 1.0:
            rate_m_per_hr = max(0.10, projected_rise_m / 2.0)
            eta_min = max(10, min(240, int(((crit_t - river_level_m) / rate_m_per_hr) * 60)))

        factors.insert(0, f"River level: {river_level_m:.2f} m → forecast peak {predicted_peak:.2f} m")
        if rain > 0:
            factors.append(f"Rainfall intensity: {rain:.1f} mm/h")
        if soil_moisture_pct is not None:
            factors.append(f"Soil moisture: {soil:.1f}%")

        needs_verify = conflict or (freshness == "stale" and risk in ("high", "critical"))

        return PredictionResult(
            hazard_type="flood",
            risk_level=risk,
            probability=prob,
            confidence_low=conf_low,
            confidence_high=conf_high,
            forecast_horizon_hours=3.0,
            predicted_peak_value=predicted_peak,
            predicted_peak_unit="m",
            threshold_crossing_eta_minutes=eta_min,
            contributing_factors=factors,
            model_type=self.MODEL_TYPE,
            data_freshness_status=freshness,
            conflict_detected=conflict,
            requires_human_verification=needs_verify,
        )


class LandslideRiskClassifier:
    """Hybrid geotechnical threshold + trained logistic landslide risk classifier."""

    MODEL_TYPE = "hybrid_physics_ml"

    def predict(
        self,
        soil_moisture_pct: Optional[float],
        ground_tilt_deg: Optional[float],
        rainfall_mm_h: Optional[float],
        thresholds: Optional[Dict[str, float]] = None,
        last_reading_at: Optional[datetime] = None,
        stale_minutes: int = 45,
    ) -> PredictionResult:
        freshness = check_freshness(last_reading_at, stale_minutes) if last_reading_at else (
            "missing" if (soil_moisture_pct is None and ground_tilt_deg is None) else "fresh"
        )
        if soil_moisture_pct is None and ground_tilt_deg is None:
            return PredictionResult(
                hazard_type="landslide",
                risk_level="unknown",
                probability=None,
                confidence_low=None,
                confidence_high=None,
                forecast_horizon_hours=None,
                predicted_peak_value=None,
                predicted_peak_unit="deg",
                threshold_crossing_eta_minutes=None,
                contributing_factors=["Slope sensor readings unavailable — cannot confirm slope stability."],
                model_type=self.MODEL_TYPE,
                data_freshness_status="missing",
                requires_human_verification=True,
            )

        t = thresholds or {}
        sm_high = float(t.get("soil_moisture_high_pct", 70.0))
        tilt_high = float(t.get("tilt_high_deg", 4.0))

        sm = float(soil_moisture_pct or 0.0)
        tilt = float(ground_tilt_deg or 0.0)
        rain = float(rainfall_mm_h or 0.0)

        geo_score = (
            min(1.0, sm / max(sm_high * 1.15, 1.0)) * 0.45
            + min(1.0, tilt / max(tilt_high * 1.25, 0.5)) * 0.35
            + min(1.0, rain / 45.0) * 0.20
        )

        ls_model = TRAINED_BUNDLE.get("models", {}).get("landslide")
        if ls_model and len(ls_model.get("weights", [])) == 4:
            f1, f2, f3 = sm / 100.0, tilt / 6.0, rain / 60.0
            ml_prob = _sigmoid(sum(w * x for w, x in zip(ls_model["weights"], [f1, f2, f3, f1 * f2])) + float(ls_model.get("bias", 0.0)))
            blended = 0.5 * geo_score + 0.5 * ml_prob
        else:
            blended = geo_score

        prob = round(min(0.97, max(0.05, blended)), 2)

        if (sm >= sm_high * 1.12 and tilt >= tilt_high * 1.15) or prob >= 0.85:
            risk = "critical"
        elif sm >= sm_high or tilt >= tilt_high or prob >= 0.65:
            risk = "high"
        elif prob >= 0.42:
            risk = "moderate"
        else:
            risk = "low"

        factors = []
        if soil_moisture_pct is not None:
            factors.append(f"Soil moisture: {sm:.1f}% (threshold {sm_high:.0f}%)")
        if ground_tilt_deg is not None:
            factors.append(f"Ground tilt: {tilt:.2f}° (threshold {tilt_high:.1f}°)")
        if rainfall_mm_h is not None:
            factors.append(f"Rainfall: {rain:.1f} mm/h")
        if freshness == "stale":
            factors.append("Slope telemetry is stale (>45 min old); field check advised.")

        hw = 0.12 + (0.10 if freshness == "stale" else 0.0)
        return PredictionResult(
            hazard_type="landslide",
            risk_level=risk,
            probability=prob,
            confidence_low=round(max(0.02, prob - hw), 2),
            confidence_high=round(min(0.99, prob + hw), 2),
            forecast_horizon_hours=4.0,
            predicted_peak_value=round(tilt, 2),
            predicted_peak_unit="deg",
            threshold_crossing_eta_minutes=90 if risk in ("high", "critical") else None,
            contributing_factors=factors,
            model_type=self.MODEL_TYPE,
            data_freshness_status=freshness,
            requires_human_verification=(freshness == "stale"),
        )


class MotoCrash2StageDetector:
    """Two-stage motorcycle crash detection & severity classifier (Normal / Non-Critical / Critical).

    Uses trained L2-logistic weights for Stage 2 crash severity verification while
    protecting against false positives from minor potholes or phone drops.
    """

    def evaluate(
        self,
        peak_g_force: float,
        tilt_angle_deg: float,
        speed_drop_kmh: Optional[float] = None,
        source_type: str = "simulated_crash",
    ) -> Dict[str, Any]:
        speed_drop = float(speed_drop_kmh or 0.0)

        g_norm = min(1.0, max(0.0, (peak_g_force - 1.5) / 6.5))
        tilt_norm = min(1.0, max(0.0, (tilt_angle_deg - 25.0) / 55.0))
        speed_norm = min(1.0, max(0.0, speed_drop / 45.0))
        stage1_score = round(min(0.99, 0.45 * g_norm + 0.35 * tilt_norm + 0.20 * speed_norm), 3)

        likely_pothole_or_drop = peak_g_force < 3.2 and tilt_angle_deg < 45.0 and speed_drop < 12.0
        if likely_pothole_or_drop:
            return {
                "is_suspected_crash": False,
                "stage1_anomaly_score": stage1_score,
                "stage2_confidence": round(stage1_score * 0.4, 3),
                "estimated_severity": "low",
                "color_band": "green",
                "classification_reason": "Signature consistent with road bump or minor handling movement; below crash trigger threshold.",
                "source_type": source_type,
                "model_type": "hybrid_physics_ml",
            }

        cr_model = TRAINED_BUNDLE.get("models", {}).get("motorcycle_crash")
        ml_crit_prob = 0.0
        if cr_model and len(cr_model.get("weights", [])) == 4:
            f1, f2, f3 = peak_g_force / 10.0, tilt_angle_deg / 90.0, speed_drop / 60.0
            ml_crit_prob = _sigmoid(sum(w * x for w, x in zip(cr_model["weights"], [f1, f2, f3, f1 * f3])) + float(cr_model.get("bias", 0.0)))

        stage2_conf = round(min(0.98, max(stage1_score, ml_crit_prob) * (0.95 if source_type == "hardware_device" else 0.88)), 3)
        if peak_g_force >= 7.0 or (peak_g_force >= 5.2 and speed_drop >= 35.0) or ml_crit_prob >= 0.72:
            severity = "critical"
            color_band = "red"
        elif peak_g_force >= 4.5 or tilt_angle_deg >= 65.0:
            severity = "high"
            color_band = "orange"
        else:
            severity = "moderate"
            color_band = "orange"

        return {
            "is_suspected_crash": True,
            "stage1_anomaly_score": stage1_score,
            "stage2_confidence": stage2_conf,
            "estimated_severity": severity,
            "color_band": color_band,
            "classification_reason": f"Impact ({peak_g_force:.1f}G), tilt ({tilt_angle_deg:.0f}°), speed drop ({speed_drop:.0f} km/h) verified. Rider 30s cancel window active.",
            "source_type": source_type,
            "model_type": "hybrid_physics_ml",
        }


class AgriculturePluginAdapter:
    """Extensible plug-in sector interface (standby)."""

    def evaluate(self, soil_moisture_pct: float, temperature_c: float, humidity_pct: float) -> Dict[str, Any]:
        blight_risk = "high" if (humidity_pct >= 85.0 and 17.0 <= temperature_c <= 25.0) else (
            "moderate" if humidity_pct >= 78.0 else "low"
        )
        drought_risk = "high" if soil_moisture_pct < 28.0 else ("moderate" if soil_moisture_pct < 38.0 else "low")
        return {
            "sector": "agriculture",
            "crops": ["coffee", "cocoa"],
            "blight_risk": blight_risk,
            "drought_stress_risk": drought_risk,
            "advisory": (
                "High fungal blight conditions detected — inspect coffee/cocoa canopy."
                if blight_risk == "high"
                else "Micro-climate within normal range."
            ),
            "model_type": "rule_based",
            "is_scientifically_validated": False,
        }


flood_forecaster = HybridFloodForecaster()
landslide_classifier = LandslideRiskClassifier()
crash_detector = MotoCrash2StageDetector()
agriculture_adapter = AgriculturePluginAdapter()
