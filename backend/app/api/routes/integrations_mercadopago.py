import logging
from datetime import UTC, datetime, timedelta
from urllib.parse import urlparse

import jwt
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import RedirectResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import require_permission
from app.core.config import get_settings
from app.core.permissions import Permission
from app.core.queue import get_queue_pool
from app.core.security import decode_token, decrypt_secret, encrypt_secret
from app.db.session import get_db
from app.integrations.mercadopago.client import MercadoPagoClient, MercadoPagoError
from app.models import MercadoPagoAccount, MercadoPagoConfig, User
from app.schemas.mercadopago import (
    MercadoPagoConfigOut,
    MercadoPagoConfigUpdate,
    MercadoPagoStatus,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/integrations/mercadopago", tags=["Mercado Pago"])
def _config_out(config: MercadoPagoConfig | None) -> MercadoPagoConfigOut:
    settings = get_settings()
    return MercadoPagoConfigOut(
        client_id=config.client_id if config else "",
        client_secret_configured=bool(config.encrypted_client_secret) if config else False,
        webhook_secret_configured=bool(config.encrypted_webhook_secret) if config else False,
        redirect_uri=(config.redirect_uri if config else None)
        or f"{settings.frontend_url.rstrip('/')}/api/v1/integrations/mercadopago/callback",
    )


@router.get("/status", response_model=MercadoPagoStatus)
def status(
    db: Session = Depends(get_db),
    _: User = Depends(require_permission(Permission.INTEGRATION_STATUS)),
) -> MercadoPagoStatus:
    config = db.scalar(select(MercadoPagoConfig).limit(1))
    account = db.scalar(
        select(MercadoPagoAccount).where(MercadoPagoAccount.active.is_(True)).limit(1)
    )
    return MercadoPagoStatus(
        configured=bool(config and config.client_id and config.encrypted_client_secret),
        connected=account is not None,
        seller_id=account.seller_id if account else None,
        nickname=account.nickname if account else None,
        token_expires_at=account.token_expires_at if account else None,
        last_sync_at=account.last_sync_at if account else None,
    )


@router.get("/config", response_model=MercadoPagoConfigOut)
def get_config(
    db: Session = Depends(get_db),
    _: User = Depends(require_permission(Permission.INTEGRATION_CONFIG)),
) -> MercadoPagoConfigOut:
    return _config_out(db.scalar(select(MercadoPagoConfig).limit(1)))


@router.put("/config", response_model=MercadoPagoConfigOut)
def update_config(
    payload: MercadoPagoConfigUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_permission(Permission.INTEGRATION_CONFIG)),
) -> MercadoPagoConfigOut:
    settings = get_settings()
    parsed = urlparse(payload.redirect_uri.strip())
    if parsed.scheme not in {"http", "https"} or not parsed.netloc or parsed.fragment:
        raise HTTPException(status_code=422, detail="URL de retorno inválida")
    if settings.app_env == "production" and parsed.scheme != "https":
        raise HTTPException(status_code=422, detail="A URL de retorno precisa usar HTTPS")
    config = db.scalar(select(MercadoPagoConfig).limit(1)) or MercadoPagoConfig()
    config.client_id = payload.client_id.strip()
    config.redirect_uri = payload.redirect_uri.strip()
    if payload.client_secret:
        config.encrypted_client_secret = encrypt_secret(payload.client_secret)
    if payload.webhook_secret:
        config.encrypted_webhook_secret = encrypt_secret(payload.webhook_secret)
    db.add(config)
    db.commit()
    db.refresh(config)
    return _config_out(config)


@router.get("/connect")
def connect(
    db: Session = Depends(get_db),
    user: User = Depends(require_permission(Permission.INTEGRATION_CONFIG)),
) -> dict[str, str]:
    settings = get_settings()
    client = MercadoPagoClient(db)
    try:
        now = datetime.now(UTC)
        state = jwt.encode(
            {
                "sub": user.id,
                "type": "mp_oauth",
                "iat": now,
                "exp": now + timedelta(minutes=10),
            },
            settings.secret_key.get_secret_value(),
            algorithm="HS256",
        )
        return {"authorization_url": client.authorization_url(state)}
    except MercadoPagoError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.get("/callback")
async def callback(
    code: str | None = None,
    state: str = "",
    error: str | None = None,
    db: Session = Depends(get_db),
) -> RedirectResponse:
    settings = get_settings()
    result = "mercadopago_error=oauth"
    if code and not error:
        try:
            claims = decode_token(state)
            if claims.get("type") != "mp_oauth" or not claims.get("sub"):
                raise jwt.InvalidTokenError
            client = MercadoPagoClient(db)
            tokens = client.exchange_code(code)
            account_id = str(tokens.get("user_id") or "")
            if not account_id or not tokens.get("refresh_token"):
                raise MercadoPagoError("Autorização do Mercado Pago incompleta")
            temporary = MercadoPagoAccount(
                seller_id=account_id,
                encrypted_access_token=encrypt_secret(str(tokens["access_token"])),
                encrypted_refresh_token=encrypt_secret(str(tokens["refresh_token"])),
                token_expires_at=datetime.now(UTC)
                + timedelta(seconds=int(tokens.get("expires_in", 15552000)) - 120),
                active=True,
            )
            profile = MercadoPagoClient(db, temporary).get("/users/me")
            temporary.nickname = str(profile.get("nickname") or "")[:160] or None
            account = db.scalar(
                select(MercadoPagoAccount).where(MercadoPagoAccount.seller_id == account_id)
            )
            for previous in db.scalars(
                select(MercadoPagoAccount).where(MercadoPagoAccount.active.is_(True))
            ):
                if previous.seller_id != account_id:
                    previous.active = False
                    previous.encrypted_access_token = encrypt_secret("disconnected")
                    previous.encrypted_refresh_token = None
                    db.add(previous)
            if account:
                account.nickname = temporary.nickname
                account.encrypted_access_token = temporary.encrypted_access_token
                account.encrypted_refresh_token = temporary.encrypted_refresh_token
                account.token_expires_at = temporary.token_expires_at
                account.active = True
            else:
                account = temporary
                db.add(account)
            db.commit()
            try:
                queue = await get_queue_pool()
                await queue.enqueue_job("sync_mp_payments", 30)
            except Exception:
                logger.warning("OAuth concluído, mas a sincronização inicial não entrou na fila.")
            result = "mercadopago_connected=true"
        except (jwt.PyJWTError, KeyError, MercadoPagoError, ValueError):
            db.rollback()
    return RedirectResponse(f"{settings.frontend_url}/integrations?{result}")


@router.delete("/disconnect", status_code=204)
def disconnect(
    db: Session = Depends(get_db),
    _: User = Depends(require_permission(Permission.INTEGRATION_CONFIG)),
) -> None:
    account = db.scalar(select(MercadoPagoAccount).where(MercadoPagoAccount.active.is_(True)))
    if account:
        account.active = False
        account.encrypted_access_token = encrypt_secret("disconnected")
        account.encrypted_refresh_token = None
        db.add(account)
        db.commit()
