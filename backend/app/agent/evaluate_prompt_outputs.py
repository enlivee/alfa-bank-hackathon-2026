"""Offline checklist evaluation for saved interpretation prompt outputs.

Input is a JSON array of objects with ``case_id``, ``allowed_source_ids`` and
``draft`` (the raw model JSON object). This checker measures structural and
provenance compliance; it does not claim to judge semantic truth.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

try:
    from .interpretation import InterpretationDraft
except ImportError:
    import sys
    _BACKEND_ROOT = Path(__file__).resolve().parents[2]
    if str(_BACKEND_ROOT) not in sys.path:
        sys.path.insert(0, str(_BACKEND_ROOT))
    from app.agent.interpretation import InterpretationDraft

_FIELD_ORIGIN = {
    "what_happened": "fact",
    "why_important": "ai_inference",
    "consequences": "ai_inference",
    "suggested_actions": "ai_inference",
    "bank_assessment": "bank_position",
}


def evaluate_case(case: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(case, dict):
        return {
            "case_id": "unknown",
            "schema_valid": False,
            "claims": 0,
            "claims_with_sources": 0,
            "claims_with_valid_sources": 0,
            "origin_consistent_claims": 0,
            "issues": ["invalid_case_shape"],
        }
    case_id = str(case.get("case_id", "unknown"))
    allowed = {str(source_id) for source_id in case.get("allowed_source_ids", [])}
    issues: list[str] = []
    try:
        draft = InterpretationDraft.model_validate(case["draft"])
    except (KeyError, TypeError, ValueError):
        return {
            "case_id": case_id,
            "schema_valid": False,
            "claims": 0,
            "claims_with_sources": 0,
            "claims_with_valid_sources": 0,
            "origin_consistent_claims": 0,
            "issues": ["invalid_draft_schema"],
        }

    claims = 0
    claims_with_sources = 0
    claims_with_valid_sources = 0
    origin_consistent_claims = 0
    for field, expected_origin in _FIELD_ORIGIN.items():
        for claim in getattr(draft, field):
            claims += 1
            if claim.source_ids:
                claims_with_sources += 1
                if set(claim.source_ids) <= allowed:
                    claims_with_valid_sources += 1
                else:
                    issues.append(f"{field}:unknown_source_id")
            else:
                issues.append(f"{field}:missing_source_id")
            if claim.origin == expected_origin:
                origin_consistent_claims += 1
            else:
                issues.append(f"{field}:origin_mismatch")

    unknown_basis = set(draft.basis_source_ids) - allowed
    if unknown_basis:
        issues.append("basis:unknown_source_id")
    return {
        "case_id": case_id,
        "schema_valid": True,
        "claims": claims,
        "claims_with_sources": claims_with_sources,
        "claims_with_valid_sources": claims_with_valid_sources,
        "origin_consistent_claims": origin_consistent_claims,
        "issues": issues,
    }


def evaluate_cases(cases: list[dict[str, Any]]) -> dict[str, Any]:
    results = [evaluate_case(case) for case in cases]
    claim_count = sum(result["claims"] for result in results)

    def rate(count: int, denominator: int) -> float | None:
        return round(count / denominator, 4) if denominator else None

    schema_valid = sum(bool(result["schema_valid"]) for result in results)
    covered = sum(result["claims_with_sources"] for result in results)
    valid_sources = sum(result["claims_with_valid_sources"] for result in results)
    consistent = sum(result["origin_consistent_claims"] for result in results)
    return {
        "cases": len(results),
        "schema_valid_rate": rate(schema_valid, len(results)),
        "claim_source_coverage": rate(covered, claim_count),
        "valid_source_reference_rate": rate(valid_sources, claim_count),
        "origin_consistency_rate": rate(consistent, claim_count),
        "results": results,
        "limitations": "Checks structure and provenance only; human semantic review is still required.",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="JSON file containing saved prompt outputs")
    args = parser.parse_args()
    cases = json.loads(args.input.read_text(encoding="utf-8"))
    if not isinstance(cases, list):
        parser.error("input must be a JSON array")
    print(json.dumps(evaluate_cases(cases), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
