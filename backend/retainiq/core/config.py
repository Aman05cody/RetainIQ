from pathlib import Path
from typing import Literal
from uuid import UUID

from pydantic import Field, AnyHttpUrl, SecretStr, TypeAdapter, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

AppEnvironment = Literal["development", "test", "staging", "production"]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_ignore_empty=True,
        extra="ignore",
    )

    app_env: AppEnvironment = "development"
    app_version: str = "0.1.0"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    cors_origins: list[str] | None = None

    supabase_url: AnyHttpUrl | None = None
    supabase_publishable_key: str | None = None
    database_url: SecretStr | None = None
    api_database_url: SecretStr | None = None
    worker_database_url: SecretStr | None = None
    model_version: str | None = Field(default=None, pattern=r"^[0-9a-f]{16}$")
    segmentation_version: str | None = Field(default=None, pattern=r"^[0-9a-f]{16}$")
    artifact_archive_sha256: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    artifact_root: Path | None = None
    jwt_audience: str = "authenticated"
    demo_org_id: UUID | None = None
    demo_actor_id: UUID | None = None
    demo_run_id: UUID | None = None
    trusted_hosts: list[str] | None = None
    request_bytes: int = Field(default=2_200_000, ge=1024, le=4_000_000)
    rate_per_minute: int = Field(default=120, ge=1, le=2000)
    demo_rate_per_minute: int = Field(default=25, ge=1, le=300)
    inference_slots: int = Field(default=2, ge=1, le=8)
    pool_size: int = Field(default=6, ge=1, le=20)
    groq_api_key: SecretStr | None = None
    stripe_test_secret_key: SecretStr | None = None
    stripe_test_webhook_secret: SecretStr | None = None
    stripe_test_price_id: str | None = None
    stripe_site_origin: AnyHttpUrl | None = None
    stripe_test_free_batch_limit: int | None = Field(default=None, ge=1, le=256)
    billing_database_url: SecretStr | None = None
    mlflow_tracking_uri: SecretStr | None = None

    @field_validator("cors_origins")
    @classmethod
    def validate_origins(cls, origins: list[str] | None) -> list[str] | None:
        if origins is None:
            return None

        validated = []
        parse = TypeAdapter(AnyHttpUrl)
        for origin in origins:
            url = parse.validate_python(origin)
            if (
                url.path not in ("", "/")
                or url.query is not None
                or url.fragment is not None
            ):
                raise ValueError(
                    "CORS entries must be HTTP(S) origins without a path or query"
                )
            if url.username is not None or url.password is not None or "*" in origin:
                raise ValueError(
                    "CORS entries must identify a specific host without credentials"
                )
            # The browser sends a serialized origin without a trailing slash or default port.
            normalized = str(url).removesuffix("/")
            if normalized not in validated:
                validated.append(normalized)
        return validated

    @property
    def allowed_origins(self) -> list[str]:
        if self.cors_origins is not None:
            return self.cors_origins
        if self.app_env == "development":
            return ["http://localhost:3000", "http://127.0.0.1:3000"]
        return []
