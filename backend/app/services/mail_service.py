from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.infra.identity_models import Outbox
from app.infra.models import Account

from .mail_templates import ALIASES, LINKS, NOTICES, VERSION


class MailService:
    """Enqueue within the caller's transaction. The outbox UUID identifies one intent."""

    @staticmethod
    async def enqueue(
        db: AsyncSession,
        destination: str,
        purpose: str,
        account: Account | None = None,
        parent: UUID | None = None,
        *,
        intent: UUID | None = None,
        expires_at: datetime | None = None,
    ):
        template = ALIASES.get(purpose, purpose)
        if template not in LINKS and template not in NOTICES:
            raise ValueError("Modelo desconhecido.")
        key = intent or uuid4()
        stmt = (
            insert(Outbox)
            .values(
                id=key,
                address=destination,
                purpose=purpose,
                template_version=VERSION,
                state="cancelled" if purpose == "reset" and not account else "queued",
                parent_id=parent,
                account_id=account.id if account else None,
                security_version=account.security_version if account else None,
                expires_at=expires_at or datetime.now(UTC) + timedelta(minutes=15),
            )
            .on_conflict_do_nothing(index_elements=[Outbox.id])
            .returning(Outbox.id)
        )
        if await db.scalar(stmt) is None:
            prior = await db.get(Outbox, key)
            if not prior or (prior.purpose, prior.address, prior.parent_id, prior.account_id) != (
                purpose,
                destination,
                parent,
                account.id if account else None,
            ):
                raise ValueError("Intenção de correio incompatível.")
        return key
