"""Deterministic first-pass routing across configured text-model tiers."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Literal

from ..config import settings
from .model_catalog import price_for_model
from ..schemas import RankedEvent

RouteName = Literal["simple", "deep", "general", "research"]


@dataclass(frozen=True)
class ModelRoute:
    name: RouteName
    model_id: str
    input_price_rub_per_1m: float | None
    output_price_rub_per_1m: float | None
    reason: str


_HIGH_IMPACT = re.compile(
    r"банкрот|дефолт|санкц|арест|\bиск\w*|судебн|штраф|мошен|отзыв лицензии|запрет|авария|"
    r"массовая приостанов|остановка производств|резкое падение",
    re.IGNORECASE,
)
_CONTRADICTION_CUES = re.compile(
    r"опроверг|отрицает|не подтверд|не соглас|сообщает об отсутствии|"
    r"однако|в то же время|противореч",
    re.IGNORECASE,
)


def select_interpretation_model(
    event: RankedEvent,
    bank_materials: list[dict],
) -> ModelRoute:
    """Route by evidence volume and conservative high-impact/disagreement cues."""
    news_count = len(event.cluster)
    bank_count = len(bank_materials)
    combined_text = " ".join(
        [
            event.event_id,
            *(item.title + " " + item.text for item in event.cluster),
            *(str(item.get("title") or "") + " " + str(item.get("text") or "")
              for item in bank_materials),
        ]
    )
    source_count = news_count + bank_count

    if _HIGH_IMPACT.search(combined_text):
        route_name: RouteName = "deep"
        reason = "high_impact_cue"
    elif source_count >= 2 and _CONTRADICTION_CUES.search(combined_text):
        route_name = "research"
        reason = "possible_source_disagreement"
    elif news_count >= 4 or bank_count >= 4:
        route_name = "general"
        reason = "many_relevant_sources"
    else:
        route_name = "simple"
        reason = "routine_event"

    model_by_route = {
        "simple": settings.llm_model_simple,
        "deep": settings.llm_model_deep,
        "general": settings.llm_model_general,
        "research": settings.llm_model_research,
    }
    model_id = model_by_route[route_name]
    input_price, output_price = price_for_model(model_id) or (None, None)
    return ModelRoute(
        name=route_name,
        model_id=model_id,
        input_price_rub_per_1m=input_price,
        output_price_rub_per_1m=output_price,
        reason=reason,
    )
