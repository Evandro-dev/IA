"""Provision local Compose secrets once, without reading the user's .env."""

import argparse
from pathlib import Path
from secrets import token_hex

cli = argparse.ArgumentParser()
cli.add_argument("--test", action="store_true")
directory = Path(__file__).resolve().parents[1] / (
    ".tools/validation" if cli.parse_args().test else ".secrets"
)
directory.mkdir(mode=0o700, exist_ok=True, parents=True)


def provision(name: str, value: str):
    path = directory / name
    if not path.exists():
        with path.open("x", encoding="ascii", newline="\n") as file:
            file.write(value)
        path.chmod(0o444)
    return path.read_text(encoding="ascii").strip()


provision("postgres_password", token_hex(32))
db = provision("ia_password", token_hex(32))
cache = provision("redis_password", token_hex(32))
provision("database_url", f"postgresql+psycopg://ia:{db}@postgres:5432/ia")
provision("redis_url", f"redis://:{cache}@redis:6379/0")
provision(
    "redis.conf",
    f'requirepass {cache}\nmaxmemory 96mb\nmaxmemory-policy noeviction\nsave ""\nappendonly no\n',
)
