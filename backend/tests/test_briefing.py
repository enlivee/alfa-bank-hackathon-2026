import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.routers.briefing import _focus_products, _urgent_actions, company_briefing
from app.schemas import NewsItem, RankedEvent


def event(event_id, score, title, event_type="ставка"):
    return RankedEvent(
        event_id=event_id,
        relevance_score=score,
        cluster=[NewsItem(news_id=event_id, title=title, text=title, event_type=event_type)],
    )


class TestCompanyBriefing(unittest.TestCase):
    @patch("app.routers.briefing.require_company_access")
    @patch("app.routers.briefing.build_company_profile", return_value=object())
    @patch("app.routers.briefing.build_ranked_events_for_company")
    def test_returns_three_highest_scoring_events_and_share_text(self, feed, _profile, _access):
        feed.return_value = [
            event("low", 0.1, "Низкий риск"),
            event("high", 0.9, "Рост ключевой ставки"),
            event("mid", 0.5, "Изменение ставки"),
            event("extra", 0.4, "Изменение ставки"),
        ]

        result = company_briefing("company-1", db=object(), user=SimpleNamespace(id=1))

        self.assertEqual([item.event_id for item in result.top_events], ["high", "mid", "extra"])
        self.assertEqual(len(result.urgent_actions), 3)
        self.assertTrue(any(product.name.startswith("Процентный своп") for product in result.focus_products))
        self.assertIn("Утренний дайджест", result.share_text)

    @patch("app.routers.briefing.require_company_access")
    @patch("app.routers.briefing.build_company_profile", return_value=object())
    @patch("app.routers.briefing.build_ranked_events_for_company", return_value=[])
    def test_empty_feed_still_returns_three_actions(self, _feed, _profile, _access):
        result = company_briefing("company-1", db=object(), user=SimpleNamespace(id=1))

        self.assertEqual(result.top_events, [])
        self.assertEqual(len(result.urgent_actions), 3)
        self.assertIn("Новых подходящих событий нет", result.summary)

    def test_export_logistics_event_recommends_letter_of_credit(self):
        products = _focus_products([
            event("export", 0.8, "Экспортная поставка стали в Азию", event_type="логистика"),
        ])

        self.assertEqual([product.name for product in products], ["Аккредитив"])

    def test_actions_are_returned_for_event_without_news_items(self):
        event_without_cluster = RankedEvent(
            event_id="empty-event",
            relevance_score=0.2,
            cluster=[],
        )

        actions = _urgent_actions([event_without_cluster])

        self.assertEqual(len(actions), 3)
        self.assertIn("empty-event", actions[0])


if __name__ == "__main__":
    unittest.main()
