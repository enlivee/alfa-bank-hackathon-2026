"""Offline evaluation of the baseline company-material ranker."""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any

from .ranking import retrieve_candidate_materials

DEFAULT_DATASET = Path(__file__).resolve().parents[2] / "tests" / "data" / "ranking_eval.json"


def precision_at_k(ranked_ids: list[str], relevance: dict[str, int], k: int) -> float:
    """Share of top-k ranked materials meeting the relevance threshold (>= 2)."""
    if k <= 0:
        raise ValueError("k must be positive")
    selected = ranked_ids[:k]
    if not selected:
        return 0.0
    relevant_count = sum(relevance.get(item_id, 0) >= 2 for item_id in selected)
    return relevant_count / k


def ndcg_at_k(ranked_ids: list[str], relevance: dict[str, int], k: int) -> float:
    """Normalized discounted cumulative gain using graded relevance 0..3."""
    if k <= 0:
        raise ValueError("k must be positive")

    def dcg(labels: list[int]) -> float:
        return sum((2**label - 1) / math.log2(index + 2) for index, label in enumerate(labels[:k]))

    actual = [relevance.get(item_id, 0) for item_id in ranked_ids]
    ideal = sorted(relevance.values(), reverse=True)
    ideal_dcg = dcg(ideal)
    if ideal_dcg == 0:
        return 0.0
    return dcg(actual) / ideal_dcg


def evaluate_dataset(dataset: dict[str, Any], *, k: int = 3) -> dict[str, Any]:
    """Evaluate all labeled company/material cases and aggregate metrics by split."""
    if k <= 0:
        raise ValueError("k must be positive")
    cases = dataset.get("cases")
    if not isinstance(cases, list) or not cases:
        raise ValueError("Evaluation dataset must contain a non-empty 'cases' list")

    case_results: list[dict[str, Any]] = []
    grouped: dict[str, list[dict[str, float]]] = {}
    for case in cases:
        company_id = str(case.get("company_id") or "")
        split = str(case.get("split") or "dev")
        company_features = case.get("company_features")
        materials = case.get("materials")
        if not company_id or not isinstance(company_features, dict) or not isinstance(materials, list):
            raise ValueError("Each case requires company_id, company_features and materials")
        if not materials:
            raise ValueError(f"Case {company_id} has no materials")

        relevance: dict[str, int] = {}
        for material in materials:
            material_id = str(material.get("source_id") or "")
            label = material.get("relevance")
            if not material_id or not isinstance(label, int) or not 0 <= label <= 3:
                raise ValueError(
                    f"Case {company_id}: each material needs source_id and relevance integer from 0 to 3"
                )
            if material_id in relevance:
                raise ValueError(f"Case {company_id} has duplicate source_id {material_id}")
            relevance[material_id] = label

        scored = retrieve_candidate_materials(company_features, materials, top_k=len(materials))
        ranked_ids = [item.source_id for item in scored]
        metrics = {
            "precision_at_k": precision_at_k(ranked_ids, relevance, k),
            "ndcg_at_k": ndcg_at_k(ranked_ids, relevance, k),
        }
        grouped.setdefault(split, []).append(metrics)
        case_results.append({
            "company_id": company_id,
            "split": split,
            **metrics,
            "ranking": [
                {
                    "source_id": item.source_id,
                    "score": item.score,
                    "relevance": relevance[item.source_id],
                    "matched_features": item.matched_features or [],
                }
                for item in scored
            ],
        })

    summary = {
        split: {
            metric: round(sum(row[metric] for row in rows) / len(rows), 4)
            for metric in ("precision_at_k", "ndcg_at_k")
        }
        for split, rows in grouped.items()
    }
    return {"k": k, "summary": summary, "cases": case_results}


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate company-specific material ranking.")
    parser.add_argument("--dataset", type=Path, default=DEFAULT_DATASET)
    parser.add_argument("--k", type=int, default=3)
    args = parser.parse_args()

    with args.dataset.open("r", encoding="utf-8") as file:
        dataset = json.load(file)
    result = evaluate_dataset(dataset, k=args.k)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
