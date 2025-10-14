import os

from app.config.settings import Settings


def test_settings_reads_env(monkeypatch, tmp_path):
    monkeypatch.setenv('X_API_KEY', 'abc')
    monkeypatch.setenv('X_API_SECRET', 'def')
    settings = Settings(_env_file=None)
    assert settings.x_api_key == 'abc'
    assert settings.x_api_secret == 'def'
