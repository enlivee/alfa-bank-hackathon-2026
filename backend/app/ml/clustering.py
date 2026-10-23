"""Deterministic baseline event deduplication and clustering."""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from typing import Any


@dataclass
class EventCluster:
    event_id: str
    title: str
    materials: list[dict[str, Any]]
    event_type: str | None = None
    score: float = 0.0


def _tokens(text: str) -> set[str]:
    return {
        token[:5]
        for token in re.findall(r"[\w\u0400-\u04FF]+", text.lower())
        if len(token) > 4
    }


def _same_event(left: dict[str, Any], right: dict[str, Any]) -> bool:
    left_type = left.get("event_type")
    right_type = right.get("event_type")
    left_tokens = _tokens(str(left.get("title") or ""))
    right_tokens = _tokens(str(right.get("title") or ""))
    if not left_tokens or not right_tokens:
        return bool(left_type and left_type == right_type)

    overlap = len(left_tokens & right_tokens) / len(left_tokens | right_tokens)
    return overlap >= 0.35 or bool(left_type and left_type == right_type and overlap >= 0.15)


def _event_id(materials: list[dict[str, Any]]) -> str:
    source_ids = sorted(str(item.get("source_id") or item.get("news_id") or "") for item in materials)
    digest = hashlib.sha1("|".join(source_ids).encode("utf-8")).hexdigest()[:12]
    return f"evt-{digest}"


def cluster_materials_into_events(materials: list[dict[str, Any]]) -> list[EventCluster]:
    """Group likely duplicates using title overlap and matching event type."""
    clusters: list[list[dict[str, Any]]] = []
    for material in materials:
        for cluster in clusters:
            if any(_same_event(material, existing) for existing in cluster):
                cluster.append(material)
                break
        else:
            clusters.append([material])

    events: list[EventCluster] = []
    for cluster in clusters:
        ordered = sorted(
            cluster,
            key=lambda item: (
                -float(item.get("score") or 0.0),
                str(item.get("source_id") or ""),
            ),
        )
        events.append(
            EventCluster(
                event_id=_event_id(cluster),
                title=str(ordered[0].get("title") or "Событие"),
                materials=ordered,
                event_type=ordered[0].get("event_type"),
                score=max(float(item.get("score") or 0.0) for item in cluster),
            )
        )
    events.sort(key=lambda event: (-event.score, event.event_id))
    return events
