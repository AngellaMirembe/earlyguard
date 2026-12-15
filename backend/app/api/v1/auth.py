from datetime import timedelta
import uuid
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from app.core.config import get_settings
from app.core.database import get_db
from app.core.deps import enforce_rate_limit, get_current_user, get_user_permissions, record_audit
from app.core.security import (
    create_access_token, generate_otp_code, generate_refresh_token,
    hash_password, hash_token, utcnow, verify_password,
)
from app.models import District, OtpVerification, RefreshToken, Role, User, UserProfile
from app.schemas.schemas import (
    LoginRequest, OtpRequest, OtpVerifyRequest, PasswordForgotRequest,
    PasswordResetRequest, RefreshRequest, RegisterRequest,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])
settings = get_settings()


def _serialize_user(user: User) -> dict:
    perms = sorted(get_user_permissions(user))
    profile = user.profile
    moto = user.motorcycle
    return {
        "id": user.id,
        "username": user.username,
        "email": user.email,
        "phone_number": user.phone_number,
        "role": user.role.name if user.role else "community_member",
        "role_display": user.role.display_name if user.role else "Community Member",
        "permissions": perms,
        "is_phone_verified": user.is_phone_verified,
        "profile": {
            "full_name": profile.full_name if profile else "",
            "preferred_language": profile.preferred_language if profile else "en",
            "country_code": profile.country_code if profile else "UG",
            "timezone_name": profile.timezone_name if profile else "Africa/Kampala",
            "measurement_units": profile.measurement_units if profile else "metric",
            "district_id": profile.district_id if profile else None,
            "community_name": profile.community_name if profile else None,
            "home_lat": profile.home_lat if profile else None,
            "home_lng": profile.home_lng if profile else None,
            "location_consent_at": profile.location_consent_at.isoformat() if (profile and profile.location_consent_at) else None,
            "privacy_consent_at": profile.privacy_consent_at.isoformat() if (profile and profile.privacy_consent_at) else None,
            "high_contrast_mode": profile.high_contrast_mode if profile else False,
        },
        "motorcycle": {
            "plate_number": moto.plate_number,
            "make_model": moto.make_model,
            "color": moto.color,
            "sacco_stage": moto.sacco_stage,
            "crash_device_id": moto.crash_device_id,
            "crash_device_status": moto.crash_device_status,
            "crash_detection_enabled": moto.crash_detection_enabled,
            "cancel_window_seconds": moto.cancel_window_seconds,
        } if moto else None,
    }


def _issue_token_pair(db: Session, user: User, family_id: str | None = None) -> dict:
    perms = sorted(get_user_permissions(user))
    access_token = create_access_token(
        subject=user.id,
        role=user.role.name if user.role else "community_member",
        permissions=perms,
    )
    raw_refresh, refresh_hash = generate_refresh_token()
    fam = family_id or str(uuid.uuid4())
    rt = RefreshToken(
        user_id=user.id,
        token_hash=refresh_hash,
        family_id=fam,
        expires_at=utcnow() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
    )
    db.add(rt)
    return {
        "access_token": access_token,
        "refresh_token": raw_refresh,
        "token_type": "bearer",
        "expires_in_seconds": settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    }


@router.post("/register", status_code=status.HTTP_201_CREATED, dependencies=[Depends(enforce_rate_limit("auth", 60))])
def register(payload: RegisterRequest, request: Request, db: Session = Depends(get_db)):
    if not payload.privacy_accepted:
        raise HTTPException(status_code=400, detail="Privacy policy consent is required to register.")

    uname = (payload.username or payload.email.split("@")[0] + "@earlyguard").strip().lower()
    existing = db.query(User).filter(
        or_(
            User.email == payload.email.lower(),
            User.phone_number == payload.phone_number,
            User.username == uname,
        )
    ).first()
    if existing:
        raise HTTPException(status_code=409, detail="An account with this username, email, or phone number already exists.")

    role = db.query(Role).options(joinedload(Role.permissions)).filter(Role.name == payload.role).first()
    if not role:
        raise HTTPException(status_code=400, detail=f"Unknown role: {payload.role}")

    district = db.query(District).filter(District.code == payload.district_code).first() if payload.district_code else None
    now = utcnow()
    user = User(
        username=uname,
        email=payload.email.lower(),
        phone_number=payload.phone_number,
        password_hash=hash_password(payload.password),
        role_id=role.id,
        is_active=True,
        is_phone_verified=False,
        is_seeded_account=False,
    )
    db.add(user)
    db.flush()

    profile = UserProfile(
        user_id=user.id,
        full_name=payload.full_name,
        preferred_language=payload.preferred_language,
        country_code=payload.country_code,
        timezone_name=district.timezone_name if district else settings.DEFAULT_TIMEZONE,
        district_id=district.id if district else None,
        home_lat=district.center_lat if district else None,
        home_lng=district.center_lng if district else None,
        privacy_consent_at=now,
        location_consent_at=now if payload.location_consent else None,
    )
    db.add(profile)
    db.flush()

    user = db.query(User).options(
        joinedload(User.role).joinedload(Role.permissions),
        joinedload(User.profile),
        joinedload(User.motorcycle),
    ).filter(User.id == user.id).first()

    tokens = _issue_token_pair(db, user)
    record_audit(
        db, "auth.register", "user", user.id, user=user,
        ip_address=request.client.host if request.client else None,
        details={"role": payload.role, "username": uname},
    )
    db.commit()
    return {**tokens, "user": _serialize_user(user)}


