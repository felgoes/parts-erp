from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import require_permission
from app.core.permissions import Permission
from app.db.session import get_db
from app.integrations.mercadolivre.client import MercadoLivreClient
from app.integrations.mercadolivre.ml_shipping import sync_seller_shipping_cost
from app.models import MarketplaceAccount, MarketplaceOrder, SalesInvoice, User
from app.schemas.invoice_financials import InvoiceFinancialsOut
from app.services.invoice_financials import financials_for_invoices

router = APIRouter(prefix="/invoices", tags=["Faturas de venda"])


@router.post("/{invoice_id}/financials/refresh", response_model=InvoiceFinancialsOut)
def refresh(
    invoice_id: str,
    db: Session = Depends(get_db),
    _: User = Depends(require_permission(Permission.INVOICE_READ)),
):
    invoice = db.get(SalesInvoice, invoice_id)
    if invoice is None:
        raise HTTPException(404, "Venda não encontrada.")
    orders = list(db.scalars(select(MarketplaceOrder).where(
        MarketplaceOrder.invoice_id == invoice_id, MarketplaceOrder.provider == "mercadolivre",
    )))
    if len(orders) > 1:
        raise HTTPException(409, "Mais de um pedido vinculado; conciliação necessária.")
    order = orders[0] if orders else None
    account = db.scalar(select(MarketplaceAccount).where(
        MarketplaceAccount.seller_id == order.seller_id,
        MarketplaceAccount.provider == "mercadolivre", MarketplaceAccount.active.is_(True),
    )) if order else None
    if order is None or account is None:
        raise HTTPException(409, "Não há conta Mercado Livre ativa vinculada a esta venda.")
    try:
        data = MercadoLivreClient(db, account).get(f"/orders/{order.external_order_id}")
        if (not isinstance(data, dict) or str(data.get("id")) != str(order.external_order_id)
                or str((data.get("seller") or {}).get("id")) != str(account.seller_id)):
            raise ValueError("Pedido não confirmado")
        keys = ("order_items", "payments", "total_amount", "paid_amount", "currency_id", "status", "pack_id")
        order.payload = {**(order.payload or {}), **{k: data.get(k) for k in keys},
                         "_erp_financial_synced_at": datetime.now(UTC).isoformat(),
                         "_erp_financial_sync_error": None}
        sync_seller_shipping_cost(db, order, account)
        db.commit()
    except Exception as exc:
        db.rollback()
        raise HTTPException(502, "Não foi possível atualizar os valores no Mercado Livre. Tente novamente.") from exc
    return financials_for_invoices(db, [invoice])[invoice.id]
