"""Feature engineering for company-level relevance scoring."""

from __future__ import annotations

from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..models import Company, Payment, Person
from ..services.flags import as_bool, split_countries


def _get_value(obj: Any, *names: str) -> Any:
    if isinstance(obj, dict):
        for name in names:
            if name in obj and obj[name] not in (None, ""):
                return obj[name]
        return None
    for name in names:
        value = getattr(obj, name, None)
        if value not in (None, ""):
            return value
    return None


def _as_flag(value: Any) -> bool:
    return value if isinstance(value, bool) else as_bool(value)


def build_company_feature_vector(company_or_db: Any, company_id: str | None = None) -> dict[str, Any]:
    """Build a structured feature vector from either a DB-backed object or a dict-like mock.

    This keeps the ML pipeline easy to test without a live Postgres instance while still
    supporting the real backend flow.
    """
    db: Session | None = None
    if isinstance(company_or_db, dict):
        company = company_or_db
    else:
        if company_id is None:
            raise ValueError("company_id is required when using a DB-like object")
        if hasattr(company_or_db, "execute") and hasattr(company_or_db, "get"):
            db = company_or_db
            company = company_or_db.get(Company, company_id)
        elif hasattr(company_or_db, "get"):
            try:
                company = company_or_db.get(Company, company_id)
            except TypeError:
                company = company_or_db.get(company_id)
        else:
            company = company_or_db

    if company is None:
        return {}

    if isinstance(company, dict):
        group_size = int(company.get("group_size") or company.get("group_id_count") or 1)
        top_counterparties = company.get("top_counterparties") or []
        linked_via_persons = company.get("linked_via_persons") or []
        fields = {
            "company_id": company.get("company_id") or company.get("id"),
            "industry_okved_code": company.get("industry_okved_code") or company.get("okved_code"),
            "industry_okved_name": company.get("industry_okved_name") or company.get("okved_name"),
            "revenue": company.get("revenue"),
            "scale_gradation": company.get("scale_gradation") or company.get("workers_spark_gradation"),
            "business_stage": company.get("business_stage") or company.get("eco_mark_label"),
            "age_gradation": company.get("age_gradation") or company.get("company_age_gradation"),
            "region": company.get("region"),
            "city": company.get("city"),
            "has_loans": _as_flag(company.get("has_loans") if "has_loans" in company else company.get("prod_loa")),
            "has_leasing": _as_flag(company.get("has_leasing") if "has_leasing" in company else company.get("prod_lea")),
            "has_deposits": _as_flag(company.get("has_deposits") if "has_deposits" in company else company.get("prod_dep")),
            "has_guarantees": _as_flag(company.get("has_guarantees") if "has_guarantees" in company else company.get("prod_gar")),
            "has_factoring": _as_flag(company.get("has_factoring") if "has_factoring" in company else company.get("factoring_mark")),
            "has_rko": _as_flag(company.get("has_rko") if "has_rko" in company else company.get("prod_rko")),
            "has_payroll": _as_flag(company.get("has_payroll") if "has_payroll" in company else company.get("prod_zpp")),
            "is_exporter_importer": _as_flag(company.get("is_exporter_importer") if "is_exporter_importer" in company else company.get("fts_flag")),
            "foreign_trade_countries": company.get("foreign_trade_countries") or split_countries(company.get("fts_country")),
            "group_size": group_size,
            "top_counterparties": list(top_counterparties),
            "linked_via_persons": list(linked_via_persons),
            "company_group_id": company.get("company_group_id") or company.get("group_id"),
            "org_type": company.get("org_type"),
        }
        return fields

    company_id_value = _get_value(company, "id", "company_id")
    group_size = 1
    top_counterparties: list[str] = []
    linked_via_persons: list[str] = []
    if db is not None and isinstance(company, Company):
        if company.group_id:
            group_size = db.scalar(
                select(func.count()).select_from(Company).where(Company.group_id == company.group_id)
            ) or 1

        outgoing = db.execute(
            select(Payment.beneficiary_id, Payment.pay_amt)
            .where(Payment.payer_id == company_id)
            .order_by(Payment.pay_amt.desc().nulls_last())
            .limit(8)
        ).all()
        incoming = db.execute(
            select(Payment.payer_id, Payment.pay_amt)
            .where(Payment.beneficiary_id == company_id)
            .order_by(Payment.pay_amt.desc().nulls_last())
            .limit(8)
        ).all()
        seen: set[str] = set()
        for row in list(outgoing) + list(incoming):
            other_id = row[0]
            if other_id and other_id not in seen:
                seen.add(other_id)
                top_counterparties.append(other_id)

        person_ids = db.scalars(select(Person.id).where(Person.company_id == company_id)).all()
        if person_ids:
            linked_via_persons = list(
                db.scalars(
                    select(Person.company_id)
                    .where(Person.id.in_(person_ids), Person.company_id != company_id)
                    .distinct()
                ).all()
            )

    fields: dict[str, Any] = {
        "company_id": company_id_value,
        "industry_okved_code": _get_value(company, "okved_code", "industry_okved_code"),
        "industry_okved_name": _get_value(company, "okved_name", "industry_okved_name"),
        "revenue": _get_value(company, "revenue"),
        "scale_gradation": _get_value(company, "workers_spark_gradation", "workers_fns_gradation", "scale_gradation"),
        "business_stage": _get_value(company, "eco_mark_label", "business_stage"),
        "age_gradation": _get_value(company, "company_age_gradation", "age_gradation"),
        "region": _get_value(company, "region"),
        "city": _get_value(company, "city"),
        "has_loans": _as_flag(_get_value(company, "prod_loa")),
        "has_leasing": _as_flag(_get_value(company, "prod_lea")),
        "has_deposits": _as_flag(_get_value(company, "prod_dep")),
        "has_guarantees": _as_flag(_get_value(company, "prod_gar")),
        "has_factoring": _as_flag(_get_value(company, "factoring_mark")),
        "has_rko": _as_flag(_get_value(company, "prod_rko")),
        "has_payroll": _as_flag(_get_value(company, "prod_zpp")),
        "is_exporter_importer": _as_flag(_get_value(company, "fts_flag")),
        "foreign_trade_countries": split_countries(_get_value(company, "fts_country")),
        "group_size": int(_get_value(company, "group_size") or group_size),
        "top_counterparties": list(_get_value(company, "top_counterparties") or top_counterparties),
        "linked_via_persons": list(_get_value(company, "linked_via_persons") or linked_via_persons),
        "company_group_id": _get_value(company, "group_id", "company_group_id"),
        "org_type": _get_value(company, "org_type"),
    }
    return fields
