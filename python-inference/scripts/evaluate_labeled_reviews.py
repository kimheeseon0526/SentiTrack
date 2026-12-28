"""직접 판정한 리뷰 200건을 개선용(dev)과 최종 확인용(holdout)으로 나눠 실제 /predict로 측정한다.

python scripts/evaluate_labeled_reviews.py            # 개선용 100건
python scripts/evaluate_labeled_reviews.py --agent-all  # 개선용 100건을 모두 Gemini로 보내 호출 기준별 점수 비교
python scripts/evaluate_labeled_reviews.py --holdout  # 최종 확인용 100건. 개선이 끝난 뒤 한 번만 실행
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path
from typing import Any, Callable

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


def ask_agent(
    predictions: list[dict[str, Any]], decide: Callable[[dict[str, Any]], Any], delay_seconds: float
) -> int:
    """모든 리뷰의 Gemini 판정을 저장하고, 실패한 리뷰만 한 번 더 시도한다. 첫 시도의 실패 건수를 반환한다."""
    first_failures = 0
    for attempt in range(2):
        for row in predictions:
            if row.get("agent_label"):
                continue
            decision = decide(row)
            row["agent_label"] = decision.label if decision else None
            row["agent_reasoning"] = decision.reasoning if decision else None
            time.sleep(delay_seconds)
        if attempt == 0:
            first_failures = sum(1 for row in predictions if row["agent_label"] is None)
    return first_failures


def simulate_thresholds(predictions: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """저장된 Gemini 판정으로 호출 기준별 최종 점수를 계산한다. 판정이 없으면 KoELECTRA 라벨을 쓴다."""
    results = []
    for threshold in (0.0, *THRESHOLDS, 1.01):
        result = {
            "threshold": threshold,
            "calls": 0,
            "final_correct": 0,
            "fixed": 0,
            "broke": 0,
            "final_correct_without_clause_split": 0,
        }
        for row in predictions:
            sent = row["confidence"] < threshold
            agent_label = row["agent_label"] if sent else None
            before = row["is_correct"]
            after = (agent_label or row["predicted_label"]) == row["gold_label"]
            result["calls"] += sent
            result["final_correct"] += after
            result["fixed"] += after and not before
            result["broke"] += before and not after
            result["final_correct_without_clause_split"] += (
                agent_label or row["whole_text_label"]
            ) == row["gold_label"]
        results.append(result)
    return results


def format_agent_markdown(report: dict[str, Any]) -> str:
    lines = [
        f"## Gemini 호출 기준별 점수 (개선용 {report['total']}건)",
        "",
        f"- 첫 시도 실패: {report['agent_first_attempt_failures']}건, 재시도 후에도 실패: {report['agent_final_failures']}건",
        "",
        "| 호출 기준 | 호출 | 최종 정답 | 고친 건수 | 망가뜨린 건수 | 문장 분리 규칙을 껐을 때 정답 |",
        "|---|---|---|---|---|---|",
    ]
    names = {0.0: "호출 안 함", 1.01: "전부 호출"}
    for row in report["agent_thresholds"]:
        name = names.get(row["threshold"], f"확신도 {row['threshold']:.0%} 미만")
        lines.append(
            f"| {name} | {row['calls']} | {row['final_correct']} | {row['fixed']} | {row['broke']} "
            f"| {row['final_correct_without_clause_split']} |"
        )
    return "\n".join(lines)


def main_run() -> int:
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--holdout", action="store_true")
    mode.add_argument("--agent-all", action="store_true")
    args = parser.parse_args()

    # /predict가 저신뢰 리뷰를 먼저 호출해 중복 호출하지 않도록, 키는 KoELECTRA 측정 뒤에 되돌린다.
    api_key = os.environ.pop("GEMINI_API_KEY", None) if args.agent_all else None
    if args.agent_all and not api_key:
        print("GEMINI_API_KEY가 없어 측정할 수 없습니다")
        return 1

    from fastapi.testclient import TestClient

    import main
    from agent import agent_runner
    from agent.schema import ReviewInput
    from evaluate_predict_endpoint import (
        GEMINI_RATE_LIMIT_DELAY_SECONDS,
        evaluate_via_predict_endpoint,
        per_label_metrics,
    )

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
    if args.agent_all:
        os.environ["GEMINI_API_KEY"] = api_key
        report["agent_model"] = agent_runner.MODEL_NAME
        report["agent_first_attempt_failures"] = ask_agent(
            predictions,
            lambda row: agent_runner.run_agent(
                ReviewInput(
                    text=row["text"],
                    koelectra_label=row["predicted_label"],
                    koelectra_confidence=row["confidence"],
                )
            ),
            GEMINI_RATE_LIMIT_DELAY_SECONDS,
        )
        report["agent_final_failures"] = sum(1 for row in predictions if row["agent_label"] is None)
        report["agent_thresholds"] = simulate_thresholds(predictions)

    output_path = ROOT_DIR / "evaluation" / f"labeled_{report['split']}_report.json"
    output_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "predictions"}, ensure_ascii=False, indent=2))
    if args.agent_all:
        summary = format_agent_markdown(report)
        print(summary)
        if summary_path := os.environ.get("GITHUB_STEP_SUMMARY"):
            with open(summary_path, "a", encoding="utf-8") as file:
                file.write(summary + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main_run())
