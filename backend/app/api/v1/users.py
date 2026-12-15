from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, record_audit, require_permissions
from app.core.geo import validate_coordinates
from app.core.security import utcnow
from app.models import DeviceRegistration, EmergencyContact, MotorcycleProfile, User
from app.schemas.schemas import (
    DeviceRegistrationRequest, EmergencyContactCreate,
    MotorcycleUpsertRequest, ProfileUpdateRequest,
)
from app.api.v1.auth import _serialize_user

router = APIRouter(prefix="/users", tags=["Users & Profiles"])


@router.patch("/me/profile")
def update_my_profile(
    payload: ProfileUpdateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = user.profile
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found.")
    if payload.home_lat is not None and payload.home_lng is not None:
        ok, msg = validate_coordinates(payload.home_lat, payload.home_lng)
        if not ok:
            raise HTTPException(status_code=422, detail=msg)
        profile.home_lat = payload.home_lat
        profile.home_lng = payload.home_lng
    for field in ("full_name", "preferred_language", "country_code", "timezone_name",
                  "measurement_units", "district_id", "community_name", "high_contrast_mode"):
        val = getattr(payload, field)
        if val is not None:
            setattr(profile, field, val)
    if payload.location_consent is not None:
        profile.location_consent_at = utcnow() if payload.location_consent else None
    record_audit(db, "user.profile_updated", "user_profile", profile.id, user=user)
    db.commit()
    db.refresh(user)
    return _serialize_user(user)


@router.get("/me/emergency-contacts")
def list_emergency_contacts(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    contacts = db.query(EmergencyContact).filter(EmergencyContact.user_id == user.id).all()
    return [
        {
            "id": c.id,
            "name": c.name,
            "relationship_label": c.relationship_label,
            "phone_number": c.phone_number,
            "notify_on_sos": c.notify_on_sos,
            "notify_on_crash": c.notify_on_crash,
        }
        for c in contacts
    ]


@router.post("/me/emergency-contacts", status_code=status.HTTP_201_CREATED)
def add_emergency_contact(
    payload: EmergencyContactCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    c = EmergencyContact(
        user_id=user.id,
        name=payload.name,
        relationship_label=payload.relationship_label,
        phone_number=payload.phone_number,
        notify_on_sos=payload.notify_on_sos,
        notify_on_crash=payload.notify_on_crash,
    )
    db.add(c)
    db.commit()
    db.refresh(c)
    return {
        "id": c.id,
        "name": c.name,
        "relationship_label": c.relationship_label,
        "phone_number": c.phone_number,
        "notify_on_sos": c.notify_on_sos,
        "notify_on_crash": c.notify_on_crash,
    }


@router.delete("/me/emergency-contacts/{contact_id}")
def delete_emergency_contact(
    contact_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    c = db.query(EmergencyContact).filter(
        EmergencyContact.id == contact_id, EmergencyContact.user_id == user.id
    ).first()
    if not c:
        raise HTTPException(status_code=404, detail="Emergency contact not found.")
    db.delete(c)
    db.commit()
    return {"status": "deleted", "id": contact_id}


@router.put("/me/motorcycle")
def upsert_motorcycle_profile(
    payload: MotorcycleUpsertRequest,
    user: User = Depends(require_permissions("motorcycle:manage")),
    db: Session = Depends(get_db),
):
    moto = db.query(MotorcycleProfile).filter(MotorcycleProfile.user_id == user.id).first()
    if not moto:
        moto = MotorcycleProfile(user_id=user.id, plate_number=payload.plate_number, make_model=payload.make_model)
        db.add(moto)
    moto.plate_number = payload.plate_number
    moto.make_model = payload.make_model
    moto.color = payload.color
    moto.sacco_stage = payload.sacco_stage
    moto.crash_device_id = payload.crash_device_id
    moto.crash_device_status = "paired" if payload.crash_device_id else "not_paired"
    moto.crash_detection_enabled = payload.crash_detection_enabled
    moto.cancel_window_seconds = payload.cancel_window_seconds
    record_audit(db, "rider.motorcycle_updated", "motorcycle_profile", moto.id, user=user)
    db.commit()
    db.refresh(moto)
    return {
        "id": moto.id,
        "plate_number": moto.plate_number,
        "make_model": moto.make_model,
        "color": moto.color,
        "sacco_stage": moto.sacco_stage,
        "crash_device_id": moto.crash_device_id,
        "crash_device_status": moto.crash_device_status,
        "crash_detection_enabled": moto.crash_detection_enabled,
        "cancel_window_seconds": moto.cancel_window_seconds,
    }


@router.post("/me/devices", status_code=status.HTTP_201_CREATED)
def register_device(
    payload: DeviceRegistrationRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    existing = db.query(DeviceRegistration).filter(
        DeviceRegistration.user_id == user.id, DeviceRegistration.push_token == payload.push_token
    ).first()
    if existing:
        existing.last_seen_at = utcnow()
        existing.is_active = True
        existing.app_version = payload.app_version
        db.commit()
        return {"id": existing.id, "status": "updated"}
    dev = DeviceRegistration(
        user_id=user.id,
        platform=payload.platform,
        push_token=payload.push_token,
        device_model=payload.device_model,
        app_version=payload.app_version,
    )
    db.add(dev)
    db.commit()
    db.refresh(dev)
    return {"id": dev.id, "status": "registered"}
