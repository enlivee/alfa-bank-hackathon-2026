"""Поисковые эндпоинты RAG для новостей и банковской аналитики (роль Бекендер 2)."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import get_current_user
from ..models import User
from ..services.search import search_bank_analytics, search_news

router = APIRouter(prefix="/search", tags=["search"])


@router.get("/news")
def search_news_endpoint(
    q: str | None = Query(default=None, description="Поисковый запрос (ключевые слова)"),
    industry: str | None = Query(default=None, description="Фильтр по отрасли (Металлургия, Сельское хозяйство и т.д.)"),
    event_type: str | None = Query(default=None, description="Тип события (ставка, регуляторика, логистика и т.д.)"),
    topic: str | None = Query(default=None, description="Тема (кредиты, экспорт, субсидии и т.д.)"),
    limit: int = Query(default=20, le=100, description="Максимальное количество результатов"),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Полнотекстовый и фасетный поиск по базе внешних новостей с ранжированием."""
    return search_news(
        db,
        query=q,
        industry=industry,
        event_type=event_type,
        topic=topic,
        limit=limit,
    )


@router.get("/bank-analytics")
def search_bank_analytics_endpoint(
    q: str | None = Query(default=None, description="Поисковый запрос по макроотчетам"),
    limit: int = Query(default=10, le=50, description="Максимальное количество результатов"),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Поиск по базе знаний Центра макроэкономических исследований Альфа-Банка."""
    return search_bank_analytics(
        db,
        query=q,
        limit=limit,
    )
