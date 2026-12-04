
import pytest
from pydantic import ValidationError

from voxguard.core.config import Settings, get_settings


def test_default_settings():
    settings = Settings(_env_file=None)

    assert settings.app_name == "VoxGuard"
    assert settings.app_version == "0.1.0"
    assert settings.environment == "development"
    assert settings.api_port == 8000


def test_custom_api_port():
    settings = Settings(_env_file=None, api_port=9000)

    assert settings.api_port == 9000


def test_invalid_api_port():
    with pytest.raises(ValidationError):
        Settings(_env_file=None, api_port=70000)


def test_get_settings_returns_cached_instance():
    get_settings.cache_clear()

    first = get_settings()
    second = get_settings()

    assert first is second

    get_settings.cache_clear()
