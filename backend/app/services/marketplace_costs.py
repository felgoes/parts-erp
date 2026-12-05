from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import InvoiceSource, MarketplaceOrder, SalesInvoice

ZERO = Decimal("0")


@dataclass(frozen=True)
class MarketplaceOrderCosts:
    sale_fee: Decimal
    seller_shipping_cost: Decimal
    sale_fee_known: bool
    shipping_cost_known: bool
    financial_safe: bool = True
    platform_gross: Decimal | None = None

    @property
    def complete(self) -> bool:
        return self.sale_fee_known and self.shipping_cost_known and self.financial_safe


@dataclass(frozen=True)
class InvoiceRevenue:
    gross: Decimal
    marketplace_fee: Decimal
    seller_shipping: Decimal
    net: Decimal
    costs_complete: bool


@dataclass
class RevenueTotals:
    gross: Decimal = ZERO
    marketplace_fees: Decimal = ZERO
    seller_shipping: Decimal = ZERO
    net: Decimal = ZERO
    costs_pending: int = 0

    def add(self, revenue: InvoiceRevenue) -> None:
        self.gross += revenue.gross
        self.marketplace_fees += revenue.marketplace_fee
        self.seller_shipping += revenue.seller_shipping
        self.net += revenue.net
        if not revenue.costs_complete:
            self.costs_pending += 1


def _amount(value: Any) -> Decimal | None:
    if value is None or value == "":
        return None
    try:
        if isinstance(value, bool):
            return None
        amount = Decimal(str(value).replace(",", "."))
        return amount if amount.is_finite() and amount >= ZERO else None
    except (InvalidOperation, ValueError):
        return None


def _sale_fee(payload: dict[str, Any]) -> tuple[Decimal, bool]:
    items = payload.get("order_items")
    if isinstance(items, list) and items:
        values = []
        for item in items:
            if not isinstance(item, dict):
                break
            fee, quantity = _amount(item.get("sale_fee")), _amount(item.get("quantity"))
            if fee is None or quantity is None or quantity <= ZERO or quantity != quantity.to_integral_value():
                break
            values.append(fee * quantity)
        if len(values) == len(items):
            return sum(values, ZERO), True

    # Alguns pedidos antigos não repetem sale_fee por item, mas trazem a
    # tarifa consolidada no pagamento. O valor já inclui custo fixo e parcelamento.
    payments = payload.get("payments")
    if isinstance(payments, list) and payments:
        values = [
            _amount(payment.get("marketplace_fee"))
            for payment in payments
            if isinstance(payment, dict) and payment.get("status") == "approved"
        ]
        if values and all(value is not None for value in values):
            total = sum((value for value in values if value is not None), ZERO)
            if total > ZERO:
                return total, True
    return ZERO, False


def marketplace_order_costs(
    order: MarketplaceOrder, shipment_order_count: int = 1
) -> MarketplaceOrderCosts:
    payload = order.payload if isinstance(order.payload, dict) else {}
    sale_fee, sale_fee_known = _sale_fee(payload)
    shipment_cost = _amount(payload.get("_erp_seller_shipping_cost"))
    shipping_cost = shipment_cost if shipment_cost is not None else ZERO
    allocation = payload.get("_erp_shipping_order_ids")
    single_order = not payload.get("pack_id") or allocation == [str(order.external_order_id)]
    shipping_cost_known = bool(
        payload.get("_erp_shipping_cost_synced_at") and shipment_cost is not None
        and not payload.get("_erp_shipping_cost_error")
        and shipment_order_count == 1 and single_order
    )
    payments = [p for p in (payload.get("payments") or []) if isinstance(p, dict)]
    refunded = any(
        p.get("status") in {"refunded", "charged_back", "in_mediation"}
        or (_amount(p.get("transaction_amount_refunded")) or ZERO) > ZERO
        for p in payments
    )
    platform_gross = _amount(payload.get("total_amount"))
    payment_ids = [str(p.get("id")) for p in payments if p.get("id")]
    financial_safe = (
        len(payment_ids) == len(set(payment_ids))
        and all(p.get("currency_id", "BRL") == "BRL" for p in payments)
        and not refunded and payload.get("currency_id", "BRL") == "BRL"
        and str(payload.get("status") or order.status) == "paid"
        and not payload.get("_erp_financial_sync_error")
    )
    return MarketplaceOrderCosts(
        sale_fee=sale_fee,
        seller_shipping_cost=shipping_cost,
        sale_fee_known=sale_fee_known,
        shipping_cost_known=shipping_cost_known,
        financial_safe=financial_safe,
        platform_gross=platform_gross,
    )


