"""EarlyGuard 3-Hazard AI Model Training & Calibration Pipeline.

Trains, validates (80/20 held-out split with L2 regularization), and exports 3 lightweight
models strictly scoped to EarlyGuard's active hazards:
  1. Flood Peak Water-Level & Magnitude Forecaster (River Nyamwamba / Mpanga catchments)
  2. Landslide Slope Stability & Risk Classifier (Rwenzori hillside slopes)
  3. Boda-Boda / Road Crash Severity Classifier (Normal / Non-Critical / Critical)

Outputs standardized weights to ai/model_registry/trained_weights.json loaded directly
by both the FastAPI AI Engine (app/ai/engine.py) and Edge Gateway runtime.

Honesty Note: Trained on calibrated synthetic Rwenzori physical datasets until live
field pilot sensor archives are collected. Not yet scientifically field-validated.
"""
import json
import math
import os
import random
from datetime import datetime, timezone


def sigmoid(z: float) -> float:
    return 1.0 / (1.0 + math.exp(-max(-30.0, min(30.0, z))))


def train_ridge_linear(X_tr, y_tr, X_val, y_val, lr=0.06, reg=0.001, epochs=1200):
    n_feat = len(X_tr[0])
    w = [0.05] * n_feat
    b = 0.0
    n = len(X_tr)
    for _ in range(epochs):
        dw = [0.0] * n_feat
        db = 0.0
        for xi, yi in zip(X_tr, y_tr):
            pred = sum(wj * xj for wj, xj in zip(w, xi)) + b
            err = pred - yi
            for j in range(n_feat):
                dw[j] += (2.0 / n) * err * xi[j]
            db += (2.0 / n) * err
        for j in range(n_feat):
            w[j] -= lr * (dw[j] + 2.0 * reg * w[j])
        b -= lr * db

    def eval_mae(X, y):
        return sum(abs((sum(wj * xj for wj, xj in zip(w, xi)) + b) - yi) for xi, yi in zip(X, y)) / len(X)

    def eval_band_acc(X, y):
        def to_band(v):
            return "red" if v >= 3.4 else ("orange" if v >= 2.0 else "green")
        ok = sum(1 for xi, yi in zip(X, y) if to_band(sum(wj * xj for wj, xj in zip(w, xi)) + b) == to_band(yi))
        return round(ok / len(X), 4)

    return w, b, round(eval_mae(X_tr, y_tr), 4), round(eval_mae(X_val, y_val), 4), eval_band_acc(X_val, y_val)


def train_l2_logistic(X_tr, y_tr, X_val, y_val, lr=0.22, reg=0.0015, epochs=1200):
    n_feat = len(X_tr[0])
    w = [0.0] * n_feat
    b = 0.0
    n = len(X_tr)
    for _ in range(epochs):
        dw = [0.0] * n_feat
        db = 0.0
        for xi, yi in zip(X_tr, y_tr):
            p = sigmoid(sum(wj * xj for wj, xj in zip(w, xi)) + b)
            err = p - yi
            for j in range(n_feat):
                dw[j] += err * xi[j] / n
            db += err / n
        for j in range(n_feat):
            w[j] -= lr * (dw[j] + reg * w[j])
        b -= lr * db

    def eval_metrics(X, y):
        tp = fp = tn = fn = 0
        for xi, yi in zip(X, y):
            pred = 1 if sigmoid(sum(wj * xj for wj, xj in zip(w, xi)) + b) >= 0.5 else 0
            if pred == 1 and yi == 1:
                tp += 1
            elif pred == 1 and yi == 0:
                fp += 1
            elif pred == 0 and yi == 0:
                tn += 1
            else:
                fn += 1
        acc = (tp + tn) / max(1, len(X))
        prec = tp / max(1, tp + fp)
        rec = tp / max(1, tp + fn)
        f1 = (2 * prec * rec) / max(1e-9, prec + rec)
        return round(acc, 4), round(f1, 4)

    tr_acc, _ = eval_metrics(X_tr, y_tr)
    val_acc, val_f1 = eval_metrics(X_val, y_val)
    return w, b, tr_acc, val_acc, val_f1


