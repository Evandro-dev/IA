"""Windows development launcher for the portable binaries under .tools."""

import argparse
import os
import secrets
import socket
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / ".tools"
PG = TOOLS / "pgsql/bin"
REDIS = TOOLS / "Redis-8.12.2-Windows-x64-msys2"
DEV = TOOLS / "development"
DATA = DEV / "pgdata"
PORT = 55543
CACHE = 56580
HOST = "127.0.0.1"


def run(*args: str | Path, env: dict[str, str] | None = None, sql: str | None = None):
    subprocess.run(args, env=env, input=sql, text=True, check=True, cwd=ROOT / "backend")


def listening(port: int):
    try:
        with socket.create_connection((HOST, port), timeout=1):
            return True
    except OSError:
        return False


def secret(name: str):
    path = DEV / name
    if not path.exists():
        with path.open("x", encoding="ascii") as f:
            f.write(secrets.token_hex(32))
    return path.read_text(encoding="ascii").strip()


def provision():
    if not (PG / "pg_ctl.exe").exists() or not (REDIS / "redis-server.exe").exists():
        raise SystemExit("Instale os binários portáteis indicados no README.")
    DEV.mkdir(exist_ok=True)
    admin = secret("admin.key")
    password = secret("app.key")
    cache = secret("redis.key")
    if not (DATA / "PG_VERSION").exists():
        run(
            PG / "initdb.exe",
            "-D",
            DATA,
            "-U",
            "local_admin",
            "--pwfile",
            DEV / "admin.key",
            "-A",
            "scram-sha-256",
            "--locale=C",
            "-E",
            "UTF8",
        )
    if not listening(PORT):
        run(
            PG / "pg_ctl.exe",
            "-D",
            DATA,
            "-o",
            f"-p {PORT} -h {HOST}",
            "-l",
            DEV / "postgres.log",
            "start",
        )
    elif subprocess.run(
        [PG / "pg_ctl.exe", "-D", DATA, "status"], capture_output=True, check=False
    ).returncode:
        raise SystemExit("Porta do PostgreSQL ocupada por outra instância.")
    pg_env = {
        **os.environ,
        "PGHOST": HOST,
        "PGUSER": "local_admin",
        "PGPORT": str(PORT),
        "PGPASSWORD": admin,
        "IA_PASSWORD": password,
    }
    run(
        PG / "psql.exe",
        "-X",
        "-d",
        "postgres",
        "-v",
        "ON_ERROR_STOP=1",
        env=pg_env,
        sql=r"""
\getenv pass IA_PASSWORD
SELECT format('CREATE ROLE ia LOGIN PASSWORD %L', :'pass') WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname='ia') \gexec
SELECT 'CREATE DATABASE ia OWNER ia' WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname='ia') \gexec
""",
    )
    if not listening(CACHE):
        conf = DEV / "redis.conf"
        conf.write_text(
            f'bind {HOST}\nport {CACHE}\nrequirepass {cache}\nsave ""\nappendonly no\nmaxmemory 96mb\nmaxmemory-policy noeviction\n',
            encoding="ascii",
        )
        with (DEV / "redis.log").open("ab") as log:
            subprocess.Popen(
                [REDIS / "redis-server.exe", conf.name],
                cwd=DEV,
                stdout=log,
                stderr=log,
                creationflags=subprocess.CREATE_NO_WINDOW,
            )
        for _ in range(50):
            if listening(CACHE):
                break
            time.sleep(0.1)
    from redis import Redis

    with Redis(host=HOST, port=CACHE, password=cache, socket_timeout=3) as client:
        client.ping()


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=["start", "user", "api", "worker", "stop"])
    cli.add_argument("username", nargs="?")
    cli.add_argument("--admin", action="store_true")
    args = cli.parse_args()
    if args.action == "start":
        provision()
    if not (DEV / "app.key").exists():
        raise SystemExit("Execute start primeiro.")
    cache = secret("redis.key")
    if args.action == "stop":
        if listening(CACHE):
            from redis import Redis

            with Redis(host=HOST, port=CACHE, password=cache, socket_timeout=3) as client:
                client.shutdown(nosave=True)
        if (DATA / "postmaster.pid").exists():
            run(PG / "pg_ctl.exe", "-D", DATA, "stop", "-m", "smart", "-t", "15")
        return
    env = {
        **os.environ,
        "DATABASE_URL": f"postgresql+psycopg://ia:{secret('app.key')}@{HOST}:{PORT}/ia",
        "REDIS_URL": f"redis://:{cache}@{HOST}:{CACHE}/0",
        "WORK_MODE": "development",
        "OPENAI_ENABLED": "false",
    }
    match args.action:
        case "start":
            run(sys.executable, "-m", "alembic", "upgrade", "head", env=env)
        case "api":
            run(
                sys.executable,
                "-m",
                "uvicorn",
                "app.entrypoints.main:app",
                "--host",
                HOST,
                "--port",
                "8000",
                "--loop",
                "asyncio:SelectorEventLoop",
                "--no-access-log",
                "--no-proxy-headers",
                env=env,
            )
        case "user":
            if not args.username:
                cli.error("Informe o nome da conta.")
            run(
                sys.executable,
                "-m",
                "app.entrypoints.manage",
                args.username,
                *(["--admin"] if args.admin else []),
                env=env,
            )
        case "worker":
            run(sys.executable, "-m", "app.entrypoints.worker", env=env)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
