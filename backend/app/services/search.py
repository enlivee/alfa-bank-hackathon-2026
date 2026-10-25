"""Поисковый движок и RAG-индекс по внешним новостям и аналитике Альфа-Банка.

Реализует ранжированный поиск по ключевым словам, тегам, отраслям и типам событий
для агентов и пользовательских запросов (роль Бекендер 2).
"""

from __future__ import annotations

import re
from typing import Any

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from ..models import BankMaterial, NewsArticle


def _tokenize(text: str | None) -> list[str]:
    """Токенизация текста с нормализацией до стеммов (от 3 символов)."""
    if not text:
        return []
    words = re.findall(r"[\w\u0400-\u04FF]+", text.lower())
    return [w for w in words if len(w) >= 3]


def _calculate_relevance(
    query_tokens: list[str],
    title: str,
    text: str,
    tags: list[str] | None = None,
) -> float:
    """Оценка текстовой релевантности запросу.

    Веса:
    - Совпадение в заголовке: 3.0
    - Совпадение в тегах / отраслях: 2.0
    - Совпадение в основном тексте: 1.0
    """
    if not query_tokens:
        return 1.0

    score = 0.0
    title_norm = (title or "").lower()
    text_norm = (text or "").lower()
    tags_norm = " ".join(tags or []).lower()

    for token in query_tokens:
        # Прямое совпадение префикса слова
        if token in title_norm:
            score += 3.0
        if token in tags_norm:
            score += 2.0
        if token in text_norm:
            score += 1.0

    # Нормализуем по количеству токенов
    return round(score / (len(query_tokens) * 6.0), 3)


def search_news(
    db: Session,
    query: str | None = None,
    industry: str | None = None,
    event_type: str | None = None,
    topic: str | None = None,
    limit: int = 20,
) -> list[dict[str, Any]]:
    """Поиск по базе внешних новостей с ранжированием и фильтрацией."""
    stmt = select(NewsArticle)

    if event_type:
        stmt = stmt.where(NewsArticle.event_type.ilike(f"%{event_type}%"))

    # Базовая фильтрация по тексту в БД для оптимизации
    query_tokens = _tokenize(query) if query else []
    if query_tokens:
        filters = []
        for token in query_tokens[:5]:
            like = f"%{token}%"
            filters.append(NewsArticle.title.ilike(like))
            filters.append(NewsArticle.text.ilike(like))
        stmt = stmt.where(or_(*filters))

    rows = db.scalars(stmt.limit(limit * 3)).all()

    results: list[dict[str, Any]] = []
    for row in rows:
        row_industries = row.industries or []
        row_topics = row.topics or []

        # Фильтрация по отрасли, если задана
        if industry and not any(industry.lower() in ind.lower() for ind in row_industries):
            continue

        # Фильтрация по теме, если задана
        if topic and not any(topic.lower() in t.lower() for t in row_topics):
            continue

        rel_score = _calculate_relevance(
            query_tokens,
            row.title,
            row.text,
            row_industries + row_topics,
        )

        results.append({
            "id": row.id,
            "title": row.title,
            "text": row.text,
            "url": row.url,
            "published_at": row.published_at,
            "source_name": row.source_name,
            "industries": row_industries,
            "topics": row_topics,
            "event_type": row.event_type,
            "relevance_score": rel_score,
        })

    # Сортируем по релевантности и возвращаем запрошенный limit
    results.sort(key=lambda item: item["relevance_score"], reverse=True)
    return results[:limit]


def search_bank_analytics(
    db: Session,
    query: str | None = None,
    limit: int = 10,
) -> list[dict[str, Any]]:
    """Поиск по базе аналитических материалов Центра макроэкономических исследований Альфа-Банка."""
    stmt = select(BankMaterial)

    query_tokens = _tokenize(query) if query else []
    if query_tokens:
        filters = []
        for token in query_tokens[:5]:
            like = f"%{token}%"
            filters.append(BankMaterial.title.ilike(like))
            filters.append(BankMaterial.body.ilike(like))
        stmt = stmt.where(or_(*filters))

    rows = db.scalars(stmt.limit(limit * 3)).all()

    results: list[dict[str, Any]] = []
    for row in rows:
        rel_score = _calculate_relevance(query_tokens, row.title, row.body)
        results.append({
            "id": row.id,
            "title": row.title,
            "body": row.body,
            "origin_file": row.origin_file,
            "published_at": row.published_at,
            "relevance_score": rel_score,
        })

    results.sort(key=lambda item: item["relevance_score"], reverse=True)
    return results[:limit]
