"""Transparent baseline scoring for company-specific materials."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from .classification import classify_material

@dataclass
class RankedMaterial:
    """Candidate material scored for a single company."""

    source_type: str
    source_id: str
    title: str
    text: str
    url: str | None = None
    published_at: str | None = None
    source_name: str | None = None
    industries: list[str] | None = None
    topics: list[str] | None = None
    event_type: str | None = None
    score: float = 0.0
    matched_features: list[str] | None = None


SCORING_WEIGHTS = {
    "industry": 0.35,
    "region": 0.15,
    "products": 0.30,
    "foreign_trade": 0.10,
    "network": 0.10,
}

PRODUCT_TERMS = {
    "has_loans": ("кредит", "займ", "ставк", "процент", "долгов", "финансирован"),
    "has_leasing": ("лизинг", "leasing"),
    "has_deposits": ("депозит", "вклад", "доходност"),
    "has_guarantees": ("гаранти", "обеспечени"),
    "has_factoring": ("факторинг", "дебиторск", "оборотн капитал"),
    "has_rko": ("рко", "расчетн счет", "платеж", "эквайринг"),
    "has_payroll": ("зарплат", "фонд оплаты", "персонал"),
}


def _normalise(text: Any) -> str:
    return " ".join(re.findall(r"[\w\u0400-\u04FF]+", str(text or "").lower()))


def _contains_phrase(text: str, phrase: str) -> bool:
    normalized_phrase = _normalise(phrase)
    if not normalized_phrase:
        return False
    return normalized_phrase in text


def _location_matches(text: str, location: str) -> bool:
    if _contains_phrase(text, location):
        return True
    location_tokens = _normalise(location).split()
    text_tokens = set(text.split())
    return any(
        len(token) >= 4
        and any(candidate.startswith(token[:4]) for candidate in text_tokens)
        for token in location_tokens
    )


def score_material_against_company(
    company_features: dict[str, Any],
    material: dict[str, Any],
) -> tuple[float, list[str]]:
    """Score industry, geography, bank-product and graph relevance.

    Scores are deterministic weighted matches, not probabilities. Material metadata
    (industries/topics) is preferred when available; text is used as a fallback.
    """
    if not company_features:
        return 0.0, []

    text = _normalise(
        " ".join(
            str(material.get(key) or "")
            for key in ("title", "text", "event_type")
        )
    )
    classified_material = classify_material(material)
    industry_metadata = _normalise(" ".join(classified_material.get("industries") or []))
    topics_metadata = _normalise(" ".join(material.get("topics") or []))
    matched: list[str] = []
    score = 0.0

    industry_code = str(company_features.get("industry_okved_code") or "").strip()
    industry_name = str(company_features.get("industry_okved_name") or "").strip()
    industry_match = False
    if industry_code and industry_code in industry_metadata:
        industry_match = True
    elif industry_name:
        company_industries = classify_material({"title": industry_name})["industries"]
        industry_match = (
            _contains_phrase(industry_metadata, industry_name)
            or _contains_phrase(text, industry_name)
            or any(_contains_phrase(industry_metadata, label) for label in company_industries)
            or any(_contains_phrase(text, label) for label in company_industries)
        )
    if industry_match:
        score += SCORING_WEIGHTS["industry"]
        matched.append("industry")

    geography = [
        str(value).strip()
        for value in (company_features.get("region"), company_features.get("city"))
        if value
    ]
    if any(_location_matches(text, value) for value in geography):
        score += SCORING_WEIGHTS["region"]
        matched.append("region")

    active_products = [
        (field, terms)
        for field, terms in PRODUCT_TERMS.items()
        if company_features.get(field)
    ]
    product_matches = [
        field
        for field, terms in active_products
        if any(term in text or term in topics_metadata for term in terms)
    ]
    if product_matches:
        score += SCORING_WEIGHTS["products"]
        matched.extend(product_matches)

    if company_features.get("is_exporter_importer"):
        trade_terms = ("экспорт", "импорт", "вэд", "тамож", "валют", "поставк")
        country_terms = company_features.get("foreign_trade_countries") or []
        if any(term in text for term in trade_terms) or any(
            _contains_phrase(text, str(country)) for country in country_terms
        ):
            score += SCORING_WEIGHTS["foreign_trade"]
            matched.append("foreign_trade")

    network_ids = (
        list(company_features.get("top_counterparties") or [])
        + list(company_features.get("linked_via_persons") or [])
    )
    if any(_contains_phrase(text, str(identifier)) for identifier in network_ids if identifier):
        score += SCORING_WEIGHTS["network"]
        matched.append("network")

    return round(min(score, 1.0), 4), matched


def retrieve_candidate_materials(
    company_features: dict[str, Any],
    materials: list[dict[str, Any]],
    *,
    top_k: int = 20,
) -> list[RankedMaterial]:
    """Score provided candidate records and return the highest-ranked materials."""
    if top_k <= 0:
        return []

    ranked: list[RankedMaterial] = []
    for raw_material in materials:
        material = classify_material(raw_material)
        score, matched = score_material_against_company(company_features, material)
        ranked.append(
            RankedMaterial(
                source_type=str(material.get("source_type") or "news"),
                source_id=str(material.get("source_id") or material.get("id") or "unknown"),
                title=str(material.get("title") or "Untitled"),
                text=str(material.get("text") or ""),
                url=material.get("url"),
                published_at=material.get("published_at"),
                source_name=material.get("source_name"),
                industries=list(material.get("industries") or []),
                topics=list(material.get("topics") or []),
                event_type=material.get("event_type"),
                score=score,
                matched_features=matched,
            )
        )

    ranked.sort(key=lambda item: item.score, reverse=True)
    return ranked[:top_k]
