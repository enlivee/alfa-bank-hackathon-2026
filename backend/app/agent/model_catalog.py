"""Allowed team gateway model IDs and their approximate RUB token prices."""

from __future__ import annotations

from ..config import settings

MODEL_PRICE_RUB_PER_1M: dict[str, tuple[float, float]] = {
    "google/gemma-4-26b-a4b-it": (
        settings.llm_price_gemma_input_rub_per_1m,
        settings.llm_price_gemma_output_rub_per_1m,
    ),
    "z-ai/glm-5.3-flash": (
        settings.llm_price_glm_input_rub_per_1m,
        settings.llm_price_glm_output_rub_per_1m,
    ),
    "qwen/qwen3.6-35b-a3b": (
        settings.llm_price_qwen_input_rub_per_1m,
        settings.llm_price_qwen_output_rub_per_1m,
    ),
    "deepseek/deepseek-v4.1-flash": (
        settings.llm_price_deepseek_input_rub_per_1m,
        settings.llm_price_deepseek_output_rub_per_1m,
    ),
    "qwen/qwen3-vl-30b-a3b-instruct": (
        settings.llm_price_qwen_vl_input_rub_per_1m,
        settings.llm_price_qwen_vl_output_rub_per_1m,
    ),
    "moonshotai/kimi-k2.6": (
        settings.llm_price_kimi_input_rub_per_1m,
        settings.llm_price_kimi_output_rub_per_1m,
    ),
}

ALLOWED_MODELS = frozenset(MODEL_PRICE_RUB_PER_1M)


def price_for_model(model_id: str) -> tuple[float, float] | None:
    return MODEL_PRICE_RUB_PER_1M.get(model_id)
