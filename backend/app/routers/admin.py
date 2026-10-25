from pathlib import Path

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..config import settings
from ..db import get_db
from ..deps import require_admin
from ..models import AuditLog, User
from ..schemas import IngestResult
from ..services.crawler import crawl_and_ingest
from ..services.ingest import ingest_data_dir
from ..services.seed import seed_users

router = APIRouter(prefix="/admin", tags=["admin"])


@router.post("/ingest", response_model=IngestResult)
def ingest(db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    counts = ingest_data_dir(db, Path(settings.data_dir))
    users = seed_users(db)
    db.add(AuditLog(user_id=admin.id, action="ingest", extra=counts))
    db.commit()
    return IngestResult(
        companies=counts["companies"],
        persons=counts["persons"],
        payments=counts["payments"],
        news_articles=counts["news_articles"],
        bank_materials=counts["bank_materials"],
        users_seeded=users,
    )


@router.post("/crawl-news")
def crawl_news_endpoint(
    include_fallback: bool = True,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """Сбор и дедупликация свежих внешних новостей из RSS-фидов и источников."""
    result = crawl_and_ingest(db, include_fallback=include_fallback)
    db.add(AuditLog(user_id=admin.id, action="crawl_news", extra=result))
    db.commit()
    return result

