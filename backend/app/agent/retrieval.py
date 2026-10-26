"""Bounded lexical evidence expansion over material already ingested locally."""

from __future__ import annotations

import re
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import BankMaterial, NewsArticle
from ..schemas import NewsItem, RankedEvent

_TOKEN = re.compile(r"[a-zа-яё0-9]{4,}", re.IGNORECASE)
_STOP_WORDS = {
    "который", "которая", "которые", "этот", "этого", "также", "после", "перед",
    "компания", "компании", "компанию", "сообщает", "сообщили", "заявил", "заявила",
    "россии", "российский", "российская", "может", "будет", "были", "есть", "для",
    "между", "через", "поскольку", "однако", "около", "более", "менее", "вместе",
}
_CONTRADICTION = re.compile(
    r"опроверг|отрицает|не подтверд|не соглас|сообщает об отсутствии|"
    r"однако|в то же время|противореч|по данным .*? тогда как",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class EvidenceSearchResult:
    searched: bool
    reason: str | None
    event: RankedEvent
    bank_materials: list[dict]
    related_news: list[NewsItem]
    added_news_ids: list[str]
    added_bank_ids: list[str]
    candidates_considered: int


def _tokens(value: str) -> set[str]:
    return {
        token.lower()
        for token in _TOKEN.findall(value or "")
        if token.lower() not in _STOP_WORDS
    }


def _search_reason(event: RankedEvent, bank_materials: list[dict]) -> str | None:
    corpus = " ".join(
        [
            *(item.title + " " + item.text for item in event.cluster),
            *(str(item.get("title") or "") + " " + str(item.get("text") or "")
              for item in bank_materials),
        ]
    )
    if _CONTRADICTION.search(corpus):
        return "possible_source_disagreement"
    news_chars = sum(len(item.text.strip()) for item in event.cluster)
    if (len(event.cluster) < 2 and not bank_materials) or news_chars < 300:
        return "thin_initial_evidence"
    return None


def _rank_rows(query_tokens: set[str], rows: list[dict], excluded: set[str]) -> list[dict]:
    ranked: list[tuple[float, dict]] = []
    for row in rows:
        source_id = str(row["source_id"])
        if source_id in excluded:
            continue
        title_tokens = _tokens(str(row.get("title") or ""))
        body_tokens = _tokens(str(row.get("text") or ""))
        overlap = query_tokens & (title_tokens | body_tokens)
        if len(overlap) < 2:
            continue
        score = len(overlap) / max(1, len(query_tokens))
        score += 0.25 * len(query_tokens & title_tokens) / max(1, len(query_tokens))
        ranked.append((score, row))
    ranked.sort(key=lambda item: (item[0], str(item[1]["source_id"])), reverse=True)
    return [row for _, row in ranked[:3]]


def search_additional_evidence(
    db: Session,
    *,
    event: RankedEvent,
    bank_materials: list[dict],
    query_text: str = "",
    force_search: bool = False,
) -> EvidenceSearchResult:
    """Run at most one local search when evidence is thin, disputed, or asked for."""
    reason = "followup_question" if force_search else _search_reason(event, bank_materials)
    if reason is None:
        return EvidenceSearchResult(False, None, event, bank_materials, [], [], [], 0)

    query_tokens = _tokens(
        " ".join(item.title + " " + item.text for item in event.cluster)
        + " "
        + query_text
    )
    if len(query_tokens) < 2:
        return EvidenceSearchResult(True, reason, event, bank_materials, [], [], [], 0)

    news_rows = db.scalars(
        select(NewsArticle)
        .order_by(NewsArticle.published_at.desc().nulls_last(), NewsArticle.created_at.desc())
        .limit(500)
    ).all()
    bank_rows = db.scalars(
        select(BankMaterial)
        .order_by(BankMaterial.published_at.desc().nulls_last(), BankMaterial.created_at.desc())
        .limit(500)
    ).all()
    current_news_ids = {item.news_id for item in event.cluster}
    current_bank_ids = {str(item["source_id"]) for item in bank_materials}
    news_candidates = [
        {
            "source_id": row.id,
            "title": row.title,
            "text": row.text,
            "url": row.url,
            "published_at": row.published_at,
            "source_name": row.source_name,
            "industries": list(row.industries or []),
            "topics": list(row.topics or []),
            "event_type": row.event_type,
        }
        for row in news_rows
    ]
    bank_candidates = [
        {"source_id": row.id, "title": row.title, "text": row.body,
         "published_at": row.published_at}
        for row in bank_rows
    ]
    matched_news = _rank_rows(query_tokens, news_candidates, current_news_ids)
    matched_bank = _rank_rows(query_tokens, bank_candidates, current_bank_ids)
    related_news = [
        NewsItem(
            news_id=str(row["source_id"]),
            title=row["title"],
            text=row["text"],
            url=row.get("url"),
            published_at=row.get("published_at"),
            source_name=row.get("source_name"),
            industries=row.get("industries") or [],
            topics=row.get("topics") or [],
            event_type=row.get("event_type"),
        )
        for row in matched_news
    ]
    return EvidenceSearchResult(
        searched=True,
        reason=reason,
        event=event,
        bank_materials=[*bank_materials, *matched_bank],
        related_news=related_news,
        added_news_ids=[str(row["source_id"]) for row in matched_news],
        added_bank_ids=[str(row["source_id"]) for row in matched_bank],
        candidates_considered=len(news_rows) + len(bank_rows),
    )
