"""Загрузка CSV кейса в Postgres. Потоково, батчами, без pandas."""
import csv
from pathlib import Path

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from ..models import Company, Payment, Person
from .flags import as_float, as_int

COMPANY_FILE_CANDIDATES = ("df_Uid_data_hack.csv", "companies.csv")
PERSON_FILE_CANDIDATES = ("df_Fid_Uid_link_hack.csv", "persons.csv")
PAYMENT_FILE_CANDIDATES = ("df_Uid_payment_hack.csv", "payments.csv")

BATCH = 1000


def _norm_header(name: str) -> str:
    return name.strip().lstrip("\ufeff").upper()


def _open_csv(path: Path):
    return path.open("r", encoding="utf-8-sig", newline="")


def _dict_reader(fh):
    """Read common comma- or semicolon-separated CSV exports."""
    sample = fh.read(8192)
    fh.seek(0)
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
    except csv.Error:
        dialect = csv.excel
    return csv.DictReader(fh, dialect=dialect)


def _find_all(data_dir: Path, names: tuple[str, ...]) -> list[Path]:
    found: list[Path] = []
    for name in names:
        candidate = next(
            (path for path in (data_dir / name, data_dir / "raw" / name) if path.exists()),
            None,
        )
        if candidate is not None:
            found.append(candidate)
            break
    for name in names:
        synthetic = data_dir / "synthetic" / name
        if synthetic.exists():
            found.append(synthetic)
            break
    return found


def _row(raw: dict[str, str]) -> dict[str, str]:
    return {_norm_header(k): (v.strip() if isinstance(v, str) else v) for k, v in raw.items()}


def _dedupe(rows: list[dict], keys: tuple[str, ...]) -> list[dict]:
    """Keep the last CSV row for each database key, preserving file order."""
    unique: dict[tuple[str, ...], dict] = {}
    for row in rows:
        unique[tuple(row[key] for key in keys)] = row
    return list(unique.values())


def _get(row: dict[str, str], *keys: str) -> str | None:
    for key in keys:
        if key in row and row[key] not in (None, ""):
            return row[key]
    return None


def ingest_companies(db: Session, path: Path) -> int:
    count = 0
    batch: list[dict] = []
    with _open_csv(path) as fh:
        reader = _dict_reader(fh)
        for raw in reader:
            row = _row(raw)
            company_id = _get(row, "SYNTHETIC_U", "ID", "COMPANY_ID")
            if not company_id:
                continue
            batch.append(
                {
                    "id": company_id,
                    "org_type": _get(row, "ORG_TYPE"),
                    "okfs_name": _get(row, "OKFS_NAME"),
                    "company_age_gradation": _get(row, "COMPANY_AGE_YEARS_GRADATION"),
                    "eco_mark_label": _get(row, "ECO_MARK_LABEL"),
                    "okved_code": _get(row, "MAINOKVED_CODE"),
                    "okved_name": _get(row, "MAINOKVED_NAME"),
                    "negative_mark": _get(row, "NEGATIVEMARK"),
                    "workers_fns_gradation": _get(row, "AMOUNT_WORKERS_FNS_GRADATION"),
                    "workers_spark_gradation": _get(row, "AMOUNT_WORKERS_SPARK_GRADATION"),
                    "cl_type": _get(row, "CL_TYPE"),
                    "prod_rko": _get(row, "CL_PRODUCT_RKO_MARK"),
                    "prod_gar": _get(row, "CL_PRODUCT_GAR_MARK"),
                    "prod_loa": _get(row, "CL_PRODUCT_LOA_MARK"),
                    "prod_lea": _get(row, "CL_PRODUCT_LEA_MARK"),
                    "prod_dep": _get(row, "CL_PRODUCT_DEP_MARK"),
                    "prod_zpp": _get(row, "CL_PRODUCT_ZPP_MARK"),
                    "factoring_mark": _get(row, "FACTORING_MARK"),
                    "fts_flag": _get(row, "FTS_FLAG"),
                    "fts_country": _get(row, "FTS_COUNTRY_NAME"),
                    "revenue": as_float(_get(row, "REVENUE_COMPANY")),
                    "group_id": _get(row, "GROUP_ID"),
                    "city": _get(row, "CITY"),
                    "region": _get(row, "REGION"),
                }
            )
            if len(batch) >= BATCH:
                count += _upsert_companies(db, batch)
                batch = []
        if batch:
            count += _upsert_companies(db, batch)
    db.commit()
    return count


