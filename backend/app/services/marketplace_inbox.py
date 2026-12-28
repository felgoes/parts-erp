"""Database-backed webhook receipt independent of Redis availability."""
import hashlib
from datetime import UTC, datetime, timedelta
from uuid import uuid4
from sqlalchemy import or_, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.models import MarketplaceAccount
from app.models.marketplace_recovery import MarketplaceInbox

LEASE = timedelta(minutes=10)


def receive(db: Session, topic: str, resource: str, seller_id: str, *, discovered: bool = False) -> str | None:
    known = db.scalar(select(MarketplaceAccount.id).where(
        MarketplaceAccount.provider == "mercadolivre",
        MarketplaceAccount.seller_id == seller_id, MarketplaceAccount.active.is_(True),
    ))
    if not known:
        return None
    key = hashlib.sha256(f"mercadolivre:{seller_id}:{topic}:{resource}".encode()).hexdigest()
    if discovered:
        existing = db.get(MarketplaceInbox, key, populate_existing=True)
        if existing and existing.revision > existing.processed_revision:
            db.commit()
            return key
    now = datetime.now(UTC)
    statement = update(MarketplaceInbox).execution_options(synchronize_session="fetch").where(MarketplaceInbox.id == key).values(
        revision=MarketplaceInbox.revision + 1, received_at=now, next_attempt_at=now,
    )
    if not db.execute(statement).rowcount:
        try:
            with db.begin_nested():
                db.add(MarketplaceInbox(id=key, seller_id=seller_id, topic=topic, resource=resource))
                db.flush()
        except IntegrityError:
            db.execute(statement)
    db.commit()
    return key


def due_ids(db: Session, limit: int = 100) -> list[str]:
    now = datetime.now(UTC)
    return list(db.scalars(select(MarketplaceInbox.id).where(
        MarketplaceInbox.revision > MarketplaceInbox.processed_revision,
        MarketplaceInbox.next_attempt_at <= now,
        or_(MarketplaceInbox.lease_until.is_(None), MarketplaceInbox.lease_until <= now),
    ).order_by(MarketplaceInbox.next_attempt_at, MarketplaceInbox.id).limit(limit)))


def claim(db: Session, key: str) -> tuple | None:
    now, owner = datetime.now(UTC), str(uuid4())
    changed = db.execute(update(MarketplaceInbox).execution_options(synchronize_session="fetch").where(
        MarketplaceInbox.id == key,
        MarketplaceInbox.revision > MarketplaceInbox.processed_revision,
        MarketplaceInbox.next_attempt_at <= now,
        or_(MarketplaceInbox.lease_until.is_(None), MarketplaceInbox.lease_until <= now),
    ).values(lease_until=now + LEASE, lease_owner=owner))
    db.commit()
    if not changed.rowcount:
        return None
    row = db.get(MarketplaceInbox, key, populate_existing=True)
    return owner, row.revision, row.topic, row.resource, row.seller_id


def finish(db: Session, key: str, owner: str, revision: int, error: Exception | None) -> None:
    row = db.scalar(select(MarketplaceInbox).where(
        MarketplaceInbox.id == key, MarketplaceInbox.lease_owner == owner,
    ))
    if not row:
        return
    values = dict(lease_owner=None, lease_until=None)
    if error is None:
        values.update(processed_revision=revision, attempts=0, last_error=None,
                      next_attempt_at=datetime.now(UTC))
    else:
        attempts = row.attempts + 1
        values.update(attempts=attempts, last_error=type(error).__name__[:80],
                      next_attempt_at=datetime.now(UTC) + timedelta(seconds=min(3600, 15 * 2 ** min(attempts, 8))))
    db.execute(update(MarketplaceInbox).execution_options(synchronize_session="fetch").where(
        MarketplaceInbox.id == key, MarketplaceInbox.lease_owner == owner,
    ).values(**values))
    db.commit()
