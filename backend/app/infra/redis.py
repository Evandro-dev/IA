from redis.asyncio import Redis

from app.core.config import Settings


def create_cache(cfg: Settings):
    return (
        Redis.from_url(
            cfg.redis_url.get_secret_value(),
            socket_timeout=2,
            socket_connect_timeout=2,
            max_connections=32,
            decode_responses=True,
        )
        if cfg.redis_url
        else None
    )
