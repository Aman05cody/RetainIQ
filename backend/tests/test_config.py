import pytest
from pydantic import ValidationError

from retainiq.core.config import Settings


@pytest.fixture(autouse=True)
def clean_settings_environment(monkeypatch):
    for field in Settings.model_fields:
        monkeypatch.delenv(field.upper(), raising=False)
        monkeypatch.delenv(field, raising=False)


def test_development_starts_without_credentials():
    settings = Settings(_env_file=None)

    assert settings.app_env == "development"
    assert settings.allowed_origins == ["http://localhost:3000", "http://127.0.0.1:3000"]
    assert settings.database_url is None
    assert settings.groq_api_key is None


@pytest.mark.parametrize("environment", ["test", "staging", "production"])
def test_non_development_denies_all_origins_by_default(environment):
    assert Settings(_env_file=None, app_env=environment).allowed_origins == []


def test_environment_overrides_dotenv_and_empty_values_are_optional(tmp_path, monkeypatch):
    env_file = tmp_path / ".env"
    env_file.write_text(
        'APP_ENV=staging\nSUPABASE_URL=\nCORS_ORIGINS=["https://Example.com:443/"]\n',
        encoding="utf-8",
    )
    monkeypatch.setenv("APP_ENV", "test")
    settings = Settings(_env_file=env_file)

    assert settings.app_env == "test"
    assert settings.supabase_url is None
    assert settings.allowed_origins == ["https://example.com"]


@pytest.mark.parametrize("origin", ["*", "https://example.com/path", "https://user@example.com"])
def test_invalid_origin_is_rejected(origin):
    with pytest.raises(ValidationError):
        Settings(_env_file=None, cors_origins=[origin])
