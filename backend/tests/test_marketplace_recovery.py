import asyncio
from contextlib import nullcontext
from datetime import UTC, datetime, timedelta
from urllib.parse import parse_qs, urlsplit
from types import SimpleNamespace

import pytest
from sqlalchemy import select
from starlette.responses import Response
from app.api.routes import webhooks
from app.models import MarketplaceAccount, MarketplaceConfig, Product, SalesInvoice, StockMovement
from app.models.marketplace_recovery import MarketplaceInbox, MarketplaceRecovery
from app.services import marketplace_inbox as inbox, marketplace_recovery as recovery
from app.integrations.mercadolivre.client import MercadoLivreClient, MercadoLivreError
from app.workers import marketplace_recovery as worker, settings
from tests.test_request_security import request

NOW = datetime(2026, 12, 28, 16, 20, tzinfo=UTC)


@pytest.fixture
def seller(db):
    row = MarketplaceAccount(seller_id="77", encrypted_access_token="mock", active=True)
    db.add(row)
    db.commit()
    return row


def test_receipt_survives_redis_failure_and_is_acknowledged_only_after_persistence(db, monkeypatch, seller):
    import json
    monkeypatch.setattr(webhooks, "SessionLocal", lambda: nullcontext(db))
    async def unavailable():
        raise ConnectionError("offline")
    monkeypatch.setattr(webhooks, "get_queue_pool", unavailable)
    body = json.dumps({"topic": "orders_v2", "resource": "/orders/123", "user_id": "77"}).encode()
    response = Response()
    assert asyncio.run(webhooks.mercadolivre_webhook(request(body), response)) == {"accepted": True}
    assert response.status_code == 200
    row = db.scalars(select(MarketplaceInbox)).one()
    assert row.processed_revision == 0
    assert inbox.due_ids(db) == [row.id]
    def broken(*args):
        raise RuntimeError("database offline")
    monkeypatch.setattr(webhooks, "receive", broken)
    with pytest.raises(RuntimeError, match="database offline"):
        asyncio.run(webhooks.mercadolivre_webhook(request(body), Response()))


def test_inbox_retains_new_update_during_processing_and_retries_after_failure(db, seller):
    key = inbox.receive(db, "orders_v2", "/orders/123", "77")
    owner, revision, *_ = inbox.claim(db, key)
    assert inbox.claim(db, key) is None
    inbox.receive(db, "orders_v2", "/orders/123", "77")
    inbox.finish(db, key, owner, revision, None)
    assert inbox.due_ids(db) == [key]
    owner, revision, *_ = inbox.claim(db, key)
    inbox.finish(db, key, owner, revision, ConnectionError())
    row = db.get(MarketplaceInbox, key, populate_existing=True)
    assert row.attempts == 1 and row.processed_revision < row.revision
    assert inbox.due_ids(db) == []
    row.next_attempt_at = datetime.now(UTC) - timedelta(seconds=1)
    db.commit()
    owner, revision, *_ = inbox.claim(db, key)
    inbox.finish(db, key, owner, revision, None)
    assert inbox.due_ids(db) == []


def test_expired_lease_is_recovered_and_old_owner_cannot_ack_new_work(db, seller):
    key = inbox.receive(db, "orders_v2", "/orders/123", "77")
    owner, revision, *_ = inbox.claim(db, key)
    row = db.get(MarketplaceInbox, key)
    row.lease_until = datetime.now(UTC) - timedelta(seconds=1)
    db.commit()
    newer, _, *_ = inbox.claim(db, key)
    inbox.finish(db, key, owner, revision, None)
    db.refresh(row)
    assert row.lease_owner == newer and row.processed_revision == 0


