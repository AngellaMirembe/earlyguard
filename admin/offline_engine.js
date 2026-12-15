/**
 * EarlyGuard Offline-First Standalone Engine (for Android APK & Offline Resilience).
 * Activates automatically when running from bundled APK assets (file://) or when
 * the remote server is temporarily unreachable. Persists state in localStorage.
 */
(function () {
  const STORE_KEY = "eg_standalone_db_v4";
  const isFileProtocol = location.protocol === "file:";
  if (isFileProtocol) {
    window.EARLYGUARD_USE_LOCAL = true;
  }

  const ROLE_DISPLAY = {
    community_member: "Community Member",
    boda_rider: "Boda-Boda Rider",
    emergency_responder: "Emergency Responder",
    healthcare_facility: "Healthcare Facility",
    police_officer: "Police / Disaster Officer",
    district_admin: "District Administrator",
    system_admin: "System Administrator",
  };

  function uid(prefix = "id") {
    return `${prefix}-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 7)}`;
  }

  function defaultState() {
    const now = new Date().toISOString();
    const mkUser = (id, username, email, phone, password, role, fullName, lang, comm, moto = null) => ({
      id, username, email, phone_number: phone, password, role,
      role_display: ROLE_DISPLAY[role],
      is_active: true, is_phone_verified: true,
      profile: { full_name: fullName, preferred_language: lang, community_name: comm, country_code: "UG" },
      motorcycle: moto,
    });
    const users = [
      mkUser("u-comm", "community@earlyguard", "community@earlyguard.org", "+256700100001", "community123", "community_member", "Kato Grace", "lhx", "Kilembe Valley"),
      mkUser("u-rider", "rider@earlyguard", "rider@earlyguard.org", "+256700100002", "rider123", "boda_rider", "Businge Robert", "ttj", "Fort Portal Main Stage", {
        plate_number: "UFD 418K", make_model: "Bajaj Boxer BM150", sacco_stage: "Fort Portal – Kasese Stage",
        crash_device_id: "EG-IMU-01", crash_device_status: "simulated", crash_detection_enabled: true, cancel_window_seconds: 30,
      }),
      mkUser("u-resp", "responder@earlyguard", "responder@earlyguard.org", "+256700100003", "responder123", "emergency_responder", "Ahebwa Samuel", "en", "Kasese Response Base"),
      mkUser("u-hosp", "hospital@earlyguard", "hospital@earlyguard.org", "+256700100004", "hospital123", "healthcare_facility", "Dr. Biira Joan", "en", "Kasese Emergency Unit"),
      mkUser("u-pol", "police@earlyguard", "police@earlyguard.org", "+256700100005", "police123", "police_officer", "Insp. Mugisa Patrick", "en", "Fort Portal Traffic HQ"),
      mkUser("u-dist", "district@earlyguard", "district@earlyguard.org", "+256700100006", "district123", "district_admin", "Nyakato Sarah", "ttj", "Kasese District HQ"),
      mkUser("u-adm", "admin@earlyguard", "admin@earlyguard.org", "+256700100007", "admin123", "system_admin", "Tumwine Nathan", "en", "Rwenzori Operations Centre"),
    ];

    const alerts = [
      {
        id: "al-1", category: "flood", risk_level: "moderate", status: "active", is_simulated: true,
        issuing_authority: "EarlyGuard Automated Early-Warning Engine",
        title: "River Nyamwamba Water Level Watch",
        message: "Upstream river station reports rising water levels (2.18 m) with sustained rainfall. Residents near riverbanks should stay alert.",
        instructions: "Keep emergency kit ready, monitor updates, and review your route to Kasese Higher-Ground Shelter.",
        translations: {
          en: { title: "River Nyamwamba Water Level Watch", message: "Upstream river station reports rising water levels (2.18 m). Stay alert.", instructions: "Keep emergency kit ready and know your evacuation route." },
          ttj: { title: "Okwetegereza Omugera Nyamwamba", message: "Ekyoma nikyooleka amaazi gukweyongera (2.18 m). Mube begendereza.", instructions: "Mutekanize ebintu by'okwehungiraho." },
          lhx: { title: "Erilhangira Olhusi Nyamwamba", message: "Ekyuma kikakanganaya amaghetsi akayongera (2.18 m). Mubye imunalhangire.", instructions: "Mutegekanaye ebindu by'eribisama." },
        },
        affected_locations: ["Kilembe Valley Trading Centre", "Nyamwamba Bridge Crossing"],
        channels: ["push", "in_app"], issued_at: now, expires_at: now, acked_by: [],
      },
      {
        id: "al-2", category: "landslide", risk_level: "high", status: "active", is_simulated: true,
        issuing_authority: "EarlyGuard Automated Early-Warning Engine",
        title: "High Landslide Risk — Bubukwanga Hillside",
        message: "Slope sensors detect 73.4% soil moisture saturation and 3.9° ground tilt. Prepare to evacuate steep slopes.",
        instructions: "Move away from steep escarpment slopes toward Bundibugyo Safe Assembly Ground.",
        translations: {
          en: { title: "High Landslide Risk — Bubukwanga Hillside", message: "Slope sensors detect 73.4% soil moisture and 3.9 deg ground tilt.", instructions: "Move toward Bundibugyo Safe Assembly Ground." },
          ttj: { title: "Akabi K'okugwa Kw'ensozi — Bubukwanga", message: "Itaka rinywire amaazi maingi (73.4%).", instructions: "Muruge haihi n'ensozi ezicwamire." },
          lhx: { title: "Obubi Bw'eritwika Ly'ekitwa — Bubukwanga", message: "Ekitaka kyabiri tsama kutsibu (73.4%).", instructions: "Mulhwe hakuhi n'ebitwa binene." },
        },
        affected_locations: ["Bubukwanga Hillside", "Nyahuka Access Road"],
        channels: ["push", "in_app", "siren"], issued_at: now, expires_at: now, acked_by: [],
      },
    ];

    const notifications = [];
    users.forEach(u => {
      alerts.forEach(a => {
        const tr = a.translations[u.profile.preferred_language] || a.translations.en;
        notifications.push({
          id: uid("ntf"), user_id: u.id, title: tr.title,
          body: `${tr.message}\nAction: ${tr.instructions}`,
          notification_type: `alert_${a.category}`, channel: "push", is_read: false,
          payload: { alert_id: a.id, risk_level: a.risk_level, issuing_authority: a.issuing_authority },
          created_at: now,
        });
      });
    });

    return {
      users,
      alerts,
      notifications,
      contacts: [
        { id: "ec-1", user_id: "u-rider", name: "Businge Mary", relationship_label: "Spouse", phone_number: "+256700199001" },
        { id: "ec-2", user_id: "u-comm", name: "Kato Joseph", relationship_label: "Brother", phone_number: "+256700199003" },
      ],
      reports: [
        { id: "rep-1", category: "flooding", severity: "high", title: "River Nyamwamba approaching riverbank near Kilembe Bridge", description: "Water level rose close to bridge decking after upstream mountain rain.", lat: 0.2055, lng: 30.0135, location_label: "Kilembe Bridge, Kasese", moderation_status: "verified", is_simulated: true, created_at: now },
        { id: "rep-2", category: "road_accident", severity: "high", title: "Motorcycle skid & collision risk at Rwimi bend", description: "Two boda-bodas skidded on the wet highway curve; riders advised to slow down.", lat: 0.3918, lng: 30.2045, location_label: "Rwimi Curve, Fort Portal–Kasese Road", moderation_status: "pending", is_simulated: true, created_at: now },
      ],
      messages: [],
      sos: [],
      crashes: [],
      assignments: [],
      facilities: [
        { id: "fac-1", name: "Kasese Referral Emergency Unit", facility_type: "hospital", lat: 0.1838, lng: 30.0885, availability_status: "operational", emergency_beds_available: 14, ambulance_available: true, distance_km: 0.6, is_simulated: true },
        { id: "fac-2", name: "Fort Portal Regional Referral Hospital", facility_type: "hospital", lat: 0.6635, lng: 30.2775, availability_status: "operational", emergency_beds_available: 22, ambulance_available: true, distance_km: 57.4, is_simulated: true },
        { id: "fac-3", name: "Kasese Red Cross Rapid Response Post", facility_type: "red_cross", lat: 0.1865, lng: 30.0812, availability_status: "operational", ambulance_available: true, distance_km: 0.4, is_simulated: true },
        { id: "fac-4", name: "Fort Portal Central Traffic & Rescue Desk", facility_type: "police", lat: 0.6722, lng: 30.2740, availability_status: "operational", distance_km: 58.1, is_simulated: true },
        { id: "ev-1", name: "Kasese Primary Higher-Ground Shelter", facility_type: "evacuation_centre", lat: 0.1912, lng: 30.0940, availability_status: "open", capacity: 450, current_occupancy: 0, distance_km: 1.5, is_simulated: true },
        { id: "ev-2", name: "Bundibugyo Town Safe Assembly Ground", facility_type: "evacuation_centre", lat: 0.7140, lng: 30.0690, availability_status: "open", capacity: 320, current_occupancy: 18, distance_km: 59.0, is_simulated: true },
      ],
      blackSpots: [
        { id: "bs-1", name: "Rwimi Steep Curve & Bridge Approach", corridor: "Fort Portal – Kasese Highway", lat: 0.3910, lng: 30.2050, risk_level: "high", hazard_factors: ["Sharp bend", "Wet tarmac", "Low night visibility"] },
        { id: "bs-2", name: "Hima Cement Junction", corridor: "Fort Portal – Kasese Highway", lat: 0.2895, lng: 30.1790, risk_level: "high", hazard_factors: ["Heavy truck merging", "Pedestrian crossing"] },
        { id: "bs-3", name: "Semuliki Escarpment Hairpins", corridor: "Fort Portal – Bundibugyo Road", lat: 0.7280, lng: 30.1410, risk_level: "critical", hazard_factors: ["Rockfall risk", "Steep drop", "Fog"] },
      ],
      floodReadings: [1.55, 1.62, 1.71, 1.85, 1.98, 2.18],
      models: [
        { id: "m-1", name: "EarlyGuard FloodForecaster-Hybrid", version: "0.9.0", engine_type: "hybrid_physics_ml", deployment_status: "active", is_scientifically_validated: false, provenance_notes: "Hybrid kinematic routing + residual adapter calibrated on Nyamwamba hydrographs." },
        { id: "m-2", name: "EarlyGuard SlopeRisk-Classifier", version: "0.9.0", engine_type: "rule_based", deployment_status: "active", is_scientifically_validated: false, provenance_notes: "Geotechnical soil-moisture & ground-tilt threshold classifier." },
        { id: "m-3", name: "EarlyGuard MotoCrash-2Stage", version: "0.9.0", engine_type: "hybrid_physics_ml", deployment_status: "active", is_scientifically_validated: false, provenance_notes: "Two-stage IMU impact verification with 30s rider cancel window." },
      ],
      audits: [
        { id: "au-1", actor_role: "earlyguard_system", action: "system.initialized", entity_type: "engine", created_at: now },
      ],
      automation: { enabled: true, interval_seconds: 45, cycles_completed: 1, auto_warnings_issued: 2, notifications_sent: notifications.length, auto_dispatches_completed: 0, last_run_at: now },
    };
  }

  function loadDB() {
    try {
      const raw = localStorage.getItem(STORE_KEY);
      if (raw) return JSON.parse(raw);
    } catch {}
    const d = defaultState();
    saveDB(d);
    return d;
  }

  function saveDB(db) {
    try { localStorage.setItem(STORE_KEY, JSON.stringify(db)); } catch {}
  }

  function getAuthUser(db, token) {
    if (!token || !token.startsWith("local:")) return null;
    const id = token.slice(6);
    return db.users.find(u => u.id === id) || null;
  }

  function fanOut(db, alert) {
    let count = 0;
    const now = new Date().toISOString();
    db.users.filter(u => u.is_active).forEach(u => {
      const lang = u.profile?.preferred_language || "en";
      const tr = alert.translations?.[lang] || { title: alert.title, message: alert.message, instructions: alert.instructions };
      db.notifications.unshift({
        id: uid("ntf"), user_id: u.id, title: tr.title,
        body: `${tr.message}\nAction: ${tr.instructions}`,
        notification_type: `alert_${alert.category}`, channel: "push", is_read: false,
        payload: { alert_id: alert.id, risk_level: alert.risk_level, issuing_authority: alert.issuing_authority },
        created_at: now,
      });
      count++;
    });
    if (window.EarlyGuardAndroid && typeof window.EarlyGuardAndroid.showNotification === "function") {
      try { window.EarlyGuardAndroid.showNotification(alert.title, alert.message, alert.risk_level); } catch {}
    }
    return count;
  }

  async function handle(rawPath, opts = {}, token = "") {
    const db = loadDB();
    const method = (opts.method || "GET").toUpperCase();
    const [path, qs] = rawPath.split("?");
    const params = new URLSearchParams(qs || "");
    const body = opts.body ? JSON.parse(opts.body) : {};
    const me = getAuthUser(db, token);
    const now = new Date().toISOString();

    // ---- AUTH ----
    if (path === "/auth/login" && method === "POST") {
      const ident = (body.identifier || "").trim().toLowerCase();
      const alt = ident.endsWith("@earlyguar") ? ident + "d" : (!ident.includes("@") && !ident.startsWith("+") ? ident + "@earlyguard" : ident);
      const u = db.users.find(x =>
        (x.username.toLowerCase() === ident || x.username.toLowerCase() === alt || x.email.toLowerCase() === ident || x.phone_number === (body.identifier || "").trim()) &&
        x.password === body.password
      );
      if (!u) throw new Error("Invalid username/email or password.");
      if (!u.is_active) throw new Error("Account is suspended.");
      db.audits.unshift({ id: uid("au"), actor_role: u.role, action: "auth.login", entity_type: "user", created_at: now });
      saveDB(db);
      return { access_token: `local:${u.id}`, refresh_token: `local-rt:${u.id}`, user: u };
    }

    if (path === "/auth/register" && method === "POST") {
      if (["system_admin", "district_admin", "police_officer"].includes(body.role)) {
        throw new Error("Public registration only allows community_member or boda_rider.");
      }
      const uname = (body.username || body.email.split("@")[0] + "@earlyguard").toLowerCase();
      if (db.users.some(x => x.username === uname || x.email === body.email.toLowerCase())) {
        throw new Error("Account with that username or email already exists.");
      }
      const newU = {
        id: uid("u"), username: uname, email: body.email.toLowerCase(), phone_number: body.phone_number,
        password: body.password, role: body.role || "community_member",
        role_display: ROLE_DISPLAY[body.role || "community_member"],
        is_active: true, is_phone_verified: false,
        profile: { full_name: body.full_name, preferred_language: body.preferred_language || "en", community_name: "Rwenzori", country_code: "UG" },
        motorcycle: null,
      };
      db.users.push(newU);
      // Deliver current active alerts to the newly registered user immediately
      db.alerts.filter(a => a.status === "active").forEach(a => {
        db.notifications.unshift({
          id: uid("ntf"), user_id: newU.id, title: a.title, body: a.message,
          notification_type: `alert_${a.category}`, channel: "push", is_read: false,
          payload: { alert_id: a.id, risk_level: a.risk_level, issuing_authority: a.issuing_authority }, created_at: now,
        });
      });
      saveDB(db);
      return { access_token: `local:${newU.id}`, refresh_token: `local-rt:${newU.id}`, user: newU };
    }

    if (path === "/auth/me") {
      if (!me) throw new Error("Not authenticated.");
      return me;
    }

    if (path === "/auth/password/forgot" && method === "POST") {
      return { status: "if_account_exists_otp_sent", dev_reset_code: "482910", phone_number: "+256700100001" };
    }
    if (path === "/auth/password/reset" && method === "POST") {
      return { status: "password_reset_complete" };
    }

    // ---- DASHBOARD, MAP, FLOODS, LANDSLIDES ----
    const latestLevel = db.floodReadings[db.floodReadings.length - 1] || 2.18;
    const floodRisk = latestLevel >= 3.4 ? "critical" : (latestLevel >= 2.6 ? "high" : (latestLevel >= 2.0 ? "moderate" : "low"));
    const lang = params.get("lang") || me?.profile?.preferred_language || "en";

    const fmtGps = (lat, lng) => `${Math.abs(lat).toFixed(4)}°${lat >= 0 ? "N" : "S"}, ${Math.abs(lng).toFixed(4)}°${lng >= 0 ? "E" : "W"}`;
    const sigmoid = (z) => 1 / (1 + Math.exp(-Math.max(-30, Math.min(30, z))));

    if (path === "/hazards/ai-status") {
      return {
        version: "1.2.0-calibrated-3hazard",
        active_hazards: ["flood", "landslide", "road_crash"],
        is_scientifically_validated: false,
        models: {
          flood: { val_mae_m: 0.1138, val_color_band_accuracy: 0.955, features: ["river_level_norm", "rainfall_norm", "soil_moisture_norm", "level_rain_interaction"] },
          landslide: { val_accuracy: 0.955, val_f1: 0.9596, features: ["soil_moisture_norm", "ground_tilt_norm", "rainfall_norm", "saturation_tilt_interaction"] },
          motorcycle_crash: { val_accuracy: 0.955, val_f1: 0.9627, features: ["peak_g_norm", "tilt_deg_norm", "speed_drop_norm", "impact_energy_proxy"] },
        },
      };
    }

    if (path === "/floods/predict" && method === "POST") {
      const lvl = Number(body.river_level_m ?? 2.2);
      const rain = Number(body.rainfall_mm_h ?? 18);
      const soil = Number(body.soil_moisture_pct ?? 60);
      const f1 = lvl / 4, f2 = rain / 60, f3 = soil / 100;
      const mlPeak = 3.20387 * f1 + 0.91052 * f2 + 0.61293 * f3 + 1.23365 * f1 * f2 + 0.09988;
      const physPeak = lvl + rain * 0.014 * (1 + Math.max(0, (soil - 45) / 100)) * 1.65;
      const peak = Number(Math.max(lvl, 0.5 * physPeak + 0.5 * mlPeak).toFixed(2));
      const risk = peak >= 3.4 ? "critical" : (peak >= 2.6 ? "high" : (peak >= 2.0 ? "moderate" : "low"));
      const color_band = risk === "critical" ? "red" : (risk === "low" ? "green" : "orange");
      const prob = Number(Math.min(0.98, Math.max(0.05, (peak / 3.4 - 0.35) / 0.72)).toFixed(2));
      return {
        hazard_type: "flood", risk_level: risk, color_band, probability: prob,
        confidence_interval: [Number(Math.max(0.01, prob - 0.11).toFixed(2)), Number(Math.min(0.99, prob + 0.11).toFixed(2))],
        forecast_horizon_hours: 3.0, predicted_peak_value: peak, predicted_peak_unit: "m",
        threshold_crossing_eta_minutes: peak >= 2.6 ? 45 : null,
        contributing_factors: [`River: ${lvl.toFixed(2)} m → Forecast peak ${peak.toFixed(2)} m`, `Rainfall: ${rain.toFixed(1)} mm/h`, `Soil moisture: ${soil.toFixed(0)}%`],
        model_type: "hybrid_physics_ml", model_version: "1.2.0-calibrated-3hazard",
      };
    }

    if (path === "/landslides/predict" && method === "POST") {
      const sm = Number(body.soil_moisture_pct ?? 55);
      const tilt = Number(body.ground_tilt_deg ?? 2.0);
      const rain = Number(body.rainfall_mm_h ?? 15);
      const f1 = sm / 100, f2 = tilt / 6, f3 = rain / 60;
      const mlProb = sigmoid(2.91919 * f1 + 3.06659 * f2 + 2.28013 * f3 + 3.93192 * f1 * f2 - 5.09817);
      const geo = Math.min(1, sm / 80.5) * 0.45 + Math.min(1, tilt / 5) * 0.35 + Math.min(1, rain / 45) * 0.2;
      const prob = Number(Math.min(0.97, Math.max(0.05, 0.5 * geo + 0.5 * mlProb)).toFixed(2));
      const risk = (sm >= 78 && tilt >= 4.6) || prob >= 0.85 ? "critical" : (sm >= 70 || tilt >= 4.0 || prob >= 0.65 ? "high" : (prob >= 0.42 ? "moderate" : "low"));
      const color_band = risk === "critical" ? "red" : (risk === "low" ? "green" : "orange");
      return {
        hazard_type: "landslide", risk_level: risk, color_band, probability: prob,
        confidence_interval: [Number(Math.max(0.02, prob - 0.12).toFixed(2)), Number(Math.min(0.99, prob + 0.12).toFixed(2))],
        contributing_factors: [`Soil moisture: ${sm.toFixed(0)}%`, `Ground tilt: ${tilt.toFixed(1)}°`, `Rainfall: ${rain.toFixed(1)} mm/h`],
        model_type: "hybrid_physics_ml", model_version: "1.2.0-calibrated-3hazard",
      };
    }

    if (path === "/crashes/predict" && method === "POST") {
      const g = Number(body.peak_g_force ?? 3.0);
      const tilt = Number(body.tilt_angle_deg ?? 35);
      const spd = Number(body.speed_drop_kmh ?? 10);
      const gN = Math.min(1, Math.max(0, (g - 1.5) / 6.5));
      const tN = Math.min(1, Math.max(0, (tilt - 25) / 55));
      const sN = Math.min(1, Math.max(0, spd / 45));
      const s1 = Number(Math.min(0.99, 0.45 * gN + 0.35 * tN + 0.2 * sN).toFixed(3));
      if (g < 3.2 && tilt < 45 && spd < 12) {
        return { is_suspected_crash: false, stage1_anomaly_score: s1, stage2_confidence: Number((s1 * 0.4).toFixed(3)), estimated_severity: "low", color_band: "green", classification_reason: "Road bump / minor handling — ignored (no false alarm).", model_version: "1.2.0-calibrated-3hazard" };
      }
      const f1 = g / 10, f2 = tilt / 90, f3 = spd / 60;
      const mlCrit = sigmoid(6.21533 * f1 - 0.24614 * f2 - 0.56081 * f3 + 3.66781 * f1 * f3 - 4.02197);
      const isCrit = g >= 7.0 || (g >= 5.2 && spd >= 35) || mlCrit >= 0.72;
      return {
        is_suspected_crash: true, stage1_anomaly_score: s1, stage2_confidence: Number(Math.min(0.98, Math.max(s1, mlCrit) * 0.94).toFixed(3)),
        estimated_severity: isCrit ? "critical" : "moderate", color_band: isCrit ? "red" : "orange",
        classification_reason: `Impact ${g.toFixed(1)}G · Tilt ${tilt.toFixed(0)}° · Drop ${spd.toFixed(0)} km/h → ${isCrit ? "CRITICAL" : "NON-CRITICAL"} crash (30s rider cancel window).`,
        model_version: "1.2.0-calibrated-3hazard",
      };
    }

    if (path === "/hazards/proximity") {
      return {
        nearest_police: { name: "Fort Portal Central Traffic & Rescue Desk", distance_km: 1.8 },
        nearest_health_centre: { name: "Kasese Referral Emergency Unit", distance_km: 0.6, beds: 14 },
      };
    }

    if (path === "/hazards/dashboard") {
      const motoReps = db.reports.filter(r => r.category === "road_accident");
      const motoCrit = motoReps.some(r => r.severity === "critical") || db.sos.some(s => s.severity === "critical");
      const motoBand = motoCrit ? "red" : (motoReps.length ? "orange" : "green");
      return {
        data_status: "SIMULATED",
        ai_model_version: "1.2.0-calibrated-3hazard",
        location: { district_name: "Kasese & Rwenzori", region: "Western Uganda", lat: 0.1833, lng: 30.0833 },
        overall_risk: { risk_level: floodRisk === "critical" ? "critical" : "moderate", color_band: floodRisk === "critical" ? "red" : "orange", data_status: "SIMULATED", is_simulated: true, updated_at: now },
        hazards: {
          flood: { risk_level: floodRisk, color_band: floodRisk === "critical" ? "red" : (floodRisk === "low" ? "green" : "orange"), probability: floodRisk === "critical" ? 0.9 : 0.58, data_status: "SIMULATED", predicted_peak_value: Number((latestLevel + 0.35).toFixed(2)), predicted_peak_unit: "m", location_name: "River Nyamwamba", data_freshness_status: "fresh" },
          landslide: { risk_level: "high", color_band: "orange", probability: 0.76, data_status: "SIMULATED", location_name: "Bubukwanga Ridge", data_freshness_status: "fresh" },
          road_safety: {
            risk_level: motoCrit ? "critical" : (motoReps.length ? "moderate" : "low"),
            color_band: motoBand, active_crashes: motoReps.length, monitored_black_spots: db.blackSpots.length,
            recent_crashes: motoReps.slice(0, 3).map(r => ({ id: r.id, title: r.title, location: r.location_label, exact_location: `${r.location_label || "Road Corridor"} · ${fmtGps(r.lat, r.lng)}`, lat: r.lat, lng: r.lng, severity: r.severity, color_band: r.severity === "critical" ? "red" : (r.severity === "low" ? "green" : "orange"), status: r.moderation_status })),
            data_status: "SIMULATED",
          },
        },
        active_alerts: db.alerts.filter(a => a.status === "active").map(a => ({ ...a, ...(a.translations?.[lang] || {}) })),
        nearby_facilities: db.facilities.slice(0, 4),
        recent_incidents: db.reports.filter(r => r.category !== "fire").slice(0, 5),
      };
    }

    if (path === "/hazards/map") {
      const flBand = floodRisk === "critical" ? "red" : (floodRisk === "low" ? "green" : "orange");
      const floods = [
        { id: "z1", hazard_type: "flood", title: "River Nyamwamba (Kilembe)", exact_location: `River Nyamwamba · ${fmtGps(0.1975, 30.0420)}`, severity: floodRisk, color_band: flBand, disaster_tag: `FLOOD · ${flBand === "red" ? "CRITICAL" : (flBand === "orange" ? "MODERATE" : "NORMAL")}`, metric_summary: `${latestLevel} m`, magnitude: flBand === "red" ? 90 : 58, lat: 0.1975, lng: 30.0420, radius_km: flBand === "red" ? 3.8 : 2.4 },
        { id: "z3", hazard_type: "flood", title: "River Mpanga (Fort Portal)", exact_location: `River Mpanga · ${fmtGps(0.6688, 30.2758)}`, severity: "low", color_band: "green", disaster_tag: "FLOOD · NORMAL", metric_summary: "1.24 m", magnitude: 18, lat: 0.6688, lng: 30.2758, radius_km: 1.3 },
      ];
      const landslides = [
        { id: "z2", hazard_type: "landslide", title: "Bubukwanga Ridge", exact_location: `Bubukwanga Ridge · ${fmtGps(0.7042, 30.0495)}`, severity: "moderate", color_band: "orange", disaster_tag: "LANDSLIDE · MODERATE", metric_summary: "73% soil", magnitude: 73, lat: 0.7042, lng: 30.0495, radius_km: 2.5 },
        { id: "z4", hazard_type: "landslide", title: "Kilembe Upper Slope", exact_location: `Kilembe Upper Slope · ${fmtGps(0.2140, 30.0040)}`, severity: "low", color_band: "green", disaster_tag: "LANDSLIDE · NORMAL", metric_summary: "41% soil", magnitude: 24, lat: 0.2140, lng: 30.0040, radius_km: 1.3 },
      ];
      const crashes = db.blackSpots.map(b => {
        const cb = b.risk_level === "critical" ? "red" : (b.risk_level === "low" ? "green" : "orange");
        return { id: b.id, hazard_type: "road_crash", title: b.name, name: b.name, corridor: b.corridor, exact_location: `${b.name} · ${fmtGps(b.lat, b.lng)}`, lat: b.lat, lng: b.lng, risk_level: b.risk_level, color_band: cb, disaster_tag: `BODA · ${cb === "red" ? "CRITICAL" : (cb === "orange" ? "NON-CRITICAL" : "NORMAL")}` };
      }).concat(
        db.reports.filter(r => r.category === "road_accident").map(r => {
          const cb = r.severity === "critical" ? "red" : (r.severity === "low" ? "green" : "orange");
          return { id: r.id, hazard_type: "road_crash", title: r.title, exact_location: `${r.location_label || r.title} · ${fmtGps(r.lat, r.lng)}`, lat: r.lat, lng: r.lng, severity: r.severity, color_band: cb, disaster_tag: `CRASH · ${cb === "red" ? "CRITICAL" : (cb === "orange" ? "NON-CRITICAL" : "NORMAL")}`, status: r.moderation_status };
        })
      );
      return {
        data_status: "SIMULATED",
        active_hazards: ["flood", "landslide", "road_crash"],
        layers: { floods, landslides, crashes, zones: floods.concat(landslides), black_spots: db.blackSpots, incidents: crashes },
      };
    }

    if (path === "/floods/stations") {
      return [
        { id: "stn-nyam", code: "STN-NYAM-UP-01", name: "Nyamwamba Upstream Gauge — Kilembe", river_or_slope_name: "River Nyamwamba", station_type: "flood", connection_status: "connected", data_status: "SIMULATED", last_reading_at: now, latest_metrics: { river_level: { value: latestLevel, unit: "m", data_source: "simulated_nyamwamba" }, rainfall: { value: 26.4, unit: "mm/h" } } },
        { id: "stn-mpanga", code: "STN-MPANGA-03", name: "River Mpanga Bridge Station — Fort Portal", river_or_slope_name: "River Mpanga", station_type: "flood", connection_status: "connected", data_status: "SIMULATED", last_reading_at: now, latest_metrics: { river_level: { value: 1.24, unit: "m", data_source: "simulated_mpanga" }, rainfall: { value: 4.2, unit: "mm/h" } } },
      ];
    }

    if (path.startsWith("/floods/stations/") && path.endsWith("/readings")) {
      return { readings: db.floodReadings.map((v, i) => ({ metric: "river_level", value: v, unit: "m", recorded_at: now })) };
    }

    if (path === "/floods/predictions") {
      return [{
        location_name: "River Nyamwamba — Kilembe to Kasese Town", risk_level: floodRisk, data_status: "SIMULATED",
        predicted_peak_value: Number((latestLevel + 0.35).toFixed(2)), predicted_peak_unit: "m",
        forecast_horizon_hours: 3, confidence_interval: [0.48, 0.74], model_version: "0.9.0",
        prediction_disclaimer: "AI risk estimate with confidence interval — not a guaranteed outcome.",
      }];
    }

    if (path === "/landslides/stations") {
      return [{
        id: "stn-slope-1", name: "Bubukwanga Ridge Slope Station — Bundibugyo", connection_status: "connected", data_status: "SIMULATED", last_reading_at: now,
        latest_metrics: { soil_moisture: { value: 73.4, unit: "%" }, ground_tilt: { value: 3.9, unit: "deg" }, rainfall: { value: 28.0, unit: "mm/h" } },
        risk_assessment: { risk_level: "high", contributing_factors: ["Soil moisture at 73.4% (>68% threshold)", "Ground tilt reached 3.9°", "Antecedent rainfall 28.0 mm/h"] },
      }];
    }

    if (path === "/sensors/stations") {
      return {
        gateways: [{ code: "GW-KSE-NYAMWAMBA-01", hardware_model: "Orange Pi AIPro (Huawei Ascend 310B)", status: "online", local_inference_active: true, siren_connected: true, is_simulated: true }],
        stations: [
          { name: "Nyamwamba Upstream Gauge — Kilembe", station_type: "flood", connection_status: "connected", data_status: "SIMULATED", latest_metrics: { river_level: { value: latestLevel, unit: "m" }, rainfall: { value: 26.4, unit: "mm/h" } } },
          { name: "Bubukwanga Ridge Slope Station", station_type: "landslide", connection_status: "connected", data_status: "SIMULATED", latest_metrics: { soil_moisture: { value: 73.4, unit: "%" }, ground_tilt: { value: 3.9, unit: "deg" } } },
        ],
      };
    }

    if (path === "/facilities") return db.facilities;
    if (path === "/facilities/pre-alerts") {
      return db.sos.filter(s => !["resolved", "cancelled"].includes(s.status)).map(s => ({
        incident_code: s.incident_code, severity: s.severity, casualties_estimate: 1,
        receiving_facility: "Kasese Referral Emergency Unit", location_label: s.location_label,
      }));
    }
    if (path.startsWith("/facilities/") && path.endsWith("/availability") && method === "PATCH") {
      const fid = path.split("/")[2];
      const f = db.facilities.find(x => x.id === fid);
      if (f) { f.availability_status = body.availability_status; f.emergency_beds_available = body.emergency_beds_available; saveDB(db); }
      return f || {};
    }

    // ---- ALERTS & NOTIFICATIONS ----
    if (path === "/alerts/templates") {
      return [{ code: "FLOOD_HIGH_NYAMWAMBA", hazard_type: "flood", severity: "high", titles_i18n: { en: "FLOOD WARNING: River Nyamwamba Rising", ttj: "OKWEGENDEREZA AMAAZI", lhx: "ERILHABUKYA LHY'AMAGHETSI" }, messages_i18n: { en: "Water rising rapidly.", ttj: "Amaazi gukweyongera.", lhx: "Amaghetsi akayongera." }, instructions_i18n: { en: "Move to higher ground immediately.", ttj: "Mugende omu biikaro ebiruguru.", lhx: "Mughende endata lhuba." } }];
    }
    if (path === "/alerts" && method === "GET") {
      return db.alerts.map(a => ({ ...a, ...(a.translations?.[lang] || {}), acknowledged: (a.acked_by || []).includes(me?.id) }));
    }
    if (path === "/alerts/publish" && method === "POST") {
      if (!me || !["police_officer", "district_admin", "system_admin"].includes(me.role)) throw new Error("Authorized officer role required.");
      const al = { id: uid("al"), ...body, status: "active", issuing_authority: `${me.profile.full_name} (${me.role_display})`, issued_at: now, expires_at: now, acked_by: [] };
      db.alerts.unshift(al);
      fanOut(db, al);
      saveDB(db);
      return al;
    }
    if (path.startsWith("/alerts/") && path.endsWith("/acknowledge")) {
      const aid = path.split("/")[2];
      const a = db.alerts.find(x => x.id === aid);
      if (a && me) { a.acked_by = [...new Set([...(a.acked_by || []), me.id])]; saveDB(db); }
      return { status: "acknowledged" };
    }
    if (path.startsWith("/admin/alerts/") && path.endsWith("/status") && method === "PATCH") {
      const aid = path.split("/")[3];
      const a = db.alerts.find(x => x.id === aid);
      if (a) { a.status = body.status; saveDB(db); }
      return a || {};
    }

    if (path === "/messages" && method === "GET") {
      const list = db.messages || [];
      const isAuth = me && ["emergency_responder", "healthcare_facility", "police_officer", "district_admin", "system_admin"].includes(me.role);
      return isAuth ? list : list.filter(m => m.sender_user_id === me?.id);
    }
    if (path === "/messages" && method === "POST") {
      db.messages = db.messages || [];
      const m = {
        id: uid("msg"), sender_user_id: me?.id || "anon",
        sender_name: me?.profile?.full_name || me?.username || "User",
        sender_role: me?.role || "community_member",
        recipient_group: body.recipient_group || "all_authorities",
        hazard_type: body.hazard_type || "flood",
        urgency: body.urgency || "urgent",
        message: body.message, reply_text: null, replied_by_name: null, created_at: now,
      };
      db.messages.unshift(m);
      db.users.filter(u => ["emergency_responder", "healthcare_facility", "police_officer", "district_admin", "system_admin"].includes(u.role)).forEach(u => {
        db.notifications.unshift({ id: uid("ntf"), user_id: u.id, title: `[${m.urgency.toUpperCase()}] Help Message from ${m.sender_name}`, body: m.message, notification_type: "emergency_message", channel: "push", is_read: false, payload: { risk_level: m.urgency === "emergency" ? "critical" : "high" }, created_at: now });
      });
      if (window.EarlyGuardAndroid && typeof window.EarlyGuardAndroid.showNotification === "function") {
        try { window.EarlyGuardAndroid.showNotification(`Help Message Sent`, m.message, m.urgency === "emergency" ? "critical" : "high"); } catch {}
      }
      saveDB(db);
      return m;
    }
    if (path.startsWith("/messages/") && path.endsWith("/reply") && method === "POST") {
      const id = path.split("/")[2];
      const m = (db.messages || []).find(x => x.id === id);
      if (m) {
        m.reply_text = body.reply_text;
        m.replied_by_name = `${me?.profile?.full_name || "Authority"} (${me?.role_display || ""})`;
        db.notifications.unshift({ id: uid("ntf"), user_id: m.sender_user_id, title: `Reply from ${me?.profile?.full_name || "Authority"}`, body: body.reply_text, notification_type: "message_reply", channel: "push", is_read: false, payload: {}, created_at: now });
        saveDB(db);
      }
      return m || {};
    }

    if (path === "/notifications" && method === "GET") {
      const mine = db.notifications.filter(n => n.user_id === me?.id);
      return { unread_count: mine.filter(n => !n.is_read).length, items: mine.slice(0, 40) };
    }
    if (path === "/notifications/read-all" && method === "POST") {
      db.notifications.filter(n => n.user_id === me?.id).forEach(n => { n.is_read = true; });
      saveDB(db);
      return { marked_read: 1 };
    }
    if (path.startsWith("/notifications/") && path.endsWith("/read")) {
      const nid = path.split("/")[2];
      const n = db.notifications.find(x => x.id === nid && x.user_id === me?.id);
      if (n) { n.is_read = true; saveDB(db); }
      return { is_read: true };
    }

    // ---- SOS, REPORTS, CRASHES, RESPONDERS ----
    if (path === "/incidents/sos" && method === "POST") {
      const inc = {
        id: uid("sos"), incident_code: `EG-MOB-${Math.floor(100000 + Math.random() * 899999)}`,
        requester_id: me?.id, incident_type: body.incident_type, severity: body.severity || "critical",
        status: "queued_offline", lat: body.lat, lng: body.lng,
        location_label: body.location_label || `GPS (${body.lat}, ${body.lng})`,
        description: `${body.description || "Emergency SOS"} [Saved locally — syncs when server connects]`,
        created_at: now,
      };
      db.sos.unshift(inc);
      db.assignments.unshift({
        id: uid("asg"), status: "assigned", responder: { call_sign: "RWENZORI-RESCUE-01" },
        incident: { ...inc, victim_name: me?.profile?.full_name || "User", victim_phone: me?.phone_number },
      });
      saveDB(db);
      return inc;
    }
    if (path === "/incidents/sos" && method === "GET") {
      if (me && ["emergency_responder", "healthcare_facility", "police_officer", "district_admin", "system_admin"].includes(me.role)) return db.sos;
      return db.sos.filter(s => s.requester_id === me?.id);
    }
    if (path.startsWith("/incidents/sos/") && path.endsWith("/cancel")) {
      const id = path.split("/")[3];
      const s = db.sos.find(x => x.id === id);
      if (s) { s.status = "cancelled"; saveDB(db); }
      return s || {};
    }

    if (path === "/incidents/reports" && method === "GET") return db.reports;
    if (path === "/incidents/reports" && method === "POST") {
      const rep = { id: uid("rep"), ...body, moderation_status: "pending", is_simulated: false, created_at: now };
      db.reports.unshift(rep);
      const prefix = rep.category === "sensor_fault" ? "SENSOR CRASH REPORTED" : "HAZARD REPORT";
      db.users.filter(u => ["emergency_responder", "police_officer", "district_admin", "system_admin"].includes(u.role)).forEach(u => {
        db.notifications.unshift({ id: uid("ntf"), user_id: u.id, title: `${prefix}: ${rep.title}`, body: rep.description || rep.location_label || "", notification_type: rep.category === "sensor_fault" ? "sensor_fault" : "community_report", channel: "push", is_read: false, payload: { risk_level: rep.severity || "high" }, created_at: now });
      });
      saveDB(db);
      return rep;
    }
    if (path.startsWith("/incidents/reports/") && path.endsWith("/moderate")) {
      const id = path.split("/")[3];
      const r = db.reports.find(x => x.id === id);
      if (r) { r.moderation_status = body.moderation_status; saveDB(db); }
      return r || {};
    }

    if (path === "/crashes/black-spots") return db.blackSpots;
    if (path === "/crashes/events") return db.crashes;
    if (path === "/crashes/events/suspect" && method === "POST") {
      if (!me || !["boda_rider", "system_admin"].includes(me.role)) {
        throw new Error("Only Boda-Boda Riders can trigger motorcycle crash detection.");
      }
      const ev = { id: uid("crh"), ...body, estimated_severity: "critical", status: "pending_rider_confirmation", cancel_window_seconds: body.cancel_window_seconds || 30 };
      db.crashes.unshift(ev);
      saveDB(db);
      return { crash_triggered: true, event: ev };
    }
    if (path.startsWith("/crashes/events/") && path.endsWith("/cancel")) {
      const id = path.split("/")[3];
      const c = db.crashes.find(x => x.id === id);
      if (c) { c.status = "cancelled_by_rider"; saveDB(db); }
      return { status: "cancelled_by_rider" };
    }
    if (path.startsWith("/crashes/events/") && path.endsWith("/confirm")) {
      const id = path.split("/")[3];
      const c = db.crashes.find(x => x.id === id);
      if (c) c.status = "escalated";
      const code = `EG-CRH-${Math.floor(100000 + Math.random() * 899999)}`;
      db.sos.unshift({ id: uid("sos"), incident_code: code, requester_id: me?.id, incident_type: "crash_auto", severity: "critical", status: "assigned", lat: c?.lat || 0.391, lng: c?.lng || 30.205, location_label: "Rwimi Curve", description: "Auto-escalated motorcycle crash.", created_at: now });
      saveDB(db);
      return { incident_code: code, incident_status: "assigned", assigned_responder: "RWENZORI-RESCUE-01", receiving_hospital: "Kasese Referral Emergency Unit" };
    }

    if (path === "/responders/assignments") return db.assignments;
    if (path.startsWith("/responders/assignments/") && path.endsWith("/status")) {
      const id = path.split("/")[3];
      const a = db.assignments.find(x => x.id === id);
      if (a) { a.status = body.status; if (a.incident) a.incident.status = body.status; saveDB(db); }
      return a || {};
    }

    // ---- PROFILE & CONTACTS ----
    if (path === "/users/me/profile" && method === "PATCH" && me) {
      me.profile.full_name = body.full_name || me.profile.full_name;
      me.profile.community_name = body.community_name || me.profile.community_name;
      me.profile.preferred_language = body.preferred_language || me.profile.preferred_language;
      saveDB(db);
      return me;
    }
    if (path === "/users/me/motorcycle" && method === "PUT" && me) {
      if (!["boda_rider", "system_admin"].includes(me.role)) {
        throw new Error("Only Boda-Boda Riders can register or manage motorcycles.");
      }
      me.motorcycle = { ...body, crash_device_status: body.crash_device_id ? "paired" : "not_paired" };
      saveDB(db);
      return me.motorcycle;
    }
    if (path === "/users/me/emergency-contacts" && method === "GET") return db.contacts.filter(c => c.user_id === me?.id);
    if (path === "/users/me/emergency-contacts" && method === "POST") {
      const ec = { id: uid("ec"), user_id: me?.id, ...body };
      db.contacts.push(ec);
      saveDB(db);
      return ec;
    }
    if (path.startsWith("/users/me/emergency-contacts/") && method === "DELETE") {
      const id = path.split("/")[4];
      db.contacts = db.contacts.filter(c => c.id !== id);
      saveDB(db);
      return { status: "deleted" };
    }

    // ---- ADMIN, AUTOMATION & SCENARIOS ----
    if (path === "/admin/health") {
      return {
        status: "healthy", database_dialect: "on_device_offline_store",
        metrics: { users: db.users.length, sensor_stations: 6 },
        huawei_integrations: [
          { service: "Huawei MindSpore / MindSpore Lite", mode: "standby_adapter", connected: false },
          { service: "Huawei Ascend 310B Edge Gateway", mode: "standby_adapter", connected: false },
          { service: "Huawei Cloud ModelArts & IoTDA", mode: "standby_adapter", connected: false },
        ],
      };
    }
    if (path === "/admin/automation/status") return db.automation;
    if (path === "/admin/automation/toggle") {
      db.automation.enabled = params.get("enabled") === "true";
      saveDB(db);
      return db.automation;
    }
    if (path === "/admin/automation/run-now") {
      db.automation.cycles_completed++;
      db.automation.last_run_at = now;
      const al = {
        id: uid("al"), category: "flood", risk_level: "critical", status: "active", is_simulated: true,
        issuing_authority: "EarlyGuard Automated Early-Warning Engine",
        title: "AUTOMATIC FLOOD WARNING: River Nyamwamba",
        message: `Automated gauge check detected rapid rise (${latestLevel.toFixed(2)} m). Move to higher ground immediately.`,
        instructions: "Evacuate low-lying riverbanks toward Kasese Higher-Ground Shelter.",
        translations: {
          en: { title: "AUTOMATIC FLOOD WARNING: River Nyamwamba", message: "Rapid rise detected. Evacuate riverbanks.", instructions: "Move to Kasese Higher-Ground Shelter." },
          ttj: { title: "OKWEGENDEREZA AMAAZI: Nyamwamba", message: "Amaazi geyongiire bwangu.", instructions: "Mugende omu kiikaro ky'okwehungiraho." },
          lhx: { title: "ERILHABUKYA LY'AMAGHETSI: Nyamwamba", message: "Amaghetsi abiri yongera lhuba.", instructions: "Mughende oko mwanya w'eribisama." },
        },
        channels: ["push", "in_app", "siren"], issued_at: now, expires_at: now, acked_by: [],
      };
      db.alerts.unshift(al);
      const n = fanOut(db, al);
      db.automation.auto_warnings_issued++;
      db.automation.notifications_sent += n;
      saveDB(db);
      return { status: db.automation, cycle_result: { stations_evaluated: 5, auto_alerts_issued: 1, notifications_fanned_out: n } };
    }
    if (path === "/admin/ai-models") return db.models;
    if (path.startsWith("/admin/ai-models/") && method === "POST") {
      const parts = path.split("/");
      const m = db.models.find(x => x.id === parts[3]);
      if (m) { m.deployment_status = parts[4] === "rollback" ? "rolled_back" : "active"; saveDB(db); }
      return m || {};
    }
    if (path === "/admin/users" && method === "GET") {
      return db.users.map(u => ({ id: u.id, username: u.username, email: u.email, role: u.role, full_name: u.profile.full_name, is_active: u.is_active }));
    }
    if (path === "/admin/users/create-staff" && method === "POST") {
      const u = { id: uid("u"), username: body.username.toLowerCase(), email: body.email.toLowerCase(), phone_number: body.phone_number, password: body.password, role: body.role_name, role_display: ROLE_DISPLAY[body.role_name] || body.role_name, is_active: true, profile: { full_name: body.full_name, preferred_language: "en" } };
      db.users.push(u);
      saveDB(db);
      return u;
    }
    if (path.startsWith("/admin/users/") && path.endsWith("/role")) {
      const id = path.split("/")[3];
      const u = db.users.find(x => x.id === id);
      if (u) { u.role = body.role_name; u.role_display = ROLE_DISPLAY[body.role_name]; u.is_active = body.is_active; saveDB(db); }
      return u || {};
    }
    if (path === "/admin/audit-logs") return db.audits;

    if (path.startsWith("/demo/simulate/")) {
      const sc = path.split("/")[3];
      if (sc === "rising_river" || sc === "flood_escalation") {
        db.floodReadings.push(sc === "flood_escalation" ? 3.25 : Number((latestLevel + 0.45).toFixed(2)));
        saveDB(db);
        const lvl = db.floodReadings[db.floodReadings.length - 1];
        return {
          scenario: sc, stage: sc === "rising_river" ? "DETECT" : "PREDICT",
          headline: sc === "rising_river" ? "River Nyamwamba Storm Surge Detected" : `Flood AI Forecast: ${(lvl + 0.85).toFixed(2)} m Peak (CRITICAL)`,
          what_happened: sc === "rising_river" ? `Kilembe upstream gauge recorded ${lvl} m river level with heavy storm rainfall.` : "Hybrid Flood AI predicted bank overflow within 3 hours across Kilembe Valley.",
          location: "River Nyamwamba, Kasese (0.2120°N, 30.0080°E)",
          system_impact: sc === "rising_river" ? "Flood curve updated" : "Map flood zone → RED",
          river_level_m: lvl, data_status: "SIMULATED",
        };
      }
      if (sc === "landslide_escalation") {
        const res = await handle("/admin/automation/run-now", { method: "POST" }, token);
        return {
          scenario: sc, stage: "PREDICT",
          headline: "Bubukwanga Landslide Alert (CRITICAL)",
          what_happened: "Landslide AI evaluated 84.5% soil saturation and 5.2° ground tilt on Bubukwanga Ridge and warned hillside communities.",
          location: "Bubukwanga Ridge, Bundibugyo (0.7042°N, 30.0495°E)",
          system_impact: `Map slope zone → RED · ${res.cycle_result.notifications_fanned_out} Alerts Sent`,
          soil_moisture: "84.5%", ground_tilt: "5.2°", notified_users: res.cycle_result.notifications_fanned_out, data_status: "SIMULATED",
        };
      }
      if (sc === "community_warning") {
        const res = await handle("/admin/automation/run-now", { method: "POST" }, token);
        return {
          scenario: sc, stage: "WARN",
          headline: "Multilingual Flood Warning & Edge Siren Activated",
          what_happened: `Broadcasted Critical Warning in EN, Rutooro & Lhukonzo to ${res.cycle_result.notifications_fanned_out} accounts and opened Kasese shelters.`,
          location: "Kilembe Valley & Nyamwamba Bridge, Kasese",
          system_impact: `${res.cycle_result.notifications_fanned_out} Alerts Sent · Shelters OPEN`,
          notified_users: res.cycle_result.notifications_fanned_out, data_status: "SIMULATED",
        };
      }
      if (sc === "full_workflow") {
        const s1 = await handle("/demo/simulate/rising_river", { method: "POST" }, token);
        const s2 = await handle("/demo/simulate/flood_escalation", { method: "POST" }, token);
        const s3 = await handle("/demo/simulate/community_warning", { method: "POST" }, token);
        const s4 = await handle("/demo/simulate/landslide_escalation", { method: "POST" }, token);
        return { scenario: "full_workflow", steps: [s1, s2, s3, s4], data_status: "SIMULATED" };
      }
      return { scenario: sc, stage: "RESPOND", status: "completed", data_status: "SIMULATED" };
    }

    // ---- 7-ROLE OPERATIONS & 3-HAZARD HEALTH PARITY (OFFLINE APK) ----
    if (path === "/ops/role-summary") {
      const r = me?.role || "community_member";
      const kpis = r === "healthcare_facility"
        ? [
            { label: "Available ER Beds", value: 26, sub: "3-Hazard ER ready", band: "green", tab: "health_ops" },
            { label: "Incoming Casualties", value: db.sos.length, sub: "Flood · Landslide · Moto ONLY", band: db.sos.length ? "red" : "green", tab: "health_ops" },
            { label: "Available Ambulances", value: "2/3", sub: "3-Hazard trauma fleet", band: "green", tab: "health_ops" },
            { label: "Active 3-Hazard Cases", value: db.sos.length, sub: "Tracked live", band: "orange", tab: "health_ops" },
          ]
        : [
            { label: "Active Incidents", value: db.sos.length + db.reports.length, sub: "Flood · Landslide · Crash", band: "orange", tab: "incidents" },
            { label: "Active Alerts", value: db.alerts.length, sub: "Multilingual warnings", band: "red", tab: "alerts" },
            { label: "Sensors Online", value: "3/3", sub: "Rwenzori stations", band: "green", tab: "sensors" },
            { label: "Safe Locations", value: db.facilities.length, sub: "Hospitals · Police · Shelters", band: "green", tab: "facilities" },
          ];
      return { role: r, generated_at: now, kpis };
    }
    if (path === "/ops/incidents") {
      return db.sos.map(s => ({ id: s.id, record_kind: "emergency", code: s.incident_code, title: s.incident_code, hazard: "road_crash", severity: s.severity, location: s.location_label, lat: s.lat, lng: s.lng, verification_status: "verified", response_status: s.status, assigned_unit: "RWENZORI-RESCUE-01", created_at: s.created_at }))
        .concat(db.reports.map(r => ({ id: r.id, record_kind: "report", code: `REP-${r.id.slice(-5).toUpperCase()}`, title: r.title, hazard: r.category === "road_accident" ? "road_crash" : "flood", severity: r.severity, location: r.location_label, lat: r.lat, lng: r.lng, verification_status: r.moderation_status, response_status: "monitoring", assigned_unit: "District Desk", created_at: r.created_at })));
    }
    if (path === "/ops/health/workspace") {
      return {
        allowed_hazards: ["flood", "landslide", "road_crash"],
        hospitals: db.facilities.filter(f => f.facility_type === "hospital"),
        ambulances: [{ id: "amb-1", vehicle_reg: "UG 4821M", facility_name: "Kasese Referral ER", crew_lead: "Nurse Mumbere Grace", availability_status: "available", equipment_status: "Road Crash & Flood Ready" }],
        supplies: [{ id: "sup-1", item_name: "Motorcycle Crash Trauma Kits", supported_hazard: "road_crash", quantity: 42, unit: "kits", status: "adequate", expiry_date: "2027-08-30" }],
        incoming_cases: db.sos.map(s => ({ id: s.id, incident_code: s.incident_code, hazard_type: "road_crash", severity: s.severity, status: s.status, casualties_estimate: 1, location_label: s.location_label })),
        referrals: [],
      };
    }
    if (path === "/ops/police/units") {
      return [{ id: "pu-1", unit_code: "UPF-FPT-TRAFFIC-01", unit_type: "traffic", officers_count: 5, availability_status: "available", equipment: "Traffic cones & GPS radio", shift_notes: "Fort Portal–Kasese Rd" }];
    }
    if (path === "/ops/district/overview") {
      return {
        resources: [{ id: "dr-1", name: "Flood Rescue Boats & Lifejackets", available_qty: 6, allocated_qty: 2, unit: "sets", location: "Kasese Store", responsible_institution: "Kasese DDMC" }],
        communities: [{ id: "c-1", name: "Kilembe Valley", population_estimate: 14500, preferred_language: "lhx", lat: 0.2055, lng: 30.0135 }],
      };
    }
    if (path === "/ops/localization") {
      return {
        countries: [
          { code: "UG", name: "Uganda", default_language: "en", languages: [
            { code: "en", name: "English", native_name: "English" }, { code: "lg", name: "Luganda", native_name: "Oluganda" },
            { code: "ttj", name: "Rutooro", native_name: "Orutooro" }, { code: "lhx", name: "Lhukonzo", native_name: "Olhukonzo" },
            { code: "nyn", name: "Runyankore-Rukiga", native_name: "Runyankore / Rukiga" }, { code: "sw", name: "Kiswahili", native_name: "Kiswahili" },
            { code: "ach", name: "Acholi (Luo)", native_name: "Leb Acholi" }, { code: "teo", name: "Ateso", native_name: "Ateso" },
            { code: "xog", name: "Lusoga", native_name: "Olusoga" }, { code: "lgg", name: "Lugbara", native_name: "Lugbarati" },
          ]},
          { code: "KE", name: "Kenya", default_language: "en", languages: [{ code: "en", name: "English" }, { code: "sw", name: "Kiswahili" }] },
          { code: "RW", name: "Rwanda", default_language: "en", languages: [{ code: "en", name: "English" }, { code: "rw", name: "Kinyarwanda" }, { code: "fr", name: "French" }] },
          { code: "TZ", name: "Tanzania", default_language: "sw", languages: [{ code: "sw", name: "Kiswahili" }, { code: "en", name: "English" }] },
          { code: "CD", name: "DR Congo", default_language: "fr", languages: [{ code: "fr", name: "French" }, { code: "sw", name: "Kiswahili" }] },
          { code: "GLOBAL", name: "Global / International", default_language: "en", languages: [{ code: "en", name: "English" }, { code: "fr", name: "French" }, { code: "es", name: "Spanish" }, { code: "ar", name: "Arabic" }] },
        ],
      };
    }
    if (path.startsWith("/ops/incidents/") && method === "GET") {
      const parts = path.split("/");
      const kind = parts[3], id = parts[4];
      const list = await handle("/ops/incidents", { method: "GET" }, token);
      const item = list.find(x => x.id === id) || list[0] || {};
      return { ...item, record_kind: kind, description: item.title || "Offline cached incident record.", timeline: [{ stage: "Recorded", at: item.created_at || now, detail: "Cached on device" }], audit_history: [] };
    }
    if (path.startsWith("/ops/incidents/") && path.endsWith("/action") && method === "POST") {
      return { status: "updated", action: body.action };
    }
    if (path === "/ops/simulations" && method === "GET") return db.simulations || [];
    if (path === "/ops/simulations/run" && method === "POST") {
      const sim = {
        id: uid("sim"), scenario_type: body.scenario_type || "flood", location_label: body.location_label || "River Nyamwamba",
        affected_population: 6500, predicted_risk: "critical", color_band: "red", confidence: 0.91,
        recommended_action: "Issue multilingual warning & open nearby shelter.", created_at: now, is_simulated: true,
      };
      db.simulations = [sim, ...(db.simulations || [])];
      saveDB(db);
      return sim;
    }
    if (path === "/ops/reports/analytics") {
      return {
        incident_frequency: { total_emergencies: db.sos.length, total_reports: db.reports.length, resolved_emergencies: 0 },
        hazard_distribution: { flood: 2, landslide: 1, road_crash: Math.max(1, db.sos.length), sensor_fault: 0 },
        alert_metrics: { total_alerts: db.alerts.length, active_alerts: db.alerts.length, critical_alerts: 1 },
        sensor_uptime_pct: 100.0,
        hospital_readiness: { facilities: 2, total_er_beds_available: 24 },
      };
    }

    return {};
  }

  window.EARLYGUARD_OFFLINE_ENGINE = { handle };
})();
