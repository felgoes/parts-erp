import hashlib
import hmac
from datetime import UTC, date, datetime
from decimal import Decimal

from sqlalchemy import func, select

from app.api.routes.integrations_mercadopago_finance import overview
from app.api.routes.webhooks_mercadopago import _valid_signature
from app.integrations.mercadopago import finance
from app.models import MercadoPagoAccount, MercadoPagoMovement, MercadoPagoPayment, MercadoPagoReportTask


def account(db):
    row = MercadoPagoAccount(
        seller_id="12345", nickname="seller", encrypted_access_token="encrypted",
        encrypted_refresh_token="encrypted", active=True,
    )
    db.add(row)
    db.commit()
    return row


def test_webhook_hmac_is_checked_for_id_and_request_id():
    signing_key = "test-key"
    manifest = "id:123;request-id:req-1;ts:1700000000;"
    digest = hmac.new(signing_key.encode(), manifest.encode(), hashlib.sha256).hexdigest()
    signature = f"ts=1700000000,v1={digest}"
    assert _valid_signature(signature, "req-1", "123", signing_key)
    assert not _valid_signature(signature, "req-other", "123", signing_key)
    assert not _valid_signature(signature, "req-1", "999", signing_key)


def test_payment_upsert_is_idempotent_and_uses_decimal_amounts(db):
    owner = account(db)
    data = {
        "id": 991, "collector_id": 12345, "status": "approved", "currency_id": "BRL",
        "transaction_amount": "125.50",
        "transaction_details": {"net_received_amount": "117.00"},
        "fee_details": [{"amount": "8.50"}],
        "date_approved": "2026-11-30T10:01:00-03:00",
        "money_release_date": "2026-12-02T00:00:00-03:00",
    }
    finance.upsert_payment(db, owner, data)
    db.commit()
    data["status"] = "refunded"
    data["transaction_amount_refunded"] = "125.50"
    finance.upsert_payment(db, owner, data)
    db.commit()
    row = db.scalars(select(MercadoPagoPayment)).one()
    assert db.scalar(select(func.count()).select_from(MercadoPagoPayment)) == 1
    assert (row.status, row.transaction_amount, row.net_received_amount) == (
        "refunded", Decimal("125.50"), Decimal("117.00")
    )
    assert row.fee_amount == Decimal("8.50")
    assert row.refunded_amount == Decimal("125.50")


def test_report_import_keeps_credits_debits_and_skips_totals(db, monkeypatch):
    owner = account(db)
    task = MercadoPagoReportTask(
        account_id=owner.id, remote_task_id="77", status="pending",
        begin_date=datetime(2026, 11, 1, tzinfo=UTC),
        end_date=datetime(2026, 11, 30, tzinfo=UTC),
    )
    db.add(task)
    db.commit()
    content = '''DATE;SOURCE_ID;RECORD_TYPE;DESCRIPTION;NET_CREDIT_AMOUNT;NET_DEBIT_AMOUNT;GROSS_AMOUNT;MP_FEE_AMOUNT;PAYMENT_METHOD
2026-11-01T00:00:00Z;;initial_available_balance;balance;1000.00;0.00;1000.00;0.00;
2026-11-02T00:00:00Z;123;release;payment;50.00;0.00;55.00;5.00;visa
2026-11-03T00:00:00Z;456;release;withdrawal;0.00;20.00;-20.00;0.00;pix
2026-11-30T00:00:00Z;;total;;1050.00;20.00;1035.00;5.00;
'''

    class FakeClient:
        def __init__(self, *_args):
            pass

        def get(self, path, params=None):
            assert path == "/v1/account/release_report/task/77"
            return {"status": "processed", "file_name": "release.csv"}

        def download(self, path):
            assert path.endswith("release.csv")
            return content

    monkeypatch.setattr("app.integrations.mercadopago.client.MercadoPagoClient", FakeClient)
    assert finance.process_release_report(db, task) == "completed"
    rows = list(db.scalars(select(MercadoPagoMovement)))
    assert len(rows) == 3
    assert sum((r.net_credit_amount for r in rows), Decimal("0")) == Decimal("1050.00")
    assert sum((r.net_debit_amount for r in rows), Decimal("0")) == Decimal("20.00")


def test_finance_period_uses_sao_paulo_calendar_day_bounds(db):
    owner = account(db)
    db.add(MercadoPagoPayment(
        account_id=owner.id, external_payment_id="boundary", status="approved",
        currency_id="BRL", transaction_amount=Decimal("40"),
        net_received_amount=Decimal("37"), fee_amount=Decimal("3"),
        refunded_amount=Decimal("0"),
        date_approved=datetime(2026, 11, 30, 3, 0, tzinfo=UTC), live_mode=True,
    ))
    db.commit()
    result = overview(date(2026, 11, 30), date(2026, 11, 30), db, None)
    assert result.gross_received == Decimal("40.00")
    assert result.net_received == Decimal("37.00")
    assert result.period_start == result.period_end == date(2026, 11, 30)
