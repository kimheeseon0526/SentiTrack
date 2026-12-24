"""Render the "agent" block of evaluation/predict_endpoint_full40_report.json as a
markdown summary. Used by the manual, agent-inclusive CI workflow to populate the
GitHub Actions Job Summary -- purely informational, does not gate the job (the Gemini
agent path is non-deterministic, so there is no fixed baseline to compare it against).

Usage: python scripts/summarize_agent_run.py
"""
from __future__ import annotations

import json
import os
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
REPORT_PATH = ROOT_DIR / "evaluation" / "predict_endpoint_full40_report.json"


def format_markdown(report: dict) -> str:
    agent = report["agent"]
    metadata = report["metadata"]
    lines = [
        "## Agent-inclusive evaluation results",
        "",
        f"- `gemini_api_key_configured`: {metadata['gemini_api_key_configured']}",
        f"- `low_confidence_count`: {agent['low_confidence_count']} (reviews eligible for agent re-analysis)",
        f"- `agent_invoked_count`: {agent['agent_invoked_count']} (agent calls attempted)",
        f"- `agent_failed_count`: {agent['agent_failed_count']} (attempts that fell back to KoELECTRA)",
        f"- `agent_correction_count`: {agent['agent_correction_count']} (koelectra was wrong, agent fixed it)",
        f"- `agent_regression_count`: {agent['agent_regression_count']} (koelectra was right, agent made it wrong)",
        f"- `overall_accuracy_4class` (koelectra-only): {report['overall_accuracy_4class']}",
        f"- `effective_overall_accuracy_4class` (final label): {agent['effective_overall_accuracy_4class']}",
        f"- `accuracy_delta_4class`: {agent['accuracy_delta_4class']}",
    ]
    if agent["agent_correction_cases"]:
        lines.append("")
        lines.append("### Corrections")
        lines.append("| id | gold | koelectra | agent |")
        lines.append("|---|---|---|---|")
        for case in agent["agent_correction_cases"]:
            lines.append(f"| {case['id']} | {case['gold_label']} | {case['predicted_label']} | {case['agent_label']} |")
    if agent["agent_regression_cases"]:
        lines.append("")
        lines.append("### Regressions")
        lines.append("| id | gold | koelectra | agent |")
        lines.append("|---|---|---|---|")
        for case in agent["agent_regression_cases"]:
            lines.append(f"| {case['id']} | {case['gold_label']} | {case['predicted_label']} | {case['agent_label']} |")
    return "\n".join(lines)


def main() -> int:
    if not REPORT_PATH.exists():
        print(json.dumps({"error": "report_not_found", "detail": str(REPORT_PATH)}, ensure_ascii=False, indent=2))
        return 1

    report = json.loads(REPORT_PATH.read_text(encoding="utf-8"))
    summary_markdown = format_markdown(report)
    print(summary_markdown)

    step_summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if step_summary_path:
        with open(step_summary_path, "a", encoding="utf-8") as file:
            file.write(summary_markdown + "\n")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
