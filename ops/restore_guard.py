"""Replay independent retirement markers only into the newly created recovery DB."""

import json
import re
import subprocess
from uuid import UUID

MARKERS = """
from pathlib import Path
import json
folder=Path('/srv/backend/data/objects/.retired')
if folder.is_symlink():
    raise ValueError('Diretório inválido')
print(json.dumps([p.name for p in folder.iterdir()] if folder.exists() else []))
"""


def read_markers(compose):
    data = subprocess.check_output(compose + ["exec", "-T", "api", "python", "-c", MARKERS])
    return {UUID(hex=key).hex for key in json.loads(data)}


def replay(command, database, retired):
    if not re.fullmatch("ia_recovery_[0-9a-f]{12}", database):
        raise ValueError("Destino fora do ensaio de restauração")
    if not retired:
        return
    keys = ",".join("('" + str(UUID(hex=key)) + "')" for key in retired)
    sql = (
        """
    BEGIN;
    CREATE TEMP TABLE retired (id uuid PRIMARY KEY) ON COMMIT DROP;
    INSERT INTO retired VALUES """
        + keys
        + """;
    UPDATE accounts SET status='disabled' WHERE id IN (SELECT id FROM retired);
    DELETE FROM sessions WHERE owner IN (SELECT id FROM retired);
    UPDATE tasks SET state='cancelled',lease=NULL WHERE owner IN (SELECT id FROM retired)
        AND state IN ('pending','running','queued');
    DO $guard$
    BEGIN
      IF to_regclass('public.account_deletions') IS NOT NULL THEN
        INSERT INTO account_deletions(account_id,state,due_at,next_attempt)
          SELECT id,'purging',now(),now() FROM retired WHERE id IN (SELECT id FROM accounts)
          ON CONFLICT(account_id) DO UPDATE SET state='purging',due_at=now(),next_attempt=now();
      ELSIF EXISTS (SELECT id FROM accounts JOIN retired USING(id)) THEN
        RAISE EXCEPTION 'Snapshot anterior à 0012. Restauração bloqueada para evitar reativação.';
      END IF;
    END
    $guard$;
    COMMIT;
    """
    )
    subprocess.run(
        [*command[:-1], command[-1] + database],
        input=sql.encode(),
        check=True,
        stdout=subprocess.DEVNULL,
    )
