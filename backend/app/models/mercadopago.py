from datetime import datetime
from decimal import Decimal

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Numeric, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.models.base import TimestampMixin, new_id


class MercadoPagoConfig(TimestampMixin, Base):
    __tablename__ = "mercadopago_config"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    client_id: Mapped[str] = mapped_column(String(120), default="")
    encrypted_client_secret: Mapped[str | None] = mapped_column(Text)
    redirect_uri: Mapped[str | None] = mapped_column(String(500))
    encrypted_webhook_secret: Mapped[str | None] = mapped_column(Text)


class MercadoPagoAccount(TimestampMixin, Base):
    __tablename__ = "mercadopago_accounts"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    seller_id: Mapped[str] = mapped_column(String(80), unique=True)
    nickname: Mapped[str | None] = mapped_column(String(160))
    encrypted_access_token: Mapped[str] = mapped_column(Text)
    encrypted_refresh_token: Mapped[str | None] = mapped_column(Text)
    token_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    last_sync_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class MercadoPagoPayment(TimestampMixin, Base):
    __tablename__ = "mercadopago_payments"
    __table_args__ = (
        UniqueConstraint("external_payment_id", name="uq_mercadopago_external_payment_id"),
        Index("ix_mercadopago_payments_release", "account_id", "money_release_date"),
        Index("ix_mercadopago_payments_updated", "account_id", "date_last_updated"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    account_id: Mapped[str] = mapped_column(
        ForeignKey("mercadopago_accounts.id", ondelete="CASCADE"), index=True
    )
    external_payment_id: Mapped[str] = mapped_column(String(80))
    status: Mapped[str] = mapped_column(String(40), index=True)
    status_detail: Mapped[str | None] = mapped_column(String(80))
    currency_id: Mapped[str] = mapped_column(String(10), default="BRL")
    transaction_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=0)
    net_received_amount: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))
    fee_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=0)
    refunded_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=0)
    payment_method_id: Mapped[str | None] = mapped_column(String(80))
    payment_type_id: Mapped[str | None] = mapped_column(String(80))
    operation_type: Mapped[str | None] = mapped_column(String(80))
    date_created: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    date_approved: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    date_last_updated: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    money_release_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    live_mode: Mapped[bool] = mapped_column(Boolean, default=False)


class MercadoPagoReportTask(TimestampMixin, Base):
    __tablename__ = "mercadopago_report_tasks"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    account_id: Mapped[str] = mapped_column(
        ForeignKey("mercadopago_accounts.id", ondelete="CASCADE"), index=True
    )
    remote_task_id: Mapped[str] = mapped_column(String(80), unique=True)
    status: Mapped[str] = mapped_column(String(30), default="pending")
    begin_date: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    end_date: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    file_name: Mapped[str | None] = mapped_column(String(255))
    error: Mapped[str | None] = mapped_column(String(250))


class MercadoPagoMovement(TimestampMixin, Base):
    __tablename__ = "mercadopago_movements"
    __table_args__ = (
        UniqueConstraint("row_hash", name="uq_mercadopago_movements_row_hash"),
        Index("ix_mercadopago_movements_account_date", "account_id", "date"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    account_id: Mapped[str] = mapped_column(
        ForeignKey("mercadopago_accounts.id", ondelete="CASCADE"), index=True
    )
    report_task_id: Mapped[str | None] = mapped_column(
        ForeignKey("mercadopago_report_tasks.id", ondelete="SET NULL")
    )
    row_hash: Mapped[str] = mapped_column(String(64))
    source_id: Mapped[str | None] = mapped_column(String(100))
    record_type: Mapped[str] = mapped_column(String(40))
    description: Mapped[str | None] = mapped_column(String(100))
    date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    net_credit_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=0)
    net_debit_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=0)
    gross_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=0)
    fee_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=0)
    payment_method: Mapped[str | None] = mapped_column(String(80))
