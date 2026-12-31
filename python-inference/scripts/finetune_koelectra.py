"""KoELECTRA의 출력을 2개(긍정·부정)에서 4개 라벨로 바꿔 학습하고, 개선용 100건으로 비교한다.

python scripts/finetune_koelectra.py                 # 시드 3개로 학습하고 비교
python scripts/finetune_koelectra.py --seeds 0 --save  # 모델을 .local/에 저장
"""
from __future__ import annotations

import argparse
import json
import random
import sys
import time
from collections import Counter
from pathlib import Path
from statistics import mean

import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR / "scripts"))

from evaluate_labeled_reviews import load_split  # noqa: E402
from labeling import LABELS, compare, read_rows, retest_path  # noqa: E402

MODEL_NAME = "jaehyeong/koelectra-base-v3-generalized-sentiment-analysis"
MODEL_REVISION = "370f325ce11aabd837b89bfb3ffdc26fde354689"
TRAIN_PATH = ROOT_DIR / "training" / "train_01.csv"
REPORT_PATH = ROOT_DIR / "training" / "finetune_dev_report.json"
MODEL_DIR = ROOT_DIR / ".local" / "koelectra-4label"

LABEL_NAMES = list(LABELS.values())
BASE_LABEL_NAMES = ["NEGATIVE", "POSITIVE"]
EPOCHS = 5
BATCH_SIZE = 16
LEARNING_RATE = 5e-5
MAX_TOKENS = 128
HIGH_CONFIDENCE = 0.9


def load_training_rows() -> list[dict[str, str]]:
    """사람의 재판정과 초안이 다른 문장은 정답이 불확실하므로 학습에서 뺀다."""
    drafts = read_rows(TRAIN_PATH)
    _, changed = compare(drafts, read_rows(retest_path(TRAIN_PATH)))
    disputed = {line.split(":", 1)[0] for line in changed}
    return [row for row in drafts if row["번호"] not in disputed]


def load_model(num_labels: int):
    return AutoModelForSequenceClassification.from_pretrained(
        MODEL_NAME,
        revision=MODEL_REVISION,
        num_labels=num_labels,
        id2label=dict(enumerate(LABEL_NAMES if num_labels == 4 else BASE_LABEL_NAMES)),
        ignore_mismatched_sizes=True,  # 2개짜리 출력층을 버리고 4개짜리를 새로 만든다
    )


def encode(tokenizer, texts: list[str]):
    return tokenizer(texts, padding=True, truncation=True, max_length=MAX_TOKENS, return_tensors="pt")


def train(tokenizer, rows: list[dict[str, str]], seed: int):
    torch.manual_seed(seed)
    model = load_model(num_labels=4)    #답안수 2개 -> 4개로 변경
    optimizer = torch.optim.AdamW(model.parameters(), lr=LEARNING_RATE, weight_decay=0.01)
    order = random.Random(seed)
    total_steps = EPOCHS * -(-len(rows) // BATCH_SIZE)
    scheduler = torch.optim.lr_scheduler.LinearLR(
        optimizer, start_factor=1.0, end_factor=0.0, total_iters=total_steps
        # 고치는 크기를 점점 0으로 줄임. 처음엔 크게, 끝에는 세밀하게 고침.
    )

    model.train() #반복 학습 모드로 전환. dropout, batchnorm 등 학습용으로 동작
    for epoch in range(EPOCHS): #한바퀴가 1 epoch
        rows = order.sample(rows, len(rows))    #16문제씩 묶어 꺼냄
        losses = [] #틀린 정도 적인 목록 생성
        for start in range(0, len(rows), BATCH_SIZE):
            batch = rows[start : start + BATCH_SIZE]
            answers = torch.tensor([LABEL_NAMES.index(LABELS[row["정답"]]) for row in batch])
            loss = model(**encode(tokenizer, [row["문장"] for row in batch]), labels=answers).loss
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            optimizer.step()
            scheduler.step()
            optimizer.zero_grad()
            losses.append(loss.item())
        print(f"seed={seed} epoch={epoch + 1}/{EPOCHS} loss={mean(losses):.3f}", flush=True)
    return model


@torch.no_grad()
def predict(model, tokenizer, texts: list[str]) -> list[tuple[str, float]]:
    model.eval()
    results = []
    for start in range(0, len(texts), BATCH_SIZE):
        probabilities = model(**encode(tokenizer, texts[start : start + BATCH_SIZE])).logits.softmax(-1)
        for score, index in zip(*probabilities.max(-1)):
            results.append((model.config.id2label[index.item()], score.item()))
    return results


def score(gold: list[str], predictions: list[tuple[str, float]]) -> dict:
    correct = [answer == label for answer, (label, _) in zip(gold, predictions)]
    confident = [ok for ok, (_, confidence) in zip(correct, predictions) if confidence >= HIGH_CONFIDENCE]
    return {
        "correct": sum(correct),
        "total": len(gold),
        "correct_per_label": {
            name: sum(ok for ok, answer in zip(correct, gold) if answer == name) for name in LABEL_NAMES
        },
        "high_confidence": len(confident),
        "high_confidence_wrong": confident.count(False),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2])
    parser.add_argument("--save", action="store_true")
    args = parser.parse_args()

    tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME, revision=MODEL_REVISION)
    rows = load_training_rows()
    dev = load_split(holdout=False)
    texts, gold = [row["text"] for row in dev], [row["overall_label"] for row in dev]
    if overlap := {row["문장"] for row in rows} & set(texts):
        raise ValueError(f"학습용과 개선용에 같은 문장이 있음: {overlap}")

    report = {
        "train_size": len(rows),
        "dev_labels": dict(Counter(gold)),
        "base": score(gold, predict(load_model(num_labels=2), tokenizer, texts)),
        "runs": [],
    }
    for seed in args.seeds:
        started = time.perf_counter()
        model = train(tokenizer, rows, seed)
        predictions = predict(model, tokenizer, texts)
        report["runs"].append(
            {
                "seed": seed,
                "seconds": round(time.perf_counter() - started),
                **score(gold, predictions),
                "errors": [
                    {"text": text, "gold": answer, "predicted": label, "confidence": round(confidence, 3)}
                    for text, answer, (label, confidence) in zip(texts, gold, predictions)
                    if answer != label
                ],
            }
        )
        if args.save:
            model.save_pretrained(MODEL_DIR)
            tokenizer.save_pretrained(MODEL_DIR)

    REPORT_PATH.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("base", report["base"])
    for run in report["runs"]:
        print({key: value for key, value in run.items() if key != "errors"})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
