from app.core.runtime import Runtime
from app.domain.exceptions import Fault

WINDOW = """local n = redis.call('INCR',KEYS[1])
if n==1 then redis.call('EXPIRE',KEYS[1],ARGV[1]) end
return n"""


async def throttle(rt: Runtime, key: str, limit: int, seconds: int = 60):
    count = await rt.redis.eval(WINDOW, 1, f"ia:v1:limit:{key}", str(seconds))
    if int(count) > limit:
        raise Fault(429, "rate_limit", "Aguarde antes de tentar novamente.")
