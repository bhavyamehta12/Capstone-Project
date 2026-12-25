"""Track email code verification and failed attempts."""
import sqlalchemy as sa
from alembic import op

revision = "009"
down_revision = "008"


def upgrade():
    op.add_column("password_reset_tokens", sa.Column("otp_hash", sa.String(64)))
    op.add_column("password_reset_tokens", sa.Column("verified_at", sa.DateTime(timezone=True)))
    op.add_column("password_reset_tokens", sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"))
    op.execute("UPDATE password_reset_tokens SET used_at = CURRENT_TIMESTAMP WHERE used_at IS NULL")


def downgrade():
    op.execute("UPDATE password_reset_tokens SET used_at = CURRENT_TIMESTAMP WHERE used_at IS NULL")
    for name in ("attempts", "verified_at", "otp_hash"):
        op.drop_column("password_reset_tokens", name)
