"""Database-backed news retrieval, ranking and feed contract adaptation."""

from __future__ import annotations

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import BankMaterial, NewsArticle
from ..schemas import NewsItem, RankedEvent, SourceRef
from .clustering import cluster_materials_into_events
from .feature_builder import build_company_feature_vector
from .ranking import RankedMaterial, retrieve_candidate_materials


def _as_material(row: NewsArticle | BankMaterial, source_type: str) -> dict[str, Any]:
    is_news = source_type == "news"
    return {
        "source_type": source_type,
        "source_id": row.id,
        "title": row.title,
        "text": row.text if is_news else row.body,
        "url": row.url if is_news else None,
        "published_at": row.published_at,
        "source_name": row.source_name if is_news else "Альфа-Банк",
        "industries": list(row.industries or []) if is_news else [],
        "topics": list(row.topics or []) if is_news else [],
        "event_type": row.event_type if is_news else None,
    }


def _source_ref(material: dict[str, Any]) -> SourceRef:
    return SourceRef(
        source_id=material["source_id"],
        source_type="bank_analytics" if material["source_type"] == "bank_analytics" else "news",
        title=material["title"],
        url=material.get("url"),
        published_at=material.get("published_at"),
    )


def _ranked_material_to_news_item(material: dict[str, Any]) -> NewsItem:
    return NewsItem(
        news_id=material["source_id"],
        title=material["title"],
        text=material["text"],
        url=material.get("url"),
        published_at=material.get("published_at"),
        source_name=material.get("source_name"),
        industries=material.get("industries") or [],
        topics=material.get("topics") or [],
        event_type=material.get("event_type"),
    )


def _load_materials(db: Session, *, limit: int = 500) -> list[dict[str, Any]]:
    """Load recent ingested news and bank analytics from the shared database."""
    news = db.scalars(
        select(NewsArticle)
        .order_by(NewsArticle.published_at.desc().nulls_last(), NewsArticle.created_at.desc())
        .limit(limit)
    ).all()
    bank_materials = db.scalars(
        select(BankMaterial)
        .order_by(BankMaterial.published_at.desc().nulls_last(), BankMaterial.created_at.desc())
        .limit(limit)
    ).all()
    return [
        *(_as_material(row, "news") for row in news),
        *(_as_material(row, "bank_analytics") for row in bank_materials),
    ]


def _to_dict(material: RankedMaterial) -> dict[str, Any]:
    return {
        "source_type": material.source_type,
        "source_id": material.source_id,
        "title": material.title,
        "text": material.text,
        "url": material.url,
        "published_at": material.published_at,
        "source_name": material.source_name,
        "industries": material.industries or [],
        "topics": material.topics or [],
        "event_type": material.event_type,
        "score": material.score,
        "matched_features": material.matched_features or [],
    }


def build_ranked_events_for_company(
    db: Session,
    company_id: str,
    *,
    top_k: int = 20,
    candidate_limit: int = 500,
) -> list[RankedEvent]:
    """Retrieve stored materials, rank by company context and return API events."""
    features = build_company_feature_vector(db, company_id)
    if not features:
        return []

    candidates = retrieve_candidate_materials(
        features,
        _load_materials(db, limit=candidate_limit),
        top_k=candidate_limit * 2,
    )
    news = [
        _to_dict(material)
        for material in candidates
        if material.source_type == "news" and material.score > 0
    ][:top_k]
    bank = [
        _to_dict(material)
        for material in candidates
        if material.source_type == "bank_analytics" and material.score > 0
    ][:candidate_limit]

    events: list[RankedEvent] = []
    for event in cluster_materials_into_events(news):
        matched_features = sorted({
            feature
            for item in event.materials
            for feature in (item.get("matched_features") or [])
        })
        event_bank_refs = [
            _source_ref(item)
            for item in bank
            if set(item.get("matched_features") or []).intersection(matched_features)
        ]
        events.append(
            RankedEvent(
                event_id=event.event_id,
                cluster=[_ranked_material_to_news_item(item) for item in event.materials],
                relevance_score=event.score,
                matched_features=matched_features,
                bank_analytics_refs=event_bank_refs,
            )
        )
    return events


def find_event_materials(
    db: Session,
    company_id: str,
    event_id: str,
) -> tuple[RankedEvent | None, list[dict[str, Any]]]:
    """Find an event and its grounded bank references for interpretation."""
    events = build_ranked_events_for_company(db, company_id)
    event = next((candidate for candidate in events if candidate.event_id == event_id), None)
    if event is None:
        return None, []

    references = {
        source.source_id
        for source in event.bank_analytics_refs
    }
    bank_rows = db.scalars(
        select(BankMaterial).where(BankMaterial.id.in_(references))
    ).all() if references else []
    return event, [
        {
            "source_id": row.id,
            "title": row.title,
            "text": row.body,
            "published_at": row.published_at,
        }
        for row in bank_rows
    ]


def run_company_pipeline(
    company_or_db: Any,
    company_id: str | None = None,
    *,
    materials: list[dict[str, Any]] | None = None,
    top_k: int = 20,
) -> dict[str, Any]:
    """Run the baseline pipeline on a test fixture or real database session."""
    features = build_company_feature_vector(company_or_db, company_id)
    if materials is None:
        materials = []
    ranked = retrieve_candidate_materials(features, materials, top_k=top_k)
    ranked_materials = [_to_dict(material) for material in ranked]
    events = cluster_materials_into_events([
        material for material in ranked_materials if material["source_type"] == "news"
    ])
    return {
        "company_id": features.get("company_id") or company_id,
        "features": features,
        "candidates": ranked_materials,
        "events": [
            {
                "event_id": event.event_id,
                "title": event.title,
                "materials": event.materials,
                "event_type": event.event_type,
                "score": event.score,
            }
            for event in events
        ],
    }
