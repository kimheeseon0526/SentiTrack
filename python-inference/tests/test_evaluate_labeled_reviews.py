from collections import Counter

from scripts.evaluate_labeled_reviews import load_split, threshold_table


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
