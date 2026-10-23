from pathlib import Path

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..config import settings
from ..db import get_db
from ..deps import require_admin
from ..models import AuditLog, User
from ..schemas import IngestResult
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
