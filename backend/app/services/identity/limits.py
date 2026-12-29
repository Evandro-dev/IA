import asyncio
from contextlib import asynccontextmanager
from typing import Literal

from app.core.rate_limit import throttle
from app.core.runtime import Runtime
from app.core.security import digest
from app.domain.exceptions import Fault

# Minimum elapsed time for a neutral response. Sleep only after releasing DB locks.
MINIMUM_SECONDS = {"signup": 0.45, "recovery": 0.2, "resend": 0.2}


@asynccontextmanager
async def neutral_response(operation: Literal["signup", "recovery", "resend"]):
    loop = asyncio.get_running_loop()
    deadline = loop.time() + MINIMUM_SECONDS[operation]
    yield
    if (remaining := deadline - loop.time()) > 0:
        await asyncio.sleep(remaining)


async def allowed(rt: Runtime, key: str, purpose: str):
    name = "destination:" + digest(key)
    try:
        await throttle(rt, name + ":" + purpose, 1, 60)
        await throttle(rt, name + ":hour", 5, 3600)
        await throttle(rt, "mail:global", 100, 3600)
    except Fault:
        return False
    return True
