from datetime import UTC, date, datetime, time, timedelta, timezone

import jwt
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.api.deps import require_permission
from app.core.config import get_settings
from app.services.document_access import document_response
from app.core.permissions import Permission, has_permission
from app.db.session import get_db
from app.models import (
    AfterSaleCase,
    InvoiceDocument,
    MarketplaceAccount,
    MarketplaceOrder,
    MarketplaceOrderEvent,
    Product,
    SalesInvoice,
    User,
)
from app.schemas.common import (
    AfterSaleCaseOut,
    InvoiceCreate,
    InvoiceCustomerOut,
    InvoiceOut,
    InvoiceTrackingEventOut,
    InvoiceTrackingOut,
)
from app.services.after_sale import after_sales_for_invoices, invoice_after_sale
from app.services.invoice_financials import attach_invoice_financials
from app.services.invoice_tracking import attach_invoice_tracking, tracking_last_update
from app.services.shipping_route import build_shipping_route, shipping_route_synced
from app.services.tracking_destination import (
    tracking_destination_address,
    tracking_destination_locality,
)
from app.services.sales import cancel_invoice, confirm_invoice, create_invoice


def _locked_invoice(db: Session, invoice_id: str) -> SalesInvoice:
    """Carrega a fatura travando a linha.

    Confirmação e cancelamento mexem em estoque a partir de uma decisão tomada na leitura do
    status; sem a trava, dois pedidos simultâneos leem "rascunho" e tentam a mesma baixa. Em
    SQLite a trava é ignorada e quem protege é a chave de idempotência do movimento; em
    Postgres ela fecha a janela antes de qualquer escrita.
    """
    invoice = db.scalar(select(SalesInvoice).where(SalesInvoice.id == invoice_id).with_for_update())
    if not invoice:
        raise HTTPException(status_code=404, detail="Fatura não encontrada")
    return invoice


router = APIRouter(prefix="/invoices", tags=["Faturas de venda"])
BRAZIL_TZ = timezone(timedelta(hours=-3))


def _sync_marketplace_stock_for_invoice(db: Session, invoice: SalesInvoice) -> None:
    from app.services.product_channels import sync_product_stock_all

    product_ids = {item.product_id for item in invoice.items}
    for product_id in product_ids:
        product = db.get(Product, product_id)
        if product:
            try:
                sync_product_stock_all(db, product)
            except Exception:
                # A venda local não falha se o marketplace estiver temporariamente indisponível.
                db.rollback()


@router.get("", response_model=list[InvoiceOut])
def list_invoices(
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    db: Session = Depends(get_db),
    _: User = Depends(require_permission(Permission.INVOICE_READ)),
) -> list[InvoiceOut]:
    today = datetime.now(BRAZIL_TZ).date()
    start = start_date or today.replace(day=1)
    end = end_date or today
    if start > end:
        raise HTTPException(status_code=422, detail="A data inicial deve ser anterior à data final")
    if (end - start).days > 364:
        raise HTTPException(status_code=422, detail="O período máximo é de 365 dias")
    since = datetime.combine(start, time.min, BRAZIL_TZ).astimezone(UTC)
    until = datetime.combine(end + timedelta(days=1), time.min, BRAZIL_TZ).astimezone(UTC)
    invoice_date = func.coalesce(SalesInvoice.issued_at, SalesInvoice.created_at)
    query = (
        select(SalesInvoice)
        .options(
            selectinload(SalesInvoice.items),
            selectinload(SalesInvoice.documents),
            selectinload(SalesInvoice.customer),
        )
        .where(invoice_date >= since, invoice_date < until)
        .order_by(SalesInvoice.created_at.desc())
        .limit(200)
    )
    invoices = list(db.scalars(query))
    after_sales = after_sales_for_invoices(db, invoices)
    outputs = []
    for invoice in invoices:
        output = InvoiceOut.model_validate(invoice)
        output.after_sale = after_sales.get(invoice.id)
        outputs.append(output)
    attach_invoice_financials(db, outputs)
    attach_invoice_tracking(db, outputs)
    return outputs


