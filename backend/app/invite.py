"""Administrative operation in the local development environment only."""

import asyncio

from app.config import settings
from app.domain.identity import address
from app.infra.resources import resources
from app.services.mail_service import MailService


async def main():
    if (
        settings.registration_mode != "invite"
        or settings.mail_backend != "smtp"
        or settings.work_mode != "development"
    ):
        raise SystemExit("Ative o piloto local com entrega de e-mail configurada.")
    recipient = address((await asyncio.to_thread(input, "E-mail do convidado ")).strip())
    async with resources(settings) as rt, rt.db.begin() as db:
        await MailService.enqueue(db, recipient, "invite")
    print("Convite enfileirado. Confira a caixa do piloto local.")


if __name__ == "__main__":
    asyncio.run(main(), loop_factory=asyncio.SelectorEventLoop)
