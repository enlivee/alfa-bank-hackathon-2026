"""Deterministic post-generation checks for basic evidence support anchors."""

from __future__ import annotations

import re
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation

from ..schemas import Claim, Interpretation, NewsItem, RankedEvent, SourceRef

_TOKEN = re.compile(r"[a-zа-яё0-9]{4,}", re.IGNORECASE)
_NUMBER = re.compile(r"\d+(?:[.,]\d+)?")
_STOP_WORDS = {
    "который", "которая", "которые", "этот", "этого", "также", "после", "перед",
    "компания", "компании", "компанию", "сообщает", "сообщили", "заявил", "заявила",
    "россии", "российский", "российская", "может", "будет", "были", "есть", "для",
    "между", "через", "поскольку", "однако", "около", "более", "менее", "вместе",
    "данных", "материалам", "источникам", "согласно", "отмечает", "указывает",
}


@dataclass(frozen=True)
class ClaimAuditIssue:
    field: str
    index: int
    reason: str


@dataclass(frozen=True)
class InterpretationAudit:
    interpretation: Interpretation
    claims_checked: int
    issues: list[ClaimAuditIssue]


class EvidenceCheckFailed(ValueError):
    """A generated answer failed deterministic evidence-anchor checks."""


def _stem_tokens(text: str) -> set[str]:
    terms: set[str] = set()
    for token in _TOKEN.findall(text or ""):
        token = token.lower()
        if token not in _STOP_WORDS:
            terms.add(token[:5] if re.search(r"[а-яё]", token) else token[:4])
    return terms


def _number_values(text: str) -> set[Decimal]:
    values: set[Decimal] = set()
    for match in _NUMBER.findall(text or ""):
        try:
            values.add(Decimal(match.replace(",", ".")).normalize())
        except InvalidOperation:
            continue
    return values


def source_text_catalog(
    event: RankedEvent,
    bank_materials: list[dict],
    related_news: list[NewsItem] | None = None,
) -> dict[str, str]:
    texts = {
        item.news_id: f"{item.title}\n{item.published_at or ''}\n{item.text}"
        for item in [*event.cluster, *(related_news or [])]
    }
    texts.update(
        {
            str(material["source_id"]):
                f"{material.get('title') or ''}\n{material.get('published_at') or ''}\n{material.get('text') or ''}"
            for material in bank_materials
        }
    )
    return texts


def _unsupported_reason(
    text: str,
    source_ids: list[str],
    evidence: dict[str, str],
) -> str | None:
    cited_text = "\n".join(evidence[source_id] for source_id in source_ids if source_id in evidence)
    if not cited_text:
        return "cited_source_text_missing"
    if not (_stem_tokens(text) & _stem_tokens(cited_text)):
        return "no_lexical_evidence_anchor"
    missing_numbers = _number_values(text) - _number_values(cited_text)
    if missing_numbers:
        return "numeric_value_not_in_cited_sources"
    return None


def audit_interpretation(
    interpretation: Interpretation,
    *,
    evidence: dict[str, str],
) -> InterpretationAudit:
    """Remove claims with no lexical anchor or with unsupported numeric values.

    This is a conservative mechanical screen, not a semantic entailment model.
    """
    fields = (
        "what_happened",
        "why_important",
        "consequences",
        "suggested_actions",
        "bank_assessment",
    )
    updates: dict[str, list[Claim]] = {}
    issues: list[ClaimAuditIssue] = []
    checked = 0
    kept_refs: dict[str, SourceRef] = {}
    for field_name in fields:
        kept: list[Claim] = []
        for index, claim in enumerate(getattr(interpretation, field_name)):
            checked += 1
            reason = _unsupported_reason(
                claim.text,
                [reference.source_id for reference in claim.source_refs],
                evidence,
            )
            if reason:
                issues.append(ClaimAuditIssue(field_name, index, reason))
                continue
            kept.append(claim)
            for reference in claim.source_refs:
                kept_refs[reference.source_id] = reference
        updates[field_name] = kept
    updates["basis"] = list(kept_refs.values())
    audited = interpretation.model_copy(update=updates)
    return InterpretationAudit(audited, checked, issues)


def audit_answer(
    answer: str,
    source_refs: list[SourceRef],
    *,
    evidence: dict[str, str],
) -> str | None:
    """Return a reason when a follow-up answer lacks a cited evidence anchor."""
    return _unsupported_reason(
        answer,
        [reference.source_id for reference in source_refs],
        evidence,
    )