@router.post("", response_model=InvoiceOut, status_code=201)
def add_invoice(
    payload: InvoiceCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_permission(Permission.INVOICE_CREATE)),
) -> SalesInvoice:
    invoice = create_invoice(db, payload)
    db.commit()
    db.refresh(invoice)
    return invoice


@router.get("/{invoice_id}", response_model=InvoiceOut)
def get_invoice(
    invoice_id: str,
    db: Session = Depends(get_db),
    _: User = Depends(require_permission(Permission.INVOICE_READ)),
) -> InvoiceOut:
    invoice = db.scalar(
        select(SalesInvoice)
        .options(
            selectinload(SalesInvoice.items),
            selectinload(SalesInvoice.documents),
            selectinload(SalesInvoice.customer),
        )
        .where(SalesInvoice.id == invoice_id)
    )
    if not invoice:
        raise HTTPException(status_code=404, detail="Fatura não encontrada")
    result = InvoiceOut.model_validate(invoice)
    if invoice.customer:
        result.customer = InvoiceCustomerOut(
            name=invoice.customer.name,
            document=invoice.customer.document,
            email=invoice.customer.email,
            phone=invoice.customer.phone,
        )
    if invoice.marketplace_order_id:
        order = db.scalar(
            select(MarketplaceOrder).where(
                MarketplaceOrder.provider == "mercadolivre",
                MarketplaceOrder.external_order_id == invoice.marketplace_order_id,
            )
        )
        if order:
            result.after_sale = invoice_after_sale(order, invoice.total)
            if result.after_sale:
                return_cases = list(
                    db.scalars(
                        select(AfterSaleCase)
                        .options(
                            selectinload(AfterSaleCase.items),
                            selectinload(AfterSaleCase.events),
                        )
                        .where(AfterSaleCase.invoice_id == invoice.id)
                        .order_by(AfterSaleCase.created_at.desc())
                    )
                )
                result.after_sale.cases = [
                    AfterSaleCaseOut.model_validate(case) for case in return_cases
                ]
                result.after_sale.history = [
                    InvoiceTrackingEventOut(
                        status=event.status,
                        detail=event.detail,
                        created_at=event.created_at,
                    )
                    for event in db.scalars(
                        select(MarketplaceOrderEvent)
                        .where(
                            MarketplaceOrderEvent.order_id == order.id,
                            MarketplaceOrderEvent.event_type == "after_sale",
                        )
                        .order_by(MarketplaceOrderEvent.created_at.asc())
                    )
                ] or result.after_sale.history
            if order.shipment_id:
                account = db.scalar(
                    select(MarketplaceAccount).where(
                        MarketplaceAccount.provider == "mercadolivre",
                        MarketplaceAccount.seller_id == order.seller_id,
                        MarketplaceAccount.active.is_(True),
                    )
                )
                if account:
                    try:
                        from app.integrations.mercadolivre.sync import (
                            sync_shipping_history,
                            sync_shipping_status,
                        )

                        if shipping_route_synced(order):
                            sync_shipping_history(db, order, account)
                        else:
                            sync_shipping_status(db, order, account)
                            db.commit()
                    except Exception:
                        # A detail screen must remain available if ML is temporarily offline.
                        db.rollback()
            events = db.scalars(
                select(MarketplaceOrderEvent)
                .where(MarketplaceOrderEvent.order_id == order.id)
                .where(MarketplaceOrderEvent.event_type == "shipment_status")
                .order_by(MarketplaceOrderEvent.created_at.asc())
            )
            event_list = list(events)
            last_update, last_update_source = tracking_last_update(order, event_list)
            result.tracking = InvoiceTrackingOut(
                shipment_id=order.shipment_id,
                destination_address=tracking_destination_address(order),
                destination_locality=tracking_destination_locality(order),
                shipping_route=build_shipping_route(order, event_list),
                status=order.status,
                shipping_status=order.shipping_status,
                shipping_substatus=order.shipping_substatus,
                label_status=order.label_status,
                last_update=last_update,
                last_update_source=last_update_source,
                history=[
                    InvoiceTrackingEventOut(
                        status=event.status,
                        detail=event.detail,
                        created_at=event.created_at,
                    )
                    for event in event_list
                ],
            )
    attach_invoice_financials(db, [result])
    return result