def _upsert_companies(db: Session, rows: list[dict]) -> int:
    rows = _dedupe(rows, ("id",))
    stmt = insert(Company).values(rows)
    update_cols = {c.name: getattr(stmt.excluded, c.name) for c in Company.__table__.columns if c.name != "id"}
    db.execute(stmt.on_conflict_do_update(index_elements=["id"], set_=update_cols))
    return len(rows)


def ingest_persons(db: Session, path: Path) -> int:
    count = 0
    batch: list[dict] = []
    with _open_csv(path) as fh:
        reader = _dict_reader(fh)
        for raw in reader:
            row = _row(raw)
            person_id = _get(row, "SYNTHETIC_F", "ID")
            company_id = _get(row, "SYNTHETIC_U", "COMPANY_ID")
            if not person_id or not company_id:
                continue
            batch.append(
                {
                    "id": person_id,
                    "company_id": company_id,
                    "city_name": _get(row, "CITY_NAME"),
                    "rc_name": _get(row, "RC_NAME"),
                }
            )
            if len(batch) >= BATCH:
                count += _upsert_persons(db, batch)
                batch = []
        if batch:
            count += _upsert_persons(db, batch)
    db.commit()
    return count


def _upsert_persons(db: Session, rows: list[dict]) -> int:
    rows = _dedupe(rows, ("id", "company_id"))
    stmt = insert(Person).values(rows)
    db.execute(
        stmt.on_conflict_do_update(
            index_elements=["id", "company_id"],
            set_={
                "city_name": stmt.excluded.city_name,
                "rc_name": stmt.excluded.rc_name,
            },
        )
    )
    return len(rows)


def ingest_payments(db: Session, path: Path, *, replace: bool = True) -> int:
    if replace:
        db.query(Payment).delete()
        db.commit()
    count = 0
    batch: list[dict] = []
    with _open_csv(path) as fh:
        reader = _dict_reader(fh)
        for raw in reader:
            row = _row(raw)
            payer = _get(row, "PAYER")
            beneficiary = _get(row, "BENEFICIARY")
            if not payer or not beneficiary:
                continue
            batch.append(
                {
                    "payer_id": payer,
                    "beneficiary_id": beneficiary,
                    "pay_amt": as_float(_get(row, "PAY_AMT")),
                    "pay_cnt": as_int(_get(row, "PAY_CNT")),
                }
            )
            if len(batch) >= BATCH:
                db.execute(insert(Payment), batch)
                db.commit()
                count += len(batch)
                batch = []
        if batch:
            db.execute(insert(Payment), batch)
            db.commit()
            count += len(batch)
    return count


def ingest_data_dir(db: Session, data_dir: Path) -> dict[str, int]:
    result = {"companies": 0, "persons": 0, "payments": 0}
    # Keep the full anonymized case data and the small demo fixtures together:
    # test accounts and the README walkthrough depend on the fixture IDs.
    for path in _find_all(data_dir, COMPANY_FILE_CANDIDATES):
        result["companies"] += ingest_companies(db, path)
    for path in _find_all(data_dir, PERSON_FILE_CANDIDATES):
        result["persons"] += ingest_persons(db, path)
    for index, path in enumerate(_find_all(data_dir, PAYMENT_FILE_CANDIDATES)):
        result["payments"] += ingest_payments(db, path, replace=index == 0)
    return result
