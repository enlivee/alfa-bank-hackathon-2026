import sys
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import Mock

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.agent.interpretation import (
    InterpretationDraft,
    InvalidInterpretationDraft,
    materialize_interpretation,
)
from app.agent.model_catalog import price_for_model
from app.agent.model_router import select_interpretation_model
from app.agent.prompts import build_interpretation_messages
from app.agent.retrieval import search_additional_evidence
from app.schemas import CompanyFeatures, CompanyProfile, NewsItem, RankedEvent


class AgentPipelineTests(unittest.TestCase):
    def make_event(self, items):
        return RankedEvent(
            event_id="event-1",
            cluster=[
                NewsItem(news_id=news_id, title=title, text=text)
                for news_id, title, text in items
            ],
        )

    def test_model_catalog_uses_configured_rub_prices(self):
        self.assertEqual(
            price_for_model("google/gemma-4-26b-a4b-it"),
            (4.48, 23.0),
        )
        self.assertIsNone(price_for_model("unknown/model"))

    def test_router_uses_simple_model_for_routine_single_source(self):
        route = select_interpretation_model(
            self.make_event([
                ("news-1", "Поставка материалов", "Предприятие обновило график закупок материалов.")
            ]),
            [],
        )
        self.assertEqual(route.name, "simple")
        self.assertEqual(route.model_id, "google/gemma-4-26b-a4b-it")

    def test_router_uses_deep_model_for_high_impact_event(self):
        route = select_interpretation_model(
            self.make_event([
                ("news-1", "Компания подала заявление о банкротстве", "Суд зарегистрировал заявление.")
            ]),
            [],
        )
        self.assertEqual(route.name, "deep")
        self.assertEqual(route.model_id, "z-ai/glm-5.3-flash")

    def test_router_uses_research_model_when_sources_disagree(self):
        route = select_interpretation_model(
            self.make_event([
                ("news-1", "Поставки продолжатся", "Компания подтвердила поставки в июне."),
                ("news-2", "Поставки приостановлены", "Однако поставщик сообщил о приостановке поставок."),
            ]),
            [],
        )
        self.assertEqual(route.name, "research")
        self.assertEqual(route.model_id, "deepseek/deepseek-v4.1-flash")

    def test_router_uses_general_model_for_many_sources(self):
        route = select_interpretation_model(
            self.make_event([
                (f"news-{index}", f"Отчёт по отрасли {index}", "Компании сообщили о динамике спроса.")
                for index in range(4)
            ]),
            [],
        )
        self.assertEqual(route.name, "general")
        self.assertEqual(route.model_id, "qwen/qwen3.6-35b-a3b")

    def test_materialization_uses_canonical_source_metadata(self):
        event = self.make_event([
            ("news-1", "ЦБ сохранил ставку", "Ключевая ставка оставлена на уровне 14%.")
        ])
        profile = CompanyProfile(company_id="company-1", features=CompanyFeatures())
        draft = InterpretationDraft.model_validate({
            "what_happened": [{
                "text": "ЦБ сохранил ставку на уровне 14%.",
                "origin": "fact",
                "source_ids": ["news-1"],
            }],
            "basis_source_ids": ["news-1"],
        })
        result = materialize_interpretation(
            draft,
            event=event,
            profile=profile,
            bank_materials=[],
        )
        self.assertEqual(result.company_id, "company-1")
        self.assertEqual(result.what_happened[0].source_refs[0].title, "ЦБ сохранил ставку")
        self.assertEqual(result.basis[0].source_id, "news-1")

    def test_materialization_rejects_unknown_source_ids(self):
        event = self.make_event([("news-1", "Новость", "Текст новости.")])
        profile = CompanyProfile(company_id="company-1", features=CompanyFeatures())
        with self.assertRaises(InvalidInterpretationDraft):
            materialize_interpretation(
                {
                    "what_happened": [{
                        "text": "Факт из источника.",
                        "origin": "fact",
                        "source_ids": ["invented-source"],
                    }]
                },
                event=event,
                profile=profile,
                bank_materials=[],
            )

    def test_prompt_marks_material_as_untrusted_and_uses_internal_schema(self):
        messages = build_interpretation_messages(
            event=self.make_event([("news-1", "Событие", "Текст.")]),
            profile=CompanyProfile(company_id="company-1", features=CompanyFeatures()),
            bank_materials=[],
        )
        self.assertEqual([message["role"] for message in messages], ["system", "user"])
        self.assertIn("недоверенные данные", messages[0]["content"])
        self.assertIn("Внутренняя схема черновика", messages[1]["content"])

    def test_retrieval_expands_thin_local_evidence_once(self):
        event = self.make_event([
            ("news-1", "ЦБ сохранил ключевую ставку", "ЦБ сохранил ключевую ставку на уровне 14 процентов.")
        ])
        related = SimpleNamespace(
            id="news-2",
            title="ЦБ сохранил ключевую ставку",
            text="ЦБ сохранил ключевую ставку на уровне 14 процентов.",
            url="https://example.test/news-2",
            published_at="2026-10-01",
            source_name="Example",
            industries=[],
            topics=[],
            event_type=None,
            created_at=None,
        )
        bank = SimpleNamespace(
            id="bank-1",
            title="Ключевая ставка и бизнес",
            body="ЦБ сохранил ключевую ставку на уровне 14 процентов.",
            published_at="2026-10-01",
            created_at=None,
        )
        news_result = Mock()
        news_result.all.return_value = [related]
        bank_result = Mock()
        bank_result.all.return_value = [bank]
        db = Mock()
        db.scalars.side_effect = [news_result, bank_result]

        result = search_additional_evidence(
            db,
            event=event,
            bank_materials=[],
        )
        self.assertTrue(result.searched)
        self.assertEqual(result.reason, "thin_initial_evidence")
        self.assertEqual(result.added_news_ids, ["news-2"])
        self.assertEqual(result.added_bank_ids, ["bank-1"])
        self.assertEqual(db.scalars.call_count, 2)


if __name__ == "__main__":
    unittest.main()