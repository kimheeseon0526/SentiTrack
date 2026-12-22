"""사람이 채운 라벨 CSV를 점검하고, 시간차 재판정의 일치율을 계산한다.

python scripts/labeling.py check evaluation/labeling/batch_01.csv
python scripts/labeling.py retest evaluation/labeling/batch_01.csv --size 6
python scripts/labeling.py compare evaluation/labeling/batch_01.csv
"""
from __future__ import annotations

import argparse
import csv
import random
from collections import Counter
from pathlib import Path

LABELS = {"긍정": "POSITIVE", "부정": "NEGATIVE", "혼합": "MIXED", "중립": "NEUTRAL"}
FIELDS = ["번호", "문장", "정답", "헷갈림", "메모"]


def read_rows(path: Path) -> list[dict[str, str]]:
    raw = path.read_bytes()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("cp949")  # 한국어 Excel의 기본 CSV 저장 형식
    reader = csv.DictReader(text.splitlines())
    if reader.fieldnames != FIELDS:
        raise ValueError(f"{path}: 첫 줄은 {','.join(FIELDS)} 이어야 합니다")
    return [{key: (row[key] or "").strip() for key in FIELDS} for row in reader]


def write_rows(path: Path, rows: list[dict[str, str]]) -> None:
    with path.open("x", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)


def find_problems(rows: list[dict[str, str]]) -> list[str]:
    problems = [f"{row['번호']}: 정답이 비어 있음" for row in rows if not row["정답"]]
    problems += [
        f"{row['번호']}: 알 수 없는 정답 {row['정답']!r}"
        for row in rows
        if row["정답"] and row["정답"] not in LABELS
    ]
    for field in ("번호", "문장"):
        counts = Counter(row[field] for row in rows)
        problems += [f"중복된 {field}: {value}" for value, count in counts.items() if count > 1]
    return problems


def make_retest(rows: list[dict[str, str]], size: int) -> list[dict[str, str]]:
    sample = random.Random(42).sample(rows, min(size, len(rows)))
    return [{**row, "정답": "", "헷갈림": "", "메모": ""} for row in sample]


def compare(first: list[dict[str, str]], second: list[dict[str, str]]) -> tuple[float, list[str]]:
    before = {row["번호"]: row["정답"] for row in first}
    changed = [
        f"{row['번호']}: {before[row['번호']]} -> {row['정답']} | {row['문장']}"
        for row in second
        if before[row["번호"]] != row["정답"]
    ]
    return 1 - len(changed) / len(second), changed


def retest_path(path: Path) -> Path:
    return path.with_name(f"{path.stem}_retest.csv")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["check", "retest", "compare"])
    parser.add_argument("path", type=Path)
    parser.add_argument("--size", type=int, default=6)
    args = parser.parse_args()

    rows = read_rows(args.path)
    problems = find_problems(rows)
    if args.command == "compare":
        second = read_rows(retest_path(args.path))
        problems += find_problems(second)
    if problems:
        print("\n".join(problems))
        return 1

    if args.command == "check":
        print("라벨별 개수:", dict(Counter(row["정답"] for row in rows)))
        for row in rows:
            if row["헷갈림"]:
                print(f"헷갈림 {row['번호']} [{row['정답']}] {row['문장']} {row['메모']}")
    elif args.command == "retest":
        write_rows(retest_path(args.path), make_retest(rows, args.size))
        print(f"생성: {retest_path(args.path)}")
    else:
        agreement, changed = compare(rows, second)
        print(f"일치율: {agreement:.0%} ({len(second) - len(changed)}/{len(second)})")
        print("\n".join(changed))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
