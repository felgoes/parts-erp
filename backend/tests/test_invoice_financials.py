from datetime import UTC, date, datetime
from decimal import Decimal

import pytest

from app.models import InvoiceSource, InvoiceStatus, MarketplaceOrder, SalesInvoice
from app.services.invoice_financials import financials_for_invoices
from app.services.marketplace_costs import marketplace_order_costs
from app.api.routes.dashboard import summary
from app.api.routes.invoices import list_invoices, get_invoice


def sale(db, suffix="1", **overrides):
    payload = {
        "status": "paid", "currency_id": "BRL", "total_amount": "137.40",
        "order_items": [{"quantity": 1, "unit_price": "137.40", "sale_fee": "23.36", "gross_price": "137.40"}],
        "payments": [{"id": "QA-PAY-" + suffix, "status": "approved", "total_paid_amount": "137.40", "marketplace_fee": 0,
                      "transaction_amount_refunded": "0", "money_release_status": None}],
        "_erp_seller_shipping_cost": "16.70", "_erp_shipping_cost_synced_at": "2026-12-05T12:00:00Z",
    }
    payload.update(overrides)
    invoice = SalesInvoice(number="QA-P61-" + suffix, total=Decimal(payload["total_amount"]),
                           subtotal=Decimal(payload["total_amount"]), source=InvoiceSource.mercadolivre,
                           status=InvoiceStatus.confirmed, issued_at=datetime(2026,12,5,12,tzinfo=UTC))
    db.add(invoice); db.flush()
    order = MarketplaceOrder(provider="mercadolivre", external_order_id="QA-ORDER-" + suffix,
                             seller_id="QA", status="paid", invoice_id=invoice.id, payload=payload,
                             shipment_id="QA-SHIP-" + suffix)
    db.add(order); db.flush()
    return invoice, order


def test_exact_decimal_composition_and_no_false_cash_release(db):
    invoice, order = sale(db)
    result = financials_for_invoices(db, [invoice])[invoice.id]
    assert (result.gross, result.marketplace_fee, result.seller_shipping, result.net) == tuple(map(Decimal, ["137.40", "23.36", "16.70", "97.34"]))
    assert result.deductions == Decimal("40.06")
    assert result.release_status == "unknown"
    assert result.released_amount is None
    serialized = result.model_dump(mode="json")
    assert serialized["net"] == "97.34"
    assert result.status == "complete"


def test_fee_is_per_unit_and_payment_zero_does_not_override_it(db):
    invoice, order = sale(db, total_amount="274.80", order_items=[{"quantity": 2, "unit_price": "137.40", "sale_fee": "23.36"}])
    result = financials_for_invoices(db, [invoice])[invoice.id]
    assert result.marketplace_fee == Decimal("46.72")
    assert result.net == Decimal("211.38")


@pytest.mark.parametrize("update", [
    {"_erp_seller_shipping_cost": None},
    {"_erp_shipping_cost_error": "Indisponível"},
    {"currency_id": "USD"},
    {"order_items": [{"sale_fee": "23.36"}]},
    {"order_items": [{"sale_fee": "NaN", "quantity": 1}]},
    {"payments": [{"status": "refunded", "transaction_amount_refunded": "137.40"}]},
    {"payments": [{"status": "approved", "transaction_amount_refunded": "10.00"}]},
    {"pack_id": "QA-PACK", "_erp_shipping_order_ids": ["QA-ORDER-1", "QA-ORDER-2"]},
])
def test_unknown_invalid_refund_or_shared_cost_never_becomes_confirmed_net(db, update):
    invoice, order = sale(db, **update)
    result = financials_for_invoices(db, [invoice])[invoice.id]
    assert result.net is None
    assert result.status == "pending"
    assert result.issues


def test_stale_invoice_and_duplicate_payments_are_pending(db):
    invoice, order = sale(db)
    invoice.total = Decimal("100")
    assert financials_for_invoices(db, [invoice])[invoice.id].net is None
    invoice.total = Decimal("137.40")
    order.payload = {**order.payload, "payments": order.payload["payments"] * 2}
    assert financials_for_invoices(db, [invoice])[invoice.id].net is None


