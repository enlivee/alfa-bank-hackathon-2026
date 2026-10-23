from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import get_current_user, require_company_access
from ..ml.pipeline import build_ranked_events_for_company, find_event_materials
from ..models import User
from ..schemas import Claim, FeedResponse, Interpretation, SourceRef
from ..services.profile import build_company_profile

router = APIRouter(tags=["feed"])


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
    """Return source-grounded event facts and bank materials as an interpretation scaffold.

    This endpoint deliberately does not invent risk/action claims. LLM interpretation
    can be added later while preserving these source references and API shape.
    """
    require_company_access(company_id, user)
    if build_company_profile(db, company_id) is None:
        raise HTTPException(status_code=404, detail="Компания не найдена")

    event, bank_materials = find_event_materials(db, company_id, event_id)
    if event is None:
        raise HTTPException(status_code=404, detail="Событие не найдено для этой компании")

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
    return Interpretation(
        event_id=event.event_id,
        company_id=company_id,
        what_happened=[
            Claim(
                text=item.title,
                origin="fact",
                source_refs=[reference for reference in news_refs if reference.source_id == item.news_id],
                confidence=1.0,
            )
            for item in event.cluster
        ],
        bank_assessment=[
            Claim(
                text=f"{material['title']}: {material['text']}",
                origin="bank_position",
                source_refs=[reference for reference in bank_refs if reference.source_id == material["source_id"]],
                confidence=1.0,
            )
            for material in bank_materials
        ],
        basis=news_refs + bank_refs,
    )
