"""Загрузка CSV кейса в Postgres. Потоково, батчами, без pandas."""
import csv
import hashlib
from pathlib import Path

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from ..ml.classification import classify_material
from ..models import BankMaterial, Company, NewsArticle, Payment, Person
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
    result = {
        "companies": 0,
        "persons": 0,
        "payments": 0,
        "news_articles": 0,
        "bank_materials": 0,
    }
    # Keep the full anonymized case data and the small demo fixtures together:
    # test accounts and the README walkthrough depend on the fixture IDs.
    for path in _find_all(data_dir, COMPANY_FILE_CANDIDATES):
        result["companies"] += ingest_companies(db, path)
    for path in _find_all(data_dir, PERSON_FILE_CANDIDATES):
        result["persons"] += ingest_persons(db, path)
    for index, path in enumerate(_find_all(data_dir, PAYMENT_FILE_CANDIDATES)):
        result["payments"] += ingest_payments(db, path, replace=index == 0)
    result["news_articles"] = ingest_news_csv(db, data_dir)
    result["bank_materials"] = ingest_bank_materials_csv(db, data_dir)
    return result


def _find_material_csv(data_dir: Path, candidates: tuple[str, ...]) -> Path | None:
    for name in candidates:
        for path in (data_dir / name, data_dir / "raw" / name, data_dir / "synthetic" / name):
            if path.exists():
                return path
    return None


def _stable_material_id(prefix: str, title: str, body: str) -> str:
    digest = hashlib.sha256(f"{title}\n{body}".encode("utf-8")).hexdigest()[:32]
    return f"{prefix}-{digest}"


def _split_tags(value: str | None) -> list[str]:
    if not value:
        return []
    return [part.strip() for part in value.replace(";", ",").split(",") if part.strip()]


def ingest_news_csv(db: Session, data_dir: Path) -> int:
    """Import optional news_articles.csv/news.csv files from data_dir or data_dir/raw."""
    path = _find_material_csv(data_dir, ("news_articles.csv", "news.csv"))
    if path is None:
        return 0

    rows: list[dict] = []
    with _open_csv(path) as fh:
        for raw in _dict_reader(fh):
            row = _row(raw)
            title = _get(row, "TITLE", "HEADLINE")
            body = _get(row, "TEXT", "BODY", "CONTENT")
            if not title or not body:
                continue
            news_id = _get(row, "NEWS_ID", "ID") or _stable_material_id("news", title, body)
            chash = hashlib.sha256(f"{title.strip().lower()}\n{body.strip().lower()}".encode("utf-8")).hexdigest()
            classified = classify_material({
                "title": title,
                "text": body,
                "industries": _split_tags(_get(row, "INDUSTRIES", "INDUSTRY")),
                "topics": _split_tags(_get(row, "TOPICS", "TOPIC")),
                "event_type": _get(row, "EVENT_TYPE"),
            })
            rows.append({
                "id": news_id,
                "title": title,
                "text": body,
                "url": _get(row, "URL", "LINK"),
                "published_at": _get(row, "PUBLISHED_AT", "DATE"),
                "source_name": _get(row, "SOURCE_NAME", "SOURCE"),
                "industries": classified.get("industries", []),
                "topics": classified.get("topics", []),
                "event_type": classified.get("event_type"),
                "content_hash": chash,
            })

    if not rows:
        return 0
    stmt = insert(NewsArticle).values(rows)
    db.execute(
        stmt.on_conflict_do_update(
            index_elements=["id"],
            set_={key: getattr(stmt.excluded, key) for key in (
                "title", "text", "url", "published_at", "source_name",
                "industries", "topics", "event_type", "content_hash",
            )},
        )
    )
    db.commit()
    return len(rows)


def ingest_bank_materials_csv(db: Session, data_dir: Path) -> int:
    """Import optional bank_materials.csv/bank_analytics.csv files."""
    path = _find_material_csv(data_dir, ("bank_materials.csv", "bank_analytics.csv"))
    if path is None:
        return 0

    rows: list[dict] = []
    with _open_csv(path) as fh:
        for raw in _dict_reader(fh):
            row = _row(raw)
            title = _get(row, "TITLE", "HEADLINE")
            body = _get(row, "BODY", "TEXT", "CONTENT")
            if not title or not body:
                continue
            rows.append({
                "id": _get(row, "MATERIAL_ID", "ID") or _stable_material_id("bank", title, body),
                "title": title,
                "body": body,
                "origin_file": _get(row, "ORIGIN_FILE", "SOURCE_FILE") or path.name,
                "published_at": _get(row, "PUBLISHED_AT", "DATE"),
            })

    if not rows:
        return 0
    stmt = insert(BankMaterial).values(rows)
    db.execute(
        stmt.on_conflict_do_update(
            index_elements=["id"],
            set_={
                "title": stmt.excluded.title,
                "body": stmt.excluded.body,
                "origin_file": stmt.excluded.origin_file,
                "published_at": stmt.excluded.published_at,
            },
        )
    )
    db.commit()
    return len(rows)
