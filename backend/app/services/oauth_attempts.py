from datetime import UTC, datetime, timedelta
from hashlib import sha256
from hmac import compare_digest
from secrets import token_urlsafe

from fastapi import Request, Response
from jwt import InvalidTokenError
from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.permissions import Permission, has_permission
from app.models import User
from app.models.oauth_attempt import OAuthAttempt


def _cookie(provider: str) -> str:
    return f"erp_oauth_{provider}"


def _digest(value: str) -> str:
    return sha256(value.encode()).hexdigest()


def begin(db: Session, user: User, provider: str, response: Response) -> str:
    now = datetime.now(UTC)
    state = token_urlsafe(32)
    db.execute(delete(OAuthAttempt).where(OAuthAttempt.expires_at <= now))
    db.add(
        OAuthAttempt(
            id=_digest(state),
            provider=provider,
            user_id=user.id,
            password_version=_digest(user.password_hash),
            expires_at=now + timedelta(minutes=10),
        )
    )
    db.commit()
    response.set_cookie(
        _cookie(provider),
        state,
        max_age=600,
        path="/api/v1",
        secure=get_settings().app_env == "production",
        httponly=True,
        samesite="lax",
    )
    response.headers["Cache-Control"] = "no-store"
    return state


def consume(db: Session, provider: str, state: str, request: Request) -> User:
    cookie = request.cookies.get(_cookie(provider), "")
    if not state or len(state) > 100 or not compare_digest(state, cookie):
        raise InvalidTokenError("Autorização inválida")
    attempt = db.get(OAuthAttempt, _digest(state))
    if not attempt or attempt.provider != provider:
        raise InvalidTokenError("Autorização inválida")
    user = db.get(User, attempt.user_id)
    permission = (
        Permission.SETTINGS_MANAGE if provider == "drive" else Permission.INTEGRATION_CONFIG
    )
    valid = (
        user
        and user.active
        and has_permission(user.role, permission)
        and compare_digest(attempt.password_version, _digest(user.password_hash))
    )
    # Atomic deletion commits before exchanging a code; concurrent callbacks cannot reuse it.
    consumed = db.execute(
        delete(OAuthAttempt).where(
            OAuthAttempt.id == attempt.id, OAuthAttempt.expires_at > datetime.now(UTC)
        ),
        execution_options={"synchronize_session": False},
    ).rowcount
    db.commit()
    if not consumed or not valid:
        raise InvalidTokenError("Autorização expirada")
    return user
