import os
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, PydanticBaseSettingsSource, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[2]
LOCAL_ORIGINS = [
    f"http://{host}:{port}"
    for host in ("localhost", "127.0.0.1")
    for port in (5173, 4173, 8000, 8080)
]


# Microsoft's issuer for personal accounts, including Outlook.com.
PERSONAL_TENANT = "9188040d-6c67-4c5b-b112-36a304b66dad"


class Settings(BaseSettings):
    # Load only an explicitly scoped file. Never connect to a historical root DSN implicitly.
    model_config = SettingsConfigDict(
        env_file=ROOT / ".env",
        env_file_encoding="utf-8",
        secrets_dir=os.environ["IA_SECRETS_DIR"].split(os.pathsep)
        if os.getenv("IA_SECRETS_DIR")
        else None,
        extra="ignore",
        hide_input_in_errors=True,
    )

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: type[BaseSettings],
        init_settings: PydanticBaseSettingsSource,
        env_settings: PydanticBaseSettingsSource,
        dotenv_settings: PydanticBaseSettingsSource,
        file_secret_settings: PydanticBaseSettingsSource,
    ) -> tuple[PydanticBaseSettingsSource, ...]:
        # A test or production process must never inherit the developer's database or keys.
        sources = (init_settings, env_settings, file_secret_settings)
        isolated = {"test", "production"}
        if os.getenv("WORK_MODE") in isolated or init_settings().get("work_mode") in isolated:
            return sources
        return (*sources, dotenv_settings)

    work_mode: Literal["development", "test", "production"] = "development"
    database_url: SecretStr | None = None
    redis_url: SecretStr | None = None
    origins: list[str] = LOCAL_ORIGINS
    hosts: list[str] = ["localhost", "127.0.0.1"]
    session_idle_minutes: int = Field(60, ge=5, le=1440)
    deletion_days: int = Field(30, ge=1, le=365)
    reauth_minutes: int = Field(5, ge=1, le=15)
    github_client_id: str = ""
    github_client_secret: SecretStr | None = None
    google_client_id: str = ""
    google_client_secret: SecretStr | None = None
    microsoft_client_id: str = ""
    microsoft_client_secret: SecretStr | None = None
    microsoft_tenant: str = PERSONAL_TENANT
    registration_enabled: bool = True

    @property
    def signup_mode(self) -> str:
        if (
            not self.registration_enabled
            or self.mail_backend == "disabled"
            or self.work_mode == "production"
        ):
            return "closed"
        return "public"

    mail_backend: Literal["disabled", "smtp", "test"] = "disabled"
    public_origin: str = "http://localhost:8000"
    smtp_host: str = ""
    smtp_port: int = Field(587, ge=1, le=65535)
    smtp_from: str = ""
    smtp_username: str = ""
    smtp_password: SecretStr | None = None
    smtp_starttls: bool = True
    verification_minutes: int = Field(30, ge=5, le=60)
    recovery_minutes: int = Field(15, ge=5, le=30)
    grant_minutes: int = Field(10, ge=5, le=30)
    session_hours: int = Field(12, ge=1, le=168)
    max_upload_mb: int = Field(64, ge=1, le=512)
    ai_provider: Literal["disabled", "mock", "openai"] | None = None
    context_budget: int = Field(16384, ge=512, le=65536)
    objects_dir: Path | None = None
    storage_user_mib: int = Field(2048, ge=1)
    storage_total_mib: int = Field(10240, ge=1)
    storage_reserve_mib: int = Field(512, ge=1)
    temporary_hours: int = Field(24, ge=1, le=168)
    openai_enabled: bool = False
    openai_api_key: SecretStr | None = None
    openai_project: str | None = None
    openai_organization_id: str | None = None
    openai_timeout_s: float = Field(90, ge=5, le=300)
    openai_max_output_tokens: int = Field(4096, ge=256, le=32768)
    openai_max_tool_calls: int = Field(3, ge=1, le=10)
    openai_max_calls_per_session: int = Field(20, ge=1, le=500)
    openai_vector_store_ids: list[str] = []
    openai_image_generation: bool = False
    openai_code_interpreter: bool = False
    openai_web_search: bool = False
    openai_auto_continue: bool = False
    OPENAI_POLICY_DATA_DIR: str = "data/policy"
    OPENAI_POLICY_EMBEDDING_BACKEND: Literal["hashing", "sentence_transformers"] = "hashing"
    OPENAI_POLICY_EMBEDDING_MODEL_PATH: str = ""
    OPENAI_POLICY_EMBEDDING_DIMENSIONS: int = Field(512, ge=64, le=4096)

    @property
    def simulated(self) -> bool:
        return self.ai_provider == "mock"

    @model_validator(mode="after")
    def check_boundary(self):
        if self.objects_dir is not None and not self.objects_dir.is_absolute():
            self.objects_dir = ROOT / self.objects_dir
        if (self.google_client_id or self.microsoft_client_id or self.github_client_id) and (
            not self.public_origin.startswith("https://") or self.public_origin not in self.origins
        ):
            raise ValueError("Login social exige origem pública HTTPS autorizada.")
        if self.microsoft_client_id:
            from uuid import UUID

            if self.microsoft_tenant == "consumers":
                self.microsoft_tenant = PERSONAL_TENANT
            UUID(self.microsoft_tenant)
        for provider in ("google", "microsoft", "github"):
            cid = getattr(self, provider + "_client_id")
            secret = getattr(self, provider + "_client_secret")
            if bool(cid.strip()) != bool(secret and secret.get_secret_value().strip()):
                raise ValueError("Credenciais de aplicativo incompletas.")
        if self.mail_backend == "test" and self.work_mode != "test":
            raise ValueError("Correio de teste fora do ambiente de teste.")
        if self.mail_backend != "disabled" and self.public_origin not in self.origins:
            raise ValueError("A origem pública deve ser permitida.")
        if (
            self.work_mode == "production"
            and self.mail_backend == "smtp"
            and (
                "mailpit" in self.smtp_host.strip().lower()
                or self.smtp_host.strip().lower().rstrip(".") in {"localhost", "127.0.0.1", "::1"}
                or self.smtp_port == 1025
            )
        ):
            raise ValueError("Mailpit e SMTP de teste são exclusivos do ambiente local.")
        if self.mail_backend == "smtp" and (
            not self.smtp_host
            or not self.smtp_from
            or (not self.smtp_starttls and self.work_mode == "production")
        ):
            raise ValueError("Configuração SMTP inválida.")
        if self.simulated and (self.work_mode == "production" or self.openai_enabled):
            raise ValueError("Simulação incompatível com produção ou provedor real.")
        if self.ai_provider is not None and (self.ai_provider == "openai") != self.openai_enabled:
            raise ValueError("Confira AI_PROVIDER e OPENAI_ENABLED.")
        if "*" in self.hosts or "*" in self.origins:
            raise ValueError("Hosts e origens precisam ser explícitos")
        if self.work_mode == "production" and (
            not self.database_url
            or not self.redis_url
            or not self.origins
            or any(not o.startswith("https://") for o in self.origins)
        ):
            raise ValueError("Produção requer PostgreSQL, Redis e origens HTTPS")
        if self.openai_enabled and (
            not self.openai_api_key or not self.openai_api_key.get_secret_value().strip()
        ):
            raise ValueError("Defina a credencial no servidor")
        return self


settings = Settings()
