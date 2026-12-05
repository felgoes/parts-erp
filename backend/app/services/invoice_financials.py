"""Confirmed sale composition, distinct from released cash. Never infer missing charges."""
from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import InvoiceSource, InvoiceStatus, MarketplaceOrder, SalesInvoice
from app.schemas.invoice_financials import InvoiceFinancialsOut
from app.services.marketplace_costs import ZERO, _amount, costs_for_invoices, invoice_revenue


def _datetime(value):
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        return parsed.astimezone(UTC) if parsed.tzinfo else parsed.replace(tzinfo=UTC)
    except ValueError:
        return None


def financials_for_invoices(db: Session, invoices: list[SalesInvoice]) -> dict[str, InvoiceFinancialsOut]:
    costs = costs_for_invoices(db, invoices)
    rows = list(db.scalars(select(MarketplaceOrder).where(
        MarketplaceOrder.provider == "mercadolivre",
        MarketplaceOrder.invoice_id.in_([i.id for i in invoices]),
    ))) if invoices else []
    result = {}
    for invoice in invoices:
        f = InvoiceFinancialsOut(gross=invoice.total)
        result[invoice.id] = f
        if invoice.status == InvoiceStatus.cancelled:
            f.status = "cancelled"
            f.issues.append("Venda cancelada; o acerto de tarifas e estornos deve ser conferido na plataforma.")
            continue
        if invoice.source == InvoiceSource.manual:
            f.status = "manual"
            f.marketplace_fee = f.seller_shipping = f.deductions = ZERO
            f.net = invoice.total
            f.release_status = "manual"
            continue
        orders = [o for o in rows if o.invoice_id == invoice.id]
        if len(orders) != 1 or invoice.source != InvoiceSource.mercadolivre:
            f.issues.append("Valores da plataforma ainda não vinculados a esta venda.")
            continue
        order = orders[0]
        payload = order.payload if isinstance(order.payload, dict) else {}
        c = costs.get(invoice.id)
        if c is None:
            f.issues.append("Custos do Mercado Livre ainda não confirmados.")
            continue
        f.marketplace_fee = c.sale_fee if c.sale_fee_known else None
        f.seller_shipping = c.seller_shipping_cost if c.shipping_cost_known else None
        if not c.sale_fee_known:
            f.issues.append("Tarifa de venda ainda não confirmada.")
        if not c.shipping_cost_known:
            f.issues.append("Custo do envio por venda ainda não confirmado; não aplicamos rateio presumido.")
        if not c.financial_safe:
            f.issues.append("Pagamento, moeda ou estorno exige conciliação com a plataforma.")
        if c.platform_gross is not None and c.platform_gross != f.gross:
            f.issues.append("Valor do pedido diverge da fatura; confira na plataforma antes de considerar o líquido.")
        if invoice.status != InvoiceStatus.confirmed:
            f.issues.append("Venda ainda não confirmada.")
        payments = [p for p in (payload.get("payments") or []) if isinstance(p, dict) and p.get("status") == "approved"]
        payment_ids = [str(p.get("id")) for p in payments if p.get("id")]
        if len(payment_ids) != len(set(payment_ids)):
            f.issues.append("Pagamento repetido na resposta da plataforma.")
        paid = [_amount(p.get("total_paid_amount")) for p in payments]
        if paid and all(v is not None for v in paid):
            f.buyer_paid = sum(paid, ZERO)
        refunds = [_amount(p.get("transaction_amount_refunded")) for p in (payload.get("payments") or []) if isinstance(p, dict)]
        if refunds and all(v is not None for v in refunds):
            f.refund_amount = sum(refunds, ZERO)
        items = payload.get("order_items") or []
        originals = [_amount(i.get("gross_price")) for i in items if isinstance(i, dict)]
        if originals and len(originals) == len(items) and all(v is not None for v in originals):
            before = sum(originals, ZERO)
            if before >= f.gross:
                f.product_discount = before - f.gross
        f.synced_at = _datetime(payload.get("_erp_financial_synced_at")) or order.synchronized_at
        if f.synced_at and f.synced_at.tzinfo is None:
            f.synced_at = f.synced_at.replace(tzinfo=UTC)
        if not f.issues:
            revenue = invoice_revenue(invoice, c)
            if revenue.costs_complete:
                f.net = revenue.net.quantize(Decimal("0.01"))
                f.deductions = (f.marketplace_fee + f.seller_shipping).quantize(Decimal("0.01"))
                f.status = "complete"
        # Dates alone do not prove that money was actually released.
        release_states = [p.get("money_release_status") for p in payments]
        releases = [_datetime(p.get("money_release_date")) for p in payments]
        if releases and all(v is not None for v in releases):
            f.release_date = max(releases)
        if release_states and all(s == "released" for s in release_states):
            f.release_status = "released"
            f.released_amount = f.net
        elif any(s in {"pending", "on_hold", "unreleased"} for s in release_states):
            f.release_status = "pending"
    return result


def attach_invoice_financials(db: Session, outputs) -> None:
    if not outputs:
        return
    invoices = list(db.scalars(select(SalesInvoice).where(SalesInvoice.id.in_([o.id for o in outputs]))))
    financials = financials_for_invoices(db, invoices)
    for output in outputs:
        output.financials = financials.get(output.id)
