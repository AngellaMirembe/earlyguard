from datetime import timedelta
from sqlalchemy.orm import Session

from app.core.security import hash_password, utcnow
from app.models import (
    AIModel, AlertTemplate, Ambulance, Community, District, DistrictResource,
    EmergencyAlert, EmergencyContact, EvacuationCentre, Gateway, HazardEvent,
    HazardPrediction, HealthcareFacility, IncidentReport, MedicalSupply,
    MotorcycleProfile, Organization, PatientReferral, Permission, PoliceUnit,
    Responder, RoadBlackSpot, Role, RolePermission, SectorPlugin, Sensor,
    SensorReading, SensorStation, SubCounty, User, UserProfile,
)

ROLE_PERMISSIONS_MAP = {
    "community_member": [
        "hazards:read", "incidents:report", "sos:create", "alerts:read", "alerts:ack", "facilities:read",
    ],
    "boda_rider": [
        "hazards:read", "incidents:report", "sos:create", "alerts:read", "alerts:ack", "facilities:read",
        "motorcycle:manage", "crash:manage",
    ],
    "emergency_responder": [
        "hazards:read", "incidents:report", "sos:create", "alerts:read", "alerts:ack", "facilities:read",
        "responder:assignments", "incidents:view_victim_details",
    ],
    "healthcare_facility": [
        "hazards:read", "incidents:report", "sos:create", "alerts:read", "alerts:ack", "facilities:read",
        "facilities:manage", "hospitals:pre_alerts", "incidents:view_victim_details",
    ],
    "police_officer": [
        "hazards:read", "incidents:report", "sos:create", "alerts:read", "alerts:ack", "facilities:read",
        "incidents:moderate", "incidents:view_victim_details", "responders:assign", "alerts:publish",
        "analytics:read", "scenarios:simulate",
    ],
    "district_admin": [
        "hazards:read", "incidents:report", "sos:create", "alerts:read", "alerts:ack", "facilities:read",
        "incidents:moderate", "incidents:view_victim_details", "responders:assign", "alerts:publish",
        "sensors:manage", "facilities:manage", "analytics:read", "district:manage", "scenarios:simulate",
    ],
    "system_admin": [
        "system:all", "hazards:read", "incidents:report", "sos:create", "alerts:read", "alerts:ack",
        "facilities:read", "motorcycle:manage", "crash:manage", "responder:assignments",
        "incidents:moderate", "incidents:view_victim_details", "responders:assign", "alerts:publish",
        "sensors:manage", "facilities:manage", "analytics:read", "district:manage", "users:manage",
        "audit:read", "ai:manage", "scenarios:simulate",
    ],
}

ROLE_DISPLAY = {
    "community_member": ("Community Member", "Resident receiving warnings, evacuation guidance and reporting local hazards."),
    "boda_rider": ("Boda-Boda Rider", "Motorcycle rider with crash detection, road black-spot alerts and emergency SOS."),
    "emergency_responder": ("Emergency Responder", "Ambulance, Red Cross or rescue personnel handling assigned emergencies."),
    "healthcare_facility": ("Healthcare Facility", "Hospital or health centre managing ER capacity and casualty pre-alerts."),
    "police_officer": ("Police / Disaster Officer", "Traffic police and disaster management officer coordinating emergency response."),
    "district_admin": ("District Administrator", "District disaster leadership overseeing sensors, alerts and performance."),
    "system_admin": ("System Administrator", "Global administrator managing users, roles, gateways, AI models and audit logs."),
}

# Seeded accounts: login works with username (e.g. admin@earlyguard) OR full email (admin@earlyguard.org) OR phone.
# Password pattern: <short_username>123
SEEDED_ACCOUNTS = [
    ("community@earlyguard", "community@earlyguard.org", "+256700100001", "community123", "community_member", "Kato Grace", "lhx", "UG-KSE", "Kilembe Valley"),
    ("rider@earlyguard", "rider@earlyguard.org", "+256700100002", "rider123", "boda_rider", "Businge Robert", "ttj", "UG-FPT", "Fort Portal Main Stage"),
    ("responder@earlyguard", "responder@earlyguard.org", "+256700100003", "responder123", "emergency_responder", "Ahebwa Samuel", "en", "UG-KSE", "Kasese Response Base"),
    ("hospital@earlyguard", "hospital@earlyguard.org", "+256700100004", "hospital123", "healthcare_facility", "Dr. Biira Joan", "en", "UG-KSE", "Kasese Emergency Unit"),
    ("police@earlyguard", "police@earlyguard.org", "+256700100005", "police123", "police_officer", "Insp. Mugisa Patrick", "en", "UG-FPT", "Fort Portal Traffic HQ"),
    ("district@earlyguard", "district@earlyguard.org", "+256700100006", "district123", "district_admin", "Nyakato Sarah", "ttj", "UG-KSE", "Kasese District HQ"),
    ("admin@earlyguard", "admin@earlyguard.org", "+256700100007", "admin123", "system_admin", "Tumwine Nathan", "en", "UG-FPT", "Rwenzori Operations Centre"),
]


