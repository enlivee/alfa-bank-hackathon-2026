import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.agent.evidence_audit import audit_answer, audit_interpretation
from app.schemas import Claim, Interpretation, SourceRef


class EvidenceAuditTests(unittest.TestCase):
    def setUp(self):
        self.source = SourceRef(
            source_id="news-rate",
            source_type="news",
            title="ЦБ сохранил ставку на уровне 14%",
        )
        self.evidence = {
            "news-rate": "ЦБ сохранил ключевую ставку на уровне 14.0% годовых."
        }

    def test_numeric_format_variation_is_supported(self):
        issue = audit_answer(
            "ЦБ сохранил ставку на уровне 14% годовых.",
            [self.source],
            evidence=self.evidence,
        )
        self.assertIsNone(issue)

    def test_unsupported_number_is_rejected(self):
        issue = audit_answer(
            "ЦБ сохранил ставку на уровне 19% годовых.",
            [self.source],
            evidence=self.evidence,
        )
        self.assertEqual(issue, "numeric_value_not_in_cited_sources")

    def test_unrelated_source_is_rejected(self):
        issue = audit_answer(
            "Поставщик задержал отгрузку металла.",
            [self.source],
            evidence=self.evidence,
        )
        self.assertEqual(issue, "no_lexical_evidence_anchor")

    def test_interpretation_filters_only_unsupported_claim(self):
        interpretation = Interpretation(
            event_id="event-1",
            company_id="company-1",
            what_happened=[
                Claim(
                    text="ЦБ сохранил ключевую ставку на уровне 14%.",
                    origin="fact",
                    source_refs=[self.source],
                ),
                Claim(
                    text="ЦБ сохранил ставку на уровне 19%.",
                    origin="fact",
                    source_refs=[self.source],
                ),
            ],
            basis=[self.source],
        )
        audit = audit_interpretation(interpretation, evidence=self.evidence)
        self.assertEqual(audit.claims_checked, 2)
        self.assertEqual(len(audit.issues), 1)
        self.assertEqual(len(audit.interpretation.what_happened), 1)
        self.assertEqual(len(audit.interpretation.basis), 1)


if __name__ == "__main__":
    unittest.main()
