"""Compare fresh evaluate_predict_endpoint.py / evaluate_clause_normalization.py reports
against evaluation/baseline.json and fail (exit 1) on regression.

This script owns the pass/fail policy; the evaluation scripts themselves only report
measurements and exit 1 on a crash. Keeping "what did we measure" and "is that good
enough" separate means the measurement scripts stay reusable outside CI (e.g. the
manual agent-inclusive workflow, which reports numbers but does not gate on them).

Usage: python scripts/check_regression.py
Reads (from the default evaluation/ paths, not configurable -- this is a CI-only script):
  evaluation/predict_endpoint_full40_report.json
  evaluation/clause_normalization_report.json
  evaluation/baseline.json
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parents[1]
EVAL_DIR = ROOT_DIR / "evaluation"

BASELINE_PATH = EVAL_DIR / "baseline.json"
PREDICT_ENDPOINT_REPORT_PATH = EVAL_DIR / "predict_endpoint_full40_report.json"
CLAUSE_NORMALIZATION_REPORT_PATH = EVAL_DIR / "clause_normalization_report.json"


def load_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise FileNotFoundError(f"required report not found: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def check_at_least(name: str, fresh: float, baseline: float) -> dict[str, Any]:
    passed = fresh >= baseline
    return {
        "check": name,
        "direction": "must not decrease",
        "baseline": baseline,
        "fresh": fresh,
        "passed": passed,
    }


def check_at_most(name: str, fresh: float, baseline: float) -> dict[str, Any]:
    passed = fresh <= baseline
    return {
        "check": name,
        "direction": "must not increase",
        "baseline": baseline,
        "fresh": fresh,
        "passed": passed,
    }


def run_checks(baseline: dict[str, Any], predict_report: dict[str, Any], clause_report: dict[str, Any]) -> list[dict[str, Any]]:
    pe_baseline = baseline["predict_endpoint"]
    cn_baseline = baseline["clause_normalization"]
    strategy = cn_baseline["active_strategy"]
    cn_fresh = clause_report["strategy_summaries"][strategy]

    return [
        check_at_least(
            "predict_endpoint.overall_accuracy_4class",
            predict_report["overall_accuracy_4class"],
            pe_baseline["overall_accuracy_4class"],
        ),
        check_at_least(
            "predict_endpoint.positive_negative_accuracy",
            predict_report["positive_negative_accuracy"],
            pe_baseline["positive_negative_accuracy"],
        ),
        check_at_least(
            f"clause_normalization[{strategy}].positive_negative_accuracy",
            cn_fresh["positive_negative_accuracy"],
            cn_baseline["positive_negative_accuracy"],
        ),
        check_at_least(
            f"clause_normalization[{strategy}].mixed_recall_including_policy_review",
            cn_fresh["mixed_recall_including_policy_review"],
            cn_baseline["mixed_recall_including_policy_review"],
        ),
        check_at_most(
            f"clause_normalization[{strategy}].false_mixed_count",
            cn_fresh["false_mixed_count"],
            cn_baseline["false_mixed_count"],
        ),
        check_at_most(
            f"clause_normalization[{strategy}].regression_count",
            cn_fresh["regression_count"],
            cn_baseline["regression_count"],
        ),
        check_at_most(
            f"clause_normalization[{strategy}].regression_vs_raw_clause_split_count",
            cn_fresh["regression_vs_raw_clause_split_count"],
            cn_baseline["regression_vs_raw_clause_split_count"],
        ),
    ]


def format_markdown(results: list[dict[str, Any]]) -> str:
    lines = [
        "## Regression check against evaluation/baseline.json",
        "",
        "| Check | Direction | Baseline | Fresh | Result |",
        "|---|---|---|---|---|",
    ]
    for result in results:
        marker = "PASS" if result["passed"] else "FAIL"
        lines.append(
            f"| `{result['check']}` | {result['direction']} | {result['baseline']} | "
            f"{result['fresh']} | {marker} |"
        )
    failed = [r for r in results if not r["passed"]]
    lines.append("")
    if failed:
        lines.append(f"**{len(failed)} check(s) failed.**")
    else:
        lines.append("All checks passed.")
    return "\n".join(lines)


def main() -> int:
    try:
        baseline = load_json(BASELINE_PATH)
        predict_report = load_json(PREDICT_ENDPOINT_REPORT_PATH)
        clause_report = load_json(CLAUSE_NORMALIZATION_REPORT_PATH)
    except (FileNotFoundError, json.JSONDecodeError, KeyError) as exc:
        print(json.dumps({"error": "check_regression_setup_failed", "detail": str(exc)}, ensure_ascii=False, indent=2))
        return 1

    results = run_checks(baseline, predict_report, clause_report)
    summary_markdown = format_markdown(results)

    print(summary_markdown)

    step_summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if step_summary_path:
        with open(step_summary_path, "a", encoding="utf-8") as file:
            file.write(summary_markdown + "\n")

    return 1 if any(not r["passed"] for r in results) else 0


if __name__ == "__main__":
    raise SystemExit(main())
