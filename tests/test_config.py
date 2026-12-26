import pytest
from pydantic import ValidationError

from app.config import Settings


def test_settings_load_from_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("TFL_APP_KEY", "test-key")
    monkeypatch.setenv("DATABASE_URL", "test-url")

    settings = Settings(_env_file=None)

    assert settings.tfl_app_key.get_secret_value() == "test-key"
    assert settings.database_url.get_secret_value() == "test-url"


def test_missing_setting_raises_error(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("TFL_APP_KEY", "test-key")
    monkeypatch.delenv("DATABASE_URL", raising=False)

    with pytest.raises(ValidationError, match="database_url") as exc_info:
        Settings(_env_file=None)

    assert "test-key" not in str(exc_info.value)
