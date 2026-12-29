import logging
from datetime import UTC, datetime, timedelta

import jwt
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import JSONResponse, RedirectResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import require_permission
from app.core.config import get_settings
from app.core.permissions import Permission
from app.core.queue import get_queue_pool
from app.core.security import encrypt_secret
from app.db.session import get_db
from app.integrations.shopee.client import ShopeeClient, ShopeeError
from app.models import (
    MarketplaceAccount,
    ShopeeConfig,
    User,
)
from app.services import oauth_attempts
from app.schemas.common import (
    ShopeeConfigOut,
    ShopeeConfigUpdate,
    ShopeeStatus,
)

logger = logging.getLogger(__name__)

shopee_router = APIRouter(prefix="/integrations/shopee", tags=["Shopee"])


@shopee_router.get("/status", response_model=ShopeeStatus)
def shopee_status(
    db: Session = Depends(get_db),
    _: User = Depends(require_permission(Permission.INTEGRATION_STATUS)),
) -> ShopeeStatus:
    settings = get_settings()
    config = db.scalar(select(ShopeeConfig).limit(1))
    account = db.scalar(
        select(MarketplaceAccount)
        .where(
            MarketplaceAccount.provider == "shopee",
            MarketplaceAccount.active.is_(True),
        )
        .limit(1)
    )
    return ShopeeStatus(
        configured=bool(
            (config.partner_id if config else settings.shopee_partner_id)
            and (config.encrypted_partner_key if config else settings.shopee_partner_key)
        ),
        connected=account is not None,
        shop_id=account.seller_id if account else (config.shop_id if config else None),
        token_expires_at=account.token_expires_at if account else None,
    )


@shopee_router.get("/config", response_model=ShopeeConfigOut)
def shopee_config(
    db: Session = Depends(get_db),
    _: User = Depends(require_permission(Permission.INTEGRATION_CONFIG)),
) -> ShopeeConfigOut:
    settings = get_settings()
    config = db.scalar(select(ShopeeConfig).limit(1))
    return ShopeeConfigOut(
        partner_id=config.partner_id if config else settings.shopee_partner_id,
        partner_key_configured=bool(config.encrypted_partner_key)
        if config
        else bool(settings.shopee_partner_key),
        shop_id=config.shop_id if config else None,
        redirect_uri=(config.redirect_uri if config else None) or str(settings.shopee_redirect_uri),
        region=config.region if config else "BR",
        import_orders=config.import_orders if config else True,
        automatic_stock=config.automatic_stock if config else True,
        sync_documents=config.sync_documents if config else True,
    )


@shopee_router.put("/config", response_model=ShopeeConfigOut)
def update_shopee_config(
    payload: ShopeeConfigUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_permission(Permission.INTEGRATION_CONFIG)),
) -> ShopeeConfigOut:
    settings = get_settings()
    config = db.scalar(select(ShopeeConfig).limit(1)) or ShopeeConfig()
    config.partner_id = payload.partner_id.strip()
    if payload.partner_key:
        config.encrypted_partner_key = encrypt_secret(payload.partner_key)
    elif not config.encrypted_partner_key and settings.shopee_partner_key:
        config.encrypted_partner_key = encrypt_secret(
            settings.shopee_partner_key.get_secret_value()
        )
    config.shop_id = payload.shop_id.strip() if payload.shop_id else None
    config.redirect_uri = payload.redirect_uri.strip()
    config.region = payload.region.strip().upper()
    config.import_orders = payload.import_orders
    config.automatic_stock = payload.automatic_stock
    config.sync_documents = payload.sync_documents
    db.add(config)
    db.commit()
    return shopee_config(db, _)


@shopee_router.get("/connect")
def connect_shopee(
    db: Session = Depends(get_db),
    user: User = Depends(require_permission(Permission.INTEGRATION_CONFIG)),
) -> JSONResponse:
    settings = get_settings()
    config = db.scalar(select(ShopeeConfig).limit(1))
    partner_id = config.partner_id if config else settings.shopee_partner_id
    partner_key = config.encrypted_partner_key if config else settings.shopee_partner_key
    if not partner_id or not partner_key:
        raise HTTPException(status_code=503, detail="Credenciais da Shopee não configuradas")
    redirect_uri = (config.redirect_uri if config else None) or str(settings.shopee_redirect_uri)
    key = (
        partner_key.get_secret_value() if hasattr(partner_key, "get_secret_value") else partner_key
    )
    response = JSONResponse({})
    state = oauth_attempts.begin(db, user, "shopee", response)
    redirect_uri += ("&" if "?" in redirect_uri else "?") + "state=" + state
    response.body = JSONResponse({
        "authorization_url": ShopeeClient(partner_id, key).authorization_url(redirect_uri)
    }).body
    response.headers["content-length"] = str(len(response.body))
    return response


@shopee_router.get("/callback")
async def shopee_callback(
    request: Request,
    code: str,
    shop_id: str,
    state: str = "",
    db: Session = Depends(get_db),
) -> RedirectResponse:
    settings = get_settings()
    try:
        oauth_attempts.consume(db, "shopee", state, request)
        config = db.scalar(select(ShopeeConfig).limit(1))
        partner_id = config.partner_id if config else settings.shopee_partner_id
        encrypted_key = config.encrypted_partner_key if config else settings.shopee_partner_key
        key = (
            encrypted_key.get_secret_value()
            if hasattr(encrypted_key, "get_secret_value")
            else encrypted_key
        )
        if not partner_id or not key:
            raise ShopeeError("Shopee não configurada")
        tokens = ShopeeClient(partner_id, key).exchange_code(code, shop_id)
        account = db.scalar(
            select(MarketplaceAccount).where(
                MarketplaceAccount.provider == "shopee",
                MarketplaceAccount.seller_id == str(shop_id),
            )
        ) or MarketplaceAccount(provider="shopee", seller_id=str(shop_id))
        account.encrypted_access_token = encrypt_secret(tokens["access_token"])
        account.encrypted_refresh_token = (
            encrypt_secret(tokens["refresh_token"]) if tokens.get("refresh_token") else None
        )
        account.token_expires_at = datetime.now(UTC) + timedelta(
            seconds=int(tokens.get("expire_in", 14400)) - 120
        )
        account.active = True
        db.add(account)
        if config:
            config.shop_id = str(shop_id)
        db.commit()
        try:
            queue = await get_queue_pool()
            await queue.enqueue_job("sync_shopee_account", str(shop_id))
        except Exception:
            logger.warning("OAuth concluído, mas a sincronização inicial não entrou na fila.")
    except (jwt.PyJWTError, KeyError, ShopeeError, ValueError):
        response = RedirectResponse(f"{settings.frontend_url}/integrations?error=shopee_oauth")
        response.delete_cookie("erp_oauth_shopee", path="/api/v1")
        return response
    response = RedirectResponse(f"{settings.frontend_url}/integrations?shopee_connected=true")
    response.delete_cookie("erp_oauth_shopee", path="/api/v1")
    return response
