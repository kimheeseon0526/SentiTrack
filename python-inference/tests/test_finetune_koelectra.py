import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from evaluate_labeled_reviews import LABELING_DIR  # noqa: E402
from finetune_koelectra import load_training_rows, score  # noqa: E402
from labeling import read_rows  # noqa: E402


def test_training_rows_exclude_disputed_and_evaluation_sentences():
    rows = load_training_rows()
    evaluation = {row["문장"] for path in LABELING_DIR.glob("*.csv") for row in read_rows(path)}

    assert len(rows) == 398
    assert not {"t072", "t048"} & {row["번호"] for row in rows}
    assert not {row["문장"] for row in rows} & evaluation


def test_score_counts_confident_mistakes_separately():
    result = score(
        ["NEUTRAL", "MIXED", "POSITIVE"],
        [("POSITIVE", 0.95), ("NEGATIVE", 0.6), ("POSITIVE", 0.99)],
    )

    assert (result["correct"], result["high_confidence"], result["high_confidence_wrong"]) == (1, 2, 1)
    assert result["correct_per_label"]["NEUTRAL"] == 0