@router.post("/login", dependencies=[Depends(enforce_rate_limit("auth", 60))])
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    ident = payload.identifier.strip()
    ident_lower = ident.lower()
    # Allow seamless login via username (admin@earlyguard), email (admin@earlyguard.org),
    # short handle (admin), or phone (+256...)
    candidates = {ident_lower, ident}
    if "@" not in ident_lower and not ident_lower.startswith("+"):
        candidates.add(f"{ident_lower}@earlyguard")
    if ident_lower.endswith("@earlyguar"):
        candidates.add(f"{ident_lower}d")

    user = (
        db.query(User)
        .options(
            joinedload(User.role).joinedload(Role.permissions),
            joinedload(User.profile),
            joinedload(User.motorcycle),
        )
        .filter(
            or_(
                User.email.in_(candidates),
                User.username.in_(candidates),
                User.phone_number == ident,
            ),
            User.deleted_at.is_(None),
        )
        .first()
    )
    if not user or not verify_password(payload.password, user.password_hash):
        record_audit(
            db, "auth.login_failed", "user", user.id if user else None,
            ip_address=request.client.host if request.client else None,
            details={"identifier": ident},
        )
        db.commit()
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials.")

    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is deactivated.")

    user.last_login_at = utcnow()
    tokens = _issue_token_pair(db, user)
    record_audit(
        db, "auth.login", "user", user.id, user=user,
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    return {**tokens, "user": _serialize_user(user)}


@router.post("/refresh", dependencies=[Depends(enforce_rate_limit("auth", 60))])
def refresh_tokens(payload: RefreshRequest, request: Request, db: Session = Depends(get_db)):
    token_hash = hash_token(payload.refresh_token)
    rt = db.query(RefreshToken).filter(RefreshToken.token_hash == token_hash).first()
    if not rt:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token.")

    now = utcnow()
    if rt.is_revoked:
        db.query(RefreshToken).filter(RefreshToken.family_id == rt.family_id).update({"is_revoked": True})
        record_audit(
            db, "auth.refresh_reuse_detected", "refresh_token", rt.id,
            ip_address=request.client.host if request.client else None,
            details={"family_id": rt.family_id, "user_id": rt.user_id},
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token reuse detected. Session family has been revoked for security.",
        )

    exp = rt.expires_at
    if exp.tzinfo is None:
        exp = exp.replace(tzinfo=now.tzinfo)
    if exp < now:
        rt.is_revoked = True
        db.commit()
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token has expired.")

    user = (
        db.query(User)
        .options(
            joinedload(User.role).joinedload(Role.permissions),
            joinedload(User.profile),
            joinedload(User.motorcycle),
        )
        .filter(User.id == rt.user_id, User.is_active.is_(True), User.deleted_at.is_(None))
        .first()
    )
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found or inactive.")

    rt.is_revoked = True
    tokens = _issue_token_pair(db, user, family_id=rt.family_id)
    rt.replaced_by_hash = hash_token(tokens["refresh_token"])
    db.commit()
    return {**tokens, "user": _serialize_user(user)}


@router.post("/logout")
def logout(payload: RefreshRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    token_hash = hash_token(payload.refresh_token)
    rt = db.query(RefreshToken).filter(RefreshToken.token_hash == token_hash, RefreshToken.user_id == user.id).first()
    if rt:
        db.query(RefreshToken).filter(RefreshToken.family_id == rt.family_id).update({"is_revoked": True})
    record_audit(db, "auth.logout", "user", user.id, user=user)
    db.commit()
    return {"status": "logged_out"}


@router.post("/otp/request", dependencies=[Depends(enforce_rate_limit("otp", 20))])
def request_otp(payload: OtpRequest, db: Session = Depends(get_db)):
    code = generate_otp_code()
    user = db.query(User).filter(User.phone_number == payload.phone_number).first()
    otp = OtpVerification(
        user_id=user.id if user else None,
        phone_number=payload.phone_number,
        purpose=payload.purpose,
        code_hash=hash_token(code),
        expires_at=utcnow() + timedelta(minutes=10),
    )
    db.add(otp)
    db.commit()
    resp = {
        "status": "otp_issued",
        "provider_mode": "local_adapter" if not settings.SMS_GATEWAY_URL else "sms_gateway",
        "expires_in_seconds": 600,
    }
    if settings.ENVIRONMENT != "production":
        resp["dev_otp_code"] = code
    return resp


@router.post("/otp/verify", dependencies=[Depends(enforce_rate_limit("otp", 25))])
def verify_otp(payload: OtpVerifyRequest, db: Session = Depends(get_db)):
    now = utcnow()
    rec = (
        db.query(OtpVerification)
        .filter(
            OtpVerification.phone_number == payload.phone_number,
            OtpVerification.purpose == payload.purpose,
            OtpVerification.code_hash == hash_token(payload.code),
            OtpVerification.is_used.is_(False),
        )
        .order_by(OtpVerification.created_at.desc())
        .first()
    )
    if not rec:
        raise HTTPException(status_code=400, detail="Invalid OTP code.")
    exp = rec.expires_at if rec.expires_at.tzinfo else rec.expires_at.replace(tzinfo=now.tzinfo)
    if exp < now:
        raise HTTPException(status_code=400, detail="OTP code has expired.")
    rec.is_used = True
    if rec.user_id and payload.purpose == "phone_verify":
        u = db.query(User).filter(User.id == rec.user_id).first()
        if u:
            u.is_phone_verified = True
    db.commit()
    return {"status": "verified", "phone_number": payload.phone_number}


@router.post("/password/forgot", dependencies=[Depends(enforce_rate_limit("otp", 20))])
def forgot_password(payload: PasswordForgotRequest, db: Session = Depends(get_db)):
    ident = payload.identifier.strip()
    user = db.query(User).filter(
        or_(User.email == ident.lower(), User.username == ident.lower(), User.phone_number == ident)
    ).first()
    if not user:
        return {"status": "if_account_exists_otp_sent"}
    code = generate_otp_code()
    db.add(OtpVerification(
        user_id=user.id, phone_number=user.phone_number, purpose="password_reset",
        code_hash=hash_token(code), expires_at=utcnow() + timedelta(minutes=15),
    ))
    record_audit(db, "auth.password_forgot", "user", user.id, user=user)
    db.commit()
    resp = {"status": "if_account_exists_otp_sent", "phone_number_masked": f"***{user.phone_number[-4:]}"}
    if settings.ENVIRONMENT != "production":
        resp["dev_reset_code"] = code
        resp["phone_number"] = user.phone_number
    return resp


@router.post("/password/reset", dependencies=[Depends(enforce_rate_limit("otp", 20))])
def reset_password(payload: PasswordResetRequest, db: Session = Depends(get_db)):
    now = utcnow()
    rec = (
        db.query(OtpVerification)
        .filter(
            OtpVerification.phone_number == payload.phone_number,
            OtpVerification.purpose == "password_reset",
            OtpVerification.code_hash == hash_token(payload.code),
            OtpVerification.is_used.is_(False),
        )
        .order_by(OtpVerification.created_at.desc())
        .first()
    )
    if not rec:
        raise HTTPException(status_code=400, detail="Invalid password reset code.")
    exp = rec.expires_at if rec.expires_at.tzinfo else rec.expires_at.replace(tzinfo=now.tzinfo)
    if exp < now:
        raise HTTPException(status_code=400, detail="Reset code has expired.")
    user = db.query(User).filter(User.id == rec.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="Account not found.")
    user.password_hash = hash_password(payload.new_password)
    rec.is_used = True
    db.query(RefreshToken).filter(RefreshToken.user_id == user.id).update({"is_revoked": True})
    record_audit(db, "auth.password_reset", "user", user.id, user=user)
    db.commit()
    return {"status": "password_reset_complete"}


@router.get("/me")
def get_me(user: User = Depends(get_current_user)):
    return _serialize_user(user)
