from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..models import Company, Payment
from ..schemas import CompanyFeatures, CompanyProfile
from .flags import as_bool, split_countries


def build_company_profile(db: Session, company_id: str) -> CompanyProfile | None:
    company = db.get(Company, company_id)
    if company is None:
        return None

    group_size = 1
    if company.group_id:
        group_size = db.scalar(
            select(func.count()).select_from(Company).where(Company.group_id == company.group_id)
        ) or 1

    outgoing = db.execute(
        select(Payment.beneficiary_id, Payment.pay_amt)
        .where(Payment.payer_id == company_id)
        .order_by(Payment.pay_amt.desc().nulls_last())
        .limit(5)
    ).all()
    incoming = db.execute(
        select(Payment.payer_id, Payment.pay_amt)
        .where(Payment.beneficiary_id == company_id)
        .order_by(Payment.pay_amt.desc().nulls_last())
        .limit(5)
    ).all()
    top = []
    seen: set[str] = set()
    for row in list(outgoing) + list(incoming):
        other_id = row[0]
        if other_id and other_id not in seen:
            seen.add(other_id)
            top.append(other_id)

    features = CompanyFeatures(
        industry_okved_code=company.okved_code,
        industry_okved_name=company.okved_name,
        revenue=company.revenue,
        scale_gradation=company.workers_spark_gradation or company.workers_fns_gradation,
        business_stage=company.eco_mark_label,
        age_gradation=company.company_age_gradation,
        region=company.region,
        city=company.city,
        has_loans=as_bool(company.prod_loa),
        has_leasing=as_bool(company.prod_lea),
        has_deposits=as_bool(company.prod_dep),
        has_guarantees=as_bool(company.prod_gar),
        has_factoring=as_bool(company.factoring_mark),
        has_rko=as_bool(company.prod_rko),
        has_payroll=as_bool(company.prod_zpp),
        is_exporter_importer=as_bool(company.fts_flag),
        foreign_trade_countries=split_countries(company.fts_country),
        group_size=int(group_size),
        top_counterparties=top[:8],
    )
    confidence = {
        "industry": 1.0 if company.okved_code else 0.2,
        "region": 1.0 if company.region else 0.2,
        "products": 0.9 if any(
            [features.has_loans, features.has_rko, features.has_deposits, features.has_leasing]
        ) else 0.4,
        "foreign_trade": 1.0 if features.is_exporter_importer else 0.6,
        "graph": 1.0 if top else 0.3,
    }
    return CompanyProfile(company_id=company.id, features=features, confidence=confidence)
