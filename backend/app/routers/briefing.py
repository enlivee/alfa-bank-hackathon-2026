"""Morning company briefing assembled from the ranked news feed."""

import re
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import get_current_user, require_company_access
from ..ml.pipeline import build_ranked_events_for_company
from ..models import User
from ..schemas import BriefingEvent, BriefingProduct, CompanyBriefing
from ..services.profile import build_company_profile

router = APIRouter(tags=["briefing"])


def _event_text(event) -> str:
    return " ".join(
        [*event.matched_features]
        + [
            f"{item.event_type or ''} {item.title} {item.text}"
            for item in event.cluster
        ]
    ).lower()


def _contains_stem(text: str, *stems: str) -> bool:
    return any(
        re.search(rf"(?<![а-яё]){re.escape(stem)}[а-яё]*(?![а-яё])", text, re.IGNORECASE)
        for stem in stems
    )


def _focus_products(events) -> list[BriefingProduct]:
    text = " ".join(_event_text(event) for event in events)
    products: list[BriefingProduct] = []
    if _contains_stem(text, "ставк", "процент", "долг", "кредит", "плавающ"):
        products.extend([
            BriefingProduct(name="Процентный своп (IRS)", reason="Помогает управлять риском изменения процентных ставок по долгу."),
            BriefingProduct(name="Облигации с плавающим купоном (флоатеры)", reason="Инструмент для размещения ликвидности с купоном, привязанным к ставке."),
        ])
    if _contains_stem(text, "аккредит", "поставк", "контракт", "логист", "экспорт", "импорт"):
        products.append(BriefingProduct(name="Аккредитив", reason="Может снизить риск расчётов при исполнении контрактов и поставок."))
    return products


def _urgent_actions(events) -> list[str]:
    if not events:
        return [
            "Проверьте, что лента новостей и данные компании обновлены.",
            "Сверьте ближайшие платежи и обязательства на текущую неделю.",
            "Назначьте ответственного за ежедневный мониторинг новых событий.",
        ]
    lead_title = events[0].cluster[0].title if events[0].cluster else events[0].event_id
    return [
        f"Оцените влияние события «{lead_title}» на денежный поток и бюджет.",
        "Проверьте связанные договоры, сроки платежей и чувствительность к изменению ставок.",
        "Согласуйте владельца риска и контрольную дату для повторной оценки ситуации.",
    ]


@router.get("/companies/{company_id}/briefing", response_model=CompanyBriefing)
def company_briefing(
    company_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Return a shareable CFO briefing based on the company's highest ranked events."""
    require_company_access(company_id, user)
    if build_company_profile(db, company_id) is None:
        raise HTTPException(status_code=404, detail="Компания не найдена")

    events = sorted(
        build_ranked_events_for_company(db, company_id),
        key=lambda item: item.relevance_score,
        reverse=True,
    )[:3]
    top_events = [
        BriefingEvent(
            event_id=event.event_id,
            title=event.cluster[0].title if event.cluster else event.event_id,
            relevance_score=event.relevance_score,
            event_type=event.cluster[0].event_type if event.cluster else None,
            published_at=event.cluster[0].published_at if event.cluster else None,
            url=event.cluster[0].url if event.cluster else None,
        )
        for event in events
    ]
    risks = [item.title for item in top_events]
    summary = (
        f"В ленте компании найдено {len(events)} наиболее релевантных событий. "
        + (f"В первую очередь проверьте: {risks[0]}" if risks else "Новых подходящих событий нет.")
    )
    actions = _urgent_actions(events)
    products = _focus_products(events)
    share_lines = [f"Утренний дайджест — {company_id}", summary]
    if risks:
        share_lines.extend(["Ключевые риски:", *(f"• {risk}" for risk in risks)])
    share_lines.extend(["Неотложные действия:", *(f"• {action}" for action in actions)])
    if products:
        share_lines.extend(["Фокусные продукты:", *(f"• {product.name}: {product.reason}" for product in products)])

    return CompanyBriefing(
        company_id=company_id,
        generated_at=datetime.now(timezone.utc).isoformat(),
        summary=summary,
        top_events=top_events,
        key_risks=risks,
        urgent_actions=actions,
        focus_products=products,
        share_text="\n".join(share_lines),
    )