def test_missing_sale_discovery_pages_and_updated_orders_are_durable(db, monkeypatch, seller):
    db.add(MarketplaceRecovery(account_id=seller.id, discovered_until=NOW - timedelta(minutes=10)))
    db.commit()
    requests = []
    def get(self, path):
        query = parse_qs(urlsplit(path).query)
        requests.append(query)
        assert query["seller"] == ["77"]
        assert query["sort"] == ["date_asc"]
        offset = int(query["offset"][0])
        ids = list(range(100, 151)) if "order.date_created.from" in query else [999]
        return {"results": [{"id": key} for key in ids[offset:offset+50]], "paging": {"total": len(ids)}}
    monkeypatch.setattr(MercadoLivreClient, "get", get)
    assert recovery.recover_account(db, seller, now=NOW) == 52
    rows = list(db.scalars(select(MarketplaceInbox)))
    assert len(rows) == 52 and all(row.processed_revision == 0 for row in rows)
    state = db.get(MarketplaceRecovery, seller.id)
    assert recovery.utc(state.discovered_until) == NOW
    assert any(query["offset"] == ["50"] for query in requests)
    assert all(any("+00:00" in values[0] for name, values in q.items() if name.endswith(".from")) for q in requests)


def test_partial_page_does_not_advance_discovery_cursor(db, monkeypatch, seller):
    start = NOW - timedelta(minutes=10)
    db.add(MarketplaceRecovery(account_id=seller.id, discovered_until=start))
    db.commit()
    def get(self, path):
        offset = int(parse_qs(urlsplit(path).query)["offset"][0])
        return {"results": [{"id": 123}] if offset == 0 else [], "paging": {"total": 2}}
    monkeypatch.setattr(MercadoLivreClient, "get", get)
    with pytest.raises(MercadoLivreError, match="incompleta"):
        recovery.recover_account(db, seller, now=NOW)
    state = db.get(MarketplaceRecovery, seller.id)
    assert recovery.utc(state.discovered_until) == start
    assert state.lease_until is None and state.last_error
    assert len(list(db.scalars(select(MarketplaceInbox)))) == 1


def test_startup_and_repeating_recovery_are_scheduled():
    jobs = {job.name: job for job in settings.WorkerSettings.cron_jobs}
    assert jobs["recover-marketplace-sales"].run_at_startup
    assert jobs["drain-marketplace-inbox"].run_at_startup
    function = next(f for f in settings.WorkerSettings.functions if getattr(f, "name", "") == "process_stored_mercadolivre_notification")
    assert function.keep_result_s == 0


def test_sale_recovered_then_repeated_receipt_keeps_one_invoice_and_one_stock_effect(db, monkeypatch, seller):
    product = Product(sku="QA-RECOVER", name="Peça QA recuperação", current_stock=5)
    db.add_all([product, MarketplaceConfig(sync_documents=False)])
    db.commit()
    order = {"id": 123, "seller": {"id": 77}, "status": "paid", "buyer": {"id": 9},
             "date_created": "2026-12-28T10:15:00-03:00",
             "order_items": [{"item": {"seller_sku": product.sku}, "quantity": 1, "unit_price": 20}]}
    def get(self, path, **kwargs):
        if path == "/orders/123": return order
        if path == "/orders/123/shipments": return [{"id": 555, "type": "forward"}]
        if path == "/shipments/555": return {"id": 555, "logistic_type": "xd_drop_off"}
        if path == "/shipments/555/history": return []
        raise AssertionError(path)
    monkeypatch.setattr(MercadoLivreClient, "get", get)
    monkeypatch.setattr(worker, "SessionLocal", lambda: nullcontext(db))
    monkeypatch.setattr(settings, "SessionLocal", lambda: nullcontext(db))
    for _ in range(2):
        key = inbox.receive(db, "orders_v2", "/orders/123", "77")
        asyncio.run(worker.process_stored_mercadolivre_notification({}, key))
    assert len(list(db.scalars(select(SalesInvoice)))) == 1
    assert len(list(db.scalars(select(StockMovement)))) == 1
    db.refresh(product)
    assert product.current_stock == 4
    assert inbox.due_ids(db) == []
