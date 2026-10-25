"""Тесты функционала роли 'Бекендер 2' (сбор, дедупликация, RAG-поиск и агентные инструменты)."""

import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.services.crawler import clean_html, compute_content_hash, collect_news, process_and_save_news
from app.services.search import _calculate_relevance, _tokenize, search_news, search_bank_analytics
from app.services.agent_tools import get_agent_tools_spec, execute_tool


class TestBackender2Rag(unittest.TestCase):
    def test_clean_html_removes_tags_and_unescapes(self):
        raw = "<p>Минпромторг &amp; ЦБ объявили <b>новые правила</b> льготного кредитования.</p><script>alert(1)</script>"
        cleaned = clean_html(raw)
        self.assertEqual(cleaned, "Минпромторг & ЦБ объявили новые правила льготного кредитования.")

    def test_compute_content_hash_is_deterministic(self):
        h1 = compute_content_hash("ЦБ сохранил ставку 14%", "Инфляция сохраняется на высоком уровне.")
        h2 = compute_content_hash("ЦБ сохранил ставку 14%", "Инфляция сохраняется на высоком уровне.")
        h3 = compute_content_hash("ЦБ поднял ставку", "Инфляция сохраняется на высоком уровне.")
        self.assertEqual(h1, h2)
        self.assertNotEqual(h1, h3)
        self.assertEqual(len(h1), 64)

    def test_collect_news_fallback_provides_rich_business_materials(self):
        news = collect_news(feeds=[], include_fallback=True)
        self.assertGreaterEqual(len(news), 3)
        titles = [n["title"] for n in news]
        self.assertTrue(any("субсидии" in t.lower() or "кредит" in t.lower() for t in titles))
        for item in news:
            self.assertTrue(item["title"])
            self.assertTrue(item["text"])
            self.assertTrue(item["source_name"])

    def test_tokenize_filters_short_words(self):
        tokens = _tokenize("ЦБ РФ сохранил ключевую ставку на уровне 14%")
        self.assertIn("сохранил", tokens)
        self.assertIn("ключевую", tokens)
        self.assertIn("ставку", tokens)
        self.assertNotIn("на", tokens)  # len < 3

    def test_calculate_relevance_weights_title_and_tags(self):
        tokens = ["металлургия", "экспорт"]
        high_score = _calculate_relevance(tokens, "Экспорт продукции металлургии", "Текст новости", ["металлургия"])
        low_score = _calculate_relevance(tokens, "Продажи бытовой техники", "Текст новости о ритейле", ["ритейл"])
        self.assertGreater(high_score, low_score)
        self.assertGreater(high_score, 0.4)
        self.assertEqual(low_score, 0.0)

    def test_get_agent_tools_spec_matches_openai_format(self):
        specs = get_agent_tools_spec()
        self.assertEqual(len(specs), 4)
        names = {s["function"]["name"] for s in specs}
        expected = {"search_news", "search_bank_analytics", "get_company_profile", "get_counterparties"}
        self.assertEqual(names, expected)
        for s in specs:
            self.assertEqual(s["type"], "function")
            self.assertIn("parameters", s["function"])
            self.assertIn("properties", s["function"]["parameters"])

    def test_execute_tool_handles_mocked_db_gracefully(self):
        mock_db = MagicMock()
        mock_db.scalars.return_value.all.return_value = []

        res = execute_tool(mock_db, "search_news", {"query": "ставка", "limit": 2})
        self.assertEqual(res["tool_name"], "search_news")
        self.assertIsInstance(res["result"], list)
        self.assertIsInstance(res["latency_ms"], int)

        bank_res = execute_tool(mock_db, "search_bank_analytics", {"query": "инфляция", "limit": 2})
        self.assertEqual(bank_res["tool_name"], "search_bank_analytics")
        self.assertIsInstance(bank_res["result"], list)

        unknown = execute_tool(mock_db, "unknown_tool", {})
        self.assertIn("error", unknown["result"])


if __name__ == "__main__":
    unittest.main()
