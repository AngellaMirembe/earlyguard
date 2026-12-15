from typing import Callable, Iterable, Optional
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
import jwt
from sqlalchemy.orm import Session, joinedload

from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import decode_access_token, rate_limiter
from app.models import AuditLog, Role, RolePermission, User

settings = get_settings()
bearer_scheme = HTTPBearer(auto_error=False)


def enforce_rate_limit(scope: str = "general", max_per_minute: Optional[int] = None) -> Callable:
    limit = max_per_minute or settings.RATE_LIMIT_REQUESTS_PER_MINUTE

    def _checker(request: Request) -> None:
        client_ip = request.client.host if request.client else "unknown"
        allowed, retry_after = rate_limiter.check(f"{scope}:{client_ip}", limit, 60)
        if not allowed:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Rate limit exceeded. Retry in {retry_after}s.",
                headers={"Retry-After": str(retry_after)},
            )

    return _checker


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if not credentials or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication credentials were not provided.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    try:
        payload = decode_access_token(credentials.credentials)
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Access token has expired.")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid access token.")

    user_id = payload.get("sub")
    user = (
        db.query(User)
        .options(
            joinedload(User.role).joinedload(Role.permissions).joinedload(RolePermission.permission),
            joinedload(User.profile),
            joinedload(User.motorcycle),
        )
        .filter(User.id == user_id, User.deleted_at.is_(None))
        .first()
    )
    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User account is inactive or missing.")
    return user


def get_optional_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> Optional[User]:
    if not credentials or not credentials.credentials:
        return None
    try:
        return get_current_user(credentials, db)
    except HTTPException:
        return None


def get_user_permissions(user: User) -> set[str]:
    if not user.role:
        return set()
    return {rp.permission.code for rp in user.role.permissions if rp.permission}


def require_roles(*allowed_roles: str) -> Callable:
    allowed = set(allowed_roles)

    def _checker(user: User = Depends(get_current_user)) -> User:
        role_name = user.role.name if user.role else ""
        if role_name not in allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{role_name}' is not authorized for this action. Required: {sorted(allowed)}.",
            )
        return user

    return _checker


def require_permissions(*required_perms: str) -> Callable:
    needed = set(required_perms)

    def _checker(user: User = Depends(get_current_user)) -> User:
        user_perms = get_user_permissions(user)
        if "system:all" in user_perms or needed.issubset(user_perms):
            return user
        missing = sorted(needed - user_perms)
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Missing required permissions: {missing}",
        )

    return _checker


def record_audit(
    db: Session,
    action: str,
    entity_type: str,
    entity_id: Optional[str] = None,
    user: Optional[User] = None,
    ip_address: Optional[str] = None,
    details: Optional[dict] = None,
) -> AuditLog:
    log = AuditLog(
        actor_user_id=user.id if user else None,
        actor_role=user.role.name if (user and user.role) else "anonymous",
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        ip_address=ip_address,
        details=details or {},
    )
    db.add(log)
    return log
