import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from labeling import compare, find_problems, make_retest, read_rows  # noqa: E402


def _row(number, label="긍정", text=None):
    return {"번호": number, "문장": text or f"문장 {number}", "정답": label, "헷갈림": "o", "메모": "이유"}


@pytest.mark.parametrize("encoding", ["utf-8-sig", "cp949"])
def test_reads_files_saved_by_editor_or_korean_excel(tmp_path, encoding):
    path = tmp_path / "batch.csv"
    path.write_bytes('번호,문장,정답,헷갈림,메모\r\nr1,"좋아요, 정말",긍정,,\r\n'.encode(encoding))

    assert read_rows(path)[0]["문장"] == "좋아요, 정말"


def test_reports_blank_unknown_and_duplicate_rows():
    problems = find_problems([_row("1", ""), _row("2", "좋음"), _row("2", text="문장 1")])

    assert len(problems) == 4


def test_retest_hides_previous_answers_and_is_repeatable():
    rows = [_row(str(i)) for i in range(10)]
    sample = make_retest(rows, 4)

    assert len(sample) == 4
    assert all(row["정답"] == row["헷갈림"] == row["메모"] == "" for row in sample)
    assert sample == make_retest(rows, 4)
    assert rows[0]["정답"] == "긍정"


def test_compare_matches_by_number_and_lists_changes():
    agreement, changed = compare([_row("1"), _row("2"), _row("3")], [_row("2", "혼합"), _row("1")])

    assert agreement == 0.5
    assert len(changed) == 1 and changed[0].startswith("2: 긍정 -> 혼합")
