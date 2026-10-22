from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import Company, Payment, Person
from ..schemas import CompanyGraph, Counterparty


def build_company_graph(db: Session, company_id: str, limit: int = 20) -> CompanyGraph | None:
    company = db.get(Company, company_id)
    if company is None:
        return None

    group_companies: list[str] = []
    if company.group_id:
        group_companies = list(
            db.scalars(select(Company.id).where(Company.group_id == company.group_id)).all()
        )

    counterparties: list[Counterparty] = []
    outgoing = db.execute(
        select(Payment, Company)
        .outerjoin(Company, Company.id == Payment.beneficiary_id)
        .where(Payment.payer_id == company_id)
        .order_by(Payment.pay_amt.desc().nulls_last())
        .limit(limit)
    ).all()
    for payment, other in outgoing:
        counterparties.append(
            Counterparty(
                company_id=payment.beneficiary_id,
                direction="outgoing",
                pay_amt=payment.pay_amt,
                pay_cnt=payment.pay_cnt,
                okved_name=other.okved_name if other else None,
                region=other.region if other else None,
            )
        )
    incoming = db.execute(
        select(Payment, Company)
        .outerjoin(Company, Company.id == Payment.payer_id)
        .where(Payment.beneficiary_id == company_id)
        .order_by(Payment.pay_amt.desc().nulls_last())
        .limit(limit)
    ).all()
    for payment, other in incoming:
        counterparties.append(
            Counterparty(
                company_id=payment.payer_id,
                direction="incoming",
                pay_amt=payment.pay_amt,
                pay_cnt=payment.pay_cnt,
                okved_name=other.okved_name if other else None,
                region=other.region if other else None,
            )
        )

    person_ids = list(db.scalars(select(Person.id).where(Person.company_id == company_id)).all())
    linked: list[str] = []
    if person_ids:
        linked = list(
            db.scalars(
                select(Person.company_id)
                .where(Person.id.in_(person_ids), Person.company_id != company_id)
                .distinct()
            ).all()
        )

    return CompanyGraph(
        company_id=company_id,
        group_id=company.group_id,
        group_companies=group_companies,
        counterparties=counterparties,
        linked_via_persons=linked,
    )
