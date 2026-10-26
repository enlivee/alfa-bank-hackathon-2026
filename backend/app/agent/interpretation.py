"""Build and validate source-grounded interpretation drafts.

The model returns source IDs only. Canonical source metadata is attached by the
application after validation, so model output cannot invent or alter citations.
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from ..schemas import (
    Claim,
    CompanyProfile,
    Interpretation,
    RankedEvent,
    SourceRef,
)


class DraftClaim(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: str = Field(min_length=1, max_length=2000)
    origin: Literal["fact", "bank_position", "ai_inference"]
    source_ids: list[str] = Field(default_factory=list, max_length=10)
    confidence: float | None = Field(default=None, ge=0.0, le=1.0)


class InterpretationDraft(BaseModel):
    """Internal LLM JSON shape; it is not an HTTP/API contract."""

    model_config = ConfigDict(extra="forbid")

    what_happened: list[DraftClaim] = Field(default_factory=list, max_length=8)
    why_important: list[DraftClaim] = Field(default_factory=list, max_length=8)
    consequences: list[DraftClaim] = Field(default_factory=list, max_length=8)
    suggested_actions: list[DraftClaim] = Field(default_factory=list, max_length=8)
    bank_assessment: list[DraftClaim] = Field(default_factory=list, max_length=8)
    basis_source_ids: list[str] = Field(default_factory=list, max_length=30)


class InvalidInterpretationDraft(ValueError):
    """Raised when a valid JSON draft violates evidence/provenance rules."""


def source_catalog(
    event: RankedEvent,
    bank_materials: list[dict[str, Any]],
    related_news: list[Any] | None = None,
) -> dict[str, SourceRef]:
    """Return canonical references available to this interpretation call."""
    catalog: dict[str, SourceRef] = {}
    for item in event.cluster:
        if item.news_id in catalog:
            raise InvalidInterpretationDraft(f"duplicate source ID: {item.news_id}")
        catalog[item.news_id] = SourceRef(
            source_id=item.news_id,
            source_type="news",
            title=item.title,
            url=item.url,
            published_at=item.published_at,
        )
    for item in related_news or []:
        source_id = str(item.news_id if hasattr(item, "news_id") else item["news_id"])
        if source_id in catalog:
            continue
        catalog[source_id] = SourceRef(
            source_id=source_id,
            source_type="news",
            title=item.title if hasattr(item, "title") else item.get("title"),
            url=item.url if hasattr(item, "url") else item.get("url"),
            published_at=(
                item.published_at if hasattr(item, "published_at") else item.get("published_at")
            ),
        )
    for material in bank_materials:
        source_id = str(material["source_id"])
        if source_id in catalog:
            raise InvalidInterpretationDraft(f"duplicate source ID: {source_id}")
        catalog[source_id] = SourceRef(
            source_id=source_id,
            source_type="bank_analytics",
            title=material.get("title"),
            published_at=material.get("published_at"),
        )
    return catalog


def _materialize_claims(
    claims: list[DraftClaim],
    *,
    field_name: str,
    catalog: dict[str, SourceRef],
) -> list[Claim]:
    result: list[Claim] = []
    for claim in claims:
        if not claim.source_ids:
            raise InvalidInterpretationDraft(
                f"{field_name} claim has no supporting source IDs"
            )
        unknown = set(claim.source_ids) - catalog.keys()
        if unknown:
            raise InvalidInterpretationDraft(
                f"{field_name} claim references unknown sources: {sorted(unknown)}"
            )

        expected_origins = {
            "what_happened": {"fact"},
            "why_important": {"ai_inference"},
            "consequences": {"ai_inference"},
            "suggested_actions": {"ai_inference"},
            "bank_assessment": {"bank_position"},
        }
        if claim.origin not in expected_origins[field_name]:
            expected = ", ".join(sorted(expected_origins[field_name]))
            raise InvalidInterpretationDraft(
                f"{field_name} claims must have origin in: {expected}"
            )
        if field_name == "what_happened" and any(
            catalog[source_id].source_type != "news" for source_id in claim.source_ids
        ):
            raise InvalidInterpretationDraft(
                "what_happened may cite event news only"
            )
        if field_name == "bank_assessment":
            if any(
                catalog[source_id].source_type != "bank_analytics"
                for source_id in claim.source_ids
            ):
                raise InvalidInterpretationDraft(
                    "bank_assessment may cite bank analytics only"
                )

        result.append(
            Claim(
                text=claim.text,
                origin=claim.origin,
                source_refs=[catalog[source_id] for source_id in dict.fromkeys(claim.source_ids)],
                confidence=claim.confidence,
            )
        )
    return result


def materialize_interpretation(
    draft: InterpretationDraft | dict[str, Any],
    *,
    event: RankedEvent,
    profile: CompanyProfile,
    bank_materials: list[dict[str, Any]],
    related_news: list[Any] | None = None,
    trace_id: str | None = None,
) -> Interpretation:
    """Validate a model draft and map IDs to trusted SourceRef/API objects."""
    if not isinstance(draft, InterpretationDraft):
        draft = InterpretationDraft.model_validate(draft)
    catalog = source_catalog(event, bank_materials, related_news)

    unknown_basis = set(draft.basis_source_ids) - catalog.keys()
    if unknown_basis:
        raise InvalidInterpretationDraft(
            f"basis references unknown sources: {sorted(unknown_basis)}"
        )

    claims_by_field = {
        field_name: _materialize_claims(
            getattr(draft, field_name), field_name=field_name, catalog=catalog
        )
        for field_name in (
            "what_happened",
            "why_important",
            "consequences",
            "suggested_actions",
            "bank_assessment",
        )
    }
    used_ids = list(draft.basis_source_ids)
    for claims in claims_by_field.values():
        for claim in claims:
            used_ids.extend(ref.source_id for ref in claim.source_refs)
    basis = [catalog[source_id] for source_id in dict.fromkeys(used_ids)]

    return Interpretation(
        event_id=event.event_id,
        company_id=profile.company_id,
        trace_id=trace_id,
        basis=basis,
        **claims_by_field,
    )
