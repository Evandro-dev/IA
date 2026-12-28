from contextlib import asynccontextmanager
from dataclasses import dataclass

from openai import AsyncOpenAI
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.config import Settings
from app.db.session import create_database
from app.domain.exceptions import Fault, unavailable
from app.infra.github import GithubOAuth
from app.infra.oidc import configured
from app.infra.redis import create_cache


@dataclass(frozen=True)
class Runtime:
    cfg: Settings
    sessions: async_sessionmaker[AsyncSession] | None
    cache: Redis | None
    provider: AsyncOpenAI | None
    github: GithubOAuth | None = None

    @property
    def db(self):
        if self.sessions is None:
            raise unavailable()
        return self.sessions

    @property
    def redis(self):
        if self.cache is None:
            raise unavailable()
        return self.cache

    @property
    def ai(self):
        if self.provider is None:
            raise Fault(503, "ai_disabled", "OpenAI desativada pelo administrador.")
        return self.provider


@asynccontextmanager
async def resources(cfg: Settings):
    engine, sessions = create_database(cfg)
    redis = None
    client = None
    try:
        redis = create_cache(cfg)
        if cfg.openai_enabled and cfg.openai_api_key:
            client = AsyncOpenAI(
                api_key=cfg.openai_api_key.get_secret_value(),
                base_url="https://api.openai.com/v1",
                project=cfg.openai_project,
                organization=cfg.openai_organization_id,
                timeout=cfg.openai_timeout_s,
                max_retries=0,
            )
        github = configured(cfg).get("github")
        yield Runtime(cfg, sessions, redis, client, GithubOAuth(github) if github else None)
    finally:
        if client:
            await client.close()
        if redis:
            await redis.aclose()
        if engine:
            await engine.dispose()
