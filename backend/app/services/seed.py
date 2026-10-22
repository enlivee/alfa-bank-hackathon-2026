from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import Role, User
from ..security import hash_password

TEST_USERS = [
    {
        "login": "owner",
        "password": "owner123",
        "display_name": "Собственник (демо, металлургия)",
        "role": Role.owner,
        "company_id": "U_STEEL_01",
    },
    {
        "login": "cfo",
        "password": "cfo123",
        "display_name": "Финансовый директор (демо, металлургия)",
        "role": Role.cfo,
        "company_id": "U_STEEL_01",
    },
    {
        "login": "ceo_agro",
        "password": "ceo123",
        "display_name": "Генеральный директор (демо, АПК)",
        "role": Role.ceo,
        "company_id": "U_AGRO_01",
    },
    {
        "login": "treasurer",
        "password": "treasury123",
        "display_name": "Казначей (демо, нефтегаз / ВЭД)",
        "role": Role.treasurer,
        "company_id": "U_OIL_01",
    },
    {
        "login": "admin",
        "password": "admin123",
        "display_name": "Администратор сервиса",
        "role": Role.admin,
        "company_id": None,
    },
]


def seed_users(db: Session) -> int:
    created = 0
    for item in TEST_USERS:
        existing = db.scalar(select(User).where(User.login == item["login"]))
        if existing:
            continue
        db.add(
            User(
                login=item["login"],
                password_hash=hash_password(item["password"]),
                display_name=item["display_name"],
                role=item["role"],
                company_id=item["company_id"],
            )
        )
        created += 1
    db.commit()
    return created
