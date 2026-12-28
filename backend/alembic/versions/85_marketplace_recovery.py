"""Durable marketplace recovery and backup request after OAuth connection."""
from alembic import op
import sqlalchemy as sa

revision = "85_marketplace_recovery"
down_revision = "84_full_stock_origin"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("marketplace_inbox",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("seller_id", sa.String(80), nullable=False),
        sa.Column("topic", sa.String(40), nullable=False),
        sa.Column("resource", sa.String(255), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("processed_revision", sa.Integer(), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False),
        sa.Column("received_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("next_attempt_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("lease_until", sa.DateTime(timezone=True)),
        sa.Column("lease_owner", sa.String(36)),
        sa.Column("last_error", sa.String(80)),
    )
    op.create_index("ix_marketplace_inbox_seller_id", "marketplace_inbox", ["seller_id"])
    op.create_index("ix_marketplace_inbox_next_attempt_at", "marketplace_inbox", ["next_attempt_at"])
    op.create_table("marketplace_recovery",
        sa.Column("account_id", sa.String(36), sa.ForeignKey("marketplace_accounts.id"), primary_key=True),
        sa.Column("discovered_until", sa.DateTime(timezone=True)),
        sa.Column("last_attempt_at", sa.DateTime(timezone=True)),
        sa.Column("last_success_at", sa.DateTime(timezone=True)),
        sa.Column("last_error", sa.Text()),
        sa.Column("lease_until", sa.DateTime(timezone=True)),
        sa.Column("lease_owner", sa.String(36)),
    )
    op.add_column("erp_settings", sa.Column("backup_requested_at", sa.DateTime(timezone=True)))


def downgrade():
    op.drop_column("erp_settings", "backup_requested_at")
    op.drop_table("marketplace_recovery")
    op.drop_table("marketplace_inbox")
