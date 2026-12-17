from datetime import UTC, datetime, timedelta

import httpx
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.integrations.mercadolivre import ml_support
from app.integrations.mercadolivre.client import MercadoLivreClient, MercadoLivreError
from app.integrations.mercadolivre.ml_fiscal import (
    automate_order_documents,
)
from app.integrations.mercadolivre.ml_order_invoices import sync_order_invoice
from app.integrations.mercadolivre.ml_order_logistics import LOGISTICS_KEY, REPLAY_KEY, line_origins
from app.integrations.mercadolivre.ml_shipping import sync_shipping_history, sync_shipping_status
from app.integrations.mercadolivre.ml_support import (
    ORDER_RESOURCE,
    _account,
    _parse_event_datetime,
    is_cancelled,
    order_shipment_ids,
)
from app.models import MarketplaceOrder, MarketplaceOrderEvent
from app.services.push_notifications import (
    enqueue_order_status_notification,
    enqueue_sale_notification,
)


def _lock_order(db: Session, record: MarketplaceOrder) -> None:
    # SQLite does not acquire a row lock with SELECT FOR UPDATE.
    db.execute(update(MarketplaceOrder).where(MarketplaceOrder.id == record.id).values(
        sync_status=MarketplaceOrder.sync_status,
    ))
    db.refresh(record)


def _newer_provider_update(record: MarketplaceOrder, updated_at: datetime | None) -> bool:
    saved = _parse_event_datetime(str((record.payload or {}).get("_erp_source_updated_at") or ""))
    return bool(saved and updated_at and saved > updated_at)


