from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import get_current_user, require_company_access
from ..models import Company, User
from ..schemas import CompanyGraph, CompanyListItem, CompanyProfile
from ..services.graph import build_company_graph
from ..services.profile import build_company_profile

router = APIRouter(prefix="/companies", tags=["companies"])


@router.get("", response_model=list[CompanyListItem])
def list_companies(
    q: str | None = None,
    okved: str | None = None,
    region: str | None = None,
    limit: int = Query(default=50, le=200),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    stmt = select(Company)
    if q:
        like = f"%{q}%"
        stmt = stmt.where(
            or_(
                Company.id.ilike(like),
                Company.okved_name.ilike(like),
                Company.city.ilike(like),
                Company.region.ilike(like),
            )
        )
    if okved:
        stmt = stmt.where(Company.okved_code.ilike(f"{okved}%"))
    if region:
        stmt = stmt.where(Company.region.ilike(f"%{region}%"))
    stmt = stmt.order_by(Company.revenue.desc().nulls_last()).limit(limit)
    rows = db.scalars(stmt).all()
    return [
        CompanyListItem(
            company_id=row.id,
            okved_code=row.okved_code,
            okved_name=row.okved_name,
            region=row.region,
            city=row.city,
            revenue=row.revenue,
            cl_type=row.cl_type,
            group_id=row.group_id,
        )
        for row in rows
    ]


@router.get("/{company_id}/profile", response_model=CompanyProfile)
def company_profile(
    company_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    require_company_access(company_id, user)
    profile = build_company_profile(db, company_id)
    if profile is None:
        raise HTTPException(status_code=404, detail="Компания не найдена")
    return profile


@router.get("/{company_id}/graph", response_model=CompanyGraph)
def company_graph(
    company_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    require_company_access(company_id, user)
    graph = build_company_graph(db, company_id)
    if graph is None:
        raise HTTPException(status_code=404, detail="Компания не найдена")
    return graph
