import argparse
import asyncio
from datetime import UTC, datetime
from getpass import getpass

from app.core.config import settings
from app.core.runtime import resources
from app.db.models import Account
from app.domain.exceptions import Fault
from app.schemas.identity.auth import Login
from app.services.identity.credentials import encode


async def create():
    cli = argparse.ArgumentParser(description="Criar uma conta local")
    cli.add_argument("username")
    cli.add_argument("--admin", action="store_true")
    args = cli.parse_args()
    password = getpass("Senha (15 a 256 caracteres) ")
    try:
        encoded = await encode(password, getpass("Repita a senha "))
    except Fault as err:
        raise SystemExit(err.message) from None
    data = Login(username=args.username, password=password)
    assert data.username
    async with resources(settings) as rt, rt.db.begin() as db:
        db.add(
            Account(
                username=data.username.lower(),
                password_hash=encoded,
                password_policy="nfc",
                password_changed_at=datetime.now(UTC),
                admin=args.admin,
            )
        )


if __name__ == "__main__":
    asyncio.run(create(), loop_factory=asyncio.SelectorEventLoop)