def test_date_does_not_release_cash_and_discount_is_not_deducted_twice(db):
    invoice, order = sale(db, order_items=[{"quantity": 1, "unit_price": "137.40", "sale_fee": "23.36", "gross_price": "147.40"}])
    order.payload = {**order.payload, "payments": [{"status": "approved", "money_release_date": "2026-12-01T12:00:00-03:00"}]}
    result = financials_for_invoices(db, [invoice])[invoice.id]
    assert result.product_discount == Decimal("10.00")
    assert result.net == Decimal("97.34")
    assert result.release_status == "unknown"
    assert result.released_amount is None
    assert result.model_dump(mode="json")["release_date"].endswith("Z")


def test_lists_record_and_board_share_the_same_exact_net_and_period(db):
    invoice, order = sale(db)
    cancelled, _ = sale(db, "cancelled")
    cancelled.status = InvoiceStatus.cancelled
    outside, _ = sale(db, "outside")
    outside.issued_at = datetime(2026,12,4,12,tzinfo=UTC)
    db.flush()
    board = summary(date(2026,12,5), date(2026,12,5), db, None)
    listing = list_invoices(date(2026,12,5), date(2026,12,5), db, None)
    record = get_invoice(invoice.id, db, None)
    assert board.gross_revenue_month == Decimal("137.40")
    assert board.revenue_month == Decimal("97.34")
    assert board.marketplace_costs_pending == 0
    assert record.financials.net == Decimal("97.34")
    assert next(i for i in listing if i.id == invoice.id).financials.net == record.financials.net
    assert next(i for i in board.recent_invoices if i.id == invoice.id).financials.net == record.financials.net
    assert next(i for i in listing if i.id == cancelled.id).financials.net is None


def test_manual_sale_net_is_not_claimed_as_received_cash(db):
    invoice, _ = sale(db)
    invoice.source = InvoiceSource.manual
    result = financials_for_invoices(db,[invoice])[invoice.id]
    assert result.net == invoice.total
    assert result.release_status == "manual"
    assert result.released_amount is None


def test_shipping_without_shipment_or_sender_identity_stays_unknown(db, monkeypatch):
    from app.integrations.mercadolivre.ml_shipping import sync_seller_shipping_cost
    from app.integrations.mercadolivre.client import MercadoLivreClient
    from app.models import MarketplaceAccount
    invoice, order = sale(db)
    account = MarketplaceAccount(seller_id="QA", encrypted_access_token="placeholder", active=True)
    db.add(account); db.flush()
    order.shipment_id = None
    assert sync_seller_shipping_cost(db, order, account) is None
    assert financials_for_invoices(db, [invoice])[invoice.id].net is None
    order.shipment_id = "QA-SHIP"
    monkeypatch.setattr(MercadoLivreClient, "get", lambda *a, **kw: {"senders": [{"cost": "16.70"}]})
    assert sync_seller_shipping_cost(db, order, account) is None
    assert financials_for_invoices(db, [invoice])[invoice.id].net is None


def test_financial_refresh_only_reads_platform_and_preserves_operational_state(db, monkeypatch):
    from app.api.routes.invoice_financials import refresh
    from app.integrations.mercadolivre.client import MercadoLivreClient
    from app.models import MarketplaceAccount
    invoice, order = sale(db)
    db.add(MarketplaceAccount(seller_id="QA", encrypted_access_token="placeholder", active=True))
    db.flush()
    order.payload = {**order.payload, "operational_marker": "preserve"}
    order_data = {**order.payload, "id": order.external_order_id, "seller": {"id": "QA"}}
    calls = []
    def get(self, path, **kwargs):
        calls.append(path)
        if path.startswith("/orders/"):
            return order_data
        return {"senders": [{"sender_id": "QA", "cost": "16.70"}]}
    monkeypatch.setattr(MercadoLivreClient, "get", get)
    result = refresh(invoice.id, db, None)
    assert result.net == Decimal("97.34")
    assert calls == ["/orders/QA-ORDER-1", "/shipments/QA-SHIP-1/costs"]
    assert order.payload["operational_marker"] == "preserve"
    assert invoice.status == InvoiceStatus.confirmed
    assert order.status == "paid"
    assert order.payload["_erp_financial_synced_at"].endswith("+00:00")
