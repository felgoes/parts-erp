from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from threading import Barrier
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from app.db.base import Base
from app.models import MarketplaceAccount
from app.models.marketplace_recovery import MarketplaceInbox
from app.services import marketplace_inbox as inbox


def test_parallel_receipts_and_workers_keep_one_owner_and_preserve_new_revision(tmp_path):
    engine = create_engine("sqlite+pysqlite:///" + str(tmp_path / "qa-inbox.db"),
                           connect_args={"check_same_thread": False, "timeout": 10})
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        db.add(MarketplaceAccount(seller_id="77", active=True, encrypted_access_token="qa"))
        db.commit()
    barrier = Barrier(2)
    def receive():
        with Session(engine) as db:
            barrier.wait(timeout=5)
            return inbox.receive(db, "orders_v2", "/orders/123", "77")
    with ThreadPoolExecutor(max_workers=2) as pool:
        keys = list(pool.map(lambda _: receive(), range(2)))
    assert keys[0] == keys[1]
    key = keys[0]
    def claim():
        with Session(engine) as db:
            return inbox.claim(db, key)
    with ThreadPoolExecutor(max_workers=2) as pool:
        leases = list(pool.map(lambda _: claim(), range(2)))
    active = [value for value in leases if value]
    assert len(active) == 1
    owner, revision, *_ = active[0]
    assert revision == 2
    with Session(engine) as db:
        inbox.receive(db, "orders_v2", "/orders/123", "77")
    with Session(engine) as db:
        inbox.finish(db, key, owner, revision, None)
    with Session(engine) as db:
        row = db.scalars(select(MarketplaceInbox)).one()
        assert row.revision == 3 and row.processed_revision == 2
        assert inbox.due_ids(db) == [key]
    engine.dispose()
