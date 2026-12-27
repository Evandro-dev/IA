"""Local continuity, searchable memory, run provenance and file references."""

from alembic import op

revision = "0003"
down_revision = "0002"


def upgrade():
    op.execute("""
    ALTER TABLE conversations ADD COLUMN pinned_at timestamptz, ADD COLUMN archived_at timestamptz;
    CREATE INDEX ix_recent ON conversations (owner,archived_at,updated_at DESC,id DESC);
    CREATE INDEX ix_project_recent ON conversations (owner,project_id,updated_at DESC,id DESC);
    ALTER TABLE runs ADD COLUMN provider varchar NOT NULL DEFAULT 'openai';
    ALTER TABLE messages ADD COLUMN run_id uuid REFERENCES runs ON DELETE SET NULL;
    CREATE INDEX ix_messages_run_id ON messages(run_id);
    ALTER TABLE memory_items ALTER COLUMN conversation_id DROP NOT NULL,
      ADD COLUMN owner uuid REFERENCES accounts ON DELETE RESTRICT,
      ADD COLUMN project_id uuid REFERENCES projects ON DELETE CASCADE,
      ADD COLUMN origin varchar NOT NULL DEFAULT 'manual',
      ADD COLUMN version integer NOT NULL DEFAULT 1,
      ADD COLUMN updated_at timestamptz NOT NULL DEFAULT now(),
      ADD CONSTRAINT memory_single_scope CHECK(conversation_id IS NULL OR project_id IS NULL);
    UPDATE memory_items m SET owner=c.owner, updated_at=m.created_at FROM conversations c WHERE c.id=m.conversation_id;
    ALTER TABLE memory_items ALTER COLUMN owner SET NOT NULL;
    CREATE INDEX ix_memory_items_owner ON memory_items(owner);
    CREATE UNIQUE INDEX uq_memory_global ON memory_items(owner,key) WHERE project_id IS NULL AND conversation_id IS NULL;
    CREATE UNIQUE INDEX uq_memory_project ON memory_items(project_id,key) WHERE project_id IS NOT NULL;
    CREATE TABLE summaries(
       id uuid PRIMARY KEY, created_at timestamptz NOT NULL DEFAULT now(),
       conversation_id uuid NOT NULL UNIQUE REFERENCES conversations ON DELETE CASCADE,
       first_id uuid NOT NULL,last_id uuid NOT NULL,last_at timestamptz NOT NULL,
       version integer NOT NULL,text varchar NOT NULL,updated_at timestamptz NOT NULL DEFAULT now()
    );
    ALTER TABLE resources ADD COLUMN digest varchar, ADD COLUMN saved boolean NOT NULL DEFAULT false,
        ADD COLUMN project_id uuid REFERENCES projects ON DELETE RESTRICT, ADD COLUMN remote_expires_at timestamptz;
    CREATE INDEX ix_resources_project_id ON resources(project_id);
    CREATE INDEX ix_resources_digest ON resources(digest);
    ALTER TABLE tasks ADD COLUMN failure varchar;
    """)
    for table, col in (("conversations", "title"), ("messages", "text"), ("memory_items", "text")):
        for lang in ("simple", "portuguese"):
            op.execute(
                f"CREATE INDEX ix_{table}_{lang} ON {table} USING gin(to_tsvector('{lang}'::regconfig,{col}))"
            )


def downgrade():
    op.execute("""
    DO $$ BEGIN
       IF EXISTS (SELECT 1 FROM memory_items WHERE conversation_id IS NULL)
          OR EXISTS (SELECT 1 FROM resources WHERE digest IS NOT NULL)
          OR EXISTS (SELECT 1 FROM runs WHERE provider='mock') THEN
          RAISE EXCEPTION 'Exporte os dados locais antes de reverter';
       END IF;
    END $$;
    ALTER TABLE tasks DROP COLUMN failure;
    ALTER TABLE resources DROP COLUMN digest, DROP COLUMN saved, DROP COLUMN project_id, DROP COLUMN remote_expires_at;
    DROP TABLE summaries;
    ALTER TABLE memory_items DROP COLUMN owner, DROP COLUMN project_id, DROP COLUMN version, DROP COLUMN updated_at, DROP COLUMN origin, ALTER COLUMN conversation_id SET NOT NULL;
    ALTER TABLE messages DROP COLUMN run_id;
    ALTER TABLE runs DROP COLUMN provider;
    DROP INDEX ix_project_recent;
    ALTER TABLE conversations DROP COLUMN pinned_at, DROP COLUMN archived_at;
    """)
    for table in ("conversations", "messages", "memory_items"):
        for lang in ("simple", "portuguese"):
            op.drop_index(f"ix_{table}_{lang}")
