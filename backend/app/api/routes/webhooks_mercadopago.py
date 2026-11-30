import hashlib
import hmac
import logging

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.queue import get_queue_pool
from app.core.security import decrypt_secret
from app.db.session import get_db
from app.models import MercadoPagoConfig

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/webhooks", tags=["Webhooks"])


def _valid_signature(
    signature: str | None, request_id: str | None, data_id: str, secret: str
) -> bool:
    if not signature or not data_id or len(data_id) > 100:
        return False
    values = dict(
        item.split("=", 1) for item in signature.split(",") if "=" in item
    )
    ts, provided = values.get("ts"), values.get("v1")
    if not ts or not provided:
        return False
    manifest = f"id:{data_id};"
    if request_id:
        manifest += f"request-id:{request_id};"
    manifest += f"ts:{ts};"
    expected = hmac.new(secret.encode(), manifest.encode(), hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, provided)


@router.post("/mercadopago", status_code=202)
async def mercadopago_webhook(request: Request, db: Session = Depends(get_db)) -> dict[str, bool]:
    query_id = request.query_params.get("data.id", "")
    if int(request.headers.get("content-length") or 0) > 16_384:
        raise HTTPException(status_code=413, detail="Notificação muito grande")
    raw_body = await request.body()
    if len(raw_body) > 16_384:
        raise HTTPException(status_code=413, detail="Notificação muito grande")
    try:
        import json

        payload = json.loads(raw_body)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Notificação inválida") from exc
    if not isinstance(payload, dict):
        raise HTTPException(status_code=400, detail="Notificação inválida")
    if not query_id and isinstance(payload.get("data"), dict):
        query_id = str(payload["data"].get("id") or "")
    config = db.scalar(select(MercadoPagoConfig).limit(1))
    if not config or not config.encrypted_webhook_secret:
        raise HTTPException(status_code=503, detail="Webhook Mercado Pago ainda não configurado")
    secret = decrypt_secret(config.encrypted_webhook_secret)
    if not _valid_signature(
        request.headers.get("x-signature"),
        request.headers.get("x-request-id"),
        query_id,
        secret,
    ):
        raise HTTPException(status_code=401, detail="Assinatura inválida")
    if payload.get("type") not in {"payment", "payments"}:
        return {"accepted": True}
    if not query_id.isdigit():
        raise HTTPException(status_code=400, detail="Identificador de pagamento inválido")
    queue = await get_queue_pool()
    job = await queue.enqueue_job("sync_mp_payment", query_id)
    if job is None:
        return {"accepted": True}
    logger.info("mercadopago webhook accepted event=%s", str(payload.get("action", ""))[:60])
    return {"accepted": True}
