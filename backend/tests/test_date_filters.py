from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from runpy import run_path
from zoneinfo import ZoneInfoNotFoundError

import pytest
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.api.routes import dashboard
from app.api.routes.dashboard import financial_metrics, recent_sales, summary
from app.api.routes.finance import overview as finance_overview
from app.api.routes.invoices import list_invoices
from app.models import InvoiceSource, MarketplaceOrder, MarketplaceOrderEvent, Product, SalesInvoice
from app.schemas.common import InvoiceCreate, InvoiceItemCreate
from app.services.sales import cancel_invoice, confirm_invoice, create_invoice


def _sale(db: Session, product: Product, issued_at: datetime) -> None:
    invoice = create_invoice(
        db,
        InvoiceCreate(items=[InvoiceItemCreate(product_id=product.id, quantity=1)]),
    )
    confirm_invoice(db, invoice)
    invoice.issued_at = issued_at
    db.flush()


def test_dashboard_loads_and_filters_days_without_iana_timezone_data(monkeypatch) -> None:
    def unavailable(_: str) -> None:
        raise ZoneInfoNotFoundError("base indisponível")

    monkeypatch.setattr("zoneinfo.ZoneInfo", unavailable)
    route = run_path(dashboard.__file__)
    day = date(2026, 11, 8)
    _, _, start, end = route["_period"](day, day)
    assert start == datetime(2026, 11, 8, 3, tzinfo=UTC)
    assert end == datetime(2026, 11, 9, 3, tzinfo=UTC)


def test_invoice_and_dashboard_date_filters(db: Session) -> None:
    product = Product(
        sku="FILTER-001",
        name="Filtro de óleo",
        sale_price=Decimal("100.00"),
        cost_price=Decimal("50.00"),
        current_stock=Decimal("10"),
        minimum_stock=Decimal("1"),
    )
    db.add(product)
    db.flush()
    _sale(db, product, datetime(2026, 7, 15, 15, tzinfo=UTC))
    _sale(db, product, datetime(2026, 8, 16, 2, 59, tzinfo=UTC))

    start, end = date(2026, 8, 1), date(2026, 8, 31)
    invoices = list_invoices(start, end, db, None)
    dashboard = summary(start, end, db, None)
    finance = financial_metrics(start, end, db, None)

    assert len(invoices) == 1
    assert dashboard.confirmed_sales == 1
    assert dashboard.revenue_month == Decimal("100.00")
    assert finance.sales_count == 1
    assert finance.revenue == Decimal("100.00")
    assert finance.previous_revenue == Decimal("100.00")
    assert len(finance.daily) == 31
    assert dashboard.daily == finance.daily
    assert dashboard.daily[14].date == "2026-08-15"
    assert dashboard.daily[14].amount == Decimal("100.00")
    assert dashboard.daily[14].count == 1
    assert dashboard.daily[15].count == 0


def test_dashboard_can_page_through_all_sales_in_selected_day(db: Session) -> None:
    day = date(2026, 8, 15)
    end = datetime(2026, 8, 16, 3, tzinfo=UTC)
    db.add_all(
        [
            SalesInvoice(number=f"PAGE-{minute:02d}", created_at=end - timedelta(minutes=minute))
            for minute in range(13)
        ]
    )
    db.flush()

    dashboard = summary(day, day, db, None)
    assert [invoice.number for invoice in dashboard.recent_invoices] == [
        f"PAGE-{minute:02d}" for minute in range(1, 11)
    ]
    assert dashboard.recent_sales_next_offset == 10
    last = recent_sales(day, day, dashboard.recent_sales_next_offset, db, None)
    assert [invoice.number for invoice in last.items] == ["PAGE-11", "PAGE-12"]
    assert last.next_offset is None


def test_cancelled_marketplace_sale_stays_visible_but_is_not_revenue(db: Session) -> None:
    product = Product(
        sku="RETURN-001",
        name="Peça devolvida",
        sale_price=Decimal("125.00"),
        cost_price=Decimal("60.00"),
        current_stock=Decimal("4"),
        minimum_stock=Decimal("1"),
    )
    db.add(product)
    db.flush()
    invoice = create_invoice(
        db,
        InvoiceCreate(items=[InvoiceItemCreate(product_id=product.id, quantity=1)]),
        source=InvoiceSource.mercadolivre,
        marketplace_order_id="987654",
    )
    invoice.items[0].stock_origin = "local"
    confirm_invoice(db, invoice)
    invoice.issued_at = datetime(2026, 8, 15, 15, tzinfo=UTC)
    cancel_invoice(db, invoice)
    product.current_stock = Decimal("4")
    order = MarketplaceOrder(
        provider="mercadolivre",
        external_order_id="987654",
        seller_id="77",
        status="cancelled",
        invoice_id=invoice.id,
        payload={
            "cancel_detail": {"description": "Devolução solicitada pelo comprador"},
            "payments": [{"status": "refunded"}],
        },
    )
    db.add(order)
    db.flush()

    start, end = date(2026, 8, 1), date(2026, 8, 31)
    invoices = list_invoices(start, end, db, None)
    dashboard = summary(start, end, db, None)
    finance = financial_metrics(start, end, db, None)

    assert len(invoices) == 1
    assert invoices[0].status == "cancelled"
    assert invoices[0].after_sale is not None
    assert invoices[0].after_sale.reason == "Devolução solicitada pelo comprador"
    assert invoices[0].after_sale.payment_status == "refunded"
    assert invoices[0].after_sale.refund_amount == Decimal("125.00")
    assert dashboard.recent_invoices[0].status == "cancelled"
    assert dashboard.confirmed_sales == 0
    assert all(day.count == 0 and day.amount == 0 for day in dashboard.daily)
    assert dashboard.cancelled_sales == 1
    assert dashboard.cancelled_amount == Decimal("125.00")
    assert dashboard.revenue_month == Decimal("0")
    assert finance.sales_count == 0
    assert finance.revenue == Decimal("0")
    assert finance.cancelled_count == 1
    assert finance.cancelled_amount == Decimal("125.00")


