"""Конфигурация приложения. Все секреты — только через .env."""
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

_BACKEND_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        env_ignore_empty=True,
    )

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
    llm_model_simple: str = "google/gemma-4-26b-a4b-it"
    llm_model_deep: str = "z-ai/glm-5.3-flash"
    llm_model_general: str = "qwen/qwen3.6-35b-a3b"
    llm_model_research: str = "deepseek/deepseek-v4.1-flash"
    # Keep 75 RUB of the team's 500 RUB gateway cap for shared prompt/model checks.
    llm_daily_budget_rub: float = Field(default=425.0, gt=0, allow_inf_nan=False)
    # Approximate team gateway prices in RUB per 1M tokens; refresh after /key/info checks.
    llm_price_gemma_input_rub_per_1m: float = Field(
        default=4.48, ge=0, allow_inf_nan=False
    )
    llm_price_gemma_output_rub_per_1m: float = Field(
        default=23.0, ge=0, allow_inf_nan=False
    )
    llm_price_glm_input_rub_per_1m: float = Field(
        default=5.10, ge=0, allow_inf_nan=False
    )
    llm_price_glm_output_rub_per_1m: float = Field(
        default=17.0, ge=0, allow_inf_nan=False
    )
    llm_price_qwen_input_rub_per_1m: float = Field(
        default=5.33, ge=0, allow_inf_nan=False
    )
    llm_price_qwen_output_rub_per_1m: float = Field(
        default=74.0, ge=0, allow_inf_nan=False
    )
    llm_price_deepseek_input_rub_per_1m: float = Field(
        default=10.0, ge=0, allow_inf_nan=False
    )
    llm_price_deepseek_output_rub_per_1m: float = Field(
        default=21.0, ge=0, allow_inf_nan=False
    )
    llm_price_qwen_vl_input_rub_per_1m: float = Field(
        default=14.30, ge=0, allow_inf_nan=False
    )
    llm_price_qwen_vl_output_rub_per_1m: float = Field(
        default=57.10, ge=0, allow_inf_nan=False
    )
    llm_price_kimi_input_rub_per_1m: float = Field(
        default=51.0, ge=0, allow_inf_nan=False
    )
    llm_price_kimi_output_rub_per_1m: float = Field(
        default=270.0, ge=0, allow_inf_nan=False
    )
    llm_max_completion_tokens: int = Field(default=2000, gt=0)
    llm_max_prompt_bytes: int = Field(default=32000, gt=0)
    llm_cache_ttl_hours: int = Field(default=24, ge=0, le=168)

    # --- Ingest ---
    data_dir: str = str(_BACKEND_ROOT / "data")
    news_crawl_enabled: bool = True
    news_crawl_interval_minutes: int = Field(default=30, ge=1, le=1440)

    @property
    def cors_origin_list(self) -> list[str]:
        return [item.strip() for item in self.cors_origins.split(",") if item.strip()]


settings = Settings()
