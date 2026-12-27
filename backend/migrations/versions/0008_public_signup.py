"""Public signups and case-insensitive usernames. No legacy rewrite."""

import sqlalchemy as sa
from alembic import op

revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None


def upgrade():
    op.create_index(
        "uq_accounts_username_lower", "accounts", [sa.text("lower(username)")], unique=True
    )
    op.add_column("accounts", sa.Column("username_changed_at", sa.DateTime(timezone=True)))
    op.create_table(
        "pending_signups",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False, index=True),
        sa.Column("address", sa.String(), nullable=False),
        sa.Column("full_name", sa.String(), nullable=False),
        sa.Column("password_hash", sa.String(), nullable=False),
        sa.Column("browser_digest", sa.String(), nullable=False, unique=True),
        sa.Column("version", sa.String(), nullable=False),
    )


def downgrade():
    raise RuntimeError("Preserve a revisão aditiva e recue a aplicação.")
