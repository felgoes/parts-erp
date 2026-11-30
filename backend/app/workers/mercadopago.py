import asyncio
import logging
from typing import Any

from sqlalchemy import select

from app.db.session import SessionLocal
from app.integrations.mercadopago.client import MercadoPagoError
from app.integrations.mercadopago.finance import (
    process_release_report, sync_payment, sync_payments_for_range, sync_recent_payments,
)
from app.models import MercadoPagoAccount, MercadoPagoReportTask

logger = logging.getLogger(__name__)


def _active_account_id() -> str | None:
    with SessionLocal() as db:
        account = db.scalar(
            select(MercadoPagoAccount).where(MercadoPagoAccount.active.is_(True)).limit(1)
        )
        return account.id if account else None


def _sync_one(payment_id: str) -> bool:
    with SessionLocal() as db:
        account = db.scalar(
            select(MercadoPagoAccount).where(MercadoPagoAccount.active.is_(True)).limit(1)
        )
        if not account:
            return False
        try:
            return sync_payment(db, account, payment_id)
        except MercadoPagoError:
            logger.warning("mercadopago payment sync failed")
            return False


def _sync_recent(days: int, begin: str | None = None, end: str | None = None) -> int:
    with SessionLocal() as db:
        account = db.scalar(
            select(MercadoPagoAccount).where(MercadoPagoAccount.active.is_(True)).limit(1)
        )
        if not account:
            return 0
        try:
            if begin and end:
                from datetime import datetime

                return sync_payments_for_range(
                    db,
                    account,
                    datetime.fromisoformat(begin.replace("Z", "+00:00")),
                    datetime.fromisoformat(end.replace("Z", "+00:00")),
                )
            return sync_recent_payments(db, account, days)
        except MercadoPagoError:
            logger.warning("mercadopago recent sync failed")
            return 0


async def sync_mp_payment(ctx: dict[str, Any], payment_id: str) -> bool:
    del ctx
    return await asyncio.to_thread(_sync_one, payment_id)


async def sync_mp_payments(
    ctx: dict[str, Any],
    days: int = 30,
    begin: str | None = None,
    end: str | None = None,
) -> int:
    del ctx
    return await asyncio.to_thread(_sync_recent, max(1, min(days, 365)), begin, end)


async def sync_mp_recent(ctx: dict[str, Any]) -> int:
    del ctx
    return await asyncio.to_thread(_sync_recent, 1)


def _process_release_reports() -> int:
    processed = 0
    with SessionLocal() as db:
        tasks = list(
            db.scalars(
                select(MercadoPagoReportTask)
                .where(MercadoPagoReportTask.status.not_in(["completed", "failed", "unavailable"]))
                .order_by(MercadoPagoReportTask.created_at)
                .limit(10)
            )
        )
        for task in tasks:
            try:
                process_release_report(db, task)
                processed += 1
            except MercadoPagoError:
                logger.warning("mercadopago release report processing failed")
    return processed


async def sync_mp_release_reports(ctx: dict[str, Any]) -> int:
    del ctx
    return await asyncio.to_thread(_process_release_reports)
