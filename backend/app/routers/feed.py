from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import get_current_user, require_company_access
from ..models import User
from ..schemas import FeedResponse, Interpretation
from ..services.profile import build_company_profile

router = APIRouter(tags=["feed"])


@router.get("/companies/{company_id}/feed", response_model=FeedResponse)
def company_feed(
    company_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Заглушка ленты: контракт для фронта и ML. Ранжирование подключит ML-инженер."""
    require_company_access(company_id, user)
    if build_company_profile(db, company_id) is None:
        raise HTTPException(status_code=404, detail="Компания не найдена")
    return FeedResponse(
        company_id=company_id,
        events=[],
        note="Лента пока пустая: ранжирование подключает ML. Профиль и граф уже доступны.",
    )


@router.get("/events/{event_id}/interpretation", response_model=Interpretation)
def event_interpretation(
    event_id: str,
    company_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    require_company_access(company_id, user)
    return Interpretation(event_id=event_id, company_id=company_id)
