"""Mercado Livre Full identifiers linked to ERP products."""
from alembic import op
import sqlalchemy as sa

revision = "83_product_full_codes"
down_revision = '82_mercadopago_finance'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "product_full_codes",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("account_id", sa.String(36), sa.ForeignKey("marketplace_accounts.id", ondelete="CASCADE"), nullable=False),
        sa.Column("product_id", sa.String(36), sa.ForeignKey("products.id", ondelete="CASCADE"), nullable=False),
        sa.Column("code", sa.String(100), nullable=False),
        sa.Column("item_id", sa.String(100), nullable=False),
        sa.Column("variation_id", sa.String(100)),
        sa.Column("synced_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("account_id", "code", "product_id", name="uq_product_full_code"),
    )
    op.create_index("ix_product_full_codes_product_id", "product_full_codes", ["product_id"])
    op.create_index("ix_product_full_codes_code", "product_full_codes", ["code"])


def downgrade():
    op.drop_table("product_full_codes")
