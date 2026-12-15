"""User Notifications Inbox, Autonomous Monitoring Controls & Staff Provisioning API."""
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, record_audit, require_permissions
from app.core.security import hash_password, utcnow
from app.models import AIModel, District, EmergencyAlert, EmergencyMessage, Notification, Role, User, UserProfile
from app.workers.autonomous_monitor import autonomous_monitor, notify_specific_users

notifications_router = APIRouter(prefix="/notifications", tags=["User Notifications"])
automation_router = APIRouter(prefix="/admin", tags=["Administration & Automation"])
messages_router = APIRouter(prefix="/messages", tags=["Emergency Messaging"])


class EmergencyMessageCreate(BaseModel):
    recipient_group: str = Field(default="all_authorities", pattern="^(responders|police|hospital|all_authorities)$")
    hazard_type: str = Field(default="flood", pattern="^(flood|landslide|motorcycle_crash|general_help)$")
    urgency: str = Field(default="urgent", pattern="^(normal|urgent|emergency)$")
    message: str = Field(..., min_length=3, max_length=1500)
    lat: Optional[float] = None
    lng: Optional[float] = None


class EmergencyMessageReply(BaseModel):
    reply_text: str = Field(..., min_length=2, max_length=1500)


class CreateStaffUserRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=120)
    email: EmailStr
    phone_number: str = Field(..., min_length=8, max_length=32)
    password: str = Field(..., min_length=8, max_length=128)
    full_name: str = Field(..., min_length=2, max_length=150)
    role_name: str
    district_code: str = "UG-KSE"
    preferred_language: str = "en"


class AlertStatusUpdateRequest(BaseModel):
    status: str = Field(..., pattern="^(active|expired|cancelled)$")


# ---- Personal Notification Inbox (All 7 Roles & Newly Registered Accounts) ----

@notifications_router.get("")
def list_my_notifications(
    limit: int = Query(default=40, le=100),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(Notification)
        .filter(Notification.user_id == user.id)
        .order_by(Notification.created_at.desc())
        .limit(limit)
        .all()
    )
    unread = db.query(Notification).filter(
        Notification.user_id == user.id, Notification.is_read.is_(False)
    ).count()
    return {
        "unread_count": unread,
        "items": [
            {
                "id": n.id,
                "title": n.title,
                "body": n.body,
                "notification_type": n.notification_type,
                "channel": n.channel,
                "is_read": n.is_read,
                "payload": n.payload,
                "created_at": n.created_at.isoformat(),
            }
            for n in rows
        ],
    }


