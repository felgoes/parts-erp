from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, Field


class MercadoPagoConfigOut(BaseModel):
    client_id: str
    client_secret_configured: bool
    webhook_secret_configured: bool
    redirect_uri: str


class MercadoPagoConfigUpdate(BaseModel):
    client_id: str = Field(max_length=120)
    client_secret: str | None = Field(default=None, max_length=500)
    webhook_secret: str | None = Field(default=None, max_length=500)
    redirect_uri: str = Field(max_length=500)


class MercadoPagoStatus(BaseModel):
    configured: bool
    connected: bool
    seller_id: str | None = None
    nickname: str | None = None
    token_expires_at: datetime | None = None
    last_sync_at: datetime | None = None


class MercadoPagoPaymentOut(BaseModel):
    payment_id: str
    status: str
    status_detail: str | None
    currency_id: str
    gross_amount: Decimal
    net_amount: Decimal | None
    fee_amount: Decimal
    refunded_amount: Decimal
    payment_method_id: str | None
    payment_type_id: str | None
    date_created: datetime | None
    date_approved: datetime | None
    money_release_date: datetime | None


class MercadoPagoReleaseDay(BaseModel):
    date: date
    amount: Decimal
    count: int


class MercadoPagoMovementOut(BaseModel):
    date: datetime | None
    record_type: str
    description: str | None
    net_credit_amount: Decimal
    net_debit_amount: Decimal
    gross_amount: Decimal
    fee_amount: Decimal
    payment_method: str | None


class MercadoPagoOverview(BaseModel):
    connected: bool
    period_start: date
    period_end: date
    gross_received: Decimal
    net_received: Decimal
    fees: Decimal
    refunded: Decimal
    pending_amount: Decimal
    upcoming_release_amount: Decimal
    available_balance: Decimal | None
    wallet_credits: Decimal
    wallet_debits: Decimal
    report_status: str | None
    report_updated_at: datetime | None
    wallet_movements: list[MercadoPagoMovementOut]
    upcoming_release_count: int
    last_sync_at: datetime | None
    recent_payments: list[MercadoPagoPaymentOut]
    releases: list[MercadoPagoReleaseDay]


class MercadoPagoReportStatus(BaseModel):
    status: str
    created_at: datetime
    error: str | None = None