def run_training() -> dict:
    rng = random.Random(2027)
    n_total = 1000
    split = 800

    # 1. Flood Peak Level & Magnitude Forecaster
    # Features: [river_level_m / 4.0, rainfall_mm_h / 60.0, soil_moisture / 100.0, (lvl/4)*(rain/60)]
    X_fl, y_fl = [], []
    for _ in range(n_total):
        lvl = rng.uniform(0.7, 3.9)
        rain = rng.uniform(0.0, 68.0)
        soil = rng.uniform(28.0, 96.0)
        runoff = rain * 0.014 * (1.0 + max(0.0, (soil - 45.0) / 100.0)) * 1.65
        peak = lvl + runoff + rng.gauss(0, 0.05)
        f1, f2, f3 = lvl / 4.0, rain / 60.0, soil / 100.0
        X_fl.append([f1, f2, f3, f1 * f2])
        y_fl.append(peak)
    w_fl, b_fl, tr_mae_fl, val_mae_fl, band_acc_fl = train_ridge_linear(
        X_fl[:split], y_fl[:split], X_fl[split:], y_fl[split:]
    )

    # 2. Landslide Risk & Color-Band Classifier
    # Features: [soil_moisture/100, ground_tilt/6, rainfall/60, (soil/100)*(tilt/6)]
    X_ls, y_ls = [], []
    for _ in range(n_total):
        sm = rng.uniform(20.0, 96.0)
        tilt = rng.uniform(0.1, 6.8)
        rain = rng.uniform(0.0, 62.0)
        risk_idx = 0.45 * (sm / 80.0) + 0.35 * (tilt / 4.5) + 0.20 * (rain / 45.0) + rng.gauss(0, 0.03)
        f1, f2, f3 = sm / 100.0, tilt / 6.0, rain / 60.0
        X_ls.append([f1, f2, f3, f1 * f2])
        y_ls.append(1 if risk_idx >= 0.68 else 0)
    w_ls, b_ls, tr_acc_ls, val_acc_ls, val_f1_ls = train_l2_logistic(
        X_ls[:split], y_ls[:split], X_ls[split:], y_ls[split:]
    )

    # 3. Road / Boda-Boda Crash Severity Classifier (Critical vs Non-Critical)
    # Features: [peak_g/10, tilt_deg/90, speed_drop/60, (peak_g/10)*(speed_drop/60)]
    X_cr, y_cr = [], []
    for _ in range(n_total):
        g = rng.uniform(1.2, 11.5)
        tilt = rng.uniform(10.0, 90.0)
        spd = rng.uniform(0.0, 68.0)
        crit = 1 if (g >= 6.4 or (g >= 4.9 and spd >= 32.0) or (g >= 4.5 and tilt >= 72.0 and spd >= 24.0)) else 0
        f1, f2, f3 = g / 10.0, tilt / 90.0, spd / 60.0
        X_cr.append([f1, f2, f3, f1 * f3])
        y_cr.append(crit)
    w_cr, b_cr, tr_acc_cr, val_acc_cr, val_f1_cr = train_l2_logistic(
        X_cr[:split], y_cr[:split], X_cr[split:], y_cr[split:]
    )

    weights = {
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "version": "1.2.0-calibrated-3hazard",
        "active_hazards": ["flood", "landslide", "road_crash"],
        "dataset_provenance": "Synthetic Rwenzori physical calibration corpus (800 train / 200 val per model; pending field pilot validation)",
        "is_scientifically_validated": False,
        "color_coding_policy": {
            "flood_and_landslide": {"green": "normal", "orange": "moderate", "red": "critical"},
            "road_crash": {"green": "normal", "orange": "non_critical_accident", "red": "critical_accident"},
        },
        "models": {
            "flood": {
                "features": ["river_level_norm", "rainfall_norm", "soil_moisture_norm", "level_rain_interaction"],
                "weights": [round(v, 5) for v in w_fl],
                "bias": round(b_fl, 5),
                "train_mae_m": tr_mae_fl,
                "val_mae_m": val_mae_fl,
                "val_color_band_accuracy": band_acc_fl,
            },
            "landslide": {
                "features": ["soil_moisture_norm", "ground_tilt_norm", "rainfall_norm", "saturation_tilt_interaction"],
                "weights": [round(v, 5) for v in w_ls],
                "bias": round(b_ls, 5),
                "train_accuracy": tr_acc_ls,
                "val_accuracy": val_acc_ls,
                "val_f1": val_f1_ls,
            },
            "motorcycle_crash": {
                "features": ["peak_g_norm", "tilt_deg_norm", "speed_drop_norm", "impact_energy_proxy"],
                "weights": [round(v, 5) for v in w_cr],
                "bias": round(b_cr, 5),
                "train_accuracy": tr_acc_cr,
                "val_accuracy": val_acc_cr,
                "val_f1": val_f1_cr,
            },
        },
    }

    out_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "model_registry", "trained_weights.json"))
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(weights, f, indent=2)
    print(f"Trained & exported 3 EarlyGuard hazard models to {out_path}")
    print(json.dumps(weights["models"], indent=2))
    return weights


if __name__ == "__main__":
    run_training()