def sync_order(
    db: Session, seller_id: str, resource: str, *, historical: bool = False,
) -> MarketplaceOrder:
    match = ORDER_RESOURCE.fullmatch(resource)
    if not match:
        raise MercadoLivreError("Recurso de pedido inválido")
    order_id = match.group("id")
    account = _account(db, seller_id)
    client = MercadoLivreClient(db, account)
    order = client.get(f"/orders/{order_id}")
    if not isinstance(order, dict) or str(order.get("seller", {}).get("id")) != seller_id:
        raise MercadoLivreError("Pedido não pertence à conta conectada")

    # Horários da plataforma são a fonte de verdade do pedido. O horário de
    # sincronização do ERP continua separado em synchronized_at.
    source_created_at = _parse_event_datetime(str(order.get("date_created") or ""))
    source_updated_at = _parse_event_datetime(str(order.get("last_updated") or ""))

    query = select(MarketplaceOrder).where(
        MarketplaceOrder.provider == "mercadolivre",
        MarketplaceOrder.external_order_id == order_id,
    )
    record = db.scalar(query)
    if record is None:
        try:
            with db.begin_nested():
                record = MarketplaceOrder(
                    provider="mercadolivre", external_order_id=order_id, seller_id=seller_id,
                    status=str(order.get("status", "unknown")), payload=order,
                )
                db.add(record)
                db.flush()
        except IntegrityError:
            record = db.scalar(query)
            if record is None:
                raise
    if record.seller_id != seller_id:
        raise MercadoLivreError("Pedido já vinculado a outra conta.")
    _lock_order(db, record)
    if _newer_provider_update(record, source_updated_at):
        db.commit()
        return record
    previous_status = record.status
    previous_shipping_status = record.shipping_status
    previous_shipping_substatus = record.shipping_substatus
    previous_invoice_id = record.invoice_id
    previous_payload = record.payload or {}
    record.status = str(order.get("status", "unknown"))
    record.payload = {
        **order,
        **{key: value for key, value in previous_payload.items() if key.startswith("_erp_")},
    }
    if historical:
        record.payload = {**record.payload, REPLAY_KEY: True}
    if source_created_at:
        record.created_at = source_created_at
    if source_updated_at:
        record.payload = {
            **(record.payload or {}),
            "_erp_source_updated_at": source_updated_at.isoformat(),
        }
    has_event = db.scalar(
        select(MarketplaceOrderEvent.id).where(MarketplaceOrderEvent.order_id == record.id).limit(1)
    )
    if previous_status != record.status or not has_event:
        db.add(
            MarketplaceOrderEvent(
                order_id=record.id,
                event_type="order_status",
                status=record.status,
                detail=str(order.get("status_detail") or "")[:255] or None,
                payload={
                    "status": record.status,
                    "status_detail": order.get("status_detail"),
                    "cancel_detail": order.get("cancel_detail"),
                    "order_request": order.get("order_request"),
                    "source_updated_at": source_updated_at.isoformat()
                    if source_updated_at
                    else None,
                },
                created_at=source_updated_at or source_created_at or datetime.now(UTC),
            )
        )
    has_after_sale_event = db.scalar(
        select(MarketplaceOrderEvent.id)
        .where(
            MarketplaceOrderEvent.order_id == record.id,
            MarketplaceOrderEvent.event_type == "after_sale",
        )
        .limit(1)
    )
    if is_cancelled(order) and (previous_status != record.status or not has_after_sale_event):
        cancel_detail = order.get("cancel_detail")
        cancel_detail = cancel_detail if isinstance(cancel_detail, dict) else {}
        reason = str(
            cancel_detail.get("description")
            or cancel_detail.get("reason")
            or order.get("status_detail")
            or "Pedido cancelado no Mercado Livre"
        )[:500]
        db.add(
            MarketplaceOrderEvent(
                order_id=record.id,
                event_type="after_sale",
                status="cancelled",
                detail=reason,
                payload={
                    "kind": "cancellation",
                    "status": "cancelled",
                    "reason": reason,
                    "requested_by": cancel_detail.get("requested_by"),
                },
                created_at=(
                    _parse_event_datetime(
                        str(order.get("date_closed") or order.get("last_updated") or "")
                    )
                    or datetime.now(UTC)
                ),
            )
        )
    # Commit the provider order before resolving stock and commercial effects.
    record.sync_status = "pending"
    record.sync_error = None
    db.commit()
    shipment_details = None
    shipping_error = None
    try:
        shipment_ids = order_shipment_ids(client, order_id, order)
    except httpx.RequestError:
        shipment_ids = []
    if not shipment_ids:
        shipment_ids = list((record.payload or {}).get(LOGISTICS_KEY) or {})
    if not shipment_ids and record.shipment_id:
        shipment_ids = [record.shipment_id]
    if shipment_ids:
        record.shipment_id = shipment_ids[0]
        try:
            shipment_details = sync_shipping_status(db, record, account, history=False)
        except (MercadoLivreError, httpx.RequestError) as exc:
            shipping_error = f"Falha ao atualizar rastreio: {exc}"[:1000]
    record.payload = {**(record.payload or {}), "_erp_tracking_error": shipping_error}
    origins = line_origins(client, record, order, shipment_ids, shipment_details)
    db.commit()

    config = ml_support._automation_config(db)
    try:
        _lock_order(db, record)
        if _newer_provider_update(record, source_updated_at):
            db.commit()
            return record
        if historical and set(origins or []) != {"full"}:
            raise MercadoLivreError("A recuperação automática exige logística Full confirmada para todas as linhas.")
        invoice = sync_order_invoice(
            db, record, order, account.id, origins,
            import_orders=config.import_orders if config else True,
            automatic_stock=config.automatic_stock if config else True,
        )
        if invoice is not None and source_created_at:
            invoice.issued_at = source_created_at
        record.sync_status = "synced"
        record.sync_error = None
        record.synchronized_at = datetime.now(UTC)
        db.commit()
    except Exception as exc:
        db.rollback()
        persisted = db.scalar(
            select(MarketplaceOrder).where(
                MarketplaceOrder.provider == "mercadolivre",
                MarketplaceOrder.external_order_id == order_id,
            )
        )
        if persisted:
            persisted.sync_status = "error"
            persisted.sync_error = (shipping_error or str(exc))[:1000]
            persisted.synchronized_at = datetime.now(UTC)
            db.commit()
            return persisted
        raise

    db.refresh(record)
    if shipment_details is not None:
        try:
            sync_shipping_history(db, record, account)
        except httpx.RequestError:
            db.rollback()
            record.payload = {
                **(record.payload or {}), "_erp_tracking_error": "Histórico de rastreio indisponível.",
            }
            db.commit()
    replay = bool((record.payload or {}).get(REPLAY_KEY))
    if not replay:
        enqueue_order_status_notification(
            db, record, previous_status, previous_shipping_status, previous_shipping_substatus
        )
        if record.invoice_id and not previous_invoice_id:
            enqueue_sale_notification(db, record)
    sync_documents = config.sync_documents if config else True
    if record.invoice_id and sync_documents:
        return automate_order_documents(db, record, account)
    return record


def retry_due_orders(db: Session) -> int:
    cutoff = datetime.now(UTC) - timedelta(minutes=5)
    orders = list(
        db.scalars(
            select(MarketplaceOrder)
            .where(
                MarketplaceOrder.provider == "mercadolivre",
                (MarketplaceOrder.sync_status == "error")
                | MarketplaceOrder.payload["_erp_tracking_error"].as_string().is_not(None),
                MarketplaceOrder.updated_at <= cutoff,
            )
            .order_by(MarketplaceOrder.updated_at, MarketplaceOrder.id)
            .limit(10)
        )
    )
    for order in orders:
        try:
            sync_order(db, order.seller_id, f"/orders/{order.external_order_id}")
        except (MercadoLivreError, httpx.RequestError):
            # One unavailable marketplace order must not block retries for the rest.
            continue
    return len(orders)
