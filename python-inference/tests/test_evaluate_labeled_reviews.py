from collections import Counter
from types import SimpleNamespace

from scripts.evaluate_labeled_reviews import ask_agent, load_split, simulate_thresholds, threshold_table


def test_split_is_disjoint_and_balanced():
    dev, holdout = load_split(False), load_split(True)

    assert len(dev) == len(holdout) == 100
    assert not {row["text"] for row in dev} & {row["text"] for row in holdout}
    for split in (dev, holdout):
        assert set(Counter(row["overall_label"] for row in split).values()) == {25}


def test_threshold_table_counts_only_rows_below_threshold():
    rows = [
        {"confidence": 0.6, "is_correct": False},
        {"confidence": 0.7, "is_correct": True},
        {"confidence": 0.99, "is_correct": False},
    ]

    table = {row["threshold"]: row for row in threshold_table(rows)}

    assert table[0.7]["sent_to_agent"] == 1
    assert table[0.8] == {"threshold": 0.8, "sent_to_agent": 2, "wrong_sent": 1, "correct_sent": 1}


def test_ask_agent_retries_only_failed_reviews():
    rows = [{"id": "a"}, {"id": "b"}]
    calls = []

    def decide(row):
        calls.append(row["id"])
        if calls == ["a"]:
            return None
        return SimpleNamespace(label="NEUTRAL", reasoning="이유")

    assert ask_agent(rows, decide, delay_seconds=0) == 1
    assert calls == ["a", "b", "a"]
    assert [row["agent_label"] for row in rows] == ["NEUTRAL", "NEUTRAL"]


def test_simulate_thresholds_uses_agent_only_below_threshold():
    def row(confidence, gold, koelectra, agent):
        return {
            "confidence": confidence,
            "gold_label": gold,
            "predicted_label": koelectra,
            "whole_text_label": koelectra,
            "agent_label": agent,
            "is_correct": gold == koelectra,
        }

    rows = [
        row(0.6, "NEUTRAL", "POSITIVE", "NEUTRAL"),
        row(0.75, "POSITIVE", "POSITIVE", "MIXED"),
        row(0.85, "NEGATIVE", "NEGATIVE", None),
    ]

    table = {result["threshold"]: result for result in simulate_thresholds(rows)}

    assert table[0.0]["calls"] == 0 and table[0.0]["final_correct"] == 2
    assert table[0.7]["calls"] == 1 and table[0.7]["final_correct"] == 3
    assert (table[0.8]["fixed"], table[0.8]["broke"], table[0.8]["final_correct"]) == (1, 1, 2)
    assert table[1.01]["calls"] == 3 and table[1.01]["final_correct"] == 2
