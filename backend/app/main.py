from contextlib import asynccontextmanager
import asyncio
import logging
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import inspect, text

from .config import settings
from .db import Base, SessionLocal, engine
from . import models as _models  # noqa: F401 — регистрация ORM-моделей
from .routers import admin, auth, briefing, companies, feed, search, traces
from .services.ingest import ingest_data_dir
from .services.seed import seed_users
from .services.crawler import crawl_and_ingest

logger = logging.getLogger(__name__)


def _scheduled_news_crawl() -> dict[str, int]:
    db = SessionLocal()
    try:
        return crawl_and_ingest(db, include_fallback=False)
    finally:
        db.close()


async def _news_crawl_loop() -> None:
    """Run RSS collection periodically without blocking the API event loop."""
    interval = settings.news_crawl_interval_minutes * 60
    while True:
        await asyncio.sleep(interval)
        try:
            result = await asyncio.to_thread(_scheduled_news_crawl)
            logger.info("Scheduled news crawl completed: %s", result)
        except Exception:
            logger.exception("Scheduled news crawl failed")


def _ensure_schema() -> None:
    Base.metadata.create_all(bind=engine)
    inspector = inspect(engine)
    if "users" in inspector.get_table_names():
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
            conn.commit()


def _bootstrap_dev_data() -> None:
    db = SessionLocal()
    try:
        ingest_data_dir(db, Path(settings.data_dir))
        seed_users(db)
    finally:
        db.close()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    _ensure_schema()
    if settings.env == "dev":
        _bootstrap_dev_data()
    crawl_task = None
    if settings.news_crawl_enabled:
        crawl_task = asyncio.create_task(_news_crawl_loop(), name="news-rss-crawler")
    try:
        yield
    finally:
        if crawl_task is not None:
            crawl_task.cancel()
            try:
                await crawl_task
            except asyncio.CancelledError:
                pass


app = FastAPI(
    title="Alfa News Analytics API",
    description=(
        "Интеллектуальный сервис новостной аналитики и персонализированных бизнес-инсайтов "
        "для принятия решений ЛПР крупного бизнеса (Альфа-Банк)."
    ),
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(companies.router)
app.include_router(briefing.router)
app.include_router(admin.router)
app.include_router(traces.router)
app.include_router(feed.router)
app.include_router(search.router)


@app.get("/health", tags=["health"])
def health():
    return {"status": "ok", "env": settings.env}
