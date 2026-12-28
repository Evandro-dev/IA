from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, Request
from openai import AsyncOpenAI
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import Settings
from app.domain.contracts import Fault, unavailable
from app.infra.github import GithubOAuth
from app.infra.oidc import configured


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
    engine = (
        create_async_engine(
            cfg.database_url.get_secret_value(),
            pool_pre_ping=True,
            pool_size=5,
            max_overflow=5,
            pool_timeout=5,
            hide_parameters=True,
            connect_args={"connect_timeout": 5},
        )
        if cfg.database_url
        else None
    )
    redis = (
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
    client = None
    try:
        if cfg.openai_enabled and cfg.openai_api_key:
            client = AsyncOpenAI(
                api_key=cfg.openai_api_key.get_secret_value(),
                base_url="https://api.openai.com/v1",
                project=cfg.openai_project,
                organization=cfg.openai_organization_id,
                timeout=cfg.openai_timeout_s,
                max_retries=0,
            )
        sessions = (
            async_sessionmaker(engine, expire_on_commit=False) if engine is not None else None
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


def runtime(request: Request) -> Runtime:
    return request.app.state.runtime


RT = Annotated[Runtime, Depends(runtime)]