def costs_for_invoices(
    db: Session, invoices: list[SalesInvoice]
) -> dict[str, MarketplaceOrderCosts]:
    invoice_ids = [invoice.id for invoice in invoices]
    if not invoice_ids:
        return {}
    orders = list(
        db.scalars(
            select(MarketplaceOrder).where(
                MarketplaceOrder.provider == "mercadolivre",
                MarketplaceOrder.invoice_id.in_(invoice_ids),
            )
        )
    )
    shipment_ids = {order.shipment_id for order in orders if order.shipment_id}
    shipment_counts: dict[str, int] = {}
    if shipment_ids:
        shipment_orders = db.scalars(
            select(MarketplaceOrder).where(
                MarketplaceOrder.provider == "mercadolivre",
                MarketplaceOrder.shipment_id.in_(shipment_ids),
            )
        )
        for order in shipment_orders:
            if order.shipment_id:
                shipment_counts[order.shipment_id] = (
                    shipment_counts.get(order.shipment_id, 0) + 1
                )
    return {
        str(order.invoice_id): marketplace_order_costs(
            order,
            shipment_counts.get(order.shipment_id or "", 1),
        )
        for order in orders
        if order.invoice_id
    }


def invoice_revenue(
    invoice: SalesInvoice, order_costs: MarketplaceOrderCosts | None
) -> InvoiceRevenue:
    gross = Decimal(invoice.total)
    if invoice.source != InvoiceSource.mercadolivre:
        return InvoiceRevenue(
            gross=gross,
            marketplace_fee=ZERO,
            seller_shipping=ZERO,
            net=gross,
            costs_complete=True,
        )
    if order_costs is None:
        return InvoiceRevenue(
            gross=gross,
            marketplace_fee=ZERO,
            seller_shipping=ZERO,
            net=gross,
            costs_complete=False,
        )
    fee = order_costs.sale_fee if order_costs.sale_fee_known else ZERO
    shipping = order_costs.seller_shipping_cost if order_costs.shipping_cost_known else ZERO
    return InvoiceRevenue(
        gross=gross,
        marketplace_fee=fee,
        seller_shipping=shipping,
        net=gross - fee - shipping,
        costs_complete=(order_costs.complete and (
            order_costs.platform_gross is None or order_costs.platform_gross == gross
        )),
    )


def revenue_by_invoice(
    db: Session, invoices: list[SalesInvoice]
) -> dict[str, InvoiceRevenue]:
    costs = costs_for_invoices(db, invoices)
    return {
        invoice.id: invoice_revenue(invoice, costs.get(invoice.id))
        for invoice in invoices
    }


def revenue_totals(revenues: list[InvoiceRevenue]) -> RevenueTotals:
    totals = RevenueTotals()
    for revenue in revenues:
        totals.add(revenue)
    return totals


def shipping_cost_synced_at(order: MarketplaceOrder) -> datetime | None:
    payload = order.payload if isinstance(order.payload, dict) else {}
    value = payload.get("_erp_shipping_cost_synced_at")
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed.replace(tzinfo=UTC) if parsed.tzinfo is None else parsed.astimezone(UTC)
