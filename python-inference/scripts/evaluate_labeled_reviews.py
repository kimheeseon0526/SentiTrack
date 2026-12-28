"""직접 판정한 리뷰 200건을 개선용(dev)과 최종 확인용(holdout)으로 나눠 실제 /predict로 측정한다.

python scripts/evaluate_labeled_reviews.py            # 개선용 100건
python scripts/evaluate_labeled_reviews.py --holdout  # 최종 확인용 100건. 개선이 끝난 뒤 한 번만 실행
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR))
sys.path.insert(0, str(ROOT_DIR / "scripts"))

from labeling import LABELS, read_rows  # noqa: E402

LABELING_DIR = ROOT_DIR / "evaluation" / "labeling"
HOLDOUT_PATH = LABELING_DIR / "holdout_ids.txt"
THRESHOLDS = (0.7, 0.8, 0.9, 0.95, 0.98)


def load_split(holdout: bool) -> list[dict[str, Any]]:
    holdout_ids = set(HOLDOUT_PATH.read_text(encoding="utf-8").split())
    return [
        {
            "id": row["번호"],
            "text": row["문장"],
            "overall_label": LABELS[row["정답"]],
            "category": "human_labeled",
        }
        for path in sorted(LABELING_DIR.glob("batch_[0-9][0-9].csv"))
        for row in read_rows(path)
        if (row["번호"] in holdout_ids) == holdout
    ]


def threshold_table(predictions: list[dict[str, Any]]) -> list[dict[str, Any]]:
    rows = []
    for threshold in THRESHOLDS:
        sent = [row for row in predictions if row["confidence"] < threshold]
        wrong = sum(1 for row in sent if not row["is_correct"])
        rows.append(
            {
                "threshold": threshold,
                "sent_to_agent": len(sent),
                "wrong_sent": wrong,
                "correct_sent": len(sent) - wrong,
            }
        )
    return rows


def main_run() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--holdout", action="store_true")
    args = parser.parse_args()

    from fastapi.testclient import TestClient

    import main
    from evaluate_predict_endpoint import evaluate_via_predict_endpoint, per_label_metrics

    records = load_split(args.holdout)
    with TestClient(main.app) as client:
        predictions = evaluate_via_predict_endpoint(records, client)
        for row in predictions:
            whole_text = main.sentiment_pipeline(row["text"], truncation=True, max_length=main.MAX_INPUT_TOKENS)[0]
            row["whole_text_label"] = main.normalize_label(whole_text["label"])

    per_label, matrix = per_label_metrics(predictions, tuple(LABELS.values()))
    split_changed = [row for row in predictions if row["whole_text_label"] != row["predicted_label"]]
    report = {
        "split": "holdout" if args.holdout else "dev",
        "total": len(predictions),
        "whole_text_correct": sum(row["whole_text_label"] == row["gold_label"] for row in predictions),
        "koelectra_correct": sum(row["is_correct"] for row in predictions),
        "final_correct": sum(row["effective_is_correct"] for row in predictions),
        "agent_invoked": sum(row["agent_invoked"] for row in predictions),
        "clause_split_fixed": [r["id"] for r in split_changed if r["is_correct"]],
        "clause_split_broke": [r["id"] for r in split_changed if r["whole_text_label"] == r["gold_label"]],
        "per_label": per_label,
        "confusion_matrix": matrix,
        "thresholds": threshold_table(predictions),
        "predictions": predictions,
    }
    output_path = ROOT_DIR / "evaluation" / f"labeled_{report['split']}_report.json"
    output_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "predictions"}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main_run())
