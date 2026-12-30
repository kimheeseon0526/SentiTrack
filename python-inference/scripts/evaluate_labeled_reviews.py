"""직접 판정한 리뷰 200건을 개선용(dev)과 최종 확인용(holdout)으로 나눠 실제 /predict로 측정한다.

python scripts/evaluate_labeled_reviews.py            # 개선용 100건
python scripts/evaluate_labeled_reviews.py --agent-all  # 개선용 100건을 모두 Gemini로 보내 호출 기준별 점수 비교
python scripts/evaluate_labeled_reviews.py --holdout  # 이전 최종 확인용 100건. 2026-12-28에 측정 완료
python scripts/evaluate_labeled_reviews.py --final  # 새 최종 확인용 100건으로 이전 방식과 현재 방식을 함께 채점. 한 번만 실행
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
PREVIOUS_THRESHOLD = 0.9
PREVIOUS_PROMPT = (
    "당신은 향수·화장품 리뷰의 감성을 다시 판정하는 전문가입니다. "
    "빠른 로컬 분류 모델(KoELECTRA)이 이 한국어 리뷰에 라벨을 붙였지만, "
    "확신도가 기준보다 낮아 그 판정을 그대로 신뢰하지 않습니다. "
    "리뷰를 직접 읽고 스스로 판정하세요. "
    "전체적으로 긍정이면 POSITIVE, 전체적으로 부정이면 NEGATIVE를 선택하세요. "
    "MIXED는 긍정적인 점과 부정적인 점이 뚜렷하게 구분되어 함께 있을 때만 "
    "선택하세요(예: 향은 좋지만 지속력이 약함). "
    "뚜렷한 긍정이나 부정 평가 없이 사실만 적었거나, 보통이라고 평가했거나, "
    "판단을 미룬 리뷰이면 NEUTRAL을 선택하세요. "
    "판정 이유는 리뷰 내용을 근거로 짧고 구체적으로 한국어로 작성하세요."
)
THRESHOLDS = (0.7, 0.8, 0.9, 0.95, 0.98)


def load_labeled(pattern: str) -> list[dict[str, Any]]:
    return [
        {
            "id": row["번호"],
            "text": row["문장"],
            "overall_label": LABELS[row["정답"]],
            "category": "human_labeled",
        }
        for path in sorted(LABELING_DIR.glob(pattern))
        for row in read_rows(path)
    ]


def load_split(holdout: bool) -> list[dict[str, Any]]:
    holdout_ids = set(HOLDOUT_PATH.read_text(encoding="utf-8").split())
    return [
        row for row in load_labeled("batch_[0-9][0-9].csv") if (row["id"] in holdout_ids) == holdout
    ]


def load_final() -> list[dict[str, Any]]:
    return load_labeled("final_[0-9][0-9].csv")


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
        results.append(result)
    return results


def compare_methods(
    predictions: list[dict[str, Any]],
    methods: dict[str, tuple[float, Callable[[dict[str, Any]], Any]]],
    delay_seconds: float,
) -> dict[str, dict[str, int]]:
    """같은 리뷰를 방식별로 채점한다. 서비스처럼 Gemini가 실패하면 KoELECTRA 라벨을 쓴다."""
    results = {
        name: {"calls": 0, "failed": 0, "final_correct": 0, **{label: 0 for label in LABELS.values()}}
        for name in methods
    }
    for row in predictions:
        row["methods"] = {}
        for name, (threshold, decide) in methods.items():
            result = results[name]
            decision = None
            if row["confidence"] < threshold:
                decision = decide(row)
                result["calls"] += 1
                result["failed"] += decision is None
                time.sleep(delay_seconds)
            label = decision.label if decision else row["predicted_label"]
            row["methods"][name] = {
                "label": label,
                "reasoning": decision.reasoning if decision else None,
            }
            if label == row["gold_label"]:
                result["final_correct"] += 1
                result[label] += 1
    return results


def format_final_markdown(report: dict[str, Any]) -> str:
    support = report["support"]
    lines = [
        f"## 새 최종 확인용 {report['total']}건 (KoELECTRA 단독 {report['koelectra_correct']})",
        "",
        "| 방식 | 최종 정답 | 호출 | 실패 | "
        + " | ".join(f"{label} ({support[label]}건)" for label in LABELS.values())
        + " |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for name, row in report["methods"].items():
        lines.append(
            f"| {name} | {row['final_correct']} | {row['calls']} | {row['failed']} | "
            + " | ".join(str(row[label]) for label in LABELS.values())
            + " |"
        )
    return "\n".join(lines)


def format_agent_markdown(report: dict[str, Any]) -> str:
    lines = [
        f"## Gemini 호출 기준별 점수 (개선용 {report['total']}건)",
        "",
        f"- 첫 시도 실패: {report['agent_first_attempt_failures']}건, 재시도 후에도 실패: {report['agent_final_failures']}건",
        "",
        "| 호출 기준 | 호출 | 최종 정답 | 고친 건수 | 망가뜨린 건수 |",
        "|---|---|---|---|---|",
    ]
    names = {0.0: "호출 안 함", 1.01: "전부 호출"}
    for row in report["agent_thresholds"]:
        name = names.get(row["threshold"], f"확신도 {row['threshold']:.0%} 미만")
        lines.append(
            f"| {name} | {row['calls']} | {row['final_correct']} | {row['fixed']} | {row['broke']} |"
        )
    return "\n".join(lines)


def format_holdout_markdown(report: dict[str, Any]) -> str:
    agent = report["agent"]
    lines = [
        f"## 최종 확인용 {report['total']}건 (서비스와 같은 방식)",
        "",
        f"- 최종 정답: **{report['final_correct']}/{report['total']}** (KoELECTRA 단독 {report['koelectra_correct']})",
        f"- Gemini 호출: {agent['agent_invoked_count']}건, 실패: {agent['agent_failed_count']}건 (503만 1회 재시도)",
        f"- 고친 건수: {agent['agent_correction_count']}, 망가뜨린 건수: {agent['agent_regression_count']}",
        "",
        "| 정답 라벨 | 맞힘 | 전체 | precision | recall |",
        "|---|---|---|---|---|",
    ]
    for label, metrics in report["final_per_label"].items():
        lines.append(
            f"| {label} | {metrics['true_positive']} | {metrics['support']} "
            f"| {metrics['precision']:.2f} | {metrics['recall']:.2f} |"
        )
    return "\n".join(lines)


def main_run() -> int:
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--holdout", action="store_true")
    mode.add_argument("--agent-all", action="store_true")
    mode.add_argument("--final", action="store_true")
    args = parser.parse_args()

    # 키 없이 최종 확인용을 실행하면 서비스와 다른 방식의 결과를 먼저 보게 되므로 막는다.
    if (args.holdout or args.agent_all or args.final) and not os.environ.get("GEMINI_API_KEY"):
        print("GEMINI_API_KEY가 없어 측정할 수 없습니다")
        return 1
    # /predict가 저신뢰 리뷰를 먼저 호출해 중복 호출하지 않도록, 키는 KoELECTRA 측정 뒤에 되돌린다.
    api_key = os.environ.pop("GEMINI_API_KEY") if args.agent_all or args.final else None

    from fastapi.testclient import TestClient

    import main
    from agent import agent_runner
    from agent.schema import ReviewInput
    from evaluate_predict_endpoint import (
        GEMINI_RATE_LIMIT_DELAY_SECONDS,
        agent_intervention_summary,
        evaluate_via_predict_endpoint,
        per_label_metrics,
    )

    def to_review(row: dict[str, Any]) -> ReviewInput:
        return ReviewInput(
            text=row["text"],
            koelectra_label=row["predicted_label"],
            koelectra_confidence=row["confidence"],
        )

    records = load_final() if args.final else load_split(args.holdout)
    with TestClient(main.app) as client:
        predictions = evaluate_via_predict_endpoint(records, client)

    per_label, matrix = per_label_metrics(predictions, tuple(LABELS.values()))
    report = {
        "split": "final" if args.final else "holdout" if args.holdout else "dev",
        "total": len(predictions),
        "koelectra_correct": sum(row["is_correct"] for row in predictions),
        "final_correct": sum(row["effective_is_correct"] for row in predictions),
        "agent_invoked": sum(row["agent_invoked"] for row in predictions),
        "per_label": per_label,
        "confusion_matrix": matrix,
        "predictions": predictions,
    }
    summary = None
    if args.holdout:
        report["agent_model"] = agent_runner.MODEL_NAME
        report["agent"] = agent_intervention_summary(predictions)
        report["final_per_label"], report["final_confusion_matrix"] = per_label_metrics(
            [{**row, "predicted_label": row["effective_label"]} for row in predictions],
            tuple(LABELS.values()),
        )
        summary = format_holdout_markdown(report)
    else:
        report["thresholds"] = threshold_table(predictions)
    if api_key:
        os.environ["GEMINI_API_KEY"] = api_key
        report["agent_model"] = agent_runner.MODEL_NAME
    if args.final:
        current_prompt = agent_runner.SYSTEM_PROMPT

        def decide_with(prompt: str) -> Callable[[dict[str, Any]], Any]:
            def decide(row: dict[str, Any]) -> Any:
                agent_runner.SYSTEM_PROMPT = prompt
                return agent_runner.run_agent(to_review(row))

            return decide

        report["support"] = {label: per_label[label]["support"] for label in LABELS.values()}
        report["methods"] = compare_methods(
            predictions,
            {
                "이전 방식 (90%)": (PREVIOUS_THRESHOLD, decide_with(PREVIOUS_PROMPT)),
                f"현재 방식 ({main.AGENT_CONFIDENCE_THRESHOLD:.0%})": (
                    main.AGENT_CONFIDENCE_THRESHOLD,
                    decide_with(current_prompt),
                ),
            },
            GEMINI_RATE_LIMIT_DELAY_SECONDS,
        )
        summary = format_final_markdown(report)
    if args.agent_all:
        report["agent_first_attempt_failures"] = ask_agent(
            predictions,
            lambda row: agent_runner.run_agent(to_review(row)),
            GEMINI_RATE_LIMIT_DELAY_SECONDS,
        )
        report["agent_final_failures"] = sum(1 for row in predictions if row["agent_label"] is None)
        report["agent_thresholds"] = simulate_thresholds(predictions)
        summary = format_agent_markdown(report)

    output_path = ROOT_DIR / "evaluation" / f"labeled_{report['split']}_report.json"
    output_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "predictions"}, ensure_ascii=False, indent=2))
    if summary:
        print(summary)
        if summary_path := os.environ.get("GITHUB_STEP_SUMMARY"):
            with open(summary_path, "a", encoding="utf-8") as file:
                file.write(summary + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main_run())
