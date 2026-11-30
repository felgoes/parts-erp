import csv
import hashlib
import io
from datetime import UTC, datetime, timedelta
from decimal import Decimal, InvalidOperation
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    MercadoPagoAccount,
    MercadoPagoMovement,
    MercadoPagoPayment,
    MercadoPagoReportTask,
)

ZERO = Decimal("0")


def _decimal(value: Any) -> Decimal:
    try:
        return Decimal(str(value).strip()) if value is not None and str(value).strip() else ZERO
    except (InvalidOperation, ValueError):
        return ZERO


def _datetime(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed.replace(tzinfo=UTC) if parsed.tzinfo is None else parsed.astimezone(UTC)


def upsert_payment(db: Session, account: MercadoPagoAccount, data: dict[str, Any]) -> MercadoPagoPayment:
    payment_id = str(data.get("id") or "")
    if not payment_id:
        raise ValueError("Pagamento sem identificador")
    row = db.scalar(
        select(MercadoPagoPayment).where(MercadoPagoPayment.external_payment_id == payment_id)
    )
    if row is None:
        row = MercadoPagoPayment(account_id=account.id, external_payment_id=payment_id)
    fees = data.get("fee_details") or []
    fee = sum(
        (_decimal(item.get("amount")) for item in fees if isinstance(item, dict)),
        ZERO,
    )
    transaction = data.get("transaction_details")
    transaction = transaction if isinstance(transaction, dict) else {}
    row.account_id = account.id
    row.status = str(data.get("status") or "unknown")[:40]
    row.status_detail = str(data.get("status_detail") or "")[:80] or None
    row.currency_id = str(data.get("currency_id") or "BRL")[:10]
    row.transaction_amount = _decimal(data.get("transaction_amount"))
    row.net_received_amount = (
        _decimal(transaction.get("net_received_amount")) if transaction else None
    )
    row.fee_amount = fee
    row.refunded_amount = _decimal(data.get("transaction_amount_refunded"))
    row.payment_method_id = str(data.get("payment_method_id") or "")[:80] or None
    row.payment_type_id = str(data.get("payment_type_id") or "")[:80] or None
    row.operation_type = str(data.get("operation_type") or "")[:80] or None
    row.date_created = _datetime(data.get("date_created"))
    row.date_approved = _datetime(data.get("date_approved"))
    row.date_last_updated = _datetime(data.get("date_last_updated"))
    row.money_release_date = _datetime(data.get("money_release_date"))
    row.live_mode = bool(data.get("live_mode"))
    db.add(row)
    return row


def sync_payment(db: Session, account: MercadoPagoAccount, payment_id: str) -> bool:
    from app.integrations.mercadopago.client import MercadoPagoClient

    payment = MercadoPagoClient(db, account).get(f"/v1/payments/{payment_id}")
    if str(payment.get("collector_id") or "") != account.seller_id:
        return False
    upsert_payment(db, account, payment)
    account.last_sync_at = datetime.now(UTC)
    db.add(account)
    db.commit()
    return True


def sync_recent_payments(db: Session, account: MercadoPagoAccount, days: int = 30) -> int:
    from app.integrations.mercadopago.client import MercadoPagoClient

    client = MercadoPagoClient(db, account)
    begin = (datetime.now(UTC) - timedelta(days=days)).isoformat(timespec="seconds")
    offset = 0
    total_synced = 0
    while offset < 10000:
        result = client.get(
            "/v1/payments/search",
            {
                "sort": "date_last_updated",
                "criteria": "desc",
                "range": "date_last_updated",
                "begin_date": begin,
                "end_date": "NOW",
                "limit": 50,
                "offset": offset,
            },
        )
        rows = result.get("results")
        if not isinstance(rows, list) or not rows:
            break
        for payment in rows:
            if isinstance(payment, dict) and str(payment.get("collector_id") or "") == account.seller_id:
                upsert_payment(db, account, payment)
                total_synced += 1
        db.commit()
        offset += len(rows)
        paging = result.get("paging") or {}
        if offset >= int(paging.get("total") or 0) or len(rows) < 50:
            break
    account.last_sync_at = datetime.now(UTC)
    db.add(account)
    db.commit()
    return total_synced


def sync_payments_for_range(
    db: Session, account: MercadoPagoAccount, begin_date: datetime, end_date: datetime
) -> int:
    from app.integrations.mercadopago.client import MercadoPagoClient

    client = MercadoPagoClient(db, account)
    offset = 0
    total_synced = 0
    params_base = {
        "sort": "date_created",
        "criteria": "desc",
        "range": "date_created",
        "begin_date": begin_date.astimezone(UTC).isoformat(timespec="seconds"),
        "end_date": end_date.astimezone(UTC).isoformat(timespec="seconds"),
        "limit": 50,
    }
    while offset < 10000:
        result = client.get("/v1/payments/search", {**params_base, "offset": offset})
        rows = result.get("results")
        if not isinstance(rows, list) or not rows:
            break
        for payment in rows:
            if isinstance(payment, dict) and str(payment.get("collector_id") or "") == account.seller_id:
                upsert_payment(db, account, payment)
                total_synced += 1
        db.commit()
        offset += len(rows)
        paging = result.get("paging") or {}
        if offset >= int(paging.get("total") or 0) or len(rows) < 50:
            break
    account.last_sync_at = datetime.now(UTC)
    db.add(account)
    db.commit()
    return total_synced


def request_release_report(
    db: Session,
    account: MercadoPagoAccount,
    begin_date: datetime,
    end_date: datetime,
) -> MercadoPagoReportTask:
    from app.integrations.mercadopago.client import MercadoPagoClient

    client = MercadoPagoClient(db, account)
    result = client.post(
        "/v1/account/release_report",
        {
            "begin_date": begin_date.astimezone(UTC).isoformat(timespec="seconds").replace("+00:00", "Z"),
            "end_date": end_date.astimezone(UTC).isoformat(timespec="seconds").replace("+00:00", "Z"),
        },
    )
    remote_id = str(result.get("id") or "")
    if not remote_id:
        raise ValueError("Mercado Pago não retornou o identificador do relatório")
    task = MercadoPagoReportTask(
        account_id=account.id,
        remote_task_id=remote_id,
        status=str(result.get("status") or "pending")[:30],
        begin_date=begin_date.astimezone(UTC),
        end_date=end_date.astimezone(UTC),
        file_name=str(result.get("file_name") or "")[:255] or None,
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


def process_release_report(db: Session, task: MercadoPagoReportTask) -> str:
    from app.integrations.mercadopago.client import MercadoPagoClient

    account = db.get(MercadoPagoAccount, task.account_id)
    if account is None or not account.active:
        task.status = "unavailable"
        db.add(task)
        db.commit()
        return task.status
    client = MercadoPagoClient(db, account)
    status = client.get(f"/v1/account/release_report/task/{task.remote_task_id}")
    remote_status = str(status.get("status") or "pending").lower()
    file_name = str(status.get("file_name") or task.file_name or "")
    terminal = remote_status not in {
        "pending", "processing", "in_process", "created", "running", "queued"
    }
    if not file_name and terminal:
        listing = client.get("/v1/account/release_report/list", {"limit": 30, "offset": 0})
        reports = listing.get("results") or []
        report_id = str(status.get("report_id") or "")
        candidate = next(
            (
                row for row in reports
                if isinstance(row, dict)
                and (
                    str(row.get("report_id") or "") == report_id
                    or str(row.get("id") or "") == task.remote_task_id
                )
            ),
            None,
        )
        if candidate:
            file_name = str(candidate.get("file_name") or "")
    if not file_name:
        if remote_status in {"error", "failed", "failure"}:
            task.status = "failed"
            task.error = "Mercado Pago não conseguiu gerar o relatório"
            db.add(task)
            db.commit()
            return task.status
        task.status = remote_status[:30]
        db.add(task)
        db.commit()
        return task.status
    content = client.download(f"/v1/account/release_report/{file_name}")
    first_line = content.splitlines()[0] if content.splitlines() else ""
    delimiter = ";" if first_line.count(";") > first_line.count(",") else ","
    reader = csv.DictReader(io.StringIO(content), delimiter=delimiter)
    for raw in reader:
        row = {str(key or "").strip().upper(): str(value or "").strip() for key, value in raw.items()}
        record_type = row.get("RECORD_TYPE", "").lower()
        if not record_type or record_type in {"total", "subtotal"}:
            continue
        canonical = "|".join(row.get(key, "") for key in sorted(row))
        row_hash = hashlib.sha256(canonical.encode()).hexdigest()
        movement = db.scalar(
            select(MercadoPagoMovement).where(MercadoPagoMovement.row_hash == row_hash)
        )
        if movement is None:
            movement = MercadoPagoMovement(account_id=account.id, row_hash=row_hash)
        movement.account_id = account.id
        movement.report_task_id = task.id
        movement.source_id = row.get("SOURCE_ID", "")[:100] or None
        movement.record_type = record_type[:40]
        movement.description = row.get("DESCRIPTION", "")[:100] or None
        movement.date = _datetime(row.get("DATE"))
        movement.net_credit_amount = _decimal(row.get("NET_CREDIT_AMOUNT"))
        movement.net_debit_amount = _decimal(row.get("NET_DEBIT_AMOUNT"))
        movement.gross_amount = _decimal(row.get("GROSS_AMOUNT"))
        movement.fee_amount = _decimal(row.get("MP_FEE_AMOUNT"))
        movement.payment_method = row.get("PAYMENT_METHOD", "")[:80] or None
        db.add(movement)
    task.status = "completed"
    task.file_name = file_name[:255]
    task.error = None
    db.add(task)
    account.last_sync_at = datetime.now(UTC)
    db.add(account)
    db.commit()
    return task.status
