from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends, Request, Security
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import session_cookie
from app.core.principal import Principal
from app.core.runtime import Runtime
from app.domain.exceptions import Fault
from app.services.identity.access import authenticate


def get_runtime(request: Request) -> Runtime:
    return request.app.state.runtime


RT = Annotated[Runtime, Depends(get_runtime)]


async def get_db(rt: RT) -> AsyncIterator[AsyncSession]:
    """Short reads only. Use cases own write transactions and streaming lifetimes."""
    async with rt.db() as session:
        yield session


DB = Annotated[AsyncSession, Depends(get_db, scope="function")]


async def get_current_user(
    request: Request, rt: RT, token: Annotated[str | None, Security(session_cookie)]
) -> Principal:
    return await authenticate(
        rt,
        token,
        writing=request.method not in {"GET", "HEAD", "OPTIONS"},
        activity=request.headers.get("X-IA-Activity") == "1",
        csrf=request.headers.get("X-CSRF-Token", ""),
        agent=request.headers.get("user-agent", ""),
    )


User = Annotated[Principal, Depends(get_current_user)]


def require_admin(user: User):
    if not user.identity.admin:
        raise Fault(403, "admin", "Acesso restrito.")
