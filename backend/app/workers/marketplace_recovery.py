import asyncio
import logging
from typing import Any
from arq import cron
from sqlalchemy import select
from app.db.session import SessionLocal
from app.models import MarketplaceAccount
from app.services import marketplace_inbox as inbox
from app.services.marketplace_recovery import recover_account

logger = logging.getLogger(__name__)


def _due_ids():
    with SessionLocal() as db:
        return inbox.due_ids(db)


async def drain_marketplace_inbox(ctx: dict[str, Any]) -> int:
    ids = await asyncio.to_thread(_due_ids)
    for key in ids:
        await ctx["redis"].enqueue_job("process_stored_mercadolivre_notification", key,
                                     _job_id=f"marketplace-inbox:{key}")
    return len(ids)


async def process_stored_mercadolivre_notification(ctx: dict[str, Any], key: str) -> None:
    from app.workers.settings import process_mercadolivre_notification

    def claim():
        with SessionLocal() as db:
            return inbox.claim(db, key)

    leased = await asyncio.to_thread(claim)
    if not leased:
        return
    owner, revision, topic, resource, seller = leased
    error, cancelled = None, False
    try:
        await process_mercadolivre_notification(ctx, topic, resource, seller)
    except asyncio.CancelledError:
        cancelled = True
        raise
    except Exception as exc:
        error = exc
        logger.warning("marketplace inbox attempt failed type=%s", type(exc).__name__)
    finally:
        def finish():
            with SessionLocal() as db:
                inbox.finish(db, key, owner, revision, error)
        if not cancelled:
            await asyncio.to_thread(finish)


def _recover_sales():
    count = 0
    with SessionLocal() as db:
        accounts = list(db.scalars(select(MarketplaceAccount).where(
            MarketplaceAccount.provider == "mercadolivre", MarketplaceAccount.active.is_(True),
        )))
        for account in accounts:
            try:
                count += recover_account(db, account)
            except Exception as exc:
                logger.warning("marketplace recovery deferred type=%s", type(exc).__name__)
    return count


async def recover_marketplace_sales(ctx: dict[str, Any]) -> int:
    count = await asyncio.to_thread(_recover_sales)
    await drain_marketplace_inbox(ctx)
    return count


marketplace_recovery_cron_jobs = [
    cron(recover_marketplace_sales, name="recover-marketplace-sales", run_at_startup=True,
         minute=set(range(0, 60, 2)), second=5, timeout=600),
    cron(drain_marketplace_inbox, name="drain-marketplace-inbox", run_at_startup=True,
         minute=set(range(60)), second={0, 15, 30, 45}),
]
