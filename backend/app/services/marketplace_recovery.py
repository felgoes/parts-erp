"""Discover missing and changed orders into the durable inbox, one window at a time."""
from datetime import UTC, datetime, timedelta
from urllib.parse import urlencode
from uuid import uuid4
from sqlalchemy import or_, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.integrations.mercadolivre.client import MercadoLivreClient, MercadoLivreError
from app.models import MarketplaceAccount
from app.models.marketplace_recovery import MarketplaceRecovery
from app.services.marketplace_inbox import receive

INITIAL_LOOKBACK = timedelta(days=30)
OVERLAP = timedelta(hours=2)
LEASE = timedelta(minutes=10)


def utc(value: datetime) -> datetime:
    return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)


def _ids(client, seller: str, first: datetime, last: datetime, field: str):
    # The provider truncates range precision to hours; overlap whole hours.
    params = {"seller": seller, "sort": "date_asc", "limit": 50,
              f"order.{field}.from": first.replace(minute=0, second=0, microsecond=0).isoformat(),
              f"order.{field}.to": (last.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)).isoformat()}
    offset, seen = 0, set()
    while True:
        params["offset"] = offset
        body = client.get("/orders/search?" + urlencode(params))
        if not isinstance(body, dict) or not isinstance(body.get("results"), list):
            raise MercadoLivreError("Página inválida na recuperação de pedidos")
        total = int(body.get("paging", {}).get("total", -1))
        rows = body["results"]
        if total < 0 or total > 1000:
            raise MercadoLivreError("Janela de recuperação excedeu o limite seguro de paginação")
        if not rows and offset < total:
            raise MercadoLivreError("Página incompleta na recuperação de pedidos")
        for row in rows:
            key = str(row.get("id", "")) if isinstance(row, dict) else ""
            if not key.isdigit() or key in seen:
                raise MercadoLivreError("Paginação inconsistente na recuperação de pedidos")
            seen.add(key)
            yield key
        offset += len(rows)
        if offset >= total:
            return


def recover_account(db: Session, account: MarketplaceAccount, *, now: datetime | None = None) -> int:
    now = now or datetime.now(UTC)
    state = db.get(MarketplaceRecovery, account.id)
    if state is None:
        try:
            with db.begin_nested():
                db.add(MarketplaceRecovery(account_id=account.id))
                db.flush()
        except IntegrityError:
            pass
        db.commit()
    owner = str(uuid4())
    acquired = db.execute(update(MarketplaceRecovery).execution_options(synchronize_session="fetch").where(
        MarketplaceRecovery.account_id == account.id,
        or_(MarketplaceRecovery.lease_until.is_(None), MarketplaceRecovery.lease_until <= now),
    ).values(lease_owner=owner, lease_until=now + LEASE, last_attempt_at=now))
    db.commit()
    if not acquired.rowcount:
        return 0
    state = db.get(MarketplaceRecovery, account.id, populate_existing=True)
    first = utc(state.discovered_until) - OVERLAP if state.discovered_until else now - INITIAL_LOOKBACK
    first = max(first, now - timedelta(days=364))
    count = 0
    try:
        client = MercadoLivreClient(db, account)
        while first < now:
            last = min(first + timedelta(days=1), now)
            seen = set()
            for field in ("date_created", "date_last_updated"):
                for order_id in _ids(client, account.seller_id, first, last, field):
                    if order_id not in seen:
                        receive(db, "orders_v2", f"/orders/{order_id}", account.seller_id, discovered=True)
                        seen.add(order_id)
                        count += 1
            # Discovery advances after every page is durable; processing has its own
            # acknowledgement/retry lifecycle in marketplace_inbox, even if Redis is lost.
            changed = db.execute(update(MarketplaceRecovery).execution_options(synchronize_session="fetch").where(
                MarketplaceRecovery.account_id == account.id,
                MarketplaceRecovery.lease_owner == owner,
            ).values(discovered_until=max(utc(state.discovered_until), last) if state.discovered_until else last,
                     last_success_at=datetime.now(UTC), last_error=None,
                     lease_until=datetime.now(UTC) + LEASE))
            db.commit()
            if not changed.rowcount:
                raise RuntimeError("Recuperação perdeu a concessão da conta")
            first = last
        return count
    except Exception as exc:
        db.rollback()
        db.execute(update(MarketplaceRecovery).execution_options(synchronize_session="fetch").where(
            MarketplaceRecovery.account_id == account.id, MarketplaceRecovery.lease_owner == owner,
        ).values(last_error=type(exc).__name__))
        db.commit()
        raise
    finally:
        db.execute(update(MarketplaceRecovery).execution_options(synchronize_session="fetch").where(
            MarketplaceRecovery.account_id == account.id, MarketplaceRecovery.lease_owner == owner,
        ).values(lease_owner=None, lease_until=None))
        db.commit()
