from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.runtime import Runtime


def get_runtime(request: Request) -> Runtime:
    return request.app.state.runtime


RT = Annotated[Runtime, Depends(get_runtime)]


async def get_db(rt: RT) -> AsyncIterator[AsyncSession]:
    """Short reads only. Use cases own write transactions and streaming lifetimes."""
    async with rt.db() as session:
        yield session


DB = Annotated[AsyncSession, Depends(get_db, scope="function")]