@notifications_router.post("/{notification_id}/read")
def mark_notification_read(
    notification_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    n = db.query(Notification).filter(
        Notification.id == notification_id, Notification.user_id == user.id
    ).first()
    if not n:
        raise HTTPException(status_code=404, detail="Notification not found.")
    n.is_read = True
    db.commit()
    return {"id": n.id, "is_read": True}


@notifications_router.post("/read-all")
def mark_all_notifications_read(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    updated = (
        db.query(Notification)
        .filter(Notification.user_id == user.id, Notification.is_read.is_(False))
        .update({"is_read": True})
    )
    db.commit()
    return {"marked_read": updated}


# ---- Autonomous Early-Warning Controls & Complete Admin Governance ----

@automation_router.get("/automation/status")
def get_automation_status(user: User = Depends(get_current_user)):
    return autonomous_monitor.status()


@automation_router.post("/automation/run-now")
def run_automation_cycle_now(
    force_alert: bool = Query(default=False),
    user: User = Depends(require_permissions("analytics:read")),
    db: Session = Depends(get_db),
):
    result = autonomous_monitor.run_cycle(db, force_alert_check=force_alert)
    record_audit(db, "admin.automation_manual_cycle", "autonomous_monitor", None, user=user, details=result)
    db.commit()
    return {"status": autonomous_monitor.status(), "cycle_result": result}


@automation_router.post("/automation/toggle")
def toggle_automation(
    enabled: bool = Query(...),
    user: User = Depends(require_permissions("district:manage")),
    db: Session = Depends(get_db),
):
    autonomous_monitor.enabled = enabled
    record_audit(db, "admin.automation_toggled", "autonomous_monitor", None, user=user, details={"enabled": enabled})
    db.commit()
    return autonomous_monitor.status()


@automation_router.post("/users/create-staff", status_code=status.HTTP_201_CREATED)
def admin_create_staff_user(
    payload: CreateStaffUserRequest,
    user: User = Depends(require_permissions("users:manage")),
    db: Session = Depends(get_db),
):
    role = db.query(Role).filter(Role.name == payload.role_name).first()
    if not role:
        raise HTTPException(status_code=400, detail=f"Unknown role: {payload.role_name}")
    uname = payload.username.strip().lower()
    exists = db.query(User).filter(
        or_(User.username == uname, User.email == payload.email.lower(), User.phone_number == payload.phone_number)
    ).first()
    if exists:
        raise HTTPException(status_code=409, detail="Account with that username, email, or phone already exists.")

    district = db.query(District).filter(District.code == payload.district_code).first()
    now = utcnow()
    new_u = User(
        username=uname,
        email=payload.email.lower(),
        phone_number=payload.phone_number,
        password_hash=hash_password(payload.password),
        role_id=role.id,
        is_active=True,
        is_phone_verified=True,
        is_seeded_account=False,
    )
    db.add(new_u)
    db.flush()
    db.add(UserProfile(
        user_id=new_u.id,
        full_name=payload.full_name,
        preferred_language=payload.preferred_language,
        district_id=district.id if district else None,
        home_lat=district.center_lat if district else None,
        home_lng=district.center_lng if district else None,
        privacy_consent_at=now,
        location_consent_at=now,
    ))
    record_audit(db, "admin.staff_created", "user", new_u.id, user=user, details={"username": uname, "role": role.name})
    db.commit()
    return {"id": new_u.id, "username": new_u.username, "email": new_u.email, "role": role.name}


@automation_router.post("/ai-models/{model_id}/activate")
def activate_ai_model(
    model_id: str,
    user: User = Depends(require_permissions("ai:manage")),
    db: Session = Depends(get_db),
):
    m = db.query(AIModel).filter(AIModel.id == model_id).first()
    if not m:
        raise HTTPException(status_code=404, detail="AI model not found.")
    m.deployment_status = "active"
    record_audit(db, "ai.model_activated", "ai_model", m.id, user=user, details={"name": m.name, "version": m.version})
    db.commit()
    return {"id": m.id, "name": m.name, "deployment_status": m.deployment_status}


@automation_router.patch("/alerts/{alert_id}/status")
def override_alert_status(
    alert_id: str,
    payload: AlertStatusUpdateRequest,
    user: User = Depends(require_permissions("alerts:publish")),
    db: Session = Depends(get_db),
):
    a = db.query(EmergencyAlert).filter(EmergencyAlert.id == alert_id).first()
    if not a:
        raise HTTPException(status_code=404, detail="Alert not found.")
    a.status = payload.status
    record_audit(db, "alert.status_overridden", "emergency_alert", a.id, user=user, details={"status": payload.status})
    db.commit()
    return {"id": a.id, "status": a.status}


# ---- Emergency Help Messaging (Available to ALL 7 Roles) ----

@messages_router.get("")
def list_emergency_messages(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    role_name = user.role.name if user.role else ""
    is_authority = role_name in ("emergency_responder", "healthcare_facility", "police_officer", "district_admin", "system_admin")
    q = db.query(EmergencyMessage)
    if not is_authority:
        q = q.filter(EmergencyMessage.sender_user_id == user.id)
    rows = q.order_by(EmergencyMessage.created_at.desc()).limit(60).all()
    return [
        {
            "id": m.id,
            "sender_user_id": m.sender_user_id,
            "sender_name": m.sender_name,
            "sender_role": m.sender_role,
            "recipient_group": m.recipient_group,
            "hazard_type": m.hazard_type,
            "urgency": m.urgency,
            "message": m.message,
            "lat": m.lat,
            "lng": m.lng,
            "reply_text": m.reply_text,
            "replied_by_name": m.replied_by_name,
            "replied_at": m.replied_at.isoformat() if m.replied_at else None,
            "created_at": m.created_at.isoformat(),
        }
        for m in rows
    ]


@messages_router.post("", status_code=status.HTTP_201_CREATED)
def send_emergency_message(
    payload: EmergencyMessageCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    sender_name = user.profile.full_name if user.profile else (user.username or user.email)
    sender_role = user.role.name if user.role else "community_member"
    msg = EmergencyMessage(
        sender_user_id=user.id,
        sender_name=sender_name,
        sender_role=sender_role,
        recipient_group=payload.recipient_group,
        hazard_type=payload.hazard_type,
        urgency=payload.urgency,
        message=payload.message,
        lat=payload.lat,
        lng=payload.lng,
    )
    db.add(msg)
    db.flush()

    # Automatically push in-app notification to target responder/authority roles
    target_roles = {
        "responders": ["emergency_responder", "system_admin"],
        "police": ["police_officer", "district_admin", "system_admin"],
        "hospital": ["healthcare_facility", "emergency_responder", "system_admin"],
        "all_authorities": ["emergency_responder", "healthcare_facility", "police_officer", "district_admin", "system_admin"],
    }[payload.recipient_group]
    targets = (
        db.query(User)
        .join(Role, User.role_id == Role.id)
        .filter(Role.name.in_(target_roles), User.is_active.is_(True), User.deleted_at.is_(None))
        .all()
    )
    notify_specific_users(
        db,
        [t.id for t in targets],
        title=f"[{payload.urgency.upper()}] Help Message from {sender_name}",
        body=f"({payload.hazard_type.replace('_', ' ')}) {payload.message}",
        notification_type="emergency_message",
        payload={"message_id": msg.id, "hazard_type": payload.hazard_type, "urgency": payload.urgency},
    )
    record_audit(db, "message.sent", "emergency_message", msg.id, user=user, details={"urgency": payload.urgency, "hazard_type": payload.hazard_type})
    db.commit()
    db.refresh(msg)
    return {
        "id": msg.id,
        "sender_name": msg.sender_name,
        "recipient_group": msg.recipient_group,
        "hazard_type": msg.hazard_type,
        "urgency": msg.urgency,
        "message": msg.message,
        "created_at": msg.created_at.isoformat(),
    }


@messages_router.post("/{message_id}/reply")
def reply_emergency_message(
    message_id: str,
    payload: EmergencyMessageReply,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    role_name = user.role.name if user.role else ""
    if role_name not in ("emergency_responder", "healthcare_facility", "police_officer", "district_admin", "system_admin"):
        raise HTTPException(status_code=403, detail="Only responders and authorities can reply to emergency messages.")
    msg = db.query(EmergencyMessage).filter(EmergencyMessage.id == message_id).first()
    if not msg:
        raise HTTPException(status_code=404, detail="Message not found.")
    replier = user.profile.full_name if user.profile else (user.username or user.email)
    msg.reply_text = payload.reply_text
    msg.replied_by_name = f"{replier} ({user.role.display_name})"
    msg.replied_at = utcnow()

    notify_specific_users(
        db,
        [msg.sender_user_id],
        title=f"Reply from {replier}",
        body=payload.reply_text,
        notification_type="message_reply",
        payload={"message_id": msg.id},
    )
    record_audit(db, "message.replied", "emergency_message", msg.id, user=user)
    db.commit()
    return {"id": msg.id, "reply_text": msg.reply_text, "replied_by_name": msg.replied_by_name}
