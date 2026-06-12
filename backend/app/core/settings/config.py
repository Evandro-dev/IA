from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal, List

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


_CONFIG_FILE = Path(__file__).resolve()
_BACKEND_ROOT = _CONFIG_FILE.parents[3]
_PROJECT_ROOT = _BACKEND_ROOT.parent


class Settings(BaseSettings):
    """Configurações da aplicação."""

    Work_Mode: Literal["development", "production"] = "development"

    OPENAI_API_KEY: SecretStr
    OPENAI_API_BASE_URL: str = "https://api.openai.com/v1"
    OPENAI_TIMEOUT_S: float = 60.0
    OPENAI_MODEL: str = "gpt-4.1"
    OPENAI_WEB_SEARCH_POLICY_MODEL: str = "gpt-4.1-mini"
    OPENAI_CODE_INTERPRETER_POLICY_MODEL: str = "gpt-4.1-mini"
    OPENAI_ENABLE_WEB_SEARCH: bool = True
    OPENAI_ENABLE_WEB_SEARCH_POLICY: bool = True
    OPENAI_ENABLE_CODE_INTERPRETER_POLICY: bool = True
    OPENAI_ENABLE_CODE_INTERPRETER_AUTO_CONTINUE: bool = True
    OPENAI_CODE_INTERPRETER_AUTO_CONTINUE_MAX_ATTEMPTS: int = 1
    OPENAI_CODE_INTERPRETER_CONTAINER_EXPIRES_AFTER_MINUTES: int = 20
    OPENAI_ENABLE_POLICY_TELEMETRY: bool = False
    OPENAI_POLICY_TELEMETRY_INCLUDE_TEXT: bool = False
    OPENAI_POLICY_TELEMETRY_TEXT_LIMIT: int = 500
    OPENAI_POLICY_DATA_DIR: str = "data/policy"
    OPENAI_POLICY_EMBEDDING_BACKEND: str = "hashing"
    OPENAI_POLICY_EMBEDDING_MODEL_PATH: str = ""
    OPENAI_POLICY_EMBEDDING_DIMENSIONS: int = 512
    OPENAI_ENABLE_FILE_SEARCH: bool = True
    OPENAI_ENABLE_IMAGE_GENERATION: bool = False
    OPENAI_VECTOR_STORE_IDS: List[str] = []

    BACKEND_CORS_ORIGINS: List[str] = []

    DATABASE_URL: str = "postgresql+psycopg://postgres:postgres@localhost:5432/postgres"

    model_config = SettingsConfigDict(
        env_file=(
            str(_PROJECT_ROOT / ".env"),
            str(_BACKEND_ROOT / ".env"),
            ".env",
        ),
        case_sensitive=False,
    )

    @property
    def is_production(self) -> bool:
        return self.Work_Mode == "production"

    @property
    def is_development(self) -> bool:
        return self.Work_Mode == "development"

    @property
    def uvicorn_kwargs(self) -> dict:
        return {
            "host": "127.0.0.1",
            "port": 8000,
            "reload": self.is_development,
        }


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
