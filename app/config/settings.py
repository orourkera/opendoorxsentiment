"""Application configuration and environment handling."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import List, Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central application settings pulled from environment variables."""

    model_config = SettingsConfigDict(env_file=('.env',), env_file_encoding='utf-8', extra='ignore')

    app_env: str = Field(default='local', description='Deployment environment identifier')
    data_dir: Path = Field(default=Path('data'), description='Root directory for persisted artifacts')

    # X API credentials (optional for dashboard-only mode)
    x_api_key: Optional[str] = Field(default=None, alias='X_API_KEY')
    x_api_secret: Optional[str] = Field(default=None, alias='X_API_SECRET')
    x_bearer_token: Optional[str] = Field(default=None, alias='X_BEARER_TOKEN')

    # Query keywords and handles config path
    bucket_config_path: Path = Field(default=Path('config/buckets.yaml'))

    # Rate limit defaults (per 15 minute window for free tier)
    search_recent_limit: int = Field(default=300, description='Max search_recent requests per 15m window')
    user_lookup_limit: int = Field(default=180, description='Max user lookup requests per 15m window')

    # Safety buffer for halting ingestion when quota low
    rate_limit_buffer_pct: float = Field(default=0.1, ge=0.0, le=1.0)

    # Sentiment model configuration
    sentiment_model_name: str = Field(default='cardiffnlp/twitter-roberta-base-sentiment-latest')
    embedding_model_name: str = Field(default='sentence-transformers/all-MiniLM-L6-v2')

    # Dashboard and API options
    api_host: str = Field(default='0.0.0.0')
    api_port: int = Field(default=8000)
    dashboard_port: int = Field(default=8501)

    # Alerting destinations
    slack_webhook_url: Optional[str] = None
    alert_email: Optional[str] = None

    @property
    def bucket_config(self) -> Path:
        return self.bucket_config_path


@lru_cache
def get_settings() -> Settings:
    """Return cached settings instance."""

    return Settings()


__all__: List[str] = ['Settings', 'get_settings']