def test_dashboard_counts_sales_waiting_for_dispatch(db: Session) -> None:
    orders = [
        ("READY-1", "paid", "ready_to_ship", None),
        ("READY-2", "paid", "ready_to_ship", "printed"),
        ("PICKED-UP", "paid", "ready_to_ship", "picked_up"),
        ("PICKUP-LIST", "paid", "ready_to_ship", "in_pickup_list"),
        ("PACKING-LIST-SENT", "paid", "ready_to_ship", "in_packing_list"),
        ("PACKING-LIST-ONLY", "paid", "ready_to_ship", "in_packing_list"),
        ("SHIPPED", "paid", "shipped", None),
        ("CANCELLED", "cancelled", "ready_to_ship", None),
    ]
    records = {}
    for external_id, status, shipping_status, shipping_substatus in orders:
        record = MarketplaceOrder(
            provider="mercadolivre",
            external_order_id=external_id,
            seller_id="77",
            status=status,
            shipping_status=shipping_status,
            shipping_substatus=shipping_substatus,
            payload={},
        )
        db.add(record)
        records[external_id] = record
    db.flush()
    db.add(
        MarketplaceOrderEvent(
            order_id=records["PACKING-LIST-SENT"].id,
            event_type="shipment_status",
            status="ready_to_ship",
            detail="dropped_off",
            payload={"source_date": "2026-08-01T12:00:00Z"},
        )
    )
    db.flush()

    dashboard = summary(None, None, db, None)

    assert dashboard.sales_to_ship == 4


def test_marketplace_revenue_discounts_fees_and_seller_shipping(db: Session) -> None:
    product = Product(
        sku="ML-COSTS-001",
        name="Peça marketplace",
        sale_price=Decimal("100.00"),
        cost_price=Decimal("40.00"),
        current_stock=Decimal("10"),
        minimum_stock=Decimal("1"),
    )
    db.add(product)
    db.flush()
    for suffix, shipping_synced in (("A", True), ("B", False)):
        invoice = create_invoice(
            db,
            InvoiceCreate(items=[InvoiceItemCreate(product_id=product.id, quantity=1)]),
            source=InvoiceSource.mercadolivre,
            marketplace_order_id=f"COSTS-{suffix}",
        )
        invoice.items[0].stock_origin = "local"
        confirm_invoice(db, invoice)
        invoice.issued_at = datetime(2026, 8, 15, 15, tzinfo=UTC)
        payload = {"order_items": [{"sale_fee": "10.00", "quantity": 1}]}
        if shipping_synced:
            payload.update(
                {
                    "_erp_seller_shipping_cost": "5.00",
                    "_erp_shipping_cost_synced_at": "2026-08-15T15:00:00+00:00",
                }
            )
        db.add(
            MarketplaceOrder(
                provider="mercadolivre",
                external_order_id=f"COSTS-{suffix}",
                seller_id="77",
                status="paid",
                invoice_id=invoice.id,
                payload=payload,
            )
        )
    db.flush()

    start, end = date(2026, 8, 1), date(2026, 8, 31)
    dashboard = summary(start, end, db, None)
    finance = financial_metrics(start, end, db, None)
    page = finance_overview(start, end, db, None)

    assert dashboard.gross_revenue_month == Decimal("200.00")
    assert dashboard.marketplace_fee_amount == Decimal("20.00")
    assert dashboard.marketplace_shipping_amount == Decimal("5.00")
    assert dashboard.revenue_month == Decimal("175.00")
    assert dashboard.marketplace_costs_pending == 1
    assert finance.revenue == Decimal("175.00")
    assert finance.average_ticket == Decimal("87.50")
    assert page.revenue == Decimal("175.00")
    assert page.marketplace_costs_pending == 1


@pytest.mark.parametrize(
    ("start", "end"),
    [(date(2026, 8, 2), date(2026, 8, 1)), (date(2025, 1, 1), date(2026, 1, 1))],
)
def test_invoice_filter_rejects_invalid_or_oversized_range(
    db: Session, start: date, end: date
) -> None:
    with pytest.raises(HTTPException) as exc:
        list_invoices(start, end, db, None)
    assert exc.value.status_code == 422


def test_dashboard_can_request_six_sales_without_changing_default_page_size(db: Session) -> None:
    day = date(2026, 8, 15)
    end = datetime(2026, 8, 16, 3, tzinfo=UTC)
    db.add_all(
        [
            SalesInvoice(number=f"PAGE6-{minute:02d}", created_at=end - timedelta(minutes=minute))
            for minute in range(14)
        ]
    )
    db.flush()

    first = summary(day, day, db, None, recent_sales_page_size=6)
    assert len(first.recent_invoices) == 6
    assert first.recent_sales_next_offset == 6
    second = recent_sales(day, day, 6, db, None, page_size=6)
    assert len(second.items) == 6
    assert second.next_offset == 12
    final = recent_sales(day, day, 12, db, None, page_size=6)
    assert len(final.items) == 1
    assert final.next_offset is None
    assert len(summary(day, day, db, None).recent_invoices) == 10
