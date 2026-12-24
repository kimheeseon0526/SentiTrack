import sys
from pathlib import Path
from unittest.mock import MagicMock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from evaluate_predict_endpoint import agent_intervention_summary, evaluate_via_predict_endpoint  # noqa: E402


def _body(koelectra_label, label, decision_source):
    return {
        "koelectra_label": koelectra_label,
        "label": label,
        "decision_source": decision_source,
        "score": 0.55,
        "is_low_confidence": True,
    }


def test_koelectra_and_final_accuracy_are_kept_apart(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    client = MagicMock()
    client.post.return_value.json.side_effect = [
        _body("NEGATIVE", "MIXED", "GEMINI"),
        _body("NEGATIVE", "NEGATIVE", "KOELECTRA_FALLBACK"),
    ]
    records = [
        {"id": str(i), "text": "t", "overall_label": "MIXED", "category": "c"} for i in range(2)
    ]

    rows = evaluate_via_predict_endpoint(records, client)
    summary = agent_intervention_summary(rows)

    assert [row["is_correct"] for row in rows] == [False, False]
    assert [row["effective_is_correct"] for row in rows] == [True, False]
    assert summary["agent_invoked_count"] == 2
    assert summary["agent_failed_count"] == 1
    assert summary["agent_correction_count"] == 1
