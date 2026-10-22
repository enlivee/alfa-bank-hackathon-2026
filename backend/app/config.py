"""Конфигурация приложения. Все секреты — только через .env."""
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

_BACKEND_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # --- Core ---
    app_name: str = "alfa-news-analytics-backend"
    env: str = "dev"
    database_url: str = "postgresql+psycopg://alfa:alfa@db:5432/alfa"
    secret_key: str = "change-me"  # для подписи JWT, только из .env
    access_token_ttl_minutes: int = 60 * 12
    cors_origins: str = "http://localhost:3000,http://localhost:5173,http://127.0.0.1:5173,http://localhost:8080"
    # Для демо жюри: любой залогиненный пользователь может выбрать другого клиента.
    # В более строгом режиме оставить True только у admin.
    allow_client_switch: bool = True
    internal_token: str = ""  # общий токен для ML/ingest-сервисов команды

    # --- LLM (единая обёртка живёт у ML-инженера; ключ хранится здесь, только на бекенде) ---
    llm_base_url: str = "https://changellenge.up.railway.app/v1"
    llm_api_key: str = ""  # sk-..., ТОЛЬКО в .env, никогда не коммитить
    llm_daily_budget_rub: float = 500.0

    # --- Ingest ---
    data_dir: str = str(_BACKEND_ROOT / "data")

    @property
    def cors_origin_list(self) -> list[str]:
        return [item.strip() for item in self.cors_origins.split(",") if item.strip()]


settings = Settings()
