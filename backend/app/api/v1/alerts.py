from datetime import timedelta
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, get_optional_user, record_audit, require_permissions
from app.core.security import utcnow
from app.integrations.notifications.hub import notification_hub
from app.models import AlertAcknowledgement, AlertTemplate, EmergencyAlert, User
from app.schemas.schemas import AlertAckRequest, AlertPublishRequest
from app.services.realtime import realtime_hub

router = APIRouter(prefix="/alerts", tags=["Alerts & Notifications"])


def _serialize_alert(a: EmergencyAlert, lang: str = "en", acked: bool = False) -> dict:
    tr = (a.translations or {}).get(lang, {})
    return {
        "id": a.id,
        "district_id": a.district_id,
        "issuing_authority": a.issuing_authority,
        "category": a.category,
        "risk_level": a.risk_level,
        "title": tr.get("title") or a.title,
        "message": tr.get("message") or a.message,
        "instructions": tr.get("instructions") or a.instructions,
        "translations": a.translations,
        "affected_locations": a.affected_locations,
        "channels": a.channels,
        "channel_delivery_report": a.channel_delivery_report,
        "status": a.status,
        "acknowledged": acked,
        "is_simulated": a.is_simulated,
        "issued_at": a.issued_at.isoformat(),
        "expires_at": a.expires_at.isoformat(),
    }


@router.get("")
def list_alerts(
    status_filter: Optional[str] = Query(default=None, alias="status"),
    category: Optional[str] = None,
    lang: str = Query(default="en"),
    user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    q = db.query(EmergencyAlert)
    if status_filter:
        q = q.filter(EmergencyAlert.status == status_filter)
    if category:
        q = q.filter(EmergencyAlert.category == category)
    rows = q.order_by(EmergencyAlert.issued_at.desc()).limit(50).all()

    acked_ids = set()
    if user:
        acks = db.query(AlertAcknowledgement).filter(AlertAcknowledgement.user_id == user.id).all()
        acked_ids = {a.alert_id for a in acks}

    return [_serialize_alert(a, lang=lang, acked=(a.id in acked_ids)) for a in rows]


@router.post("/publish", status_code=status.HTTP_201_CREATED)
def publish_alert(
    payload: AlertPublishRequest,
    user: User = Depends(require_permissions("alerts:publish")),
    db: Session = Depends(get_db),
):
    now = utcnow()
    delivery = notification_hub.dispatch_multichannel(
        title=payload.title,
        message=payload.message,
        channels=payload.channels,
        languages=list((payload.translations or {"en": {}}).keys()),
        simulate_failure_channel=payload.simulate_channel_failure,
    )
    authority_name = f"{user.profile.full_name} ({user.role.display_name})" if user.profile else user.role.display_name
    alert = EmergencyAlert(
        district_id=payload.district_id or (user.profile.district_id if user.profile else None),
        issued_by_user_id=user.id,
        issuing_authority=authority_name,
        category=payload.category,
        risk_level=payload.risk_level,
        title=payload.title,
        message=payload.message,
        instructions=payload.instructions,
        translations=payload.translations or {
            "en": {"title": payload.title, "message": payload.message, "instructions": payload.instructions}
        },
        affected_locations=payload.affected_locations,
        channels=payload.channels,
        channel_delivery_report=delivery,
        status="active",
        is_simulated=payload.is_simulated,
        issued_at=now,
        expires_at=now + timedelta(hours=payload.expires_in_hours),
    )
    db.add(alert)
    db.flush()
    from app.workers.autonomous_monitor import fan_out_alert_to_all_users
    notified_users = fan_out_alert_to_all_users(db, alert)
    record_audit(db, "alert.published", "emergency_alert", alert.id, user=user, details={"category": alert.category, "risk_level": alert.risk_level, "channels": alert.channels, "notified_users": notified_users})
    db.commit()
    db.refresh(alert)

    serialized = _serialize_alert(alert)
    serialized["notified_account_holders"] = notified_users
    realtime_hub.broadcast_sync("alert.published", serialized)
    return serialized


@router.post("/{alert_id}/acknowledge")
def acknowledge_alert(
    alert_id: str,
    payload: AlertAckRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    alert = db.query(EmergencyAlert).filter(EmergencyAlert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found.")
    existing = db.query(AlertAcknowledgement).filter(
        AlertAcknowledgement.alert_id == alert_id, AlertAcknowledgement.user_id == user.id
    ).first()
    if existing:
        existing.status = payload.status
        existing.acknowledged_at = utcnow()
    else:
        db.add(AlertAcknowledgement(alert_id=alert_id, user_id=user.id, status=payload.status))
    db.commit()
    return {"alert_id": alert_id, "status": payload.status}


@router.get("/templates")
def list_alert_templates(db: Session = Depends(get_db)):
    templates = db.query(AlertTemplate).filter(AlertTemplate.is_human_approved.is_(True)).all()
    return [
        {
            "id": t.id, "code": t.code, "hazard_type": t.hazard_type, "severity": t.severity,
            "titles_i18n": t.titles_i18n, "messages_i18n": t.messages_i18n,
            "instructions_i18n": t.instructions_i18n, "is_human_approved": t.is_human_approved,
        }
        for t in templates
    ]
