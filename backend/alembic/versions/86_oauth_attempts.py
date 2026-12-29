"""Track pending provider authorizations."""
from alembic import op
import sqlalchemy as sa

revision = "86_oauth_attempts"
down_revision = "85_marketplace_recovery"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("oauth_attempts",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("provider", sa.String(20), nullable=False),
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("password_version", sa.String(64), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_oauth_attempts_expires_at", "oauth_attempts", ["expires_at"])


def downgrade():
    op.drop_table("oauth_attempts")
