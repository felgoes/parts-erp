from datetime import UTC, datetime
from decimal import Decimal

import pytest
from sqlalchemy import select

from app.integrations.mercadolivre.client import MercadoLivreClient
from app.integrations.mercadolivre.full_reconcile import audit_full_sales
from app.integrations.mercadolivre.ml_orders import sync_order
from app.models import (
    MarketplaceAccount, MarketplaceConfig, Product, ProductMarketplaceListing,
    PushNotification, SalesInvoice, StockMovement,
)


@pytest.fixture
def seller(db):
    product = Product(sku="QA-SENSOR", name="Sensor QA", current_stock=0)
    account = MarketplaceAccount(seller_id="77", active=True, encrypted_access_token="mock")
    db.add_all([product, account, MarketplaceConfig(sync_documents=False)])
    db.flush()
    db.add(ProductMarketplaceListing(
        product_id=product.id, provider="mercadolivre", external_item_id="MLB123",
    ))
    db.commit()
    return product, account


def provider(monkeypatch, status="paid", logistics="fulfillment"):
    order = {
        "id": 123, "seller": {"id": 77}, "status": status,
        "shipping": {"id": 555}, "date_created": "2026-12-10T22:00:00-03:00",
        "buyer": {"id": 5},
        "order_items": [{"item": {"id": "MLB123", "seller_sku": "QA-SENSOR"}, "quantity": 1, "unit_price": 90}],
    }
    shipment = {"id": 555, "sender_id": 77, "logistic": {"type": logistics}}
    def get(self, path, **kwargs):
        if path.startswith("/orders/search?"):
            return {"results": [order], "paging": {"total": 1}}
        if path == "/orders/123":
            return order
        if path == "/orders/123/shipments":
            return [{"id": 555, "type": "forward"}]
        if path == "/shipments/555":
            return shipment
        if path == "/shipments/555/history":
            return []
        raise AssertionError(path)
    monkeypatch.setattr(MercadoLivreClient, "get", get)
    return order, shipment


def test_full_confirms_with_empty_local_and_cancellation_does_not_add_stock(db, monkeypatch, seller):
    product, _ = seller
    order, shipment = provider(monkeypatch, logistics=None)
    pending = sync_order(db, "77", "/orders/123")
    assert pending.invoice_id is None and pending.sync_status == "error"

    shipment["logistic"]["type"] = "fulfillment"
    record = sync_order(db, "77", "/orders/123")
    invoice = db.get(SalesInvoice, record.invoice_id)
    assert invoice.status.value == "confirmed"
    assert invoice.issued_at.replace(tzinfo=UTC) == datetime(2026, 12, 11, 1, tzinfo=UTC)
    assert invoice.items[0].stock_origin == "full"
    assert sync_order(db, "77", "/orders/123").invoice_id == invoice.id
    order["status"] = "cancelled"
    assert sync_order(db, "77", "/orders/123").invoice_id == invoice.id
    assert invoice.status.value == "cancelled"
    assert product.current_stock == 0
    assert not list(db.scalars(select(StockMovement)))


def test_same_listing_can_be_local_when_shipment_is_agency(db, monkeypatch, seller):
    product, _ = seller
    product.current_stock = 2
    db.commit()
    provider(monkeypatch, logistics="xd_drop_off")
    record = sync_order(db, "77", "/orders/123")
    assert db.get(SalesInvoice, record.invoice_id).items[0].stock_origin == "local"
    assert product.current_stock == Decimal("1")


def test_full_recovery_is_readonly_in_preview_and_idempotent_when_applied(db, monkeypatch, seller):
    from datetime import date
    product, account = seller
    provider(monkeypatch)
    window = (date(2026, 12, 1), date(2026, 12, 17))
    report = audit_full_sales(db, account, product.sku, *window)
    assert report["recuperaveis_full"] == 1
    assert db.scalar(select(SalesInvoice)) is None
    assert audit_full_sales(db, account, product.sku, *window, apply=True)["recuperados"] == 1
    report = audit_full_sales(db, account, product.sku, *window, apply=True)
    assert report["recuperados"] == 0
    assert report["classes"]["conciliado_full"]["pedidos"] == 1
    assert db.scalars(select(SalesInvoice)).one().status.value == "confirmed"
    assert db.scalar(select(PushNotification)) is None
    assert db.scalar(select(StockMovement)) is None


def test_full_cancellation_does_not_restore_a_legacy_incorrect_local_debit(db, monkeypatch, seller):
    from app.models import MovementType
    from app.services.stock import move_stock

    product, _ = seller
    order, _ = provider(monkeypatch)
    record = sync_order(db, "77", "/orders/123")
    invoice = db.get(SalesInvoice, record.invoice_id)
    item = invoice.items[0]
    item.stock_origin = None
    product.current_stock = 1
    db.flush()
    debit = move_stock(
        db, product_id=product.id, quantity=Decimal("-1"), movement_type=MovementType.sale,
        reason="Situação legada", reference=invoice.id,
        idempotency_key=f"invoice:{invoice.id}:item:{item.id}:confirm",
    )
    db.commit()
    order["status"] = "cancelled"
    sync_order(db, "77", "/orders/123")
    assert invoice.status.value == "cancelled"
    assert item.stock_origin == "full"
    assert list(db.scalars(select(StockMovement))) == [debit]
    assert product.current_stock == 0
