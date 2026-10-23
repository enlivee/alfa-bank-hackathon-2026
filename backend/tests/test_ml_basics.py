import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.ml.feature_builder import build_company_feature_vector
from app.ml.evaluate import DEFAULT_DATASET, evaluate_dataset, ndcg_at_k, precision_at_k
from app.ml.pipeline import run_company_pipeline
from app.ml.ranking import SCORING_WEIGHTS, retrieve_candidate_materials, score_material_against_company
from app.ml.clustering import cluster_materials_into_events


class TestMlPipeline(unittest.TestCase):
    def test_precision_at_k_and_ndcg_at_k(self):
        labels = {"relevant": 3, "weak": 1, "irrelevant": 0}
        self.assertAlmostEqual(precision_at_k(["relevant", "weak", "irrelevant"], labels, 2), 0.5)
        self.assertAlmostEqual(ndcg_at_k(["relevant", "weak", "irrelevant"], labels, 3), 1.0)

    def test_evaluation_dataset_reports_dev_and_holdout(self):
        import json

        with DEFAULT_DATASET.open(encoding="utf-8") as dataset_file:
            dataset = json.load(dataset_file)
        result = evaluate_dataset(dataset, k=3)

        self.assertEqual(set(result["summary"]), {"dev", "holdout"})
        self.assertEqual(len(result["cases"]), 3)
        self.assertGreaterEqual(result["summary"]["holdout"]["ndcg_at_k"], 0.0)
        self.assertLessEqual(result["summary"]["holdout"]["ndcg_at_k"], 1.0)

    def test_build_company_feature_vector_accepts_mock_company(self):
        payload = {
            "company_id": "U_STEEL_01",
            "industry_okved_name": "Металлургия",
            "region": "Москва",
            "has_loans": True,
            "is_exporter_importer": True,
            "group_size": 3,
            "top_counterparties": ["C1", "C2"],
            "company_group_id": "GROUP_1",
            "prod_loa": "1",
            "fts_flag": "1",
        }

        features = build_company_feature_vector(payload)
        self.assertEqual(features["company_id"], "U_STEEL_01")
        self.assertTrue(features["has_loans"])
        self.assertTrue(features["is_exporter_importer"])
        self.assertEqual(features["industry_okved_name"], "Металлургия")

    def test_retrieve_candidate_materials_prioritizes_relevant_news(self):
        company_features = {
            "company_id": "U_STEEL_01",
            "industry_okved_name": "Металлургия",
            "region": "Москва",
            "has_loans": True,
            "is_exporter_importer": True,
            "group_size": 2,
            "top_counterparties": ["C1"],
            "company_group_id": "GROUP_1",
        }
        materials = [
            {
                "source_type": "news",
                "source_id": "n1",
                "title": "Снижение продаж в рознице в регионе",
                "text": "Рынок магазинов и офлайн-потребления в Москве может замедлиться.",
            },
            {
                "source_type": "news",
                "source_id": "n2",
                "title": "Ключевая ставка остаётся высокой, кредитование дорожает для металлургических компаний",
                "text": "Для металлургии и экспортеров высокий процент по кредитам сохраняет давление на оборотный капитал.",
            },
            {
                "source_type": "bank_analytics",
                "source_id": "b1",
                "title": "Рынок ювелирных камней",
                "text": "Небольшой всплеск на рынке без значимого влияния.",
            },
        ]

        ranked = retrieve_candidate_materials(company_features, materials, top_k=3)
        self.assertEqual(ranked[0].source_id, "n2")
        self.assertGreater(ranked[0].score, ranked[1].score)

    def test_scoring_uses_explicit_industry_region_and_product_weights(self):
        company_features = {
            "industry_okved_name": "Металлургия",
            "region": "Москва",
            "has_loans": True,
        }
        score, matched = score_material_against_company(
            company_features,
            {
                "title": "Металлургия и кредиты в Москве",
                "text": "Изменение кредитной ставки для отрасли.",
            },
        )

        expected_score = SCORING_WEIGHTS["industry"] + SCORING_WEIGHTS["region"]
        expected_score += SCORING_WEIGHTS["products"]
        self.assertAlmostEqual(score, expected_score)
        self.assertEqual(set(matched), {"industry", "region", "has_loans"})

    def test_nonmatching_material_scores_zero(self):
        score, matched = score_material_against_company(
            {
                "industry_okved_name": "Металлургия",
                "region": "Москва",
                "has_loans": True,
            },
            {"title": "Изменение цен на продукты в Казани", "text": "Розничные продажи выросли."},
        )
        self.assertEqual(score, 0.0)
        self.assertEqual(matched, [])

    def test_run_company_pipeline_creates_events_from_similar_materials(self):
        company_features = {
            "company_id": "U_AGRO_01",
            "industry_okved_name": "Агропромышленный комплекс",
            "region": "Краснодар",
            "has_loans": True,
            "company_group_id": "GROUP_AGRO",
        }
        materials = [
            {
                "source_type": "news",
                "source_id": "a1",
                "title": "Ключевая ставка остается высокой",
                "text": "Ставка и кредитование создают нагрузку на агробизнес.",
                "event_type": "rate",
                "score": 0.82,
            },
            {
                "source_type": "news",
                "source_id": "a2",
                "title": "ЦБ РФ сохранил ключевую ставку",
                "text": "Ставка и кредитование остаются высокими для агробизнеса.",
                "event_type": "rate",
                "score": 0.79,
            },
            {
                "source_type": "news",
                "source_id": "a3",
                "title": "Новый контракт по поставкам сырья",
                "text": "Договор о закупках импортного сырья для компании.",
                "event_type": "trade",
                "score": 0.41,
            },
        ]

        result = run_company_pipeline(company_features, materials=materials, top_k=3)
        self.assertIn("events", result)
        self.assertGreater(len(result["events"]), 0)
        self.assertGreater(result["candidates"][0]["score"], 0.0)
        self.assertIn(2, [len(event["materials"]) for event in result["events"]])

    def test_event_ids_are_stable(self):
        materials = [
            {
                "source_id": "news-1",
                "title": "ЦБ сохранил ключевую ставку",
                "event_type": "rate",
            },
            {
                "source_id": "news-2",
                "title": "Ключевая ставка осталась без изменений",
                "event_type": "rate",
            },
        ]
        first = cluster_materials_into_events(materials)
        second = cluster_materials_into_events(list(reversed(materials)))
        self.assertEqual(first[0].event_id, second[0].event_id)


if __name__ == "__main__":
    unittest.main()
