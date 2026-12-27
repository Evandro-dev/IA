"""Support accounts proved by a provider and independent email verification."""

import sqlalchemy as sa
from alembic import op

revision = "0011"
down_revision = "0010"
branch_labels = None
depends_on = None


def upgrade():
    op.alter_column("accounts", "password_hash", nullable=True)
    op.alter_column("pending_signups", "password_hash", nullable=True)
    for name in ("provider", "issuer", "subject"):
        op.add_column("pending_signups", sa.Column(name, sa.String()))
    op.create_check_constraint(
        "ck_signup_method",
        "pending_signups",
        "(password_hash IS NOT NULL AND provider IS NULL AND issuer IS NULL AND subject IS NULL) OR (password_hash IS NULL AND provider IS NOT NULL AND issuer IS NOT NULL AND subject IS NOT NULL)",
    )


def downgrade():
    raise RuntimeError("Não reintroduza senha obrigatória com contas sociais.")
