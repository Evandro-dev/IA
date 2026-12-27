"""Extend the existing transactional outbox. Keep historical states."""

import sqlalchemy as sa
from alembic import op

revision = "0010"
down_revision = "0009"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("mail_outbox", sa.Column("provider", sa.String()))
    op.add_column("mail_outbox", sa.Column("external_id", sa.String()))
    op.add_column(
        "mail_outbox",
        sa.Column("template_version", sa.String(), nullable=False, server_default="1"),
    )
    op.add_column(
        "mail_outbox",
        sa.Column(
            "available_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
    )
    op.create_unique_constraint("uq_mail_provider_id", "mail_outbox", ["provider", "external_id"])
    for name in ["mail_attempts", "mail_events"]:
        cols = [
            sa.Column("id", sa.Uuid(), primary_key=True),
            sa.Column(
                "created_at",
                sa.DateTime(timezone=True),
                server_default=sa.text("now()"),
                nullable=False,
            ),
            sa.Column(
                "outbox_id",
                sa.Uuid(),
                sa.ForeignKey("mail_outbox.id", ondelete="CASCADE"),
                nullable=False,
                index=True,
            ),
            sa.Column("provider", sa.String(), nullable=False),
            sa.Column("state", sa.String(), nullable=False),
        ]
        if name == "mail_attempts":
            op.create_table(
                name,
                *cols,
                sa.Column("ordinal", sa.Integer(), nullable=False),
                sa.Column("latency_ms", sa.Integer()),
                sa.Column("error", sa.String()),
                sa.UniqueConstraint("outbox_id", "ordinal"),
            )
        else:
            op.create_table(
                name,
                *cols,
                sa.Column("event_id", sa.String(), nullable=False),
                sa.UniqueConstraint("provider", "event_id"),
            )


def downgrade():
    raise RuntimeError("Preserve o histórico das tentativas e reconcilie o correio.")
