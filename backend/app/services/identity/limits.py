from app.auth import throttle
from app.domain.contracts import Fault
from app.infra.resources import Runtime

from .sessions import digest


async def allowed(rt: Runtime, key: str, purpose: str):
    name = "destination:" + digest(key)
    try:
        await throttle(rt, name + ":" + purpose, 1, 60)
        await throttle(rt, name + ":hour", 5, 3600)
        await throttle(rt, "mail:global", 100, 3600)
    except Fault:
        return False
    return True
