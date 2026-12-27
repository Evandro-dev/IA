"""account_identity"""

import sqlalchemy as sa
from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "account_emails",
        sa.Column("account_id", sa.Uuid(), nullable=False),
        sa.Column("address", sa.String(), nullable=False),
        sa.Column("comparison_key", sa.String(), nullable=False),
        sa.Column("verified_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["account_id"], ["accounts.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("account_id"),
        sa.UniqueConstraint("comparison_key"),
    )
    op.create_table(
        "account_profiles",
        sa.Column("account_id", sa.Uuid(), nullable=False),
        sa.Column("full_name", sa.String(), nullable=False),
        sa.Column("display_name", sa.String(), nullable=True),
        sa.Column("locale", sa.String(), server_default="pt-BR", nullable=False),
        sa.Column("time_zone", sa.String(), server_default="UTC", nullable=False),
        sa.Column("version", sa.Integer(), server_default="1", nullable=False),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["account_id"], ["accounts.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("account_id"),
    )
    op.add_column(
        "accounts", sa.Column("status", sa.String(), server_default="active", nullable=False)
    )
    op.add_column(
        "accounts", sa.Column("security_version", sa.Integer(), server_default="1", nullable=False)
    )
    op.add_column(
        "accounts",
        sa.Column("preferences_version", sa.Integer(), server_default="1", nullable=False),
    )
    op.add_column(
        "accounts",
        sa.Column("password_policy", sa.String(), server_default="legacy", nullable=False),
    )
    op.add_column(
        "accounts", sa.Column("password_changed_at", sa.DateTime(timezone=True), nullable=True)
    )
    op.add_column(
        "sessions", sa.Column("security_version", sa.Integer(), server_default="1", nullable=False)
    )
    op.add_column("sessions", sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column(
        "sessions", sa.Column("authenticated_at", sa.DateTime(timezone=True), nullable=True)
    )
    op.add_column("sessions", sa.Column("reauth_until", sa.DateTime(timezone=True), nullable=True))
    op.add_column("sessions", sa.Column("reauth_purpose", sa.String(), nullable=True))
    op.add_column("sessions", sa.Column("client_label", sa.String(), nullable=True))
    op.add_column(
        "sessions", sa.Column("method", sa.String(), server_default="password", nullable=False)
    )
    op.create_index("ix_session_owner_expiry", "sessions", ["owner", "expires_at"], unique=False)
    op.create_check_constraint("ck_account_status", "accounts", "status IN ('active','disabled')")
    op.create_check_constraint(
        "ck_account_policy", "accounts", "password_policy IN ('legacy','nfc')"
    )


def downgrade() -> None:
    raise RuntimeError(
        "Revisão de identidade irreversível. Preserve os dados e use uma revisão corretiva."
    )
