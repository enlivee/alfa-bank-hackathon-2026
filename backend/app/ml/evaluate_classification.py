"""Evaluate material classification against manually labeled examples."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from .classification import EVENT_TYPES, classify_material

DEFAULT_DATASET = Path(__file__).resolve().parents[2] / "tests" / "data" / "classification_eval.json"


def _prf(tp: int, fp: int, fn: int) -> dict[str, float]:
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
    }


def multilabel_metrics(
    actual_values: list[list[str]],
    predicted_values: list[list[str]],
) -> dict[str, float]:
    """Compute micro-averaged precision, recall, and F1 for multi-label fields."""
    if len(actual_values) != len(predicted_values):
        raise ValueError("Actual and predicted label collections must have equal length")

    true_positive = false_positive = false_negative = 0
    for actual, predicted in zip(actual_values, predicted_values):
        actual_set = set(actual)
        predicted_set = set(predicted)
        true_positive += len(actual_set & predicted_set)
        false_positive += len(predicted_set - actual_set)
        false_negative += len(actual_set - predicted_set)
    return _prf(true_positive, false_positive, false_negative)


def event_type_metrics(
    actual_values: list[str | None],
    predicted_values: list[str | None],
) -> dict[str, Any]:
    """Compute exact accuracy and macro-F1 over observed event types."""
    if len(actual_values) != len(predicted_values):
        raise ValueError("Actual and predicted labels must have equal length")
    if not actual_values:
        raise ValueError("At least one labeled event type is required")

    labels = sorted(
        {label for label in actual_values + predicted_values if label is not None}
    )
    per_label: dict[str, dict[str, float]] = {}
    for label in labels:
        tp = sum(actual == label and predicted == label for actual, predicted in zip(actual_values, predicted_values))
        fp = sum(actual != label and predicted == label for actual, predicted in zip(actual_values, predicted_values))
        fn = sum(actual == label and predicted != label for actual, predicted in zip(actual_values, predicted_values))
        per_label[label] = _prf(tp, fp, fn)

    macro_f1 = sum(metrics["f1"] for metrics in per_label.values()) / len(per_label) if per_label else 0.0
    accuracy = sum(actual == predicted for actual, predicted in zip(actual_values, predicted_values)) / len(actual_values)
    return {
        "accuracy": round(accuracy, 4),
        "macro_f1": round(macro_f1, 4),
        "per_label": per_label,
    }


def evaluate_dataset(dataset: dict[str, Any]) -> dict[str, Any]:
    """Evaluate event type and multi-label industries/topics, grouped by split."""
    cases = dataset.get("cases")
    if not isinstance(cases, list) or not cases:
        raise ValueError("Evaluation dataset must contain a non-empty 'cases' list")

    split_results: dict[str, list[dict[str, Any]]] = {}
    case_results: list[dict[str, Any]] = []
    for case in cases:
        split = str(case.get("split") or "dev")
        material = case.get("material")
        expected = case.get("labels")
        if not isinstance(material, dict) or not isinstance(expected, dict):
            raise ValueError("Each case requires 'material' and 'labels' objects")

        actual_event_type = expected.get("event_type")
        if actual_event_type is not None and actual_event_type not in EVENT_TYPES:
            raise ValueError(f"Unknown gold event_type: {actual_event_type}")
        actual_industries = expected.get("industries")
        actual_topics = expected.get("topics")
        if not isinstance(actual_industries, list) or not isinstance(actual_topics, list):
            raise ValueError("Each case requires list-valued industries and topics labels")

        prediction = classify_material(material)
        predicted_event_type = prediction["event_type"]
        if predicted_event_type is not None and predicted_event_type not in EVENT_TYPES:
            raise ValueError(f"Classifier emitted event_type outside taxonomy: {predicted_event_type}")
        result = {
            "event_type": {
                "actual": actual_event_type,
                "predicted": predicted_event_type,
            },
            "industries": {
                "actual": actual_industries,
                "predicted": prediction["industries"],
            },
            "topics": {
                "actual": actual_topics,
                "predicted": prediction["topics"],
            },
        }
        split_results.setdefault(split, []).append(result)
        case_results.append({"case_id": case.get("case_id"), "split": split, **result})

    summary: dict[str, Any] = {}
    for split, results in split_results.items():
        summary[split] = {
            "event_type": event_type_metrics(
                [row["event_type"]["actual"] for row in results],
                [row["event_type"]["predicted"] for row in results],
            ),
            "industries": multilabel_metrics(
                [row["industries"]["actual"] for row in results],
                [row["industries"]["predicted"] for row in results],
            ),
            "topics": multilabel_metrics(
                [row["topics"]["actual"] for row in results],
                [row["topics"]["predicted"] for row in results],
            ),
        }
    return {"summary": summary, "cases": case_results}


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate the material classifier.")
    parser.add_argument("--dataset", type=Path, default=DEFAULT_DATASET)
    args = parser.parse_args()

    with args.dataset.open("r", encoding="utf-8") as file:
        dataset = json.load(file)
    print(json.dumps(evaluate_dataset(dataset), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
