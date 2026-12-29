from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Account
from app.db.repositories import mail
from app.domain.mail import ALIASES, LINKS, NOTICES, VERSION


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
        state = "cancelled" if purpose == "reset" and not account else "queued"
        deadline = expires_at or datetime.now(UTC) + timedelta(minutes=15)
        if (
            await mail.insert_intent(
                db, key, destination, purpose, VERSION, state, parent, account, deadline
            )
            is None
        ):
            prior = await mail.by_id(db, key)
            if not prior or (prior.purpose, prior.address, prior.parent_id, prior.account_id) != (
                purpose,
                destination,
                parent,
                account.id if account else None,
            ):
                raise ValueError("Intenção de correio incompatível.")
        return key
