import json
import logging
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import get_current_user, require_company_access
from ..agent.cache import find_cached_interpretation, interpretation_cache_key
from ..agent.interpretation import (
    InterpretationDraft,
    InvalidInterpretationDraft,
    materialize_interpretation,
)
from ..agent.evidence_audit import audit_interpretation, source_text_catalog
from ..agent.llm_client import LLMCallError, LLMResult, request_interpretation
from ..agent.model_router import select_interpretation_model
from ..agent.prompts import build_interpretation_messages
from ..agent.retrieval import EvidenceSearchResult, search_additional_evidence
from ..ml.pipeline import build_ranked_events_for_company, find_event_materials
from ..models import AgentRun, ToolCall, User
from ..schemas import Claim, FeedResponse, Interpretation, RankedEvent, SourceRef
from ..services.profile import build_company_profile

router = APIRouter(tags=["feed"])
logger = logging.getLogger(__name__)


@router.get("/companies/{company_id}/feed", response_model=FeedResponse)
def company_feed(
    company_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Return the company-personalized event feed using stored news and bank materials."""
    require_company_access(company_id, user)
    if build_company_profile(db, company_id) is None:
        raise HTTPException(status_code=404, detail="Компания не найдена")

    events = build_ranked_events_for_company(db, company_id)
    return FeedResponse(
        company_id=company_id,
        events=events,
        note=None if events else "Нет подходящих материалов. Проверьте импорт новостей и аналитики банка.",
    )


@router.get("/events/{event_id}/interpretation", response_model=Interpretation)
def event_interpretation(
    event_id: str,
    company_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Return a source-grounded interpretation, falling back to the current scaffold."""
    require_company_access(company_id, user)
    profile = build_company_profile(db, company_id)
    if profile is None:
        raise HTTPException(status_code=404, detail="Компания не найдена")

    event, bank_materials = find_event_materials(db, company_id, event_id)
    if event is None:
        raise HTTPException(status_code=404, detail="Событие не найдено для этой компании")

    run_id = str(uuid.uuid4())
    run = AgentRun(
        id=run_id,
        user_id=user.id,
        company_id=company_id,
        kind="interpretation",
        status="running",
        request={"event_id": event_id},
    )
    db.add(run)
    db.commit()

    try:
        search_result = search_additional_evidence(
            db,
            event=event,
            bank_materials=bank_materials,
        )
    except Exception as exc:
        db.rollback()
        logger.warning("Local evidence search degraded: %s", type(exc).__name__)
        search_result = EvidenceSearchResult(
            searched=True,
            reason="search_unavailable",
            event=event,
            bank_materials=bank_materials,
            related_news=[],
            added_news_ids=[],
            added_bank_ids=[],
            candidates_considered=0,
        )
    event = search_result.event
    bank_materials = search_result.bank_materials
    related_news = search_result.related_news
    retrieval_step_no = 0
    if search_result.searched:
        retrieval_step_no = 1
        db.add(
            ToolCall(
                run_id=run_id,
                step_no=retrieval_step_no,
                tool_name="search_local_evidence",
                args={"event_id": event_id, "reason": search_result.reason},
                output_summary={
                    "status": "failed" if search_result.reason == "search_unavailable" else "completed",
                    "scope": "ingested_database_only",
                    "candidates_considered": search_result.candidates_considered,
                    "added_news_count": len(search_result.added_news_ids),
                    "added_bank_material_count": len(search_result.added_bank_ids),
                },
                source_ids=[*search_result.added_news_ids, *search_result.added_bank_ids],
                tokens_prompt=0,
                tokens_completion=0,
                cost_rub=0.0,
                latency_ms=0,
            )
        )
        db.commit()

    news_refs = [
        SourceRef(
            source_id=item.news_id,
            source_type="news",
            title=item.title,
            url=item.url,
            published_at=item.published_at,
        )
        for item in event.cluster
    ]
    bank_refs = [
        SourceRef(
            source_id=material["source_id"],
            source_type="bank_analytics",
            title=material["title"],
            published_at=material.get("published_at"),
        )
        for material in bank_materials
    ]
    route_event = event.model_copy(update={"cluster": [*event.cluster, *related_news]})
    route = select_interpretation_model(route_event, bank_materials)

    source_ids = [
        *(item.news_id for item in event.cluster),
        *(item.news_id for item in related_news),
        *(str(material["source_id"]) for material in bank_materials),
    ]
    model_result: LLMResult | None = None
    failure_code = "interpretation_failed"
    try:
        messages = build_interpretation_messages(
            event=event,
            profile=profile,
            bank_materials=bank_materials,
            related_news=related_news,
            retrieval_summary={
                "searched": search_result.searched,
                "reason": search_result.reason,
                "added_news_count": len(search_result.added_news_ids),
                "added_bank_material_count": len(search_result.added_bank_ids),
            },
        )
        if route.model_id:
            cache_key = interpretation_cache_key(
                model=route.model_id,
                route_reason=route.reason,
                messages=messages,
            )
            run.request = {
                "event_id": event_id,
                "model": route.model_id,
                "route": route.name,
                "route_reason": route.reason,
                "cache_key": cache_key,
            }
            db.flush()
            cached_run = find_cached_interpretation(
                db,
                company_id=company_id,
                cache_key=cache_key,
            )
            if cached_run is not None:
                cached_interpretation = Interpretation.model_validate(cached_run.result)
                interpretation = cached_interpretation.model_copy(
                    update={"trace_id": run_id}
                )
                db.add(
                    ToolCall(
                        run_id=run_id,
                        step_no=retrieval_step_no + 1,
                        tool_name="interpretation_cache",
                        args={
                            "model": route.model_id,
                            "route": route.name,
                            "route_reason": route.reason,
                            "event_id": event_id,
                        },
                        output_summary={
                            "status": "cache_hit",
                            "cached_from_run_id": cached_run.id,
                        },
                        source_ids=source_ids,
                        tokens_prompt=0,
                        tokens_completion=0,
                        cost_rub=0.0,
                        latency_ms=0,
                    )
                )
                run.status = "done"
                run.result = interpretation.model_dump(mode="json")
                run.finished_at = datetime.now(timezone.utc).replace(tzinfo=None)
                db.commit()
                return interpretation
        model_result = request_interpretation(db, messages=messages, route=route)
        if model_result.failure_code:
            raise LLMCallError(model_result.failure_code)
        draft = InterpretationDraft.model_validate(json.loads(model_result.content))
        interpretation = materialize_interpretation(
            draft,
            event=event,
            profile=profile,
            bank_materials=bank_materials,
            related_news=related_news,
            trace_id=run_id,
        )
        evidence_audit = audit_interpretation(
            interpretation,
            evidence=source_text_catalog(event, bank_materials, related_news),
        )
        interpretation = evidence_audit.interpretation
        db.add(
            ToolCall(
                run_id=run_id,
                step_no=retrieval_step_no + 1,
                tool_name="llm_interpretation",
                args={
                    "model": model_result.model,
                    "route": route.name,
                    "route_reason": route.reason,
                    "event_id": event_id,
                },
                output_summary={
                    "status": "validated",
                    "schema": "InterpretationDraft",
                    "route": route.name,
                },
                source_ids=source_ids,
                tokens_prompt=model_result.prompt_tokens,
                tokens_completion=model_result.completion_tokens,
                cost_rub=model_result.cost_rub,
                latency_ms=model_result.latency_ms,
            )
        )
        db.add(
            ToolCall(
                run_id=run_id,
                step_no=retrieval_step_no + 2,
                tool_name="self_check_evidence",
                args={"checks": ["source_text_anchor", "numeric_value_support"]},
                output_summary={
                    "status": "claims_filtered" if evidence_audit.issues else "passed",
                    "claims_checked": evidence_audit.claims_checked,
                    "claims_removed": len(evidence_audit.issues),
                    "issue_codes": sorted({issue.reason for issue in evidence_audit.issues}),
                },
                source_ids=[
                    source_id
                    for claim_group in (
                        interpretation.what_happened,
                        interpretation.why_important,
                        interpretation.consequences,
                        interpretation.suggested_actions,
                        interpretation.bank_assessment,
                    )
                    for claim in claim_group
                    for source_id in (ref.source_id for ref in claim.source_refs)
                ],
                tokens_prompt=0,
                tokens_completion=0,
                cost_rub=0.0,
                latency_ms=0,
            )
        )
        run.status = "done"
        run.result = interpretation.model_dump(mode="json")
        run.finished_at = datetime.now(timezone.utc).replace(tzinfo=None)
        db.commit()
        return interpretation
    except (LLMCallError, ValueError, InvalidInterpretationDraft) as exc:
        if isinstance(exc, LLMCallError):
            failure_code = exc.reason_code
        elif isinstance(exc, json.JSONDecodeError):
            failure_code = "invalid_model_json"
        elif isinstance(exc, InvalidInterpretationDraft):
            failure_code = "invalid_model_provenance"
        else:
            failure_code = "invalid_model_output"
        # Keep the budget advisory lock until an already-billed completion is
        # written to the trace below. Validation errors do not dirty the session.
        if model_result is None or not db.is_active:
            db.rollback()
        logger.warning("LLM interpretation degraded: %s", failure_code)
    except Exception as exc:
        if model_result is None or not db.is_active:
            db.rollback()
        failure_code = "internal_interpretation_error"
        logger.error("Unexpected interpretation failure: %s", type(exc).__name__)

    # Preserve the existing API behavior when the provider is unset or fails.
    fallback = _baseline_interpretation(
        event=event,
        company_id=company_id,
        news_refs=news_refs,
        bank_refs=bank_refs,
        bank_materials=bank_materials,
        trace_id=run_id,
    )
    run = db.get(AgentRun, run_id)
    if run is not None:
        db.add(
            ToolCall(
                run_id=run_id,
                step_no=retrieval_step_no + 1,
                tool_name="llm_interpretation",
                args={
                    "model": route.model_id,
                    "route": route.name,
                    "route_reason": route.reason,
                    "event_id": event_id,
                },
                output_summary={"status": "degraded", "reason_code": failure_code},
                source_ids=source_ids,
                tokens_prompt=model_result.prompt_tokens if model_result else None,
                tokens_completion=model_result.completion_tokens if model_result else None,
                cost_rub=model_result.cost_rub if model_result else None,
                latency_ms=model_result.latency_ms if model_result else None,
            )
        )
        run.status = "degraded"
        run.result = fallback.model_dump(mode="json")
        run.finished_at = datetime.now(timezone.utc).replace(tzinfo=None)
        db.commit()
    return fallback

def _baseline_interpretation(
    *,
    event: RankedEvent,
    company_id: str,
    news_refs: list[SourceRef],
    bank_refs: list[SourceRef],
    bank_materials: list[dict],
    trace_id: str,
) -> Interpretation:
    return Interpretation(
        event_id=event.event_id,
        company_id=company_id,
        trace_id=trace_id,
        what_happened=[
            Claim(
                text=item.title,
                origin="fact",
                source_refs=[reference for reference in news_refs if reference.source_id == item.news_id],
                confidence=1.0,
            )
            for item in event.cluster
        ],
        # A bank analytical source is not automatically an explicit bank position.
        # Leave the block empty unless a validated model claim identifies one.
        bank_assessment=[],
        basis=news_refs + bank_refs,
    )
