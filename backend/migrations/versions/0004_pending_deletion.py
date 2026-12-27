"""Hide conversations while an active generation is being interrupted."""

import sqlalchemy as sa
from alembic import op

revision = "0004"
down_revision = "0003"


def upgrade():
    op.add_column("conversations", sa.Column("removed_at", sa.DateTime(timezone=True)))
    op.create_index("ix_conversations_removed_at", "conversations", ["removed_at"])


def downgrade():
    op.execute("""DO $$ BEGIN IF EXISTS(SELECT 1 FROM conversations WHERE removed_at IS NOT NULL)
        THEN RAISE EXCEPTION 'Finalizar exclusões pendentes antes de reverter'; END IF; END $$""")
    op.drop_column("conversations", "removed_at")