def seed_operational_tables(db: Session) -> None:
    """Idempotently seed Police Units, District Resources, and 3-Hazard Health Ops (Flood/Landslide/Moto Crash)."""
    kasese = db.query(District).filter(District.code == "UG-KSE").first()
    fpt = db.query(District).filter(District.code == "UG-FPT").first()
    bnd = db.query(District).filter(District.code == "UG-BND").first()
    hosp_kse = db.query(HealthcareFacility).filter(HealthcareFacility.facility_type == "hospital").first()

    if db.query(PoliceUnit).count() == 0:
        db.add_all([
            PoliceUnit(unit_code="UPF-FPT-TRAFFIC-01", unit_type="traffic", officers_count=5, district_id=fpt.id if fpt else None, availability_status="available", current_lat=0.6710, current_lng=30.2750, equipment="Traffic cones, GPS radio, crash kit", shift_notes="Fort Portal–Kasese Highway patrol"),
            PoliceUnit(unit_code="UPF-KSE-RAPID-02", unit_type="rapid_response", officers_count=6, district_id=kasese.id if kasese else None, availability_status="deployed", current_lat=0.1975, current_lng=30.0420, equipment="Flood rescue ropes, megaphone, 4x4", current_incident_code="EG-FLOOD-KSE", shift_notes="Nyamwamba bridge watch"),
            PoliceUnit(unit_code="UPF-BND-SLOPE-03", unit_type="patrol", officers_count=4, district_id=bnd.id if bnd else None, availability_status="standby", current_lat=0.7042, current_lng=30.0495, equipment="Evacuation barriers, VHF radio", shift_notes="Semuliki / Bubukwanga ridge standby"),
        ])

    if db.query(DistrictResource).count() == 0:
        db.add_all([
            DistrictResource(district_id=kasese.id if kasese else None, resource_type="rescue_equipment", name="Inflatable Flood Rescue Boats & Lifejackets", available_qty=6, allocated_qty=2, unit="sets", location="Kasese District Disaster Store", responsible_institution="Kasese District DDMC", condition="operational"),
            DistrictResource(district_id=kasese.id if kasese else None, resource_type="shelter_materials", name="Emergency Family Tents & Tarpaulins", available_qty=85, allocated_qty=30, unit="kits", location="Kasese Higher-Ground Shelter", responsible_institution="Uganda Red Cross — Kasese", condition="operational"),
            DistrictResource(district_id=bnd.id if bnd else None, resource_type="rescue_equipment", name="Landslide Shovel, Rope & Earth-Clearing Kits", available_qty=18, allocated_qty=4, unit="kits", location="Bundibugyo District HQ", responsible_institution="Bundibugyo Disaster Desk", condition="operational"),
            DistrictResource(district_id=fpt.id if fpt else None, resource_type="vehicles", name="4x4 Emergency Response Pickups", available_qty=4, allocated_qty=1, unit="vehicles", location="Fort Portal City Operations Yard", responsible_institution="Fort Portal City Emergency Unit", condition="operational"),
            DistrictResource(district_id=kasese.id if kasese else None, resource_type="water_food", name="Clean Water Jerrycans & Purification Tablets", available_qty=420, allocated_qty=120, unit="packs", location="Kilembe Valley Relief Depot", responsible_institution="Kasese District Water Office", condition="operational"),
        ])

    if db.query(Ambulance).count() == 0:
        db.add_all([
            Ambulance(vehicle_reg="UG 4821M", facility_id=hosp_kse.id if hosp_kse else None, facility_name=hosp_kse.name if hosp_kse else "Kasese Referral Emergency Unit", crew_lead="Nurse Mumbere Grace", availability_status="available", equipment_status="Road Crash Trauma & Flood Resuscitation Ready"),
            Ambulance(vehicle_reg="UG 5109M", facility_id=hosp_kse.id if hosp_kse else None, facility_name="Fort Portal Regional Referral ER", crew_lead="Paramedic Katusabe Paul", availability_status="en_route", current_hazard_type="road_crash", current_incident_code="EG-CRH-RWIMI", equipment_status="Boda Trauma & Spine Board Ready"),
            Ambulance(vehicle_reg="UG 3914M", facility_id=hosp_kse.id if hosp_kse else None, facility_name="Bundibugyo General Hospital ER", crew_lead="EMT Bwambale Moses", availability_status="available", equipment_status="Landslide Crush & Oxygen Support Ready"),
        ])

    if db.query(MedicalSupply).count() == 0:
        db.add_all([
            MedicalSupply(facility_id=hosp_kse.id if hosp_kse else None, item_name="Motorcycle Crash Trauma & Splint Kits", category="trauma_kit", supported_hazard="road_crash", quantity=42, unit="kits", status="adequate", expiry_date="2027-08-30"),
            MedicalSupply(facility_id=hosp_kse.id if hosp_kse else None, item_name="Flood Emergency ORS & Water-Borne Treatment Packs", category="flood_kit", supported_hazard="flood", quantity=160, unit="packs", status="adequate", expiry_date="2027-05-15"),
            MedicalSupply(facility_id=hosp_kse.id if hosp_kse else None, item_name="Landslide Crush Injury & IV Fluid Resuscitation Packs", category="blood_iv", supported_hazard="landslide", quantity=18, unit="packs", status="low", expiry_date="2027-03-10"),
            MedicalSupply(facility_id=hosp_kse.id if hosp_kse else None, item_name="Portable Medical Oxygen Cylinders (3-Hazard ER)", category="oxygen", supported_hazard="all_three", quantity=14, unit="cylinders", status="adequate", expiry_date="2028-01-01"),
        ])

    if db.query(PatientReferral).count() == 0:
        db.add_all([
            PatientReferral(referral_code="REF-MOTO-001", patient_ref="PT-RWIMI-44B (Adult Male)", hazard_type="road_crash", incident_code="EG-CRH-RWIMI", referring_facility="Rwimi Health Centre III", receiving_facility="Fort Portal Regional Referral ER", medical_requirement="Orthopedic & trauma care following boda-boda impact", priority="critical", status="in_transit"),
            PatientReferral(referral_code="REF-FLOD-002", patient_ref="PT-KLM-19A (Child)", hazard_type="flood", incident_code="EG-FLOOD-KSE", referring_facility="Kilembe Mines Health Post", receiving_facility="Kasese Referral Emergency Unit", medical_requirement="Near-drowning observation & hypothermia stabilization", priority="high", status="handed_over"),
        ])
    db.commit()


