"""Snapshot do PostgreSQL e dos objetos privados no Compose. Nunca sobrescreve dados."""

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import tarfile
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID, uuid4

from restore_guard import read_markers, replay

ROOT = Path(__file__).resolve().parents[1]
COMPOSE = ["docker", "compose", "--env-file", "backend/.env.example"]
TEST = COMPOSE + ["-p", "ia-validation", "-f", "compose.yaml", "-f", "ops/compose.test.yaml"]
DB = 'export PGPASSWORD="$(cat /run/secrets/ia_password)" && exec '
PG = ["exec", "-T", "postgres", "sh", "-c"]
OBJECTS = """
import sys,tarfile,json
from pathlib import Path
root=Path('/srv/backend/data/objects')
with tarfile.open(fileobj=sys.stdout.buffer,mode='w|') as archive:
 for key in json.load(sys.stdin):
    p=root/key
    if p.is_symlink() or p.parent.is_symlink() or not p.is_file() or p.stat().st_nlink!=1:
        raise ValueError("Objeto ausente ou inválido")
    archive.add(p,arcname=key,recursive=False)
"""


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def verify(folder, expected, output=None, retired=frozenset()):
    seen = set()
    with tarfile.open(folder / "objects.tar", mode="r|") as archive:
        for item in archive:
            if (
                not item.isfile()
                or item.name not in expected
                or item.name in seen
                or not re.fullmatch("[a-f0-9]{32}/[a-f0-9]{64}", item.name)
            ):
                raise ValueError("Objeto inesperado")
            src = archive.extractfile(item)
            if not src:
                raise ValueError("Objeto ausente")
            if output and item.name.split("/")[0] not in retired:
                target = output / item.name
                target.parent.mkdir(exist_ok=True, parents=True)
                with target.open("xb") as out:
                    shutil.copyfileobj(src, out)
                digest = sha(target)
            else:
                record = hashlib.sha256()
                while chunk := src.read(128 * 1024):
                    record.update(chunk)
                digest = record.hexdigest()
            if digest != item.name.split("/")[1]:
                raise ValueError("Falha de integridade")
            seen.add(item.name)
    if seen != expected:
        raise ValueError("Backup incompleto")


def backup(compose):
    folder = (
        ROOT
        / ".tools"
        / "backup"
        / ("snapshot-" + datetime.now(UTC).strftime("%Y%m%d-%H%M%S") + "-" + uuid4().hex[:8])
    )
    folder.mkdir(mode=0o700, parents=True)
    with subprocess.Popen(
        compose + PG + [DB + "psql -XqAtw -v ON_ERROR_STOP=1 -U ia -d ia"],
        cwd=ROOT,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
    ) as session:
        assert session.stdin and session.stdout

        def query(sql):
            assert session.stdin and session.stdout
            session.stdin.write(sql + ";\n")
            session.stdin.flush()
            result = session.stdout.readline()
            if not result:
                raise RuntimeError("Falha de leitura do snapshot")
            return result.strip()

        try:
            query("SELECT pg_advisory_lock(703821)")
            snapshot = query(
                "BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY; SELECT pg_export_snapshot()"
            )
            if not re.fullmatch("[0-9a-fA-F-]+", snapshot):
                raise ValueError("Snapshot inválido")
            revision = query("SELECT version_num FROM alembic_version")
            keys = (
                []
                if revision in ("0001", "0002")
                else json.loads(
                    query(
                        """SELECT coalesce(json_agg(DISTINCT replace(owner::text,'-','')||'/'||digest),'[]') FROM resources WHERE digest IS NOT NULL"""
                    )
                )
            )
            if not all(re.fullmatch("[a-f0-9]{32}/[a-f0-9]{64}", k) for k in keys):
                raise ValueError("Referência inválida")
            with (folder / "ia.dump").open("xb") as dest:
                subprocess.run(
                    compose + PG + [DB + "pg_dump -w -U ia -Fc --snapshot=" + snapshot + " ia"],
                    cwd=ROOT,
                    stdout=dest,
                    check=True,
                )
            with (folder / "objects.tar").open("xb") as dest:
                subprocess.run(
                    compose + ["exec", "-T", "api", "python", "-c", OBJECTS],
                    cwd=ROOT,
                    input=json.dumps(keys).encode(),
                    stdout=dest,
                    check=True,
                )
        finally:
            if session.poll() is None:
                session.stdin.close()
            session.wait(timeout=20)
    verify(folder, set(keys))
    with (folder / "ia.dump").open("rb") as src:
        subprocess.run(
            compose + ["exec", "-T", "postgres", "pg_restore", "--list"],
            cwd=ROOT,
            stdin=src,
            stdout=subprocess.DEVNULL,
            check=True,
        )
    manifest = {
        "revision": revision,
        "source": "validation" if compose == TEST else "main",
        "retired": sorted(read_markers(compose)),
        "objects": len(keys),
        "sha256": {k: sha(folder / k) for k in ("ia.dump", "objects.tar")},
    }
    (folder / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print("Backup verificado", folder.name, revision, len(keys), "objetos")
    return folder


def drill(folder, source=None):
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf8"))
    if any(sha(folder / name) != manifest["sha256"][name] for name in ("ia.dump", "objects.tar")):
        raise ValueError("Backup corrompido")
    origin = manifest.get("source")
    if not origin and not source:
        raise ValueError("Informe source=COMPOSE ou source=TEST para cópias antigas.")
    which = TEST if origin == "validation" else COMPOSE if origin == "main" else source
    if which not in (TEST, COMPOSE):
        raise ValueError("Ambiente desconhecido")
    retired = read_markers(which) | {UUID(hex=x).hex for x in manifest.get("retired", [])}

    # Only new, isolated targets. Never start a worker or expose the restored data.
    name = "ia_recovery_" + uuid4().hex[:12]
    admin = 'export PGPASSWORD="$(cat /run/secrets/postgres_password)" && exec '
    subprocess.run(TEST + PG + [admin + "createdb -U postgres -O ia " + name], cwd=ROOT, check=True)
    with (folder / "ia.dump").open("rb") as src:
        subprocess.run(
            TEST + PG + [DB + "pg_restore --exit-on-error --no-owner -U ia -d " + name],
            cwd=ROOT,
            stdin=src,
            check=True,
        )
    sql = "SELECT DISTINCT replace(owner::text,'-','')||'/'||digest FROM resources WHERE digest IS NOT NULL"
    keys = subprocess.check_output(
        TEST + PG + [DB + "psql -XqAtw -U ia -d " + name + ' -c "' + sql + '"'], cwd=ROOT, text=True
    ).splitlines()
    replay(TEST + PG + [DB + "psql -XqAtw -v ON_ERROR_STOP=1 -U ia -d "], name, retired)
    verify(folder, set(keys), folder / ("restored-" + name), retired)
    print("Restauração isolada conferida", name, len(keys), "objetos")


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument(
        "--test", action="store_true", help="Backup e restauração apenas no projeto ia-validation"
    )
    args = cli.parse_args()
    if args.test:
        drill(backup(TEST))
    else:
        backup(COMPOSE)
