"""Persist shipment stock origin and Full transfers."""
from alembic import op
import sqlalchemy as sa

revision = "84_full_stock_origin"
down_revision = "83_product_full_codes"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("invoice_items", sa.Column("stock_origin", sa.String(16)))
    op.add_column("ml_full_inventories", sa.Column("operations_retry_at", sa.DateTime(timezone=True)))
    op.add_column("ml_full_inventories", sa.Column("operations_failures", sa.Integer(), nullable=False, server_default="0"))
    op.add_column("ml_full_shipment_items", sa.Column(
        "stock_product_id", sa.String(36),
    ))
    op.add_column("ml_full_shipment_items", sa.Column(
        "separated_quantity", sa.Integer(), nullable=False, server_default="0",
    ))
    op.add_column("ml_full_shipment_items", sa.Column(
        "returned_quantity", sa.Integer(), nullable=False, server_default="0",
    ))


def downgrade():
    op.drop_column("ml_full_shipment_items", "returned_quantity")
    op.drop_column("ml_full_shipment_items", "separated_quantity")
    op.drop_column("ml_full_shipment_items", "stock_product_id")
    op.drop_column("invoice_items", "stock_origin")
    op.drop_column("ml_full_inventories", "operations_failures")
    op.drop_column("ml_full_inventories", "operations_retry_at")