def seed_database(db: Session) -> dict:
    """Idempotent seed for roles, permissions, districts, realistic sample accounts, stations, alerts and templates."""
    if db.query(Role).count() > 0 and db.query(District).count() > 0:
        seed_operational_tables(db)
        return {"status": "already_seeded"}

    now = utcnow()

    # 1. Permissions & Roles
    perm_objs: dict[str, Permission] = {}
    all_codes = sorted({code for perms in ROLE_PERMISSIONS_MAP.values() for code in perms})
    for code in all_codes:
        p = Permission(code=code, description=f"Permission for {code}")
        db.add(p)
        perm_objs[code] = p
    db.flush()

    role_objs: dict[str, Role] = {}
    for role_name, perm_codes in ROLE_PERMISSIONS_MAP.items():
        display, desc = ROLE_DISPLAY[role_name]
        r = Role(name=role_name, display_name=display, description=desc)
        db.add(r)
        db.flush()
        for code in perm_codes:
            db.add(RolePermission(role_id=r.id, permission_id=perm_objs[code].id))
        role_objs[role_name] = r
    db.flush()

    # 2. Districts, Sub-Counties & Communities (Rwenzori Sub-Region, Western Uganda)
    districts_spec = [
        ("UG-KSE", "Kasese District", "Rwenzori Sub-Region", 0.1833, 30.0833, 793000,
         {"flood_warning_m": 2.6, "flood_critical_m": 3.4, "soil_moisture_high_pct": 72.0, "tilt_high_deg": 4.5}),
        ("UG-FPT", "Fort Portal City", "Rwenzori Sub-Region", 0.6710, 30.2750, 137000,
         {"flood_warning_m": 2.4, "flood_critical_m": 3.2, "soil_moisture_high_pct": 70.0, "tilt_high_deg": 4.0}),
        ("UG-BND", "Bundibugyo District", "Rwenzori Sub-Region", 0.7112, 30.0647, 263000,
         {"flood_warning_m": 2.3, "flood_critical_m": 3.0, "soil_moisture_high_pct": 68.0, "tilt_high_deg": 3.8}),
    ]
    district_objs: dict[str, District] = {}
    for code, name, region, lat, lng, pop, thresholds in districts_spec:
        d = District(
            code=code, name=name, region=region, country_code="UG",
            timezone_name="Africa/Kampala", currency_code="UGX",
            center_lat=lat, center_lng=lng, population_estimate=pop,
            risk_thresholds=thresholds,
        )
        db.add(d)
        district_objs[code] = d
    db.flush()

    subcounties_data = [
        ("UG-KSE", "Bulembia Division (Kilembe)", 0.2050, 30.0150, [
            ("Kilembe Valley Trading Centre", 0.2065, 30.0120, 420, "lhx"),
            ("Nyamwamba Bridge Crossing", 0.1890, 30.0720, 610, "lhx"),
        ]),
        ("UG-KSE", "Kasese Central Division", 0.1833, 30.0833, [
            ("Kasese Town Lower Ward", 0.1815, 30.0865, 950, "lhx"),
        ]),
        ("UG-FPT", "Central Division (Fort Portal)", 0.6710, 30.2750, [
            ("Mpanga Market Riverside", 0.6695, 30.2762, 540, "ttj"),
            ("Kisenyi Boda Corridor", 0.6580, 30.2680, 380, "ttj"),
        ]),
        ("UG-BND", "Nyahuka & Bubukwanga", 0.7080, 30.0520, [
            ("Bubukwanga Hillside", 0.7040, 30.0490, 310, "lhx"),
        ]),
    ]
    for dcode, sc_name, slat, slng, comms in subcounties_data:
        sc = SubCounty(district_id=district_objs[dcode].id, name=sc_name, center_lat=slat, center_lng=slng)
        db.add(sc)
        db.flush()
        for cname, clat, clng, hh, lang in comms:
            db.add(Community(sub_county_id=sc.id, name=cname, lat=clat, lng=clng, estimated_households=hh, primary_language=lang))

    # 3. Organizations
    orgs = {
        "red_cross": Organization(name="Rwenzori Emergency Response Unit", org_type="red_cross", district_id=district_objs["UG-KSE"].id, is_simulated=True),
        "kasese_hosp": Organization(name="Kasese Referral Emergency Unit", org_type="hospital", district_id=district_objs["UG-KSE"].id, is_simulated=True),
        "police": Organization(name="Rwenzori Traffic & Disaster Command", org_type="police", district_id=district_objs["UG-FPT"].id, is_simulated=True),
        "kasese_dl": Organization(name="Kasese District Disaster Management", org_type="district_govt", district_id=district_objs["UG-KSE"].id, is_simulated=True),
    }
    for o in orgs.values():
        db.add(o)
    db.flush()

    # 4. Seeded Accounts for All 7 Roles
    user_objs: dict[str, User] = {}
    for uname, email, phone, pwd, rname, full_name, lang, dcode, comm in SEEDED_ACCOUNTS:
        org_id = None
        if rname == "emergency_responder":
            org_id = orgs["red_cross"].id
        elif rname == "healthcare_facility":
            org_id = orgs["kasese_hosp"].id
        elif rname == "police_officer":
            org_id = orgs["police"].id
        elif rname == "district_admin":
            org_id = orgs["kasese_dl"].id

        u = User(
            username=uname, email=email, phone_number=phone, password_hash=hash_password(pwd),
            role_id=role_objs[rname].id, organization_id=org_id,
            is_active=True, is_phone_verified=True, is_seeded_account=True,
        )
        db.add(u)
        db.flush()
        d = district_objs[dcode]
        db.add(UserProfile(
            user_id=u.id, full_name=full_name, preferred_language=lang,
            country_code="UG", timezone_name="Africa/Kampala", measurement_units="metric",
            district_id=d.id, community_name=comm, home_lat=d.center_lat, home_lng=d.center_lng,
            location_consent_at=now, privacy_consent_at=now,
        ))
        user_objs[rname] = u

    # Emergency contacts & motorcycle profile
    db.add(EmergencyContact(
        user_id=user_objs["boda_rider"].id, name="Businge Mary",
        relationship_label="Spouse", phone_number="+256700199001", notify_on_sos=True, notify_on_crash=True,
    ))
    db.add(EmergencyContact(
        user_id=user_objs["boda_rider"].id, name="Fort Portal Stage Chairperson",
        relationship_label="SACCO Leader", phone_number="+256700199002", notify_on_sos=True, notify_on_crash=True,
    ))
    db.add(EmergencyContact(
        user_id=user_objs["community_member"].id, name="Kato Joseph",
        relationship_label="Brother", phone_number="+256700199003", notify_on_sos=True, notify_on_crash=False,
    ))
    db.add(MotorcycleProfile(
        user_id=user_objs["boda_rider"].id, plate_number="UFD 418K",
        make_model="Bajaj Boxer BM150", color="Red", sacco_stage="Fort Portal – Kasese Road Stage",
        crash_device_id="EG-IMU-01", crash_device_status="simulated",
        crash_detection_enabled=True, cancel_window_seconds=30,
    ))

    # Responder record
    db.add(Responder(
        user_id=user_objs["emergency_responder"].id, organization_id=orgs["red_cross"].id,
        district_id=district_objs["UG-KSE"].id, responder_type="red_cross",
        call_sign="RWENZORI-RESCUE-01", availability_status="available",
        current_lat=0.1865, current_lng=30.0812, is_simulated=True,
    ))

    # 5. Edge Gateways (Orange Pi AIPro / Huawei Ascend 310B)
    gw_kasese = Gateway(
        code="GW-KSE-NYAMWAMBA-01", name="Nyamwamba Valley Ascend Edge Gateway",
        hardware_model="Orange Pi AIPro (Huawei Ascend 310B)", district_id=district_objs["UG-KSE"].id,
        lat=0.1975, lng=30.0420, connectivity_mode="cellular_lora_hybrid", status="online",
        siren_connected=True, local_inference_active=True, firmware_version="1.0.0",
        huawei_iotda_device_id="iotda-gw-kse-01", is_simulated=True, last_heartbeat_at=now,
    )
    gw_fpt = Gateway(
        code="GW-FPT-HIGHWAY-02", name="Fort Portal – Kasese Corridor Edge Gateway",
        hardware_model="Orange Pi AIPro (Huawei Ascend 310B)", district_id=district_objs["UG-FPT"].id,
        lat=0.5820, lng=30.2210, connectivity_mode="cellular_lora_hybrid", status="online",
        siren_connected=True, local_inference_active=True, firmware_version="1.0.0",
        huawei_iotda_device_id="iotda-gw-fpt-02", is_simulated=True, last_heartbeat_at=now,
    )
    db.add_all([gw_kasese, gw_fpt])
    db.flush()

    # 6. Sensor Stations & Sensors (Flood, Landslide, Agriculture Plug-in)
    stations_spec = [
        ("STN-NYAM-UP-01", "Nyamwamba Upstream Gauge — Kilembe", "flood", "disaster_management",
         "UG-KSE", gw_kasese.id, "River Nyamwamba", 0.2120, 30.0080, 1460.0,
         {"moderate_m": 2.0, "high_m": 2.6, "critical_m": 3.4},
         [("river_level", "m", [1.55, 1.62, 1.71, 1.85, 1.98, 2.18]),
          ("rainfall", "mm/h", [6.2, 9.4, 14.0, 18.5, 22.0, 26.4])]),
        ("STN-NYAM-DN-02", "Nyamwamba Downstream Bridge Gauge", "flood", "disaster_management",
         "UG-KSE", gw_kasese.id, "River Nyamwamba", 0.1885, 30.0725, 1020.0,
         {"moderate_m": 1.9, "high_m": 2.5, "critical_m": 3.2},
         [("river_level", "m", [1.30, 1.35, 1.42, 1.50, 1.64, 1.78]),
          ("rainfall", "mm/h", [4.1, 6.8, 10.2, 12.5, 15.8, 19.0])]),
        ("STN-MPANGA-03", "River Mpanga Bridge Station — Fort Portal", "flood", "disaster_management",
         "UG-FPT", gw_fpt.id, "River Mpanga", 0.6688, 30.2758, 1510.0,
         {"moderate_m": 1.8, "high_m": 2.4, "critical_m": 3.2},
         [("river_level", "m", [1.10, 1.12, 1.15, 1.18, 1.21, 1.24]),
          ("rainfall", "mm/h", [2.0, 2.5, 3.1, 4.0, 3.8, 4.2])]),
        ("STN-SLOPE-BND-01", "Bubukwanga Ridge Slope Station — Bundibugyo", "landslide", "disaster_management",
         "UG-BND", gw_fpt.id, "Bubukwanga Escarpment", 0.7042, 30.0495, 1380.0,
         {"soil_moisture_high_pct": 68.0, "tilt_high_deg": 3.8},
         [("soil_moisture", "%", [58.0, 61.5, 64.0, 67.2, 70.5, 73.4]),
          ("ground_tilt", "deg", [1.2, 1.5, 1.9, 2.4, 3.1, 3.9]),
          ("rainfall", "mm/h", [11.0, 14.5, 17.0, 21.0, 24.5, 28.0])]),
        ("STN-SLOPE-KSE-02", "Kilembe Foothills Slope Monitor", "landslide", "disaster_management",
         "UG-KSE", gw_kasese.id, "Rwenzori Eastern Slope", 0.2190, 30.0020, 1620.0,
         {"soil_moisture_high_pct": 72.0, "tilt_high_deg": 4.5},
         [("soil_moisture", "%", [49.0, 51.0, 53.5, 55.0, 57.2, 59.8]),
          ("ground_tilt", "deg", [0.8, 0.9, 1.0, 1.1, 1.3, 1.5]),
          ("rainfall", "mm/h", [5.0, 7.5, 10.0, 12.0, 14.0, 16.5])]),
        ("STN-AGRI-MMU-01", "MMU Coffee & Cocoa Micro-Climate Node", "agriculture", "agriculture",
         "UG-FPT", gw_fpt.id, "Fort Portal Experimental Plot", 0.6540, 30.2510, 1525.0,
         {"soil_moisture_low_pct": 28.0, "humidity_blight_pct": 85.0},
         [("soil_moisture", "%", [44.0, 45.2, 46.1, 45.8, 47.0, 48.2]),
          ("temperature", "C", [21.5, 22.0, 23.1, 22.8, 21.9, 21.2]),
          ("humidity", "%", [74.0, 76.0, 78.5, 80.0, 81.2, 82.0])]),
    ]
    station_objs: dict[str, SensorStation] = {}
    for code, name, stype, sector, dcode, gwid, loc_name, lat, lng, elev, thresh, sensor_defs in stations_spec:
        stn = SensorStation(
            code=code, name=name, station_type=stype, sector=sector,
            district_id=district_objs[dcode].id, gateway_id=gwid,
            river_or_slope_name=loc_name, lat=lat, lng=lng, elevation_m=elev,
            status="active", thresholds=thresh, is_simulated=True, last_reading_at=now - timedelta(minutes=3),
        )
        db.add(stn)
        db.flush()
        station_objs[code] = stn
        for metric, unit, vals in sensor_defs:
            sensor = Sensor(station_id=stn.id, sensor_type=metric, unit=unit, status="active", is_simulated=True)
            db.add(sensor)
            db.flush()
            for idx, v in enumerate(vals):
                ts = now - timedelta(minutes=(len(vals) - idx) * 15)
                db.add(SensorReading(
                    station_id=stn.id, sensor_id=sensor.id, metric=metric, value=v, unit=unit,
                    quality_flag="simulated", is_simulated=True,
                    data_source=f"simulated_{code.lower()}", recorded_at=ts,
                ))

    # 7. AI Models Registry
    m_flood = AIModel(
        name="EarlyGuard FloodForecaster-Hybrid", hazard_type="flood", version="0.9.0",
        engine_type="hybrid_physics_ml", framework="MindSpore Lite Adapter + Kinematic Routing Baseline",
        training_status="calibrated", deployment_status="active",
        evaluation_metrics={"lead_time_target_min": 60, "field_validated": False},
        provenance_notes="Hybrid kinematic water-level projection + residual adapter calibrated on synthetic Nyamwamba hydrographs. Pending field calibration with DWRM gauge records.",
        is_scientifically_validated=False,
    )
    m_landslide = AIModel(
        name="EarlyGuard SlopeRisk-Classifier", hazard_type="landslide", version="0.9.0",
        engine_type="rule_based", framework="MindSpore Adapter + Soil-Tilt Saturation Index",
        training_status="rule_calibrated", deployment_status="active",
        evaluation_metrics={"field_validated": False},
        provenance_notes="Rule-based geotechnical threshold index combining soil moisture saturation, ground tilt rate, and antecedent rainfall. Not yet field-validated.",
        is_scientifically_validated=False,
    )
    m_crash = AIModel(
        name="EarlyGuard MotoCrash-2Stage", hazard_type="crash", version="0.9.0",
        engine_type="hybrid_physics_ml", framework="Stage 1 TinyML IMU + Stage 2 Ascend Verification Adapter",
        training_status="calibrated", deployment_status="active",
        evaluation_metrics={"cancel_window_sec": 30, "field_validated": False},
        provenance_notes="Two-stage motorcycle impact + tilt + speed-drop verification model with mandatory 30s rider cancellation protection.",
        is_scientifically_validated=False,
    )
    m_agri = AIModel(
        name="EarlyGuard AgriPlugIn-BlightRisk", hazard_type="agriculture", version="0.5.0",
        engine_type="rule_based", framework="Shared Sensor Encoder + Agriculture Sector Adapter",
        training_status="pilot_ready", deployment_status="active",
        evaluation_metrics={"field_validated": False},
        provenance_notes="Plug-in sector module for MMU coffee and cocoa micro-climate monitoring.",
        is_scientifically_validated=False,
    )
    db.add_all([m_flood, m_landslide, m_crash, m_agri])
    db.flush()

    # 8. Initial Hazard Predictions
    db.add_all([
        HazardPrediction(
            hazard_type="flood", district_id=district_objs["UG-KSE"].id,
            station_id=station_objs["STN-NYAM-UP-01"].id, ai_model_id=m_flood.id,
            location_name="River Nyamwamba — Kilembe to Kasese Town", lat=0.2010, lng=30.0420,
            risk_level="moderate", probability=0.58, confidence_low=0.45, confidence_high=0.71,
            forecast_horizon_hours=3.0, predicted_peak_value=2.48, predicted_peak_unit="m",
            threshold_crossing_eta_minutes=135,
            contributing_factors=["Upstream river level rising (2.18 m)", "Sustained rain at 26.4 mm/h", "Steep Rwenzori catchment runoff"],
            affected_communities=["Kilembe Valley Trading Centre", "Nyamwamba Bridge Crossing", "Kasese Town Lower Ward"],
            model_type="hybrid_physics_ml", data_source="simulated_nyamwamba_station",
            data_freshness_status="fresh", is_simulated=True,
        ),
        HazardPrediction(
            hazard_type="landslide", district_id=district_objs["UG-BND"].id,
            station_id=station_objs["STN-SLOPE-BND-01"].id, ai_model_id=m_landslide.id,
            location_name="Bubukwanga Ridge Escarpment — Bundibugyo", lat=0.7042, lng=30.0495,
            risk_level="high", probability=0.76, confidence_low=0.63, confidence_high=0.87,
            forecast_horizon_hours=4.0, predicted_peak_value=3.9, predicted_peak_unit="deg",
            contributing_factors=["Soil moisture saturated at 73.4% (>68% threshold)", "Ground tilt reached 3.9 deg", "Antecedent rainfall 28.0 mm/h"],
            affected_communities=["Bubukwanga Hillside", "Nyahuka Access Road"],
            model_type="rule_based", data_source="simulated_slope_station",
            data_freshness_status="fresh", is_simulated=True,
        ),
        HazardPrediction(
            hazard_type="flood", district_id=district_objs["UG-FPT"].id,
            station_id=station_objs["STN-MPANGA-03"].id, ai_model_id=m_flood.id,
            location_name="River Mpanga — Fort Portal City", lat=0.6688, lng=30.2758,
            risk_level="low", probability=0.16, confidence_low=0.09, confidence_high=0.25,
            forecast_horizon_hours=3.0, predicted_peak_value=1.32, predicted_peak_unit="m",
            contributing_factors=["Normal baseflow (1.24 m)", "Light rainfall (4.2 mm/h)"],
            affected_communities=["Mpanga Market Riverside"],
            model_type="hybrid_physics_ml", data_source="simulated_mpanga_station",
            data_freshness_status="fresh", is_simulated=True,
        ),
    ])

    # 9. Emergency Facilities & Evacuation Centres (Unverified phone numbers omitted honestly)
    db.add_all([
        HealthcareFacility(
            district_id=district_objs["UG-KSE"].id, organization_id=orgs["kasese_hosp"].id,
            name="Kasese Referral Emergency Unit", facility_type="hospital",
            lat=0.1838, lng=30.0885, address="Kasese Municipality, Rwenzori",
            contact_phone=None, contact_verified=False, availability_status="operational",
            emergency_beds_available=14, ambulance_available=True,
            notes="Contact number pending official district verification.", is_simulated=True,
        ),
        HealthcareFacility(
            district_id=district_objs["UG-FPT"].id,
            name="Fort Portal Regional Referral Hospital", facility_type="hospital",
            lat=0.6635, lng=30.2775, address="Buhinga, Fort Portal City",
            contact_phone=None, contact_verified=False, availability_status="operational",
            emergency_beds_available=22, ambulance_available=True,
            notes="Contact number pending official verification.", is_simulated=True,
        ),
        HealthcareFacility(
            district_id=district_objs["UG-FPT"].id, organization_id=orgs["police"].id,
            name="Fort Portal Central Traffic & Rescue Desk", facility_type="police",
            lat=0.6722, lng=30.2740, address="Fort Portal City Centre",
            contact_phone=None, contact_verified=False, availability_status="operational",
            ambulance_available=False, notes="Traffic and rapid rescue coordination desk.", is_simulated=True,
        ),
        HealthcareFacility(
            district_id=district_objs["UG-KSE"].id, organization_id=orgs["red_cross"].id,
            name="Kasese Red Cross Rapid Response Post", facility_type="red_cross",
            lat=0.1865, lng=30.0812, address="Kasese Town Centre",
            contact_phone=None, contact_verified=False, availability_status="operational",
            ambulance_available=True, notes="Rapid disaster response base.", is_simulated=True,
        ),
        HealthcareFacility(
            district_id=district_objs["UG-BND"].id,
            name="Bundibugyo District Health Centre", facility_type="health_centre",
            lat=0.7105, lng=30.0655, address="Bundibugyo Town",
            contact_phone=None, contact_verified=False, availability_status="limited",
            emergency_beds_available=6, ambulance_available=False, notes="District emergency triage unit.", is_simulated=True,
        ),
    ])

    db.add_all([
        EvacuationCentre(
            district_id=district_objs["UG-KSE"].id, name="Kasese Primary Higher-Ground Shelter",
            lat=0.1912, lng=30.0940, capacity=450, current_occupancy=0, status="open",
            amenities=["clean_water", "first_aid", "solar_lighting", "accessible_ramp"],
            address="Highland Ward, Kasese", is_simulated=True,
        ),
        EvacuationCentre(
            district_id=district_objs["UG-KSE"].id, name="Kilembe Hill Community Hall",
            lat=0.2145, lng=30.0195, capacity=250, current_occupancy=0, status="standby",
            amenities=["clean_water", "radio_comms"],
            address="Upper Kilembe Ridge", is_simulated=True,
        ),
        EvacuationCentre(
            district_id=district_objs["UG-BND"].id, name="Bundibugyo Town Safe Assembly Ground",
            lat=0.7140, lng=30.0690, capacity=320, current_occupancy=18, status="open",
            amenities=["clean_water", "first_aid", "shelter_tents"],
            address="Bundibugyo Town Council", is_simulated=True,
        ),
    ])

    # 10. Road Black Spots
    db.add_all([
        RoadBlackSpot(
            district_id=district_objs["UG-FPT"].id, name="Rwimi Steep Curve & Bridge Approach",
            corridor="Fort Portal – Kasese Highway", lat=0.3910, lng=30.2050, risk_level="high",
            hazard_factors=["Sharp bend", "Wet tarmac during heavy rain", "Low night visibility", "High boda-boda traffic"],
            road_status="open_caution", recent_incidents_count=7, is_simulated=True,
        ),
        RoadBlackSpot(
            district_id=district_objs["UG-KSE"].id, name="Hima Cement Junction & Heavy Truck Lane",
            corridor="Fort Portal – Kasese Highway", lat=0.2895, lng=30.1790, risk_level="high",
            hazard_factors=["Heavy truck merging", "Dust & visibility drop", "Pedestrian crossing"],
            road_status="open_caution", recent_incidents_count=5, is_simulated=True,
        ),
        RoadBlackSpot(
            district_id=district_objs["UG-BND"].id, name="Semuliki Escarpment Hairpin Section",
            corridor="Fort Portal – Bundibugyo Road", lat=0.7280, lng=30.1410, risk_level="critical",
            hazard_factors=["Rockfall risk", "Steep escarpment drop", "Fog and slippery slope"],
            road_status="open_caution", recent_incidents_count=4, is_simulated=True,
        ),
    ])

    # 11. Multilingual Approved Alert Templates (English, Rutooro [ttj], Lhukonzo [lhx])
    db.add_all([
        AlertTemplate(
            code="FLOOD_HIGH_NYAMWAMBA", hazard_type="flood", severity="high",
            titles_i18n={
                "en": "FLOOD WARNING: River Nyamwamba Rising Rapidly",
                "ttj": "OKWEGENDEREZA AMAAZI: Omugera Nyamwamba Gukweyongera Bwangu",
                "lhx": "ERILHABUKYA LHY'AMAGHETSI: Olhusi Nyamwamba Lhukayongera Lhuba",
            },
            messages_i18n={
                "en": "Upstream gauges indicate rapid water rise on River Nyamwamba. Flooding of low-lying riverbanks is expected within 1-2 hours.",
                "ttj": "Ebyoma by'amaazi nibyoleka ngu omugera Nyamwamba gukweyongera bwangu. Amaazi nigasobora kusandara omu bika ebiri hansi omu saaha emu kuhika ibiri.",
                "lhx": "Ebyuma by'amaghetsi bikakanganaya ngoku olhusi Nyamwamba lhukayongera lhuba. Amaghetsi akendi holha oko mbande sy'olhusi omo saaha nguma erihika ibiri.",
            },
            instructions_i18n={
                "en": "Move immediately to higher ground or the nearest Evacuation Centre. Do not attempt to cross flooded bridges or fast-moving water.",
                "ttj": "Mugende bwangu omu biikaro ebiruguru rundi omu kiikaro ky'okwehungiraho ekiri haihi. Mutalengaho kuraba ha ntindo ezijwire amaazi.",
                "lhx": "Mughende lhuba omo mwanya owali endata kutse oko mwanya w'eribisama owali hakuhi. Simughende omo maghetsi awakalhaba lhuba.",
            },
        ),
        AlertTemplate(
            code="LANDSLIDE_HIGH_SLOPE", hazard_type="landslide", severity="high",
            titles_i18n={
                "en": "LANDSLIDE ALERT: Saturated Hillside Detected",
                "ttj": "OKWEGENDEREZA OKUGWA KW'ENSOZI: Itaka Rinywire Amaazi Maingi",
                "lhx": "ERILHABUKYA LHY'ERITWIKA LY'EKITWA: Ekitaka Kyabiri Tsama Kutsibu",
            },
            messages_i18n={
                "en": "Slope sensors detect high soil saturation and ground movement following intense rainfall.",
                "ttj": "Ebyoma ha nsozi nibyoleka ngu itaka rinywire amaazi maingi kandi rikutandika kuseeta habw'enjura nyingi.",
                "lhx": "Ebyuma oko bitwa bikakanganaya ngoku ekitaka kyabiri tsama kutsibu kandi kikatsuka erisengera busana n'embulha nyingi.",
            },
            instructions_i18n={
                "en": "Evacuate homes located directly below steep slopes. Watch for cracks in the ground, tilting trees, or muddy spring water.",
                "ttj": "Muruge omu maka agali hansi y'ensozi ezicwamire. Murole obukufa omu itaka rundi emiti ekugwa.",
                "lhx": "Mulhwe omo manyumba awali ahikwa ly'ebitwa binene. Mulebaye emihando omo kitaka kutse emiti eyikawira.",
            },
        ),
        AlertTemplate(
            code="ROAD_HAZARD_CORRIDOR", hazard_type="road_safety", severity="moderate",
            titles_i18n={
                "en": "ROAD SAFETY ADVISORY: Hazardous Conditions Ahead",
                "ttj": "OKWEGENDEREZA HA MUHANDA: Omuhanda Guli Omu Kabi",
                "lhx": "ERILHABUKYA OKO NZIRA: Enzira Yiri Omo Bubi",
            },
            messages_i18n={
                "en": "Heavy rain and recent road incidents reported along the Fort Portal – Kasese corridor. Reduce speed and wear a helmet.",
                "ttj": "Enjura nyingi n'obutandwa ha muhanda gwa Fort Portal – Kasese nibiteekwa kumanyisibwa. Mukendeeze emisinde kandi mujwale enkoofiira y'oburinzi.",
                "lhx": "Embulha nyingi n'ebitsibu oko nzira ye Fort Portal – Kasese byabiri lhangirwa. Mukehaye emisinde kandi mubohere ekoofiira.",
            },
            instructions_i18n={
                "en": "Slow down near bends and bridges. Keep crash-detection enabled and avoid overtaking in low visibility.",
                "ttj": "Mugende mpora ha makoona n'entindo. Mutalengaho kuraba ha motoka omu kizima rundi omu njura.",
                "lhx": "Mughende bolho oko makona n'oko bithindo. Musighe obuyambi bw'erilhangira ebitsibu buliho.",
            },
        ),
    ])

    # 12. Initial Active Alerts
    db.add_all([
        EmergencyAlert(
            district_id=district_objs["UG-KSE"].id, issued_by_user_id=user_objs["district_admin"].id,
            issuing_authority="Kasese District Disaster Management",
            category="flood", risk_level="moderate",
            title="River Nyamwamba Water Level Watch",
            message="Upstream river station reports rising water levels (2.18 m) with sustained rainfall. Residents near riverbanks should stay alert.",
            instructions="Keep emergency kit ready, monitor EarlyGuard updates, and review your route to the nearest evacuation centre.",
            translations={
                "en": {"title": "River Nyamwamba Water Level Watch", "message": "Upstream river station reports rising water levels (2.18 m). Stay alert.", "instructions": "Keep emergency items ready and follow local evacuation routes."},
                "ttj": {"title": "Okwetegereza Omugera Nyamwamba", "message": "Ekyoma nikyooleka amaazi gukweyongera (2.18 m). Mube begendereza.", "instructions": "Mutekanize ebintu by'okwehungiraho kandi muhulirize amakuru."},
                "lhx": {"title": "Erilhangira Olhusi Nyamwamba", "message": "Ekyuma kikakanganaya amaghetsi akayongera (2.18 m). Mubye imunalhangire.", "instructions": "Mutegekanaye ebindu by'eribisama kandi mukwamaye enzira y'erihona."},
            },
            affected_locations=["Kilembe Valley Trading Centre", "Nyamwamba Bridge Crossing"],
            channels=["push", "in_app"],
            channel_delivery_report={"push": "active", "in_app": "delivered"},
            status="active", is_simulated=True, issued_at=now - timedelta(minutes=25), expires_at=now + timedelta(hours=6),
        ),
        EmergencyAlert(
            district_id=district_objs["UG-BND"].id, issued_by_user_id=user_objs["district_admin"].id,
            issuing_authority="EarlyGuard Automated Early-Warning Engine",
            category="landslide", risk_level="high",
            title="High Landslide Risk — Bubukwanga Hillside",
            message="Slope sensors report 73.4% soil saturation and 3.9° ground tilt. Residents below steep ridges are advised to prepare for evacuation.",
            instructions="Avoid steep escarpment trails and relocate vulnerable household members to Bundibugyo Safe Assembly Ground.",
            translations={
                "en": {"title": "High Landslide Risk — Bubukwanga Hillside", "message": "Slope sensors report 73.4% soil moisture and 3.9 deg ground tilt.", "instructions": "Move away from steep slopes toward Bundibugyo Safe Assembly Ground."},
                "ttj": {"title": "Akabi K'okugwa Kw'ensozi — Bubukwanga", "message": "Ebyoma nibyoleka itaka rinywire amaazi maingi (73.4%).", "instructions": "Muruge haihi n'ensozi ezicwamire mugende omu kiikaro eky'oburinzi."},
                "lhx": {"title": "Obubi Bw'eritwika Ly'ekitwa — Bubukwanga", "message": "Ebyuma bikakanganaya ekitaka kyabiri tsama kutsibu (73.4%).", "instructions": "Mulhwe hakuhi n'ebitwa binene mughende oko mwanya w'eribisama."},
            },
            affected_locations=["Bubukwanga Hillside", "Nyahuka Access Road"],
            channels=["push", "in_app", "siren"],
            channel_delivery_report={"push": "active", "in_app": "delivered", "siren": "edge_ready"},
            status="active", is_simulated=True, issued_at=now - timedelta(minutes=12), expires_at=now + timedelta(hours=8),
        ),
    ])

    # 13. Initial Community Incident Reports (Strictly Core Scope: Floods, Landslides & Motorcycle Crashes)
    db.add_all([
        IncidentReport(
            reporter_user_id=user_objs["community_member"].id, district_id=district_objs["UG-KSE"].id,
            category="flooding", severity="high",
            title="River Nyamwamba approaching riverbank near Kilembe Bridge",
            description="Water level has risen close to bridge decking following upstream rainfall in the Rwenzori catchment.",
            lat=0.2055, lng=30.0135, location_label="Kilembe Bridge, Kasese",
            moderation_status="verified", is_simulated=True, created_at=now - timedelta(minutes=35),
        ),
        IncidentReport(
            reporter_user_id=user_objs["boda_rider"].id, district_id=district_objs["UG-FPT"].id,
            category="road_accident", severity="high",
            title="Motorcycle skid & collision risk reported at Rwimi bend",
            description="Two boda-bodas skidded on the wet curve along Fort Portal–Kasese Highway; riders advised to slow down.",
            lat=0.3918, lng=30.2045, location_label="Rwimi Curve, Fort Portal–Kasese Road",
            moderation_status="pending", is_simulated=True, created_at=now - timedelta(minutes=18),
        ),
    ])

    # 14. Plug-in Sector Registry
    db.add_all([
        SectorPlugin(
            slug="disaster_management", name="Multi-Hazard Disaster Warning (Core)", version="1.0.0",
            description="Core flood, landslide, and road-crash early warning and emergency dispatch module.",
            status="active",
            sensor_schema={"metrics": ["river_level", "rainfall", "soil_moisture", "ground_tilt", "imu_g_force"]},
            model_adapter="earlyguard.ai.core.MultiHazardAdapter",
            alert_rules={"channels": ["push", "sms", "voice", "ussd", "siren"]}, is_demo_proof=False,
        ),
        SectorPlugin(
            slug="agriculture", name="Agriculture Micro-Climate & Crop Protection (MMU)", version="0.5.0",
            description="Plug-in sector module using shared edge encoder + coffee/cocoa soil moisture & blight humidity adapter.",
            status="active",
            sensor_schema={"metrics": ["soil_moisture", "temperature", "humidity"], "crops": ["coffee", "cocoa"]},
            model_adapter="earlyguard.ai.sector_plugins.agriculture.CoffeeCocoaBlightAdapter",
            alert_rules={"humidity_blight_pct": 85.0, "soil_moisture_dry_pct": 28.0}, is_demo_proof=False,
        ),
        SectorPlugin(
            slug="healthcare_surveillance", name="Post-Flood Health & Cholera Risk Plug-In", version="0.1.0",
            description="Extensible health sector manifest for casualty pre-alerts and waterborne disease risk alerts after floods.",
            status="ready_to_enable",
            sensor_schema={"metrics": ["water_turbidity", "flood_duration_hours", "er_bed_occupancy"]},
            model_adapter="earlyguard.ai.sector_plugins.health.PostFloodDiseaseAdapter",
            alert_rules={"trigger_after_flood_hours": 12}, is_demo_proof=False,
        ),
        SectorPlugin(
            slug="transport_safety", name="Transport & Bridge Safety Plug-In", version="0.1.0",
            description="Road closure, bridge scour, and boda-boda corridor safety alerts.",
            status="active",
            sensor_schema={"metrics": ["road_surface_wetness", "bridge_vibration", "crash_telemetry"]},
            model_adapter="earlyguard.ai.crash_detection.MotoCrash2StageAdapter",
            alert_rules={"corridor_alert_on_closure": True}, is_demo_proof=False,
        ),
    ])

    db.commit()
    seed_operational_tables(db)
    return {"status": "seeded", "roles": len(role_objs), "districts": len(district_objs), "users": len(user_objs)}