@router.post("/{invoice_id}/confirm", response_model=InvoiceOut)
def confirm(
    invoice_id: str,
    db: Session = Depends(get_db),
    _: User = Depends(require_permission(Permission.INVOICE_CONFIRM)),
) -> SalesInvoice:
    invoice = _locked_invoice(db, invoice_id)
    if not invoice:
        raise HTTPException(status_code=404, detail="Fatura não encontrada")
    confirm_invoice(db, invoice)
    db.commit()
    db.refresh(invoice)
    _sync_marketplace_stock_for_invoice(db, invoice)
    return invoice


@router.post("/{invoice_id}/cancel", response_model=InvoiceOut)
def cancel(
    invoice_id: str,
    db: Session = Depends(get_db),
    _: User = Depends(require_permission(Permission.INVOICE_CANCEL)),
) -> SalesInvoice:
    invoice = _locked_invoice(db, invoice_id)
    if not invoice:
        raise HTTPException(status_code=404, detail="Fatura não encontrada")
    cancel_invoice(db, invoice)
    db.commit()
    db.refresh(invoice)
    _sync_marketplace_stock_for_invoice(db, invoice)
    return invoice


@router.get("/documents/browser-url")
def create_document_browser_url(
    invoice_id: str,
    document_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission(Permission.INVOICE_READ)),
) -> dict[str, str]:
    document = db.scalar(
        select(InvoiceDocument).where(
            InvoiceDocument.id == document_id, InvoiceDocument.invoice_id == invoice_id
        )
    )
    if not document:
        raise HTTPException(status_code=404, detail="Documento não encontrado")
    now = datetime.now(UTC)
    token = jwt.encode(
        {
            "invoice_id": invoice_id,
            "document_id": document_id,
            "type": "document_view",
            "sub": user.id,
            "iat": now,
            "exp": now + timedelta(minutes=5),
        },
        get_settings().secret_key.get_secret_value(),
        algorithm="HS256",
    )
    return {"url": f"/api/v1/invoices/documents/public/{token}"}


@router.get("/documents/public/{token}")
def open_document_in_browser(token: str, db: Session = Depends(get_db)) -> FileResponse:
    try:
        payload = jwt.decode(
            token, get_settings().secret_key.get_secret_value(), algorithms=["HS256"],
            options={"require": ["exp", "iat", "sub"]}
        )
        user = db.get(User, payload["sub"])
        if payload.get("type") != "document_view" or not user or not user.active or not has_permission(user.role, Permission.INVOICE_READ):
            raise ValueError("token inválido")
    except Exception as error:
        raise HTTPException(status_code=401, detail="Link do documento expirado") from error
    document = db.scalar(
        select(InvoiceDocument).where(
            InvoiceDocument.id == payload.get("document_id"),
            InvoiceDocument.invoice_id == payload.get("invoice_id"),
        )
    )
    if not document:
        raise HTTPException(status_code=404, detail="Documento não encontrado")
    media_type = (
        "application/pdf" if document.document_type in {"pdf", "label_pdf"} else "application/xml"
    )
    return document_response(document.storage_path, document.filename, media_type, inline=True)


@router.get("/{invoice_id}/documents/{document_id}")
def download_document(
    invoice_id: str,
    document_id: str,
    db: Session = Depends(get_db),
    _: User = Depends(require_permission(Permission.INVOICE_READ)),
) -> FileResponse:
    document = db.scalar(
        select(InvoiceDocument).where(
            InvoiceDocument.id == document_id, InvoiceDocument.invoice_id == invoice_id
        )
    )
    if not document:
        raise HTTPException(status_code=404, detail="Documento não encontrado")
    media_type = (
        "application/pdf" if document.document_type in {"pdf", "label_pdf"} else "application/xml"
    )
    return document_response(document.storage_path, document.filename, media_type)
