"""Database-backed cache for validated event interpretations."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import settings
from ..models import AgentRun


def interpretation_cache_key(
    *,
    model: str,
    route_reason: str,
    messages: list[dict[str, str]],
) -> str:
    """Hash all inputs that can affect the generated interpretation."""
    cache_input = {
        "base_url": settings.llm_base_url.rstrip("/"),
        "model": model,
        "route_reason": route_reason,
        "messages": messages,
        "max_tokens": settings.llm_max_completion_tokens,
        "temperature": 0.1,
    }
    encoded = json.dumps(
        cache_input,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        default=str,
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def find_cached_interpretation(
    db: Session,
    *,
    company_id: str,
    cache_key: str,
) -> AgentRun | None:
    """Find a recent successful result for the same company and full prompt."""
    if settings.llm_cache_ttl_hours <= 0:
        return None
    cutoff = (
        datetime.now(timezone.utc).replace(tzinfo=None)
        - timedelta(hours=settings.llm_cache_ttl_hours)
    )
    return db.scalar(
        select(AgentRun)
        .where(
            AgentRun.company_id == company_id,
            AgentRun.kind == "interpretation",
            AgentRun.status == "done",
            AgentRun.created_at >= cutoff,
            AgentRun.result.is_not(None),
            AgentRun.request["cache_key"].as_string() == cache_key,
        )
        .order_by(AgentRun.created_at.desc())
        .limit(1)
    )
