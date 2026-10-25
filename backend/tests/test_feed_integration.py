"""PostgreSQL integration test for CSV ingest through the feed endpoints.

Set TEST_DATABASE_URL to a disposable PostgreSQL database whose name ends in
``_test``. This test drops and recreates that database's application tables.
"""

from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.engine import make_url

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
BACKEND_ROOT = REPOSITORY_ROOT / "backend"
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.db import Base
from app.models import Role
from app.routers.feed import company_feed, event_interpretation
from app.services.ingest import ingest_data_dir


DATABASE_URL = os.environ.get("TEST_DATABASE_URL")
DATABASE_CONFIG = make_url(DATABASE_URL) if DATABASE_URL else None
DATABASE_NAME = DATABASE_CONFIG.database if DATABASE_CONFIG else None
SAFE_TEST_DATABASE = bool(
    DATABASE_CONFIG
    and DATABASE_CONFIG.get_backend_name() == "postgresql"
    and DATABASE_NAME
    and DATABASE_NAME.endswith("_test")
)


@unittest.skipUnless(
    DATABASE_URL and SAFE_TEST_DATABASE,
    "Set TEST_DATABASE_URL to a disposable PostgreSQL database ending in _test",
)
class TestFeedIntegration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not DATABASE_URL or not SAFE_TEST_DATABASE:
            return
        cls.engine = create_engine(
            DATABASE_URL,
            pool_pre_ping=True,
            connect_args={"connect_timeout": 5},
        )
        cls.session_factory = sessionmaker(
            bind=cls.engine,
            autoflush=False,
            expire_on_commit=False,
        )
        Base.metadata.drop_all(bind=cls.engine)
        Base.metadata.create_all(bind=cls.engine)

    @classmethod
    def tearDownClass(cls):
        if getattr(cls, "engine", None):
            Base.metadata.drop_all(bind=cls.engine)
            cls.engine.dispose()

    def test_csv_import_reaches_feed_and_interpretation(self):
        db = self.session_factory()
        try:
            counts = ingest_data_dir(db, BACKEND_ROOT / "data")
            self.assertEqual(counts["news_articles"], 4)
            self.assertEqual(counts["bank_materials"], 3)

            admin_user = SimpleNamespace(role=Role.admin, company_id=None)
            feed = company_feed("U_STEEL_01", db, admin_user)
            self.assertTrue(feed.events)

            event = next(
                (
                    item for item in feed.events
                    if any(news.news_id == "news-001" for news in item.cluster)
                ),
                None,
            )
            self.assertIsNotNone(event)
            assert event is not None
            self.assertGreater(event.relevance_score, 0)
            self.assertTrue(event.matched_features)
            self.assertTrue(event.bank_analytics_refs)

            interpretation = event_interpretation(
                event.event_id,
                "U_STEEL_01",
                db,
                admin_user,
            )
            self.assertEqual(interpretation.event_id, event.event_id)
            self.assertTrue(interpretation.what_happened)
            self.assertTrue(interpretation.bank_assessment)
            self.assertTrue(interpretation.basis)
        finally:
            db.close()


if __name__ == "__main__":
    unittest.main()
