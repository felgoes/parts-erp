import logging
from datetime import UTC, date, datetime, time, timedelta, timezone
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import require_permission
from app.core.permissions import Permission
from app.core.queue import get_queue_pool
from app.db.session import get_db
from app.integrations.mercadopago.client import MercadoPagoClient, MercadoPagoError
from app.integrations.mercadopago.finance import request_release_report
from app.models import (
    MercadoPagoAccount,
    MercadoPagoMovement,
    MercadoPagoPayment,
    MercadoPagoReportTask,
    User,
)
from app.schemas.mercadopago import (
    MercadoPagoMovementOut,
    MercadoPagoOverview,
    MercadoPagoPaymentOut,
    MercadoPagoReleaseDay,
    MercadoPagoReportStatus,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/integrations/mercadopago", tags=["Mercado Pago"])
BRAZIL_TZ = timezone(timedelta(hours=-3))
ZERO = Decimal("0")


@router.post("/sync")
async def sync_now(
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    db: Session = Depends(get_db),
    _: User = Depends(require_permission(Permission.FINANCE_READ)),
) -> dict[str, bool]:
    if not db.scalar(select(MercadoPagoAccount).where(MercadoPagoAccount.active.is_(True))):
        raise HTTPException(status_code=409, detail="Conecte a conta Mercado Pago antes de sincronizar")
    now = datetime.now(UTC)
    today = now.astimezone(BRAZIL_TZ).date()
    start_day = start_date or (today - timedelta(days=29))
    end_day = end_date or today
    if start_day > end_day or (end_day - start_day).days > 364:
        raise HTTPException(status_code=422, detail="Informe um período válido de até 365 dias")
    begin = datetime.combine(start_day, time.min, BRAZIL_TZ).astimezone(UTC)
    end = datetime.combine(end_day + timedelta(days=1), time.min, BRAZIL_TZ).astimezone(UTC) - timedelta(seconds=1)
    queue = await get_queue_pool()
    await queue.enqueue_job(
        "sync_mp_payments",
        (end_day - start_day).days + 1,
        begin.isoformat(timespec="seconds").replace("+00:00", "Z"),
        end.isoformat(timespec="seconds").replace("+00:00", "Z"),
    )
    return {"accepted": True}


@router.post("/release-report", response_model=MercadoPagoReportStatus)
async def create_release_report(
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    db: Session = Depends(get_db),
    _: User = Depends(require_permission(Permission.FINANCE_READ)),
) -> MercadoPagoReportStatus:
    account = db.scalar(select(MercadoPagoAccount).where(MercadoPagoAccount.active.is_(True)).limit(1))
    if not account:
        raise HTTPException(status_code=409, detail="Conecte a conta Mercado Pago antes de gerar o extrato")
    now = datetime.now(UTC)
    today = now.astimezone(BRAZIL_TZ).date()
    start_day = start_date or (today - timedelta(days=29))
    end_day = end_date or today
    if start_day > end_day or (end_day - start_day).days > 364:
        raise HTTPException(status_code=422, detail="Informe um período válido de até 365 dias")
    begin = datetime.combine(start_day, time.min, BRAZIL_TZ).astimezone(UTC)
    end = datetime.combine(end_day + timedelta(days=1), time.min, BRAZIL_TZ).astimezone(UTC) - timedelta(seconds=1)
    pending = db.scalar(
        select(MercadoPagoReportTask)
        .where(
            MercadoPagoReportTask.account_id == account.id,
            MercadoPagoReportTask.status.not_in(["completed", "failed", "unavailable"]),
        )
        .order_by(MercadoPagoReportTask.created_at.desc())
        .limit(1)
    )
    if pending:
        task = pending
    else:
        try:
            task = request_release_report(db, account, begin, end)
        except (MercadoPagoError, ValueError) as exc:
            raise HTTPException(status_code=502, detail="Não foi possível solicitar o extrato ao Mercado Pago") from exc
    try:
        queue = await get_queue_pool()
        await queue.enqueue_job("sync_mp_release_reports")
    except Exception:
        logger.warning("Relatório solicitado, mas a sincronização não entrou na fila.")
    return MercadoPagoReportStatus(
        status=task.status, created_at=task.created_at, error=task.error
    )


@router.get("/release-report", response_model=MercadoPagoReportStatus | None)
def release_report_status(
    db: Session = Depends(get_db),
    _: User = Depends(require_permission(Permission.FINANCE_READ)),
) -> MercadoPagoReportStatus | None:
    account = db.scalar(select(MercadoPagoAccount).where(MercadoPagoAccount.active.is_(True)).limit(1))
    if not account:
        return None
    task = db.scalar(
        select(MercadoPagoReportTask)
        .where(MercadoPagoReportTask.account_id == account.id)
        .order_by(MercadoPagoReportTask.created_at.desc())
        .limit(1)
    )
    return MercadoPagoReportStatus(
        status=task.status, created_at=task.updated_at, error=task.error
    ) if task else None


@router.get("/overview", response_model=MercadoPagoOverview)
def overview(
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    db: Session = Depends(get_db),
    _: User = Depends(require_permission(Permission.FINANCE_READ)),
) -> MercadoPagoOverview:
    now = datetime.now(UTC)
    today = now.astimezone(BRAZIL_TZ).date()
    start_day = start_date or today.replace(day=1)
    end_day = end_date or today
    if start_day > end_day or (end_day - start_day).days > 364:
        raise HTTPException(status_code=422, detail="Informe um período válido de até 365 dias")
    since = datetime.combine(start_day, time.min, BRAZIL_TZ).astimezone(UTC)
    until = datetime.combine(end_day + timedelta(days=1), time.min, BRAZIL_TZ).astimezone(UTC)
    account = db.scalar(
        select(MercadoPagoAccount).where(MercadoPagoAccount.active.is_(True)).limit(1)
    )
    if not account:
        return MercadoPagoOverview(
            connected=False,
            period_start=start_day,
            period_end=end_day,
            gross_received=ZERO,
            net_received=ZERO,
            fees=ZERO,
            refunded=ZERO,
            pending_amount=ZERO,
            upcoming_release_amount=ZERO,
            upcoming_release_count=0,
            available_balance=None,
            wallet_credits=ZERO,
            wallet_debits=ZERO,
            report_status=None,
            report_updated_at=None,
            wallet_movements=[],
            last_sync_at=None,
            recent_payments=[],
            releases=[],
        )
    in_period = select(MercadoPagoPayment).where(
        MercadoPagoPayment.account_id == account.id,
        MercadoPagoPayment.date_approved >= since,
        MercadoPagoPayment.date_approved <= until,
    )
    rows = list(db.scalars(in_period.order_by(MercadoPagoPayment.date_approved.desc()).limit(5000)))
    gross = sum((p.transaction_amount for p in rows if p.status == "approved"), ZERO)
    net = sum((p.net_received_amount or p.transaction_amount for p in rows if p.status == "approved"), ZERO)
    fees = sum((p.fee_amount for p in rows if p.status == "approved"), ZERO)
    refunded = sum((p.refunded_amount for p in rows), ZERO)
    pending = sum(
        (p.transaction_amount for p in rows if p.status in {"pending", "in_process", "authorized"}),
        ZERO,
    )
    release_until = now + timedelta(days=30)
    forecast_rows = list(
        db.scalars(
            select(MercadoPagoPayment)
            .where(
                MercadoPagoPayment.account_id == account.id,
                MercadoPagoPayment.status == "approved",
                MercadoPagoPayment.money_release_date > now,
                MercadoPagoPayment.money_release_date <= release_until,
            )
            .order_by(MercadoPagoPayment.money_release_date)
        )
    )
    grouped: dict[object, list[MercadoPagoPayment]] = {}
    for payment in forecast_rows:
        day = payment.money_release_date.astimezone(BRAZIL_TZ).date() if payment.money_release_date else None
        if day is not None:
            grouped.setdefault(day, []).append(payment)
    releases = [
        MercadoPagoReleaseDay(
            date=day,
            amount=sum(
                (p.net_received_amount or p.transaction_amount for p in items), ZERO
            ),
            count=len(items),
        )
        for day, items in sorted(grouped.items())
    ]
    latest_report = db.scalar(
        select(MercadoPagoReportTask)
        .where(
            MercadoPagoReportTask.account_id == account.id,
            MercadoPagoReportTask.status == "completed",
        )
        .order_by(MercadoPagoReportTask.updated_at.desc())
        .limit(1)
    )
    wallet_movements = (
        list(
            db.scalars(
                select(MercadoPagoMovement)
                .where(MercadoPagoMovement.report_task_id == latest_report.id)
                .order_by(MercadoPagoMovement.date.desc())
                .limit(50)
            )
        )
        if latest_report
        else []
    )
    balance_statement = db.execute(
        select(
            func.coalesce(func.sum(MercadoPagoMovement.net_credit_amount), ZERO),
            func.coalesce(func.sum(MercadoPagoMovement.net_debit_amount), ZERO),
        ).where(
            MercadoPagoMovement.report_task_id == latest_report.id,
            MercadoPagoMovement.record_type.in_(
                ["initial_available_balance", "release", "block", "unblock"]
            ),
        )
    ).one() if latest_report else (ZERO, ZERO)
    available_balance = (
        balance_statement[0] - balance_statement[1] if latest_report else None
    )
    credit_statement = db.execute(
        select(
            func.coalesce(func.sum(MercadoPagoMovement.net_credit_amount), ZERO),
            func.coalesce(func.sum(MercadoPagoMovement.net_debit_amount), ZERO),
        ).where(MercadoPagoMovement.report_task_id == latest_report.id)
    ).one() if latest_report else (ZERO, ZERO)
    wallet_credits, wallet_debits = credit_statement
    latest_task = db.scalar(
        select(MercadoPagoReportTask)
        .where(MercadoPagoReportTask.account_id == account.id)
        .order_by(MercadoPagoReportTask.created_at.desc())
        .limit(1)
    )
    recent = list(
        db.scalars(
            select(MercadoPagoPayment)
            .where(MercadoPagoPayment.account_id == account.id)
            .order_by(MercadoPagoPayment.date_created.desc())
            .limit(30)
        )
    )
    return MercadoPagoOverview(
        connected=True,
        period_start=start_day,
        period_end=end_day,
        gross_received=gross,
        net_received=net,
        fees=fees,
        refunded=refunded,
        pending_amount=pending,
        upcoming_release_amount=sum((r.amount for r in releases), ZERO),
        upcoming_release_count=sum((r.count for r in releases), 0),
        available_balance=available_balance,
        wallet_credits=wallet_credits,
        wallet_debits=wallet_debits,
        report_status=latest_task.status if latest_task else None,
        report_updated_at=latest_report.updated_at if latest_report else None,
        wallet_movements=[
            MercadoPagoMovementOut(
                date=m.date,
                record_type=m.record_type,
                description=m.description,
                net_credit_amount=m.net_credit_amount,
                net_debit_amount=m.net_debit_amount,
                gross_amount=m.gross_amount,
                fee_amount=m.fee_amount,
                payment_method=m.payment_method,
            )
            for m in wallet_movements
        ],
        last_sync_at=account.last_sync_at,
        recent_payments=[
            MercadoPagoPaymentOut(
                payment_id=p.external_payment_id,
                status=p.status,
                status_detail=p.status_detail,
                currency_id=p.currency_id,
                gross_amount=p.transaction_amount,
                net_amount=p.net_received_amount,
                fee_amount=p.fee_amount,
                refunded_amount=p.refunded_amount,
                payment_method_id=p.payment_method_id,
                payment_type_id=p.payment_type_id,
                date_created=p.date_created,
                date_approved=p.date_approved,
                money_release_date=p.money_release_date,
            )
            for p in recent
        ],
        releases=releases,
    )
