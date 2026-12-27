"""Test upgrade of populated 0002 and 0004 schemas in a new, isolated validation target."""

import subprocess
from uuid import uuid4

from backup import DB, PG, ROOT, TEST

SEED = """
BEGIN;
INSERT INTO accounts(id,username,password_hash,admin,preferences)
    VALUES (gen_random_uuid(),'fixture','disabled',false,'{}');
INSERT INTO projects(id,owner,title) SELECT gen_random_uuid(),id,'Projeto' FROM accounts;
INSERT INTO conversations(id,owner,project_id,title,updated_at)
    SELECT gen_random_uuid(),owner,id,'Historico',now() FROM projects;
INSERT INTO memory_items(id,conversation_id,key,text)
    SELECT gen_random_uuid(),id,'idioma','pt-BR' FROM conversations;
INSERT INTO messages(id,conversation_id,role,text,details)
    SELECT gen_random_uuid(),id,'user','Antes da migration','{}' FROM conversations;
INSERT INTO resources(id,owner,conversation_id,kind,remote,name,mime,size,deleting)
    SELECT gen_random_uuid(),owner,id,'file','fixture','notes.txt','text/plain',6,false FROM conversations;
COMMIT;
"""
CHECK = """
SELECT a.id,p.id,c.id,m.id,m.text,n.id,n.key,n.text,r.id,r.remote
FROM accounts a JOIN projects p ON p.owner=a.id
JOIN conversations c ON c.project_id=p.id AND c.owner=a.id
JOIN messages m ON m.conversation_id=c.id
JOIN memory_items n ON n.conversation_id=c.id
JOIN resources r ON r.conversation_id=c.id AND r.owner=a.id
"""


IDENTITY_SEED = """
BEGIN;
INSERT INTO accounts(id,username,password_hash,admin,preferences)
VALUES(gen_random_uuid(),'fixture_admin','legacy_fixture',true,'{"mode":"auto","extra":42}');
INSERT INTO sessions(id,owner,digest,csrf,calls,expires_at)
SELECT gen_random_uuid(),id,'digest_'||username,'csrf_'||username,7,now()+interval '6 hours' FROM accounts;
COMMIT;
"""
IDENTITY_CHECK = """
SELECT a.id,a.username,a.password_hash,a.admin,a.preferences,s.id,s.owner,s.digest,s.csrf,s.calls,s.expires_at
FROM accounts a JOIN sessions s ON a.id=s.owner
"""


def main():
    name = "ia_upgrade_" + uuid4().hex[:12]
    admin = 'export PGPASSWORD="$(cat /run/secrets/postgres_password)" && exec '
    subprocess.run(TEST + PG + [admin + "createdb -U postgres -O ia " + name], cwd=ROOT, check=True)

    def sql(statement: str):
        return subprocess.check_output(
            TEST + PG + [DB + "psql -wXqAt -v ON_ERROR_STOP=1 -U ia -d " + name],
            cwd=ROOT,
            input=statement.encode(),
        ).strip()

    def alembic(command: str):
        configure = 'export WORK_MODE=test OPENAI_ENABLED=false AI_PROVIDER=disabled; url=$(cat /run/secrets/database_url); export DATABASE_URL="${url%/*}/'
        subprocess.run(
            TEST
            + ["exec", "-T", "api", "sh", "-ec", configure + name + '"; exec alembic ' + command],
            cwd=ROOT,
            check=True,
        )

    alembic("upgrade 0002")
    before = sql(SEED + CHECK)
    if not before or not before.endswith(b"|fixture"):
        raise RuntimeError("Dados de controle ausentes")
    alembic("upgrade 0004")
    old = sql(IDENTITY_SEED + IDENTITY_CHECK + " ORDER BY a.id")
    if len(old.splitlines()) != 2:
        raise RuntimeError("Sessões de controle ausentes")
    alembic("upgrade head")
    alembic("check")
    after = sql(
        CHECK
        + " WHERE n.owner=a.id AND n.version=1 AND n.origin='manual' AND r.digest IS NULL AND c.removed_at IS NULL"
    )
    if before != after:
        raise RuntimeError("Inconsistência após migração")
    migrated = sql(
        IDENTITY_CHECK
        + """
        WHERE a.status='active' AND a.password_policy='legacy' AND a.security_version=1
            AND s.security_version=1 AND s.last_seen_at IS NULL
            AND NOT EXISTS (SELECT 1 FROM account_emails)
            AND NOT EXISTS (SELECT 1 FROM account_profiles)
        ORDER BY a.id"""
    )
    if old != migrated:
        raise RuntimeError("Identidades ou sessões não preservadas")
    print("Conta, administrador, preferências, credenciais e sessões preservadas")
    print("IDs, vínculos, mensagem, memória e referência anterior preservados em", name)


if __name__ == "__main__":
    main()
