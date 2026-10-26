"""Small OpenAI-compatible client with a conservative daily budget guard."""

from __future__ import annotations

import json
import time
from dataclasses import dataclass
from datetime import datetime, time as day_time, timedelta, timezone
from http.client import HTTPException as HTTPProtocolError
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from ..config import settings
from ..models import AgentRun, ToolCall
from .model_catalog import ALLOWED_MODELS
from .model_router import ModelRoute

_BUDGET_LOCK_ID = 842_061_025
_MOSCOW = ZoneInfo("Europe/Moscow")
class LLMCallError(RuntimeError):
    def __init__(self, reason_code: str):
        super().__init__(reason_code)
        self.reason_code = reason_code


@dataclass(frozen=True)
class LLMResult:
    content: str
    model: str
    prompt_tokens: int
    completion_tokens: int
    cost_rub: float
    latency_ms: int
    failure_code: str | None = None


def _daily_spend_window() -> tuple[datetime, datetime]:
    now = datetime.now(_MOSCOW)
    budget_date = now.date() if now.hour >= 3 else now.date() - timedelta(days=1)
    start_local = datetime.combine(
        budget_date,
        day_time(hour=3),
        tzinfo=_MOSCOW,
    )
    end_local = start_local + timedelta(days=1)
    return (
        start_local.astimezone(timezone.utc).replace(tzinfo=None),
        end_local.astimezone(timezone.utc).replace(tzinfo=None),
    )


def request_interpretation(
    db: Session,
    *,
    messages: list[dict[str, str]],
    route: ModelRoute,
) -> LLMResult:
    """Call chat/completions only when pricing and a safe budget reservation exist."""
    if not settings.llm_api_key or not route.model_id:
        raise LLMCallError("llm_not_configured")
    if route.model_id not in ALLOWED_MODELS:
        raise LLMCallError("llm_model_not_allowed")
    if not settings.llm_base_url.startswith("https://"):
        raise LLMCallError("insecure_provider_url")
    if (
        route.input_price_rub_per_1m is None
        or route.output_price_rub_per_1m is None
        or route.input_price_rub_per_1m < 0
        or route.output_price_rub_per_1m < 0
    ):
        raise LLMCallError("llm_pricing_unavailable_for_model")
    if db.get_bind().dialect.name != "postgresql":
        raise LLMCallError("budget_guard_requires_postgresql")

    payload = {
        "model": route.model_id,
        "messages": messages,
        "max_tokens": settings.llm_max_completion_tokens,
        "temperature": 0.1,
    }
    request_body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    if len(request_body) > settings.llm_max_prompt_bytes:
        raise LLMCallError("prompt_too_large")

    # Any token occupies at least one UTF-8 byte. The byte count plus a small
    # allowance therefore gives a conservative input-token ceiling.
    reserved_cost = (
        (len(request_body) + 256) * route.input_price_rub_per_1m
        + settings.llm_max_completion_tokens * route.output_price_rub_per_1m
    ) / 1_000_000
    if reserved_cost > settings.llm_daily_budget_rub:
        raise LLMCallError("single_call_exceeds_daily_budget")

    # Serialize all callers while checking and reserving today's budget.
    db.commit()
    db.execute(text("SELECT pg_advisory_xact_lock(:lock_id)"), {"lock_id": _BUDGET_LOCK_ID})
    start_utc, end_utc = _daily_spend_window()
    spent = db.scalar(
        select(func.coalesce(func.sum(ToolCall.cost_rub), 0.0))
        .join(AgentRun, AgentRun.id == ToolCall.run_id)
        .where(AgentRun.created_at >= start_utc, AgentRun.created_at < end_utc)
    ) or 0.0
    if float(spent) + reserved_cost > settings.llm_daily_budget_rub:
        db.rollback()
        raise LLMCallError("daily_budget_exhausted")

    url = f"{settings.llm_base_url.rstrip('/')}/chat/completions"
    request = Request(
        url,
        data=request_body,
        headers={
            "Authorization": f"Bearer {settings.llm_api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    started = time.perf_counter()
    try:
        with urlopen(request, timeout=45) as response:
            response_body = response.read()
    except HTTPError as exc:
        db.rollback()
        error_body = exc.read(4096).decode("utf-8", errors="ignore").lower()
        if "budget" in error_body and "exceed" in error_body:
            raise LLMCallError("shared_key_budget_exceeded") from None
        raise LLMCallError(f"provider_http_{exc.code}") from None
    except (URLError, TimeoutError, OSError, HTTPProtocolError):
        db.rollback()
        raise LLMCallError("provider_unavailable") from None

    latency_ms = round((time.perf_counter() - started) * 1000)
    try:
        result = json.loads(response_body)
        usage = result["usage"]
        prompt_tokens = int(usage["prompt_tokens"])
        completion_tokens = int(usage["completion_tokens"])
        if prompt_tokens < 0 or completion_tokens < 0:
            raise ValueError("negative token usage")
    except (ValueError, TypeError, KeyError, IndexError):
        db.rollback()
        raise LLMCallError("invalid_provider_response") from None

    cost_rub = (
        prompt_tokens * route.input_price_rub_per_1m
        + completion_tokens * route.output_price_rub_per_1m
    ) / 1_000_000
    failure_code = None
    if prompt_tokens > len(request_body) + 256 or completion_tokens > settings.llm_max_completion_tokens:
        failure_code = "provider_usage_exceeds_reserved_tokens"
    elif float(spent) + cost_rub > settings.llm_daily_budget_rub:
        # The provider has already processed this request. Record the bill and
        # reject the answer so future calls see the real amount in the trace.
        failure_code = "provider_usage_exceeds_daily_budget"

    try:
        content = result["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError):
        content = ""
    if not isinstance(content, str):
        content = ""
    if not content.strip():
        # Fallback for thinking models that place JSON in reasoning_content
        try:
            msg = result["choices"][0]["message"]
            reasoning = msg.get("reasoning_content") or msg.get("reasoning") or ""
            if isinstance(reasoning, str) and "{" in reasoning and "}" in reasoning:
                content = reasoning
        except (KeyError, IndexError, TypeError):
            pass

    # Keep the advisory lock until the caller persists this billed call.
    return LLMResult(
        content=content,
        model=route.model_id,
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
        cost_rub=cost_rub,
        latency_ms=latency_ms,
        failure_code=failure_code,
    )
