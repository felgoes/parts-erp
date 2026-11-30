from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "82_mercadopago_finance"
down_revision: str | None = "81_marketplace_dashboard_sync"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "mercadopago_config",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("client_id", sa.String(length=120), nullable=False),
        sa.Column("encrypted_client_secret", sa.Text(), nullable=True),
        sa.Column("redirect_uri", sa.String(length=500), nullable=True),
        sa.Column("encrypted_webhook_secret", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "mercadopago_accounts",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("seller_id", sa.String(length=80), nullable=False),
        sa.Column("nickname", sa.String(length=160), nullable=True),
        sa.Column("encrypted_access_token", sa.Text(), nullable=False),
        sa.Column("encrypted_refresh_token", sa.Text(), nullable=True),
        sa.Column("token_expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("active", sa.Boolean(), nullable=False),
        sa.Column("last_sync_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("seller_id", name="uq_mercadopago_accounts_seller_id"),
    )
    op.create_table(
        "mercadopago_payments",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("account_id", sa.String(length=36), nullable=False),
        sa.Column("external_payment_id", sa.String(length=80), nullable=False),
        sa.Column("status", sa.String(length=40), nullable=False),
        sa.Column("status_detail", sa.String(length=80), nullable=True),
        sa.Column("currency_id", sa.String(length=10), nullable=False),
        sa.Column("transaction_amount", sa.Numeric(14, 2), nullable=False),
        sa.Column("net_received_amount", sa.Numeric(14, 2), nullable=True),
        sa.Column("fee_amount", sa.Numeric(14, 2), nullable=False),
        sa.Column("refunded_amount", sa.Numeric(14, 2), nullable=False),
        sa.Column("payment_method_id", sa.String(length=80), nullable=True),
        sa.Column("payment_type_id", sa.String(length=80), nullable=True),
        sa.Column("operation_type", sa.String(length=80), nullable=True),
        sa.Column("date_created", sa.DateTime(timezone=True), nullable=True),
        sa.Column("date_approved", sa.DateTime(timezone=True), nullable=True),
        sa.Column("date_last_updated", sa.DateTime(timezone=True), nullable=True),
        sa.Column("money_release_date", sa.DateTime(timezone=True), nullable=True),
        sa.Column("live_mode", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["account_id"], ["mercadopago_accounts.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("external_payment_id", name="uq_mercadopago_external_payment_id"),
    )
    op.create_index("ix_mercadopago_accounts_seller_id", "mercadopago_accounts", ["seller_id"])
    op.create_index("ix_mercadopago_payments_account_id", "mercadopago_payments", ["account_id"])
    op.create_index("ix_mercadopago_payments_status", "mercadopago_payments", ["status"])
    op.create_index(
        "ix_mercadopago_payments_release",
        "mercadopago_payments",
        ["account_id", "money_release_date"],
    )
    op.create_index(
        "ix_mercadopago_payments_updated",
        "mercadopago_payments",
        ["account_id", "date_last_updated"],
    )
    op.create_table(
        "mercadopago_report_tasks",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("account_id", sa.String(length=36), nullable=False),
        sa.Column("remote_task_id", sa.String(length=80), nullable=False),
        sa.Column("status", sa.String(length=30), nullable=False),
        sa.Column("begin_date", sa.DateTime(timezone=True), nullable=False),
        sa.Column("end_date", sa.DateTime(timezone=True), nullable=False),
        sa.Column("file_name", sa.String(length=255), nullable=True),
        sa.Column("error", sa.String(length=250), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["account_id"], ["mercadopago_accounts.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("remote_task_id", name="uq_mercadopago_report_tasks_remote_task_id"),
    )
    op.create_index(
        "ix_mercadopago_report_tasks_account_id", "mercadopago_report_tasks", ["account_id"]
    )
    op.create_table(
        "mercadopago_movements",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("account_id", sa.String(length=36), nullable=False),
        sa.Column("report_task_id", sa.String(length=36), nullable=True),
        sa.Column("row_hash", sa.String(length=64), nullable=False),
        sa.Column("source_id", sa.String(length=100), nullable=True),
        sa.Column("record_type", sa.String(length=40), nullable=False),
        sa.Column("description", sa.String(length=100), nullable=True),
        sa.Column("date", sa.DateTime(timezone=True), nullable=True),
        sa.Column("net_credit_amount", sa.Numeric(14, 2), nullable=False),
        sa.Column("net_debit_amount", sa.Numeric(14, 2), nullable=False),
        sa.Column("gross_amount", sa.Numeric(14, 2), nullable=False),
        sa.Column("fee_amount", sa.Numeric(14, 2), nullable=False),
        sa.Column("payment_method", sa.String(length=80), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["account_id"], ["mercadopago_accounts.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["report_task_id"], ["mercadopago_report_tasks.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("row_hash", name="uq_mercadopago_movements_row_hash"),
    )
    op.create_index("ix_mercadopago_movements_account_id", "mercadopago_movements", ["account_id"])
    op.create_index(
        "ix_mercadopago_movements_account_date", "mercadopago_movements", ["account_id", "date"]
    )


def downgrade() -> None:
    op.drop_index("ix_mercadopago_movements_account_date", table_name="mercadopago_movements")
    op.drop_index("ix_mercadopago_movements_account_id", table_name="mercadopago_movements")
    op.drop_table("mercadopago_movements")
    op.drop_index("ix_mercadopago_report_tasks_account_id", table_name="mercadopago_report_tasks")
    op.drop_table("mercadopago_report_tasks")
    op.drop_index("ix_mercadopago_payments_updated", table_name="mercadopago_payments")
    op.drop_index("ix_mercadopago_payments_release", table_name="mercadopago_payments")
    op.drop_index("ix_mercadopago_payments_status", table_name="mercadopago_payments")
    op.drop_index("ix_mercadopago_payments_account_id", table_name="mercadopago_payments")
    op.drop_table("mercadopago_payments")
    op.drop_index("ix_mercadopago_accounts_seller_id", table_name="mercadopago_accounts")
    op.drop_table("mercadopago_accounts")
    op.drop_table("mercadopago_config")
