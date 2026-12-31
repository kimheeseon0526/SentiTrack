# CHANGELOG

## 2026-12-31

### 배포 전 점검에서 찾은 문제 수정

- `docs/DEPLOY_CHECKLIST.md`: 신규 생성. 운영 DB와 이미지 백업, 배포 후 확인, 복구 순서 정리. 새 상품의 가격이 `NULL`이라 코드만 되돌리면 이전 홈 화면에서 오류가 나기 때문.
- `frontend/.dockerignore`: 신규 생성. Windows에서 설치한 `node_modules`가 Linux 이미지에 덮어써지지 않게 제외.
- `frontend/Dockerfile`, `gateway/Dockerfile`: `npm install` → `npm ci`. `package-lock.json`에 고정된 버전을 배포 이미지에도 설치하기 위함.
- `frontend/components/ReviewForm.tsx`: 리뷰 등록 실패 시 서버의 영어 오류 대신 상태 코드별 한국어 안내 표시.

### KoELECTRA 4개 라벨 파인튜닝 준비

- `python-inference/training/train_01.csv`: 신규 생성. 학습용 합성 리뷰 400건(라벨별 100건). 정답은 AI가 붙인 초안이며 사람의 검수 전임. 현재 KoELECTRA는 긍정·부정만 답할 수 있어 혼합·중립을 학습시키기 위함. 평가용 문장과 글자 유사도를 비교해 비슷한 문장은 교체함.
- `python-inference/training/train_01_retest.csv`: 신규 생성. 초안 정답을 가린 무작위 50건. 사람이 직접 판정해 초안의 라벨 품질을 확인하기 위함.
- `python-inference/training/train_01_retest.csv`: 50건 직접 판정 완료. 초안과 48건 일치(96%). 답이 갈린 2건은 학습에서 제외.
- `python-inference/scripts/finetune_koelectra.py`, `tests/test_finetune_koelectra.py`: 신규 생성. 출력을 4개 라벨로 바꿔 학습하고 개선용 100건으로 기존 모델과 비교. 새 라이브러리는 추가하지 않음.
- `docs/FINETUNING_EXPERIMENT.md`: 신규 생성. 결과를 보기 전에 학습 설정과 다음 단계로 넘어가는 조건을 기록.
- 1차 결과(시드 3개): 기존 45건 → 74, 84, 25건, 평균 61건. 시드 하나가 학습에 실패해 미리 정한 "평균 20건 이상 증가" 조건을 만족하지 못함. 운영 모델은 바꾸지 않음. 상세 결과는 `python-inference/training/finetune_dev_report.json`.

## 2026-12-30

### AI 분석 결과 안내 추가

- `frontend/components/ReviewNotes.tsx`: 감성 라벨이 AI의 분석 결과이며 실제 의미와 다를 수 있다는 안내 `AiNotice` 추가. 라벨이 항상 맞는 것으로 받아들이지 않게 하기 위함.
- `frontend/components/ProductReviewSection.tsx`, `frontend/app/me/page.tsx`: 리뷰 목록 위에 안내 표시.

### Gemini 지시문을 라벨 기준과 일치하도록 수정

- 분석(개선용 100건): Gemini 오답 14건 중 8건은 결론이 뚜렷한 긍정·부정 리뷰를 혼합으로 판정함. 90% 기준의 오답 약 17건 중 12건은 KoELECTRA 확신도가 90% 이상이라 Gemini에 전달되지 않은 중립·혼합 리뷰임.
- `python-inference/agent/agent_runner.py`: 라벨 기준 문서의 판정 순서(평가 유무, 최종 결론, 장단점 공존)를 지시문에 반영. 이전 지시문에는 최종 결론을 우선하는 규칙이 없었음. 예문은 평가 데이터에 없는 문장을 새로 작성함.
- 1차 측정(개선용 100건, 1회): 90% 기준 83건 → 82건, 전부 호출 86건 → 89건. 긍정·부정을 혼합으로 판정한 오답은 8건 → 0건으로 줄었지만, 혼합을 긍정·부정으로 판정한 오답이 1건 → 6건으로 늘어남.
- 2차 수정: 단점이 크다는 이유로 적혀 있지 않은 결론을 추측하지 않도록 지시문 보완.
- 2차 측정(개선용 100건, 1회): 90% 기준 84건, 95% 기준 91건, 전부 호출 93건. 긍정·부정을 혼합으로 판정한 오답 0건, 혼합을 긍정·부정으로 판정한 오답 4건. 미리 정한 채택 조건 4개 중 마지막 조건(3건 이하)은 충족하지 못함. 추가 수정 없이 세 지시문을 비교해 정답 수가 가장 많은 2차 지시문을 선택.

### Gemini 호출 기준을 95%로 변경

- `python-inference/main.py`: 호출 기준 90% → 95%. 개선용 100건에서 호출 13건이 늘고 7건을 더 맞힘. 98%는 호출 19건이 더 늘지만 정답 수가 같음.
- `frontend/components/ReviewNotes.tsx`: 저신뢰 안내 기준도 95%로 변경.
- `python-inference/tests/test_main.py`: 경계값 테스트를 95%로 변경.
- `README.md`, `docs/PORTFOLIO_SUMMARY.md`: 새 측정 결과와 최종 성능 재측정 필요성 기록. 기존 72%는 이전 지시문과 90% 기준의 점수임.
- 2차 측정의 실패 원인(GitHub 로그): 503은 11번 발생해 9번은 재시도로 성공. 최종 실패는 504 12번과 응답 시간 초과 2번이며 429는 없음. 504와 시간 초과는 재시도하면 대기 시간이 길어지므로 현재 방식(KoELECTRA 라벨 사용)을 유지.

### 새 최종 확인용 문장 100건 추가

- `python-inference/evaluation/labeling/final_01.csv`, `final_02.csv`: 신규 생성. 지시문과 호출 기준을 바꾼 뒤의 성능을 처음 보는 리뷰로 재기 위한 합성 문장. 정답은 직접 판정 완료(긍정 24, 부정 25, 혼합 23, 중립 28). 기준과 다시 비교해 바꾼 6건은 메모에 1차 판정을 남김. 기존 평가 200건과 섞이지 않도록 파일 이름을 구분함.
- `python-inference/scripts/evaluate_labeled_reviews.py`: `--final` 추가. 같은 100건을 이전 방식(최초 지시문, 90%)과 현재 방식(2차 지시문, 95%)으로 채점. Gemini가 실패하면 서비스처럼 KoELECTRA 라벨을 사용.
- `.github/workflows/eval-harness-agent.yml`: `dataset`에 `final-100-run-once` 추가. 한 번만 실행하고 결과를 보고 정답이나 지시문을 바꾸지 않음.
- `python-inference/tests/test_evaluate_labeled_reviews.py`: 기존 평가 문장과 겹치지 않는지, 방식별 호출 기준과 실패 처리가 맞는지 확인하는 테스트 추가.

### 최종 측정 결과에 따라 이전 방식으로 복원

- 결과(새 최종 확인용 100건, 1회): 이전 방식(최초 지시문, 90%) 76건, 개선안(수정 지시문, 95%) 75건, KoELECTRA 단독 42건. Gemini 실패는 각각 53건 중 6건, 65건 중 18건.
- 측정 전에 정한 "이전 방식보다 높지 않으면 되돌린다"는 조건에 따라 복원. 공식 점수는 76건.
- `python-inference/agent/agent_runner.py`, `python-inference/main.py`, `python-inference/tests/test_main.py`, `frontend/components/ReviewNotes.tsx`: 최초 지시문과 90% 기준으로 복원. AI 안내 문구는 유지.
- `python-inference/scripts/evaluate_labeled_reviews.py`, `python-inference/tests/test_evaluate_labeled_reviews.py`, `.github/workflows/eval-harness-agent.yml`: 측정이 끝난 `--final` 비교 기능 제거. 코드는 커밋 `26ab976`에 남아 있음.
- `README.md`, `docs/PORTFOLIO_SUMMARY.md`: 새 공식 점수와 채택하지 않은 개선안 기록.

## 2026-12-29

### 배포 전 검토에서 찾은 예외 처리 문제 수정

- `python-inference/main.py`: MLflow 기록이 실패해도 판정 결과를 정상 반환하고 실패 내용은 로그에 남기도록 수정. 이전에는 디스크 부족 등으로 기록이 실패하면 리뷰 등록까지 실패함.
- `gateway/src/app.ts`: 신규 생성. 요청 본문의 형식 검사와 공통 오류 처리를 한곳에 모음. 형식이 잘못되면 400을 반환하고, 예상하지 못한 오류는 내부 정보 없이 500을 반환하며 상세 내용은 로그에만 남김.
- `gateway/src/server.ts`, `gateway/src/authRoutes.ts`: 리뷰 등록, 회원가입 요청·인증, 로그인 API에 형식 검사 적용. 이전에는 본문이 `null`이거나 글자 대신 숫자가 오면 500을 반환함.
- `python-inference/tests/test_main.py`, `gateway/tests/error-handling.test.ts`: 수정 전에는 실패하고 수정 후에는 통과하는 테스트 추가.

### 배포 전 자동 점검 추가

- `.github/workflows/pre-deploy-checks.yml`: 신규 생성. 게이트웨이 테스트, Docker 이미지 3개의 빌드와 응답 확인, MySQL 8.0 migration 점검을 실행.
- `.github/scripts/check-migrations.sh`: 신규 생성. 001~003이 적용된 DB에 기존 리뷰를 넣고 전체 SQL을 두 번 적용해, 데이터 보존과 재실행 결과가 같은지 확인.
- `.github/workflows/eval-harness.yml`: 평가 전에 Python 단위 테스트 실행.
- `.github/workflows/deploy.yml`: 새 점검까지 통과해야 배포하도록 연결.
- `README.md`: 점검 구성 설명 추가.
- 로컬 검증: 임시 MySQL 8.4.13에서 점검 통과. 일부러 재실행이 불가능한 SQL을 넣으면 실패하는 것도 확인.
- GitHub Actions 검증: Docker 이미지 3개와 MySQL 8.0 migration을 포함한 모든 점검 통과.

### 포트폴리오 요약 문서 추가

- `docs/PORTFOLIO_SUMMARY.md`: 신규 생성. 핵심 성과와 문제·판단·결과를 한 페이지로 정리.
- `README.md`: 맨 위에 요약 문서 링크 추가.

### 리뷰 필터 보완과 미사용 파일 삭제

- `frontend/components/ProductReviewSection.tsx`: 혼합·중립 필터 추가. 기존에는 두 라벨의 리뷰를 전체보기에서만 볼 수 있었음.
- `frontend/app/globals.css`: 좁은 화면에서 필터 버튼이 다음 줄로 넘어가도록 수정.
- `frontend/lib/fragranceProfile.ts`: 사용처가 없어 삭제. `docs/FRAGRANCE_CATALOG.md`에 반영.

## 2026-12-28

### 감성 평가 데이터 200건 판정 완료

- `python-inference/evaluation/labeling/batch_07.csv`: 합성 문장 25건 직접 판정 완료. 기준에 맞춰 바꾼 4건은 메모에 1차 판정을 남김. 누적 200건(긍정·부정·혼합·중립 각 50건). 아직 자동 평가에는 사용하지 않음.

### 기존 평가 데이터 3건 라벨 수정과 기준 점수 재측정

- `python-inference/evaluation/sentiment_eval_reviews.jsonl`: 라벨 기준과 맞지 않던 3건 수정. `eval-008` 긍정 → 중립, `eval-023` 혼합 → 긍정, `eval-030` 혼합 → 부정. 이전 라벨과 이유는 `note`에 남김. `aspects`와 `category`는 변경하지 않음. `sentiment_eval_representative_12.jsonl`의 `eval-023`도 동일하게 수정.
- `python-inference/evaluation/baseline.json`: 수정한 라벨로 재측정한 값으로 갱신. 전체 정확도 0.60 → 0.525, 긍정·부정 정확도 1.0 → 0.905, 절 정규화 실험의 혼합 recall 0.30 → 0.25, 잘못된 혼합 판정 0 → 1건, 회귀 0 → 1건. 모델과 코드는 변경하지 않았고 정답만 바뀐 결과.
- 문장 분리 규칙이 `eval-023`, `eval-030`을 혼합으로 판정해 오답이 됨. 규칙은 200건 측정 후 결정하기로 하고 유지.
- `README.md`, `docs/SENTITRACK_SENTIMENT_LABEL_POLICY.md`: 수정 전후 수치와 재검토 결과 반영. 수정한 라벨로 계산한 Gemini 포함 정확도는 0.70(28/40)이며 재호출한 결과는 아님.
- 검증(Python 3.11, CI와 같은 고정 버전): 이전 라벨로 실행하면 이전 기준 점수가 그대로 재현됨. 새 기준 점수로 회귀 검사 7개, pytest 209개 통과.
- `.gitignore`: 로컬 평가용 Python 가상환경 `.venv/` 제외.

### 직접 판정한 200건을 나눠 개선용 100건 측정

- `python-inference/evaluation/labeling/holdout_ids.txt`: 최종 확인용 100건의 번호를 고정. 네 라벨 각 25건이며, 중간 측정에 이미 사용한 1·2번 묶음은 제외하고 3~7번 묶음에서만 무작위로 선택. 나머지 100건은 개선용.
- `python-inference/scripts/evaluate_labeled_reviews.py`: 실제 `/predict`로 측정하고, 문장 분리 규칙의 영향과 확신도 기준별 Gemini 전달 건수를 계산. 기본은 개선용이며 `--holdout`을 붙여야 최종 확인용을 측정.
- `python-inference/tests/test_evaluate_labeled_reviews.py`: 두 묶음이 겹치지 않고 라벨이 균형인지, 확신도 기준별 집계가 맞는지 확인하는 테스트 추가.
- 결과(개선용 100건, KoELECTRA 단독): 43건 정답. 긍정 20/25, 부정 19/25, 혼합 4/25, 중립 0/25.
- 문장 분리 규칙은 4건을 맞게, 6건을 틀리게 바꿈. 규칙이 없으면 45건 정답.
- 현재 기준(확신도 70% 미만)으로는 오답 57건 중 15건만 Gemini로 전달됨. 90% 미만으로 올리면 50건을 전달해 오답 39건이 포함됨. Gemini의 실제 정답 수는 미측정.
- 최종 확인용 100건은 측정하지 않음. pytest 211개 통과.

### 개선용 100건의 Gemini 호출 기준 비교 준비

- `.github/workflows/eval-harness-agent.yml`: 수동 실행 때 평가할 데이터를 고르는 `dataset` 입력 추가. `synthetic-40`은 기존 평가, `labeled-dev-100`은 개선용 100건 측정. 새 파일은 `main`에 병합하기 전까지 수동 실행할 수 없어, 이미 `main`에 있는 워크플로를 확장함. 리뷰별 판정은 artifact로 저장.
- `python-inference/scripts/evaluate_labeled_reviews.py`: `--agent-all` 추가. 100건을 모두 Gemini로 보내고 실패한 리뷰만 한 번 더 시도한 뒤, 저장한 판정으로 호출 기준별 점수를 계산. 최종 확인용 데이터와는 함께 쓸 수 없음.
- `python-inference/agent/agent_runner.py`: Gemini 지시문의 "70% 기준"을 "기준"으로 변경. 기준보다 확신도가 높은 리뷰도 보내 비교하므로 특정 숫자를 제거함. 실제 서비스의 호출 기준 70%는 변경하지 않음.
- 검증: pytest 213개 통과. 실제 KoELECTRA와 가짜 Gemini로 전체 흐름 확인(100건 호출, 실패 10건만 재시도, 요약 생성), 키가 없으면 exit 1. GitHub Actions 실행과 실제 Gemini 호출은 미검증.

### Gemini 호출 기준을 90%로 올리고 문장 분리 규칙 제거

- 근거(개선용 100건, GitHub Actions 1회 측정, 재시도 후 실패 0건): 이전 방식 57건 정답. 90% 기준은 77건, 규칙까지 제거하면 근사치로 83건. 95% 기준은 호출 13건을 늘려 4건을 더 맞히는 데 그쳐 90%를 선택.
- `python-inference/main.py`: Gemini 호출 기준 70% → 90%. 문장 분리 규칙을 제거해 KoELECTRA는 리뷰 전체를 한 번만 판정. 규칙이 고친 4건은 이제 Gemini가 판정하고, 망가뜨린 6건은 확신도 95% 이상이라 오답으로 남던 문제를 없앰. `experiments`의 실험 코드는 과거 결과 재현을 위해 유지.
- `python-inference/Dockerfile`: 서비스가 더 이상 쓰지 않는 `experiments` 복사 제거.
- `frontend/components/ReviewNotes.tsx`: 저신뢰 안내 기준도 90%로 변경. 과거 리뷰 중 확신도 70~90%인 리뷰에도 안내가 표시됨.
- `python-inference/scripts/evaluate_labeled_reviews.py`, `evaluate_predict_endpoint.py`: 규칙 비교 항목을 제거하고 서비스의 호출 기준을 직접 참조.
- `python-inference/evaluation/baseline.json`: KoELECTRA 단독 40건 정확도 0.525 → 0.50, 긍정·부정 정확도 0.905 → 0.952. 혼합 2건을 놓치는 대신 1건을 바로잡은 결과.
- `README.md`: 현재 방식과 기준별 측정 결과 추가. Gemini가 실패하면 혼합·중립을 판정하지 못하는 한계 기록.
- 검증: pytest 213개, 회귀 검사 7개, frontend 타입 검사 통과. 실제 KoELECTRA와 가짜 Gemini로 개선용 100건 중 90% 미만인 50건만 호출되는 것을 확인. `experiments` 없이 서버 코드가 import됨. 실제 Gemini를 포함한 새 방식의 점수, Docker 빌드, 운영 배포는 미검증.

### 최종 확인용 100건 측정 준비

- `.github/workflows/eval-harness-agent.yml`: `dataset`에 `holdout-100-run-once` 추가. 서비스와 같은 `/predict`로 확신도 90% 미만만 재시도 없이 Gemini에 보내 채점. 결과를 보고 기준이나 지시문을 다시 조정하지 않는 것이 원칙.
- `python-inference/scripts/evaluate_labeled_reviews.py`: `--holdout`에 최종 라벨 기준 점수와 요약 추가. 키가 없으면 측정하지 않고 종료. 조정에 쓰일 수 있는 호출 기준별 표는 개선용에서만 출력.
- 검증: 개선용 데이터와 가짜 Gemini를 넣어 `--holdout` 경로 확인, pytest 213개 통과. 최종 확인용 데이터는 아직 측정하지 않음.

### 최종 확인용 100건 측정 결과 기록

- `README.md`: 서비스와 같은 방식으로 1회 측정한 결과 반영(GitHub Actions). 정답 72건, KoELECTRA 단독 42건. Gemini 호출 54건 중 6건 실패, 고친 건수 32건, 망가뜨린 건수 2건.
- 라벨별 정답: 긍정 22/25, 부정 22/25, 혼합 16/25, 중립 12/25.
- 개선용 100건의 근사치 83건보다 11건 낮음. 개선용은 호출 기준을 고를 때 사용했고 실패한 호출도 다시 시도했으므로, 최종 성능은 72건을 사용.
- 실패 6건은 실행 로그에서 모두 `ServerError 503`(Google 서버의 일시적 이용 불가)으로 확인. 호출 한도 초과(429)나 시간 초과는 없었음. 재시도 추가 여부는 미정.
- 이 결과를 보고 기준이나 지시문을 조정하지 않음.

### Gemini 503 오류 재시도 추가

- `python-inference/agent/agent_runner.py`: 503일 때만 1초 뒤 한 번 재시도. 최종 확인용 측정에서 실패한 6건이 모두 503이었기 때문. 429, 시간 초과, 응답 형식 오류는 바로 KoELECTRA 결과를 사용. SDK의 `retry_options`는 시간 초과까지 재시도해 대기가 길어지므로 사용하지 않음.
- `python-inference/scripts/evaluate_labeled_reviews.py`: 요약의 재시도 설명 수정.
- `README.md`: 재시도 조건과 최대 대기 시간 반영. 0.72는 재시도 추가 전 점수임을 명시.
- 검증: pytest 215개 통과. 실제 SDK와 로컬 가짜 서버로 503 후 성공, 503 연속 실패, 429와 시간 초과의 재시도 없음 확인. 실제 Gemini의 503에서 성공하는 비율은 미측정.

## 2026-12-24

### 저신뢰 리뷰 Gemini 재판정을 최종 라벨·DB·화면까지 연결

- `python-inference/main.py`, `agent/schema.py`: Gemini 판정이 성공하면 최종 `label`로 사용. 응답에 `koelectra_label`, `decision_source`, `input_truncated` 추가, 중복되는 `agent_label` 제거. 키가 없으면 호출하지 않고 `KOELECTRA`, 호출이 실패하면 `KOELECTRA_FALLBACK`으로 구분.
- `python-inference/agent/agent_runner.py`: 종료 절차에 들어간 `gemini-2.5-flash`를 `gemini-3.5-flash-lite`로 변경. 재시도를 없애고 제한 시간을 20초에서 10초로 줄여 최대 대기를 약 94초에서 약 10초로 단축(연결·읽기 단계별 제한이라 엄격한 상한은 아님). 실패 시 예외 종류와 상태 코드만 로그에 기록. Gemini 3 계열 권장에 따라 `temperature=0` 제거.
- `python-inference/main.py`, `experiments/clause_sentiment.py`: 512토큰을 넘는 입력이 내부 오류를 숨기고 `NEGATIVE`, 확신도 0으로 반환되던 문제 수정. 전체 문장과 절별 예측에 절단을 적용하고, 추론 실패는 HTTP 500으로 처리.
- `python-inference/scripts/evaluate_predict_endpoint.py`, `summarize_agent_run.py`: KoELECTRA 단독 정확도와 최종 정확도를 새 응답 필드로 구분하고 호출 실패 건수 추가. `baseline.json`은 변경하지 않음.
- `gateway/migrations/006_add_review_decision.sql`: 판정 전 라벨, 판정 경로, 판정 이유, 절단 여부 컬럼 추가. 기존 리뷰는 과거 경로를 알 수 없어 `NULL` 유지. `migrate-catalog.mjs`의 적용 목록에도 추가.
- `gateway/src/reviewDto.ts`, `server.ts`: 새 필드를 저장하고 상품·내 리뷰·등록 응답에 전달.
- `frontend`: `NEUTRAL` 표시, Gemini 재판정·실패·절단 안내(`ReviewNotes.tsx`), 확신도를 KoELECTRA 값으로 명시. 한국어 모델을 영어 전용으로 안내하던 문구 수정, 리뷰가 Google로 전송될 수 있다는 안내 추가.
- `docker-compose.prod.yml`, `deploy.yml`: `GEMINI_API_KEY`를 추론 컨테이너까지 전달. 없어도 배포와 서비스는 동작.
- 검증: pytest 209개, gateway 13개, gateway/frontend build, 회귀 검사 7개 통과. KoELECTRA 단독 정확도 0.60, 키가 없는 실행의 최종 정확도 0.60.
- 검증(임시 MySQL 8.4, 실제 KoELECTRA, 가짜 Gemini 서버): migration 001~006 3회 반복 적용과 기존 리뷰 보존, 고신뢰·재판정·429·응답 지연·긴 입력의 등록부터 화면까지 확인. 응답 지연 시 등록에 11.7초 소요. 추론 서버 중단 시 502를 반환하고 저장하지 않음.
- 미측정·미검증: 실제 Gemini 호출과 정확도, 운영과 같은 MySQL 8.0, 운영 배포, 모바일 화면. 새 `NEUTRAL` 리뷰가 저장된 뒤 프론트엔드만 이전 버전으로 되돌리면 상품 페이지 오류 가능.

### Gemini 재판정 실제 측정 결과 기록

- `README.md`: `gemini-3.5-flash-lite` 측정 결과 반영. 커밋 `3fa4880`을 GitHub Actions 수동 평가로 1회 실행(합성 40건): 저신뢰 9건 호출, 실패 0건, correction 7건, regression 0건, 정확도 0.60 → 0.775. 위 항목의 "미측정" 중 실제 Gemini 호출과 정확도는 이 결과로 대체.
- 남은 오답 9건(혼합 4건, 중립 5건)은 모두 confidence 70% 이상이라 재판정 대상이 아니었음. `baseline.json`은 변경하지 않음.

### 감성 평가 데이터 재판정

- `python-inference/evaluation/labeling/batch_01_retest.csv`, `batch_02_retest.csv`: 2일 뒤 같은 사람이 이전 답을 보지 않고 12건을 재판정. 11건 일치(92%). 이 중 2건은 라벨 기준 문서에 예시로 실린 문장이라 완전히 독립적인 확인은 아님.
- `b01-08`은 혼합에서 중립으로 달라졌으나, 배송과 제품 상태의 평가가 엇갈리면 혼합으로 보는 기존 기준에 따라 원래 라벨 유지.
- `python-inference/evaluation/labeling/batch_05.csv`: 합성 문장 30건 추가 후 직접 판정 완료. 기준에 맞춰 바꾼 4건은 메모에 1차 판정을 남김. 누적 150건.
- `python-inference/evaluation/labeling/batch_06.csv`: 합성 문장 25건 추가 후 직접 판정 완료. 누적 175건. 부족한 혼합과 부정 후보를 늘려 구성했으므로 전체 정확도는 라벨 비율의 영향을 받음.
- `python-inference/evaluation/labeling/batch_07.csv`: 직접 판정할 합성 문장 25건 추가. 짧고 애매한 표현의 비중을 높임. 판정 전.

## 2026-12-22

- `.github/workflows/deploy.yml`: 앱 컨테이너를 먼저 교체한 뒤 migration을 실행하던 순서를 DB 준비 → migration → 앱 교체로 변경. 새 API가 아직 없는 컬럼을 조회하는 문제를 막고, migration 실패 시 기존 앱을 유지하기 위함.
- `docs/FRAGRANCE_CATALOG.md`: 자동 배포 순서를 반영하고, 005 적용 후 구버전 홈이 가격 NULL 때문에 오류를 낼 수 있다는 제약을 정정.
- 검증: YAML 파싱, bash 문법 검사, 가짜 `docker`로 정상·migration 실패 두 경로의 실행 순서 확인. 실패 시 앱 교체 전에 중단됨. 실제 배포와 MySQL 적용은 미검증.

### 자동 평가(Evaluation Harness) 실패 수정

- `.github/workflows/eval-harness.yml`, `eval-harness-agent.yml`: `MLFLOW_TRACKING_URI=file:///tmp/mlruns` 추가. `main.py`의 기본 경로 `/app/mlruns`는 Docker 이미지용이며, GitHub 실행 환경의 일반 사용자는 `/app`을 만들 수 없어 `import main` 단계에서 종료되는 것으로 판단. 운영 기본값은 변경하지 않음.
- `eval-harness.yml`: PR 없이도 기능 브랜치에서 평가 결과를 확인하도록 `feat/**` push 조건 추가. 배포는 계속 `main` push에서만 실행됨.
- `eval-harness.yml`: 이 워크플로 파일만 바뀌어도 자동 평가가 실행되도록 경로 조건 추가.
- 검증(Windows, Python 3.13, 임시 가상환경): 저장 경로를 만들 수 없게 하면 첫 평가 스크립트가 같은 지점에서 exit 1. 쓸 수 있는 경로에서는 평가 2종과 회귀 검사 7개 통과, pytest 195개 통과. GitHub 로그 원문은 확인하지 못했고 GitHub에서의 재실행은 미검증.
- 남은 문제: `requirements-dev.txt`의 `httpx==0.27.2`가 `google-genai==2.16.0`과 충돌해 개발용 설치가 실패함. 자동 평가는 이 파일을 쓰지 않아 영향 없음.

### Gemini 재판정에 NEUTRAL 추가

- `python-inference/agent/schema.py`, `agent_runner.py`: Gemini가 고를 수 있는 라벨에 `NEUTRAL`을 추가하고 지시문에 판정 기준(사실만 서술, 보통이라는 평가, 판단 보류)을 명시. 기준은 `docs/SENTITRACK_SENTIMENT_LABEL_POLICY.md`를 따름. 기존에는 중립 리뷰를 맞힐 선택지가 없었음.
- `python-inference/tests/test_agent_runner.py`: NEUTRAL 응답 처리, 허용 라벨이 모두 지시문에 있는지 확인하는 테스트 추가.
- `python-inference/requirements-dev.txt`: `google-genai`와 충돌하던 `httpx==0.27.2`를 `0.28.1`로 변경.
- `README.md`: 기록된 Gemini 정확도가 NEUTRAL 추가 전 수치임을 명시.
- `agent_runner.py`, `anthropic_agent_runner.py`: 시스템·사용자 프롬프트와 도구 설명을 한국어로 변경하고 판정 이유도 한국어로 작성하도록 명시. 라벨 코드는 프로그램이 읽는 값이므로 영어 유지. Anthropic 구현의 라벨 목록은 변경하지 않음.
- `experiments/llm_sentiment_prompt.py`는 유지. 버전별로 기록된 과거 평가 결과의 재현 기준이고, 캐시가 문구가 아닌 버전 이름으로 구분되어 같은 버전에서 문구만 바꾸면 이전 답을 재사용할 수 있음.
- DB 저장과 화면은 변경하지 않음. API 키가 없어 실제 Gemini 정확도는 미측정.

### 평가 데이터 확대 준비

- `docs/SENTITRACK_SENTIMENT_LABEL_POLICY.md`: 판정 순서, 헷갈리는 경우, 일관성 확인 방법 추가. 새 기준과 충돌하던 `MIXED` 예시 1개를 제거하고 기존 평가 데이터 3건을 재검토 대상으로 기록. 기존 라벨과 기준 점수는 변경하지 않음.
- `python-inference/evaluation/labeling/batch_01.csv`: 직접 판정할 합성 문장 30건 추가 후 직접 판정 완료. 기준에 맞춰 바꾼 답은 메모에 1차 판정을 남김.
- `python-inference/evaluation/labeling/batch_02.csv`: 합성 문장 30건 추가 후 직접 판정 완료. 누적 60건. 아직 자동 평가에는 사용하지 않음.
- 중간 측정(60건): 현재 서비스 방식 28건, KoELECTRA 단독 30건 정답. 중립 15건은 모두 오답이며, 문장 분리 규칙은 혼합 3건을 추가로 맞힌 대신 긍정·부정 5건을 틀리게 바꿈. 200건 확보 후 재확인 예정이며 코드는 변경하지 않음.
- `python-inference/evaluation/labeling/batch_03.csv`: 합성 문장 30건 추가 후 직접 판정 완료. 누적 90건.
- `python-inference/evaluation/labeling/batch_04.csv`: 합성 문장 30건 추가 후 직접 판정 완료. 누적 120건.
- `python-inference/scripts/labeling.py`, `tests/test_labeling.py`: 누락·오타·중복 점검, 재판정 표본 추출, 일치율 계산 추가.

### 평가 통과 후 배포

- `.github/workflows/deploy.yml`: `eval-harness.yml`을 먼저 호출하고 `needs: evaluate`로 연결. 평가가 실패하면 이미지 빌드·DB migration·서버 배포를 시작하지 않음.
- `.github/workflows/eval-harness.yml`: 다른 워크플로에서 호출할 수 있게 `workflow_call` 추가. `main` push에서는 배포가 평가를 호출하므로 중복 실행을 막기 위해 직접 실행 조건에서 `main` 제외.
- `README.md`: 변경된 실행 조건 반영.
- 검증: YAML 구조와 작업 의존 관계 확인. 실제 배포 차단은 `main` 실행 전까지 미검증.

### 운영 서버 표기 정정

- `README.md`: 과거 EC2로 적혀 있던 배포 구조 설명을 현재 운영 환경인 OCI로 정정.

## 2026-12-18

- `gateway/scripts/audit-catalog.mjs`, `package.json`: DB 없이 계열·특징·브랜드·교차 후보·중복 후보·미확인 값을 집계하는 `catalog:audit` 추가. `--write`로 문서 생성, `--check`로 원본과 일치 검사.
- `docs/FRAGRANCE_COVERAGE.md`, `FRAGRANCE_AUDIT.md`: 30종 분포 및 판단, 재검토할 편집 근거, 코드 흐름·면접 설명 자료 기록. 99개 계열 AND 특징 조합 중 53개가 빈 후보이며 특징 미부여는 6종. 원본 제품 태그는 임의 변경하지 않음.
- `gateway/scripts/catalog.mjs`, `gateway/tests/`: 편집 분류 방식 누락·오표기 차단과 집계/중복/미상 처리 테스트 추가. 전체 테스트 11개, gateway build, catalog:check, 집계 문서 일치 검사 통과. frontend·추론 코드는 이번에 변경하지 않아 해당 빌드/평가 재실행하지 않음.
- `docs/RECOMMENDATION_PLAN.md`, `FRAGRANCE_CATALOG.md`: 로컬 점검 완료와 다음 추천 규칙 구현 단계 반영. 공식 페이지 재조회·DB 통합·실사용 추천 검증은 미수행.

- 로컬 환경 제약에 따라 DB·Docker 준비를 보류하고 `docs/RECOMMENDATION_PLAN.md`에 카탈로그 품질 → 추천 순수 함수 → 화면 → DB 통합 → AI 추출 순서를 기록했다.
- `.gitignore`에 `.local/`을 추가했다. 공식 MySQL ZIP 다운로드까지 진행했으며 설치·실행·DB 적용은 하지 않았다.
- 이번 변경은 계획과 로컬 산출물 제외 설정이다. 신규 DB/로그인/리뷰 회귀 검증은 아직 실행하지 않았다.

## 2026-12-17

### 실제 향수 30종과 향 탐색 화면

- `gateway/catalog/fragrances.json`: 3개 브랜드 공식 제품 페이지를 확인한 30종, 농도·주요 노트·출처·확인일·편집 분류 근거 기록.
- `gateway/migrations/004_add_fragrance_catalog.sql`, `005_seed_verified_fragrances.sql`: 기존 상품·리뷰 ID 보존, 고유 키 기반 신규 카탈로그와 nullable 가격. 원본 JSON에서 seed 생성.
- `gateway/scripts/catalog.mjs`, `migrate-catalog.mjs`, `preview-catalog.mjs`: 데이터/seed 검증·생성, 명시적 DB 적용, DB 없는 읽기 전용 UI fixture.
- `gateway/src/productDto.ts`, `server.ts`, `frontend/lib/types.ts`: 상품 프로필 API 계약, 실제 카탈로그 목록과 기존 샘플 상세 분리, 가격 응답 제거.
- `ProductCard.tsx`, `FragranceExplorer.tsx`, `fragranceFilter.ts`, 홈·상세·Hero·CSS·색상·메타데이터: 가격 대신 한국어 향 정보, 브랜드/농도, 노트, 공식 출처, 검색·계열/특징 교차 필터, 빈 결과 초기화.
- `gateway/tests/fragrance-catalog.test.ts`, `package.json`: 관련 검증 8개 추가 및 통과. frontend/gateway build 통과. fixture 홈·상세 2건 HTTP 확인.
- `.gitignore`: 작업용 npm cache 제외. `docs/FRAGRANCE_CATALOG.md`, `FRAGRANCE_SOURCES.md`에 적용 절차와 출처, 제약 기록. 추천 계획에 후속 결정 반영.
- 미검증: 실제 MySQL 적용/재실행, 로그인·리뷰 저장 회귀, 시각적/모바일 브라우저 검증. 운영 DB·배포 변경 없음.

### 추천 확장 착수 정리

- `docs/RECOMMENDATION_PLAN.md` 추가: 현재 코드의 추천 기능 부재, 향 프로필 데이터 분리, agent 결과 미저장 등 확인 사항과 단계별 구현 범위·완료 기준 정리.
- 코드와 로컬 실행 도구를 정적으로 조사했다. 기능 코드·DB·의존성은 변경하지 않았으며 빌드·테스트·운영 검증은 수행하지 않았다.

---

## 2026-08-02

### 변경 사항 (저신뢰 리뷰 재분석 에이전트 통합 - 1단계)

- `python-inference/agent/` — 신규 디렉토리
  - `schema.py` — `ReviewInput`(text/koelectra_label/koelectra_confidence), `AgentDecision`(label: POSITIVE\|NEGATIVE\|MIXED, reasoning) Pydantic 모델 신규 정의
  - `agent_runner.py` — `run_agent()` 신규 정의. Anthropic Messages API를 `classify_sentiment` tool을 `tool_choice`로 강제해 구조화된 라벨/근거를 받는 단일 호출로 사용(멀티턴 tool-use 루프 아님 — 분류 1건짜리 결정이라 그럴 필요가 없음). 모델은 `claude-opus-5` 고정. `ANTHROPIC_API_KEY`가 환경변수에 없으면 클라이언트 생성 자체를 시도하지 않고 즉시 `None` 반환(서버가 죽지 않도록). 재시도는 Anthropic SDK 내장 `max_retries=3`(지수 백오프 포함)에 위임 — 별도 재시도 루프를 직접 구현하지 않음. API 예외, 응답에 `tool_use` 블록이 없는 경우, `AgentDecision` 검증 실패 등 모든 실패 경로에서 예외를 던지지 않고 `None`을 반환해 호출부가 기존 라벨로 안전하게 폴백하도록 함
- `python-inference/main.py` — `PredictResponse`에 `agent_label`/`agent_reasoning`(둘 다 `str | None = None`) 필드 추가. 기존 필드(`label`/`score`/`is_low_confidence`/`model_version`/`latency_ms`)는 값과 의미 모두 무변경. `predict()`가 `is_low_confidence=True`일 때만 `run_agent()`를 호출하고, 성공 시 `agent_label`/`agent_reasoning`을 응답에 별도 필드로 추가(기존 `label`은 그대로 유지, 에이전트 결과로 덮어쓰지 않음). MLflow에 `agent_invoked`/`agent_label`/`agent_reasoning`(성공 시) 태그·파라미터 추가
- `python-inference/Dockerfile` — `COPY agent ./agent` 추가. 이전에 `experiments/`를 빠뜨려 배포 시 `ModuleNotFoundError`로 컨테이너가 죽었던 것과 동일한 실수를 이번에 미리 방지(같은 실수를 반복하지 않기 위해 확인 후 추가)
- `python-inference/requirements.txt` — `anthropic==0.120.2` 추가
- `python-inference/tests/test_agent_runner.py` — 신규 파일. API 키 없을 때 skip, mock tool_use 응답 파싱, 강제 tool_choice/모델 확인, API 예외 시 `None` 반환, `tool_use` 블록 없을 때 `None` 반환, 잘못된 라벨 값일 때 `None` 반환 등 7개 테스트
- `python-inference/tests/test_main.py` — 저신뢰 + API 키 없음(안전 skip), 저신뢰 + 에이전트 호출 성공(응답 필드 확인, 기존 필드 불변 확인), 고신뢰일 때 에이전트 미호출(`run_agent` 호출 안 됨 확인), 에이전트 실패 시 기존 라벨 폴백 등 4개 테스트 추가. 기존 `is_low_confidence` 관련 테스트에도 `ANTHROPIC_API_KEY` 부재를 명시적으로 monkeypatch해 환경에 실제 키가 있고 없고에 관계없이 항상 같은 결과가 나오도록 보강
- `python-inference/scripts/evaluate_predict_endpoint.py` — 각 예측 행에 `agent_invoked`/`agent_label`/`agent_reasoning`/`effective_label`(에이전트 라벨이 있으면 그것, 없으면 기존 koelectra 라벨)/`effective_is_correct` 필드 추가. 리포트에 `agent` 블록 신설: `agent_invoked_count`, `agent_correction_count`/`agent_regression_count`(에이전트 개입으로 정답이 바뀐/틀려진 건수와 사례), `effective_overall_accuracy_4class`/`effective_positive_negative_accuracy`(에이전트 반영 시 정확도), `accuracy_delta_4class`(기존 대비 변화량). `metadata.anthropic_api_key_configured`로 이번 실행이 실제 에이전트 호출을 포함했는지 명시
- 전체 테스트: `186 passed`(기존 175 + 신규 11)

### 실행 결과 및 남은 제약

- 이 환경(로컬 개발/평가 세션)에는 `ANTHROPIC_API_KEY`가 설정돼 있지 않음 — `scripts/evaluate_predict_endpoint.py` 실행 결과 `anthropic_api_key_configured: false`, `agent_invoked_count: 0`으로 정직하게 기록됨(가짜 수치로 채우지 않음). 저신뢰 리뷰는 40건 중 9건(`low_confidence_count: 9`)으로 확인 — 에이전트 자격 증명이 준비되면 이 스크립트를 그대로 재실행해 실제 개입 전/후 정확도를 비교할 수 있음
- `/predict` 응답 스키마(`agent_label`/`agent_reasoning`)와 MLflow 로깅은 실제 모델(KoELECTRA) 기준으로 재실행 검증 완료 — 저신뢰(`is_low_confidence=True`) 시에만 호출되고, 고신뢰 시 `run_agent`가 아예 호출되지 않음을 mock으로 확인. 실제 Anthropic API 응답 파싱(tool_use 블록 추출, `strict: true` 스키마 검증)은 mock 클라이언트로만 검증했고 실제 API 호출은 이번 세션에서 실행하지 못함(자격 증명 없음)
- `docker-compose.yml`(로컬 개발용)의 `inference` 서비스에는 현재 `ANTHROPIC_API_KEY` 환경변수 전달이 배선되어 있지 않음 — 로컬에서 `uvicorn`을 직접 실행할 때는 셸의 환경변수를 그대로 상속받아 동작하지만, `docker compose up`으로 띄운 컨테이너 안에서는 키가 전달되지 않아 에이전트 경로가 항상 안전하게 skip됨. 실제 배포 환경(`docker-compose.prod.yml`)에서 이 기능을 쓰려면 `environment`/`env_file`로 `ANTHROPIC_API_KEY`를 전달하는 배선이 별도로 필요 — 이번 단계는 gateway/frontend와 마찬가지로 docker-compose도 건드리지 않았으므로 다음 단계 과제로 남김
- gateway/frontend는 이번 단계에서 변경하지 않음 — `agent_label`/`agent_reasoning`은 `/predict` 응답에는 존재하지만 gateway가 아직 읽지 않아 DB 저장이나 프론트 표시로 이어지지 않음

### 변경 사항 (절 정규화가 대조 문장의 확신에 찬 라벨을 뒤집는 오분류 수정 - RAW/정규화 상충 안전장치)

- `python-inference/experiments/clause_sentiment.py` — `analyze_clause_sentiment()`의 절별 예측 단계에서 정규화된 절 텍스트뿐 아니라 원문(RAW) 절 텍스트도 함께 예측하도록 변경. 신규 헬퍼 `_select_clause_prediction()`을 추가해, 정규화가 실제로 적용됐고(원문과 정규화 텍스트가 다름) RAW 예측과 정규화 예측의 라벨이 다르며 RAW 예측 confidence가 `DEFAULT_CONFIDENCE_THRESHOLD`(0.7) 이상으로 확신에 찬 경우에만 RAW 예측을 최종값으로 채택. 그 외(라벨 동일 또는 RAW confidence 낮음)에는 기존처럼 정규화 예측을 사용
- 각 절 결과에 `raw_text_prediction`(원문 절 예측 label/confidence), `normalized_text_prediction`(정규화 절 예측 label/confidence), `prediction_source`(`RAW_OVERRIDE`/`NORMALIZED`/`NO_NORMALIZATION`) 3개 필드를 추가해 이후 회귀 재발 시 어떤 예측이 채택됐는지 추적 가능하도록 함. `combine_clause_predictions()` 자체는 변경 없음 — 안전장치는 그 앞단(절별 예측 선택 단계)에만 적용
- `python-inference/main.py` — `PredictResponse`에 `is_low_confidence: bool` 필드 추가, `DEFAULT_CONFIDENCE_THRESHOLD`(0.7) 기준으로 단일 라벨/MIXED 응답 경로 구분 없이 응답에 실리는 `confidence_score` 하나만으로 일관 계산. MLflow 로깅에 `is_low_confidence`/`raw_override_applied` 태그와 절별 예측 상세(`clause_predictions.json`, `mlflow.log_dict`)를 추가해 향후 오분류 추적 시 어떤 절이 어떤 근거로 선택됐는지 재현 가능하도록 함
- `python-inference/scripts/evaluate_clause_normalization.py` — 기존 `regression_count`는 원문 전체 baseline 대비로만 회귀를 측정해, RAW(정규화 없이 절 분리만 한) 결과가 이미 정답이었는데 정규화가 그것을 다시 틀리게 만드는 경우(이번 버그의 실제 원인)를 놓치고 있었음. `apply_regression_vs_raw_clause_split()`을 추가해 RAW 전략의 채점 결과를 기준으로 하는 별도 축 `regression_vs_raw_clause_split_count`/`regressions_vs_raw_clause_split`를 도입하고, `strategy_comparison`의 `pass_criteria`에도 참고 지표로 포함(기존 판정 결과는 변경하지 않음 — SIMPLE_DECLARATIVE/HANGUL_AWARE_DECLARATIVE는 이미 다른 기준에서 미달 상태였음)
- `python-inference/tests/test_clause_sentiment.py`, `test_main.py` — RAW override가 트리거되는 경우(eval-030 패턴 재현)와 트리거되지 않아야 하는 경우(RAW confidence가 임계값 미만), `prediction_source` 필드 값, `/predict` 엔드포인트의 `is_low_confidence`가 단일 라벨·MIXED 경로 모두에서 정확히 계산되는지 검증하는 테스트 6개 추가
- `python-inference/tests/conftest.py` — `client_with_model` fixture에 `mlflow.log_dict` patch 추가(신규 클로징 로그 호출이 테스트 중 실제 파일 시스템에 쓰지 않도록)
- 전체 테스트: `175 passed`(기존 171 + 신규 6, 기존 저신뢰도 관련 테스트 정리로 순증 4)

### 원인 및 검증

- 진단 결과(같은 날 별도 대화에서 확인): `clause_normalization.py`의 `SIMPLE_DECLARATIVE` 정규화가 `"선물 받은 사람은 좋아했지만"` 같은 대조 연결어미 절을 `"선물 받은 사람은 좋아했다."`로 바꾸면, 그 절에 대한 KoELECTRA 예측 자체가 NEGATIVE(0.9206) → POSITIVE(0.5886)로 뒤집힘. 다른 절이 POSITIVE였던 경우 두 절이 모두 POSITIVE가 되어 MIXED로 잡혀야 할 리뷰가 POSITIVE로 오분류됨 (40건 평가셋 `eval-030`, 실제 프로덕션 사례와 동일 패턴)
- 실제 모델(`jaehyeong/koelectra-base-v3-generalized-sentiment-analysis`, revision `370f325c`, 로컬 캐시)로 수정 전/후 재실행해 검증:
  - `scripts/evaluate_predict_endpoint.py`(실제 `/predict` 엔드포인트, 40건): MIXED gold에 대한 오분류 분포가 `POSITIVE:1, NEGATIVE:6, MIXED:3` → `POSITIVE:0, NEGATIVE:6, MIXED:4`로 개선. `eval-030`이 `MIXED`로 정확히 판정됨(`is_low_confidence: true`로 정직하게 표시, confidence는 여전히 50.69%). POSITIVE/NEGATIVE 정확도 1.0 유지(회귀 없음), overall 정확도 `0.575` → `0.6`
  - `scripts/evaluate_clause_normalization.py`(정규화 전략 비교, 40건): 신규 `regression_vs_raw_clause_split_count`가 SIMPLE_DECLARATIVE/HANGUL_AWARE_DECLARATIVE 각각 `1`(=eval-030)임을 확인 — 기존 `regression_count`(둘 다 0)로는 보이지 않던 회귀가 새 지표로 정확히 드러남을 검증
  - `scripts/reproduce_prod_mismatch.py`, `scripts/verify_prod_mismatch_fix.py`(원조 프로덕션 사례 재현): 결과 불변 — `id=2` 사례는 이번 수정 전에도 이미 MIXED로 정확히 판정되고 있었고(0.6702), 이번 안전장치가 그 경로에서 override를 트리거하지 않음을 재확인(회귀 없음)
- `SIMPLE_SUFFIX_RULES`(정규화 규칙 테이블 자체)는 이번 수정에서 건드리지 않음 — 문제는 규칙이 아니라 정규화 이후 라벨이 뒤집혔을 때 이를 무비판적으로 채택하던 것이었음
- gateway/frontend는 이번 단계에서 변경하지 않음. `is_low_confidence` 필드는 `/predict` 응답에는 추가됐지만 gateway가 아직 읽지 않으므로 현재는 무시됨(다음 단계에서 별도 반영 필요)

### 변경 사항 (에이전트 모델명 수정: claude-opus-5 → claude-sonnet-5)

- `python-inference/agent/agent_runner.py` — `MODEL_NAME`을 `"claude-opus-5"`에서 `"claude-sonnet-5"`로 변경
- `tests/test_agent_runner.py`는 하드코딩된 모델 문자열이 아니라 `agent_runner.MODEL_NAME` 상수를 참조해 검증하고 있어 테스트 코드 자체는 수정 불필요 — 7개 테스트 모두 변경 없이 그대로 통과 확인

### 이유


### 변경 사항 (저신뢰 리뷰 에이전트 docker-compose 배선 및 opt-in 문서화 — 실제 API 호출 검증은 보류)

- `docker-compose.yml` — `inference` 서비스에 `environment: ANTHROPIC_API_KEY: ${ANTHROPIC_API_KEY:-}` 추가. 프로젝트 루트의 `.env`(git 추적 제외, `.gitignore`에 이미 `.env` 패턴 존재) 또는 셸 환경변수에서 값을 주입받고, 둘 다 없으면 빈 문자열로 기본값 처리 — `docker compose config`로 검증 시 미설정 상태에서 `ANTHROPIC_API_KEY: ""`로 정상 해석되고 별도 파일 존재를 요구하지 않아 기존 `docker compose up` 흐름을 깨지 않음(gateway처럼 `env_file:`로 특정 `.env` 파일을 필수로 요구하는 방식은 해당 파일이 없는 사용자의 `docker compose up` 자체를 실패시키므로 채택하지 않음)
- `python-inference/agent/agent_runner.py`의 기존 skip 로직(`if not os.environ.get("ANTHROPIC_API_KEY")`)이 완전 미설정뿐 아니라 컨테이너에서 실제로 전달되는 빈 문자열(`""`) 케이스에서도 동일하게 `None`을 반환하며 안전하게 skip하는지 재확인(빈 문자열은 Python에서 falsy이므로 기존 로직 변경 없이 그대로 동작)
- `README.md` — "주요 기능"에 저신뢰 리뷰 재분류가 옵트인(opt-in)이며 `ANTHROPIC_API_KEY` 미설정 시 자동 비활성화됨을 명시. "실행 방법"에 선택적 `ANTHROPIC_API_KEY` 설정 안내 추가. "현재 한계"에 에이전트 아키텍처는 완성·mock 테스트로 검증됐으나 실제 Anthropic API 호출 검증은 비용 승인 대기로 보류 중임을 명시(실제 correction/regression 수치는 아직 측정하지 못함)
- 코드 변경 없음 — 배선(docker-compose)과 문서(README) 작업만 수행. `python-inference/agent/agent_runner.py`의 실제 API 호출 로직은 이번 작업에서 건드리지 않음
- 전체 테스트: `186 passed`(변경 없음, 회귀 재확인만 수행)

### 검증 범위와 남은 제약

- 검증 완료: mock 클라이언트 기반 11개 테스트(tool-use 파싱, 강제 tool_choice/모델명, API 예외 시 `None` 반환·폴백, 잘못된 스키마 시 `None` 반환, API 키 없음/빈 문자열일 때 자동 skip), `docker compose config`로 compose 문법 검증
- 미검증(보류): 실제 Anthropic API 호출 — 이 환경에 `ANTHROPIC_API_KEY`가 없고, 비용 승인이 나지 않아 이번 단계에서는 실행하지 않음. `scripts/evaluate_predict_endpoint.py`가 이미 `agent_invoked_count`/`agent_correction_count`/`agent_regression_count`/`effective_overall_accuracy_4class` 등 개입 전후 비교 지표를 계산하도록 배선되어 있으므로(2026-08-02 앞선 커밋에서 완료), 승인 후 `ANTHROPIC_API_KEY`만 설정하고 그대로 재실행하면 40건 평가셋 기준 저신뢰 리뷰 9건(22.5%) 중 실제로 몇 건이 correction/regression인지 바로 측정 가능

### 변경 사항 (GEMINI_API_KEY 환경변수 방어적 읽기 준비 — SDK 호출 로직은 아직 없음)

- `python-inference/main.py` — `get_gemini_api_key()` 신규 함수 추가. `agent/agent_runner.py`의 `ANTHROPIC_API_KEY` skip-if-missing 패턴과 동일하게, 빈 문자열도 미설정으로 취급해 `None`을 반환. 이 값을 사용하는 실제 Gemini SDK 호출 코드나 라우트 배선은 이번 단계에서 만들지 않음(요청대로 "안전하게 읽어오는 것"까지만)
- `docker-compose.yml` — `inference` 서비스 `environment`에 `GEMINI_API_KEY: ${GEMINI_API_KEY:-}` 추가(기존 `ANTHROPIC_API_KEY`와 동일한 패턴). `docker compose config`로 미설정 시 빈 문자열로 정상 해석되는지 재검증
- `python-inference/tests/test_main.py` — `get_gemini_api_key()`가 미설정/빈 문자열/정상값 3가지 케이스에서 각각 `None`/`None`/원래 값을 반환하는지 검증하는 테스트 3개 추가
- 전체 테스트: `189 passed`(기존 186 + 신규 3)

### 진단 결과 (`python-inference/.env` UTF-8 재저장 검증)

- 로컬에서 UTF-16(BOM) → UTF-8로 직접 재저장한 `python-inference/.env`를 바이트 단위로 재확인: `file` 명령 기준 `UTF-8 (with BOM) text, with CRLF line terminators`. `open(path, encoding="utf-8")`는 예외 없이 읽히지만, **UTF-8 BOM(`EF BB BF`)이 그대로 남아 있어 첫 줄을 단순 `split("=")`로 파싱하면 키 이름이 `﻿GEMINI_API_KEY`로 깨진다** — `encoding="utf-8-sig"`로 열거나 BOM을 명시적으로 strip해야 안전. `GEMINI_API_KEY=...` 한 줄은 다른 줄과 섞이지 않고 깨끗하게 분리되어 있음(파일 전체가 유효한 값 1줄만 포함, 개행 문자로 인한 값 오염 없음)
- **이 BOM/CRLF 이슈는 현재 앱 동작에 실질적 영향이 없음** — 프로젝트가 python-dotenv를 쓰지 않고 `os.environ` 직접 읽기 + Docker Compose `${VAR:-}` 치환만 사용하기 때문에, `python-inference/.env` 파일 자체를 직접 파싱하는 코드 경로가 없음
- **로드 경로 관련 중요 사실**: Docker Compose는 컴포즈 파일과 같은 위치(프로젝트 루트)의 `.env`만 `${VAR:-}` 치환에 자동으로 사용하며, `python-inference/.env`는 자동으로 읽지 않는다. 즉 `python-inference/.env`의 `GEMINI_API_KEY` 값은 `docker compose up`을 실행해도 컨테이너에 전달되지 않는다 — 이 값을 실제로 쓰려면 (1) 프로젝트 루트에 `.env`를 만들어 같은 키를 넣거나, (2) `docker compose up` 실행 전 셸에서 `export GEMINI_API_KEY=...`로 직접 내보내야 한다. `ANTHROPIC_API_KEY`도 동일한 구조라 이번에 새로 생긴 문제는 아니며, 기존 패턴과의 일관성을 위해 그대로 재사용했다

### 변경 사항 (저신뢰 리뷰 재분석 에이전트: Anthropic → Gemini 실제 연동으로 교체)

- `python-inference/agent/agent_runner.py` — `run_agent()`를 Gemini API(`google-genai` SDK) 기반으로 전면 교체. 모델은 `gemini-2.5-flash` 고정. `tool_choice` 강제 방식(Anthropic) 대신 `GenerateContentConfig(response_schema=AgentDecision, response_mime_type="application/json")`으로 구조화 출력을 강제 — SDK가 응답 텍스트를 `AgentDecision` 스키마로 자체 검증해 `response.parsed`에 채워주므로 별도 JSON 파싱 로직 불필요. `GEMINI_API_KEY` 미설정/빈 문자열이면 클라이언트 생성 없이 즉시 `None`(기존 정책 유지). 429(rate limit) 에러 시에만 지수 백오프(2s/4s/8s, 최대 3회 재시도)로 재시도하고, 그 외 API 예외·일반 예외·`.parsed`가 `AgentDecision` 인스턴스가 아닌 경우는 재시도 없이 즉시 `None` 반환(모든 실패 경로에서 예외 없이 안전하게 폴백)
- `python-inference/agent/anthropic_agent_runner.py` — 신규 파일. 기존 Anthropic 구현을 주석 처리나 삭제 없이 그대로 옮겨 보존(완전히 동작하는 상태 유지, 향후 provider 비교 실험용). `main.py`는 이 모듈을 import하지 않음(현재 비활성)
- `python-inference/tests/test_anthropic_agent_runner.py` — 신규 파일. 기존 Anthropic mock 테스트 7개를 옮긴 파일(로직 변경 없음, import 경로만 `agent.anthropic_agent_runner`로 수정) — 보존된 구현이 계속 정상 동작함을 증명
- `python-inference/tests/test_agent_runner.py` — Gemini 기준으로 전면 재작성(9개): API 키 없음/`.parsed` 응답 파싱 성공/강제 모델·스키마 확인/429 재시도 후 성공/429 재시도 소진 후 `None`/비-429 API 에러는 재시도 없이 즉시 `None`/일반 예외 시 `None`/파싱 실패(`.parsed`가 없음) 시 `None`/기본 재시도 횟수 3회 확인
- `python-inference/main.py` — `run_agent()` 호출부는 인터페이스가 동일해 변경 불필요(확인 완료). 다만 앞서 추가했던 `get_gemini_api_key()` 함수를 제거 — `main.py`가 `agent_runner.py`를 import하는 구조상 `agent_runner.py`가 `main.py`의 함수를 다시 import하면 순환 참조가 발생하므로, `ANTHROPIC_API_KEY`와 동일하게 `agent_runner.py` 안에서 자체적으로 `os.environ.get("GEMINI_API_KEY")`를 읽도록 구현했고, 그 결과 `main.py`의 해당 함수는 아무 데서도 호출되지 않는 죽은 코드가 되어 제거함(관련 테스트 3개도 함께 제거)
- `python-inference/tests/test_main.py` — 기존 에이전트 통합 테스트의 `ANTHROPIC_API_KEY` 환경변수 참조를 `GEMINI_API_KEY`로 전체 교체(테스트들은 `main.run_agent`를 직접 mock하므로 동작에는 영향 없었지만, 실제로 무엇을 게이팅하는지와 이름이 어긋나 있던 것을 바로잡음)
- `python-inference/scripts/evaluate_predict_endpoint.py` — 무료 티어 rate limit(분당 약 10회) 대응: `is_low_confidence=true`인 행(실제로 에이전트를 호출하는 행)에 한해서만, `GEMINI_API_KEY`가 설정된 실행에서만 요청 사이 7초 딜레이 추가(키 없는 mock/CI 실행은 불필요한 대기 없이 그대로 빠르게 통과). 리포트 메타데이터를 `anthropic_api_key_configured` → `gemini_api_key_configured`로 교체(현재 활성 provider 반영)
- `python-inference/requirements.txt` — `google-genai==2.16.0` 추가. `anthropic==0.120.2`는 보존된 구현이 계속 동작해야 하므로 그대로 유지(제거하지 않음)
- 전체 테스트: `195 passed`(기존 189 - 제거 3(`get_gemini_api_key`) - 7(구 Anthropic mock 테스트, 위치만 이동) + 7(`test_anthropic_agent_runner.py`로 보존) + 9(Gemini 신규))

### 검증 (실제 `GEMINI_API_KEY`로 실행 — 값은 로그에 남기지 않음)

- 단일 호출 스모크 테스트: 실제 Gemini API로 `run_agent()` 직접 호출 성공, `response.parsed`가 `AgentDecision(label="MIXED", ...)`로 정상 파싱됨을 확인. (터미널에 한글 reasoning이 깨져 보이는 현상을 발견해 코드포인트 단위로 직접 검증한 결과 실제 데이터는 완전히 정상 UTF-8이었고, 이 Windows Git Bash 콘솔의 출력 코드페이지 문제일 뿐 코드/데이터 문제가 아님을 확인)
- `scripts/evaluate_predict_endpoint.py` 실제 40건 전체 재실행(저신뢰 9건에 7초 딜레이 적용): `gemini_api_key_configured: true`, `agent_invoked_count: 5`(9건 중 5건 성공, 4건은 재시도 후에도 실패해 안전하게 폴백 — 크래시 없음), `agent_correction_count: 2`(NEGATIVE로 오분류됐던 MIXED 골드 2건을 에이전트가 정확히 MIXED로 재분류 — `eval-026`, `eval-029`), `agent_regression_count: 0`(에이전트 개입으로 새로 틀려진 사례 없음), `effective_overall_accuracy_4class: 0.6 → 0.65`(`accuracy_delta_4class: +0.05`)
- 실패한 4건은 모두 `neutral_observation`/`neutral_pending_judgment` 카테고리(NEUTRAL 골드)에 몰려 있었음 — 스키마가 `POSITIVE`/`NEGATIVE`/`MIXED`만 강제하는 것과 관련된 구조적 실패인지, 우연한 rate-limit/일시적 오류 클러스터링인지는 이번 검증 범위에서 확정하지 못함(추가 재시도 횟수·딜레이 조정 여지가 있는 후속 조사 대상으로 남김)
- `docker-compose.yml`은 이번 작업에서 변경하지 않음(직전 작업에서 이미 `GEMINI_API_KEY: ${GEMINI_API_KEY:-}` 배선 완료된 상태 그대로 사용)

### 변경 사항 (평가 하네스 GitHub Actions CI 자동화)

- `python-inference/scripts/evaluate_predict_endpoint.py` — `main_run()`을 다른 평가 스크립트(`evaluate_clause_normalization.py`, `evaluate_sentiment_baseline.py`)와 동일한 패턴으로 보강: 예외를 잡아 `{"error": ..., "detail": ...}`를 출력하고 `return 1`, `if __name__ == "__main__": raise SystemExit(main_run())`. 이전에는 크래시 시 처리되지 않은 예외로 우연히 exit 1이 되긴 했지만, 다른 스크립트처럼 의도적으로 잡아서 JSON 에러를 출력하는 방식이 아니었음
- `python-inference/scripts/check_regression.py` — 신규. `evaluation/baseline.json`과 방금 생성된 `evaluate_predict_endpoint.py`/`evaluate_clause_normalization.py` 리포트를 비교해 7개 지표(`predict_endpoint.overall_accuracy_4class`/`positive_negative_accuracy`, `clause_normalization[SIMPLE_DECLARATIVE]`의 `positive_negative_accuracy`/`mixed_recall_including_policy_review`/`false_mixed_count`/`regression_count`/`regression_vs_raw_clause_split_count`)를 하락/증가 방향으로 검사. 마크다운 표를 출력하고 `GITHUB_STEP_SUMMARY`가 설정돼 있으면 같은 내용을 Job Summary에 追記. 하나라도 실패하면 exit 1. 측정(measurement)과 판정(policy)을 분리해, 에이전트 포함 수동 워크플로는 이 스크립트를 쓰지 않고 순수 리포트만 출력하도록 구성
- `python-inference/scripts/summarize_agent_run.py` — 신규. `predict_endpoint_full40_report.json`의 `agent` 블록(`agent_invoked_count`/`agent_correction_count`/`agent_regression_count`/`effective_overall_accuracy_4class` 등)과 correction/regression 사례를 마크다운 표로 렌더링해 `GITHUB_STEP_SUMMARY`에 기록. 판정하지 않음(Gemini 응답은 비결정적이라 고정 baseline과 비교해 빌드를 실패시키지 않음)
- `python-inference/evaluation/baseline.json` — 신규. `GEMINI_API_KEY` 미설정 상태로 실제 재실행해 얻은 현재 실측치를 그대로 기록(하드코딩 아님): `predict_endpoint.overall_accuracy_4class=0.6`, `positive_negative_accuracy=1.0`, `clause_normalization[SIMPLE_DECLARATIVE]`의 `mixed_recall_including_policy_review=0.3`/`false_mixed_count=0`/`regression_count=0`/`regression_vs_raw_clause_split_count=1`. `regression_vs_raw_clause_split_count`가 0이 아니라 1인 이유를 파일 내 주석으로 명시(evaluate_clause_normalization.py는 main.py의 RAW-override 안전장치와 무관하게 독립적으로 RAW 대비 비교를 하므로, 이미 알려진 eval-030류 케이스가 baseline 자체에 포함됨 — 이 숫자가 더 늘어날 때만 실패해야 함, 0이 아니라고 실패시키면 안 됨)
- `.github/workflows/eval-harness.yml` — 신규. `push(main)`/`pull_request`가 `python-inference/**`를 건드릴 때만 자동 실행. `GEMINI_API_KEY`를 어디에도 주입하지 않음(주석과 스텝 이름에도 명시). `actions/cache`로 pip 의존성과 HuggingFace 모델 가중치(`~/.cache/huggingface`, 약 450MB)를 캐싱. `evaluate_clause_normalization.py` → `evaluate_predict_endpoint.py` → `check_regression.py` 순서로 실행, 회귀 시 실패
- `.github/workflows/eval-harness-agent.yml` — 신규. `workflow_dispatch`만 트리거(자동 실행 없음). `GEMINI_API_KEY: ${{ secrets.GEMINI_API_KEY }}`로만 주입(값 하드코딩 없음). `evaluate_predict_endpoint.py` 실행 후 `summarize_agent_run.py`로 결과를 Job Summary에 출력, 빌드를 실패시키지 않음
- `README.md` — "CI — 평가 하네스" 절 신설(두 워크플로 설명 + `baseline.json` 갱신 정책: 의도적 개선을 실측 확인한 뒤 담당자가 수동 갱신, CI 자동 갱신 없음). 겸사겸사 지난 Anthropic→Gemini 교체 이후 갱신되지 않고 남아있던 옛 `ANTHROPIC_API_KEY`/`claude-sonnet-5` 언급(주요 기능/실행 방법/현재 한계 3곳)을 `GEMINI_API_KEY`/`gemini-2.5-flash` 및 실제 측정된 correction/regression 수치로 정정 — 이번 CI 작업 범위는 아니지만 같은 파일을 손대는 김에 발견해서 같이 고침
- 전체 테스트: `195 passed`(무변경 — 이번 작업은 스크립트/워크플로/문서만 다루고 테스트 대상 애플리케이션 코드는 건드리지 않음)

### 검증

- `evaluate_predict_endpoint.py`, `evaluate_clause_normalization.py` 실행 요건 확인: 둘 다 CLI 인자 없이 기본 40건 데이터셋을 사용(단, 후자는 `--dataset`/`--output`/`--confidence-threshold` 지원), `transformers`+`torch`로 실제 KoELECTRA 모델을 로드(로컬 캐시 시 각각 약 9.5초/12초, 캐시 없는 CI 환경에서는 최초 1회 모델 다운로드 시간 추가 — 그래서 `actions/cache`로 캐싱)
- `check_regression.py`를 실제 데이터로 실행해 통과(exit 0) 확인 → `baseline.json`의 `overall_accuracy_4class`를 일부러 `0.99`로 올려 재실행해 정확히 그 항목만 FAIL로 잡히고 exit 1이 되는 것을 확인(더미 변경은 커밋하지 않고 즉시 실제 값 `0.6`으로 원복) → 원복 후 다시 통과 확인
- YAML 문법: `act`/`yamllint`가 이 환경에 없어 PyYAML로 두 워크플로 + 기존 `deploy.yml`을 함께 파싱해 구조 검증(트리거, job, step 이름까지 확인). `on:` 키가 PyYAML(YAML 1.1)에서 boolean `True`로 파싱되는 현상은 세 파일 모두에서 동일하게 발생하는 알려진 무해한 오탐이며(기존 `deploy.yml`도 동일 — 실제 운영 중), GitHub Actions 자체 파서는 영향받지 않음
- `GEMINI_API_KEY`가 `eval-harness.yml`(자동)에는 어디에도 등장하지 않고, `eval-harness-agent.yml`(수동)에만 `secrets.GEMINI_API_KEY` 참조로 1회 등장함을 grep으로 재확인

### 변경 사항 (pydantic 버전 업그레이드 — google-genai 의존성 충돌 해결)

- `python-inference/requirements.txt` — `pydantic==2.9.2` → `pydantic==2.13.4  # google-genai>=2.12.5 requirement`. `importlib.metadata.requires("google-genai")`로 정확한 제약을 확인: `pydantic<3.0.0,>=2.12.5`. `2.13.4`는 이 시점 PyPI 최신 안정 2.x(`pip index versions pydantic`으로 확인)이자 `fastapi`(`>=1.7.4,<3.0.0`)·`mlflow`(`>=1.0,<3`)·`anthropic`(`>=1.9.0,<3`) 제약과도 모두 호환
- 코드 변경 없음 — 버전 핀 한 줄만 수정

### 검증

- **충돌 진단**: 이 문제는 이미 조용히 발생하고 있었음 — 이전 세션에서 `pip install google-genai`를 실행했을 때 pip가 `requirements.txt`의 `pydantic==2.9.2` 핀을 무시하고 알아서 `2.13.4`로 끌어올린 상태였음(`pip show pydantic` 확인). 이번 작업은 그 숨은 드리프트를 `requirements.txt`에 명시적으로 반영한 것
- **클린 venv 재현**: 기존 venv 재사용 없이 `python -m venv`로 새로 생성해 `pip install -r requirements.txt` 실행. 첫 시도는 스크래치패드 경로가 너무 깊어 Windows 긴 경로 제한에 걸려 `torch` 헤더 파일 설치 중 실패했으나(`OSError: ... special_shifted_chebyshev_polynomial_w_...h`), 이는 의존성 충돌이 아니라 순수 Windows 경로 길이 문제임을 로그로 확인(resolver 자체는 pydantic/google-genai 충돌 없이 끝까지 성공적으로 해석 완료). `C:\tmp_venv_check`(짧은 경로)로 재시도해 완전히 성공 — `pydantic-2.13.4`, `google-genai-2.16.0`, `anthropic-0.120.2` 정상 설치 및 import 확인 후 venv 삭제
- **pytest 전체 재실행**: `195 passed`(회귀 없음) — `PredictResponse`/`ReviewInput`/`AgentDecision` 등 기존 Pydantic 모델 동작에 영향 없음을 확인
- **docker build 재현**: `python-inference/Dockerfile`로 실제 이미지 빌드 성공(linux 컨테이너, Windows 경로 문제 없음) — `pip install --no-cache-dir -r requirements.txt` 단계에서 `pydantic-2.13.4` 포함 전체 의존성 정상 설치, `COPY main.py/experiments/agent` 이후 최종 이미지 생성까지 완료. 테스트용 이미지(`sentitrack-inference-pydantic-check`)는 검증 후 삭제

## 2026-07-28

### 변경 사항 (LLM cache 재사용 통계 교정 및 고정 모델 40건 평가 검증)

- `python-inference/scripts/evaluate_llm_sentiment.py` — `cache_hit_count`/`cache_miss_count`/`reused_success_count`/`retry_candidate_count`의 의미를 리포트 필드명과 맞게 교정. fresh cache miss를 retry candidate로 세지 않고, 과거 실패 report를 resume으로 다시 평가하는 경우만 `retry_candidate_count`에 포함하도록 수정
- resume으로 기존 report 성공 prediction을 재사용한 경우와 JSONL cache 성공 응답을 prediction으로 재사용한 경우를 `resume_reused_success_count`/`cache_reused_success_count`로 분리하고, `reused_success_count`는 둘의 합으로 보고
- `cache_miss_count`를 metadata에 추가해 compatible cache가 없어 live 평가 경로로 넘어간 수를 명시
- `python-inference/experiments/llm_sentiment_client.py` — 손상되었거나 schema/evidence 검증에 실패하는 cache entry를 성공 cache hit으로 집계하지 않고 miss처럼 live 평가 경로로 넘기도록 하위 호환 처리
- `python-inference/scripts/evaluate_llm_cache_only.py` — `--cache-path`를 받아 지정 cache 파일로 cache-only replay를 수행하고, 평가 리포트 통계가 본 평가 스크립트와 같은 의미를 쓰도록 동기화
- `python-inference/tests/test_llm_sentiment_resume.py` — 신규 cache miss 성공 호출, 성공 cache 재평가, 실패 report resume 재시도, 손상 cache 비재사용 케이스를 검증하도록 테스트 보강
- `google/gemma-4-26b-a4b-it:free` 고정 모델 한 종류로 `sentiment-aspect-v2-taxonomy`/`llm-sentiment-schema-v2-taxonomy` 전체 40건 평가를 완료하고, 동일 cache-only replay가 외부 API 호출 0건으로 같은 canonical 결과를 재현함을 확인
- 전체 테스트: `171 passed, 18 warnings`

### 평가 결과와 해석

- 최신 고정 모델 v2 전체 평가: Overall 정확도 `40/40 = 1.0000`, Aspect name F1 `0.8762`, Aspect name+sentiment pair F1 `0.8704`, evidence validation `1.0000`, taxonomy violation `0`, resolved model 분포 `google/gemma-4-26b-a4b-it:free = 40`
- cache-only replay 검증: `expected_api_call_count=0`, `actual_api_call_count=0`, `cache_hit_count=40`, `cache_miss_count=0`, `reused_success_count=40`, `retry_candidate_count=0`
- live/replay canonical 결과 hash: `D7124886816CDF3BD733C46F2733048BDA433674CA7AD3205543E33E3AA7BEF4`; cache SHA256 전후 동일: `7DD74555A4DDB51D972221B5519BE1ABABA6857D0AA7748C2C690E2862350F93`
- 이번 변경은 통계 버그 수정과 별도 고정 모델 평가 결과 기록이다. 과거 v1 cache-only 31/40의 `0.9677`과 최신 v2 고정 모델 40/40의 `1.0000`은 모델·prompt·schema·평가 범위가 달라 직접적인 성능 향상 비교로 해석하지 않는다.

## 2026-07-22

### 변경 사항 (LLM 평가 캐시 경로 분리 및 requested/resolved model 구분 기록)

- `python-inference/scripts/evaluate_llm_sentiment.py` — `--cache-path` CLI 옵션 추가(기본값은 기존 `DEFAULT_CACHE_PATH` 유지, 하위 호환). `main_cli()`, dry-run 경로(`build_dry_run_report`), 시작 요약(`format_startup_summary`), 예상 호출 수 계산(`estimated_call_count`) 4곳 모두 하드코딩된 기본 캐시 경로 대신 `args.cache_path`/`cache_path` 인자를 쓰도록 수정 — 이전에는 dry-run이 `--cache-path`를 지정해도 항상 기본 캐시 기준으로 예상 호출 수를 계산하던 버그가 있었음(이번에 같이 수정)
- `python-inference/experiments/llm_sentiment_client.py` — `LLMCallResult`에 `.requested_model`/`.resolved_model` 읽기 전용 property 추가(기존 `model`/`actual_model_if_available` 필드는 그대로 유지). 캐시 JSONL 기록에 `requested_model`/`resolved_model` 키 신규 추가(기존 `cache_key_parts.model`/`actual_model_if_available` 키는 유지). `_resolved_model_of()`/`_requested_model_of()` 헬퍼로 신규 키가 없는 과거 캐시 레코드도 예외 없이 로딩되도록 하위 호환 처리
- `python-inference/scripts/evaluate_llm_sentiment.py` — `prediction_payload()`/`failure_payload()`에 `requested_model`/`resolved_model` 키 추가, `calculate_overall_metrics()`에 `resolved_model_distribution`(모델별 건수, 미확인은 `"unknown"`) 집계 추가
- `python-inference/tests/test_llm_sentiment_cache_isolation.py` — 신규 파일, 9개 테스트 추가 (160 → 169 passed): `--cache-path` CLI 반영, 지정 경로만 쓰기·기본 캐시 무변경, requested/resolved model 저장, 레거시 캐시(필드 없음/구 필드명만 있음) 하위 호환, router alias가 호출마다 다른 resolved_model을 반환하는 경우 구분 기록, resolved_model별 집계, cache-only 실행 시 외부 호출 0건
- **새로운 성능 평가를 실행한 것은 아님** — 이번 변경은 캐시 분리·모델 추적 기능만 추가했고, OpenRouter API를 호출하지 않았으며 기존 평가 수치(`0.9677` 등)는 그대로 유지됨

### 이유

- OpenRouter 공식 문서상 `openrouter/free`는 요청마다 사용 가능한 무료 모델을 무작위로 선택하므로, 기존 31건(과거 누적 캐시)과 신규로 호출할 누락 9건을 그대로 이어 붙이면 "단일 모델의 40건 평가"로 볼 수 없다는 문제가 확인됨
- 이를 해결하려면 (1) 실제 40건 평가를 기존 캐시와 완전히 분리된 새 캐시/실행으로 진행할 수 있어야 하고 (2) 응답이 실제로 어느 모델에서 왔는지 요청 모델과 별도로 기록해 검증할 수 있어야 함 — `--cache-path`와 `requested_model`/`resolved_model` 분리 기록은 이 두 요구사항을 코드 레벨에서 최소 범위로 지원하기 위한 사전 준비 작업
- 실제 API 호출과 40건 전체 평가는 이번 작업 범위에서 제외 — 코드·테스트만 준비하고 다음 단계에서 별도로 실행하기로 함

### 변경 사항 (LLM 캐시 conflict 분류 세분화 및 실제 로컬 캐시 재현성 재검증)

- `python-inference/experiments/llm_sentiment_client.py` — 중복 캐시 항목을 하나의 `conflicts`로 뭉치지 않고 `EXACT_DUPLICATE`(같은 input hash + 같은 의미 있는 응답 payload) / `RESPONSE_CONFLICT`(같은 input hash, 다른 payload — 실제 LLM 드리프트) / `KEY_COLLISION`(input hash 자체가 다름 — cache_key 해시 충돌)로 분류. payload 비교는 `overall_label` + `aspects`(name/sentiment/evidence, 순서 무관)만 canonical 비교하고 `confidence`/`short_reason`은 제외
- `python-inference/scripts/evaluate_llm_sentiment.py` — `cache_usage_payload()`에 `cache_duplicate_count`/`cache_response_conflict_count`/`cache_key_collision_count` 분리 필드 추가(`cache_conflict_count`/`cache_conflicts`는 response_conflict+key_collision만 포함, exact_duplicate는 집계에서 제외). `cache_conflicts` 각 항목은 `cache_key`/`input_hash`/`line_number`/`conflict_type`만 포함 — 리뷰 원문·LLM 응답 텍스트는 넣지 않음
- `python-inference/tests/test_llm_sentiment.py` — 세 분류 각각의 판정, `conflicts` 프로퍼티가 exact_duplicate를 제외하는지, 중복/충돌이 있어도 실제 네트워크 호출이 0건인지 검증하는 테스트 5개 추가 (155 → 160 passed)
- **실제 로컬 캐시(`llm_sentiment_cache.jsonl`, 84KB, 이번 작업에서 수정하지 않음)로 검증**: `evaluate_llm_cache_only.py`를 캐시 파일을 건드리지 않고 동일 설정으로 2회 실행 → 리포트가 바이트 단위로 완전히 동일(SHA256 일치), `actual_api_call_count`는 2회 모두 0. 실제 conflict 집계는 `cache_duplicate_count=8`, `cache_response_conflict_count=16`, `cache_key_collision_count=0`

### 이유

- 이전 커밋에서 구현한 `.conflicts`는 같은 cache_key에서 `raw_text`가 다르면 전부 "충돌"로만 집계해, 실제로는 문제 없는 완전 동일 재기록(중복)과 진짜 LLM 응답 드리프트(response conflict), 그리고 이론상의 cache_key 해시 충돌(key collision)을 구분하지 못했다. 세 원인은 대응 방법이 다르므로 분리 집계가 필요했음
- 성능 수치가 아니라 진단 정확도를 높이는 작업이며, 실제 로컬 캐시로 검증한 결과 재현성(2회 실행 결과 완전 동일, 외부 호출 0건)은 확인됐지만 그 과정에서 **부수적으로** 31/40건 cache-only 서브셋의 overall 정확도가 `0.9355(29/31, 수정 전 last-write-wins 기준)`에서 `0.9677(30/31, 수정 후 first-write-wins 기준)`으로 달라지는 것을 확인함
- **이 수치 변화는 모델·프롬프트·평가 데이터가 개선된 것이 아니다.** KoELECTRA/`/predict`는 건드리지 않았고 LLM 쪽도 모델·프롬프트(`sentiment-aspect-v1`)·데이터셋이 동일하다 — 모델·프롬프트·평가 데이터셋은 변경되지 않았으며, 중복 캐시 중 어느 과거 예측 응답을 평가 입력으로 사용하는지가 변경된 결과다. 여전히 40건 중 31건 기준의 부분 평가이며 전체 40건 실시간 평가가 아니고, 외부 API 호출은 0건이다
- `README.md`, `docs/SENTITRACK_AI_ENHANCEMENT_LOG.md`를 이 수치 변경 원인과 함께 갱신 (기존 `0.9355` 기록은 삭제하지 않고 "수정 전 last-write-wins 기준 과거 결과"로 남김)

## 2026-07-21

### 변경 사항 (LLM 평가 캐시 재현성 버그 수정)

- `python-inference/experiments/llm_sentiment_client.py` — `JsonlLLMCache.set()`에 `allow_overwrite: bool = False` 파라미터 추가(기존 키가 있으면 기본적으로 쓰기를 건너뛰고 `False` 반환, write-once 정책). `_ensure_loaded()`를 파일 내 중복 `cache_key`에 대해 마지막 줄이 아니라 **첫 번째 줄이 항상 이기도록** 변경하고, 서로 다른 `raw_text`를 가진 중복 항목을 `conflicts` 프로퍼티로 노출
- `python-inference/experiments/llm_sentiment_client.py` — `analyze_with_cache()`에 `refresh_cache=True`의 의미를 "이번 실행은 캐시를 읽지 않고 항상 라이브 호출한다"로 한정하고, 그 결과를 캐시에 쓸 때도 기존 키를 덮어쓰지 않도록 함(이전에는 무조건 덮어썼음)
- `python-inference/scripts/evaluate_llm_sentiment.py` — `cache_usage_payload()`가 리포트 metadata에 `cache_conflict_count`/`cache_conflicts`를 포함하도록 변경 — 캐시 파일에 과거 드리프트로 생긴 중복 항목이 있으면 이후 모든 리포트(`evaluate_llm_cache_only.py` 포함)에 자동으로 노출됨
- `python-inference/tests/test_llm_sentiment.py` — write-once 기본 동작, 명시적 `allow_overwrite`, 충돌 감지, 세션 간 재사용, `refresh_cache`가 기존 캐시를 덮어쓰지 않음을 검증하는 테스트 5개 추가 (150 → 155 passed)

### 이유

- `docs/SENTITRACK_AI_ENHANCEMENT_LOG.md`의 "기술 부채 1. LLM 캐시 재현성" 항목에서 확인된 근본 원인: `JsonlLLMCache`가 같은 `cache_key`를 나중에 쓴 값이 이전 값을 덮어쓰는 last-write-wins 구조라, 비결정적인 LLM 응답이 세션 간 재호출되면 과거 캐시가 조용히 교체되어 재현성이 깨졌음(대표 12건의 aspect F1이 0.9032→0.4667로 하락한 사례)
- 목표는 특정 성능 수치를 올리는 것이 아니라 "동일한 입력·평가 설정·캐시를 사용하면 항상 동일한 예측·평가 결과가 나오도록" 만드는 것이므로, 캐시를 write-once(최초 성공 응답을 영구 보존)로 바꾸고, 그래도 발생할 수 있는 이력상의 충돌은 숨기지 않고 리포트에 명시적으로 노출하는 방향으로 수정
- `--refresh-cache`는 "라이브 호출을 강제한다"는 원래 목적은 유지하되, 그 결과가 다른 평가(예: 12건 대표셋)가 참조하는 기존 캐시 항목을 의도치 않게 덮어쓰지 않도록 쓰기 동작만 분리

### 변경 사항 (README·AI 고도화 로그 문서 정리)

- `README.md` — 신규 생성. 프로젝트 개요, 주요 기능, 기술 스택/서비스 구조, 실행 방법, 운영 주소, AI 고도화 최종 확정 지표, 현재 한계, 상세 문서 링크
- `docs/SENTITRACK_AI_ENHANCEMENT_LOG.md` — 기존 날짜별 기록은 보존하고 다음만 추가:
  - 이후 단계에서 해소된 과거 "다음 작업"/"남은 문제" 항목에 `[해결됨]`/`[부분 해결]` 태그와 해결 커밋 참조 추가 (삭제 없음)
  - "수치 구분: 오프라인 실험값 vs 실제 프로덕션(`/predict`) 최종값" 절 추가 — 같은 수치(예: MIXED Recall 0.30)가 오프라인 실험 단계와 실제 배포 단계 양쪽에 등장해 혼동될 수 있는 부분을 표로 명시적 구분
  - 문서 최하단에 "기술 부채" 섹션 신설 — LLM 캐시 last-write-wins 재현성 문제, DB root/app 비밀번호 불일치, OpenRouter 40건 중 9건 미평가, 기존 운영 리뷰 재채점 미실시를 한 곳에 모아 추적
- `docs/sessions/2026-07-21-summary.md`는 이미 시간순 기록·커밋 번호를 포함하고 있어 변경 없음

### 이유

- 목표 4(문서화)에 따라 포트폴리오 열람자가 README만 보고 프로젝트를 파악하고, 세부 근거는 상세 문서로 찾아갈 수 있도록 정리
- AI 고도화 로그가 여러 실험 단계에 걸쳐 누적되며 같은 지표가 반복 등장해 어떤 값이 최종적으로 운영에 반영된 값인지 구분하기 어려워졌던 문제를 해결
- 미해결 항목이 날짜별 기록 곳곳에 흩어져 있어 다음 작업자가 놓치기 쉬웠던 것을 한 곳에서 추적 가능하게 함

### 변경 사항 (배포 파이프라인 동시 실행 방지)

- `.github/workflows/deploy.yml` — `concurrency: { group: deploy-production, cancel-in-progress: false }` 추가

### 이유

- 오늘 짧은 간격으로 연달아 push된 두 워크플로가 동시 실행 제어 없이 같은 OCI 서버에 SSH 배포를 동시에 실행하면서 서버 load average가 9.56까지 상승했고, 이후 오래된 쪽을 취소하는 과정에서 containerd에 dangling lease가 남아 남은 배포의 `docker compose pull`이 25분 넘게 완전히 멈추는 문제가 있었음
- `cancel-in-progress: false`로 설정해 먼저 실행 중인 배포를 강제 중단시키지 않고, 뒤에 트리거된 워크플로는 대기열에서 순차 실행되도록 해서 애초에 두 배포가 동시에 같은 서버를 건드리는 상황 자체를 막음

### 변경 사항 (clause_normalization을 /predict에 연결)

- `python-inference/experiments/clause_sentiment.py` — `analyze_clause_sentiment()`에 `clause_normalizer` 선택적 인자 추가 (기본값 `None`이면 기존 동작과 동일), 절 예측 직전에만 적용
- `python-inference/main.py` — `clause_normalization.py`의 `normalize_clause`/`SIMPLE_DECLARATIVE`를 연결하는 `_normalize_clause_text()` wrapper 추가, `/predict`가 정규화된 절 텍스트로 예측하도록 변경
- `python-inference/tests/test_clause_sentiment.py`, `test_main.py` — 신규 정규화 배선 동작 검증 테스트 3개 추가

### 이유

- 목표 3 최종 평가에서 확인된 갭(프로덕션 MIXED Recall 0.20 vs 오프라인 실험 최고치 0.30)을 해소하기 위해, 이미 검증된 `clause_normalization.py`(SIMPLE_DECLARATIVE)를 배선만 함
- 재측정 결과 MIXED Recall 0.20 → **0.30**으로 개선 확인 (오프라인 실험 수치와 정확히 일치), POSITIVE/NEGATIVE 정확도 1.0 유지(회귀 없음), false MIXED 0건(신규 오탐 없음)
- 전체 테스트 150개(기존 147 + 신규 3) 통과

### 변경 사항 (목표 3: KoELECTRA·Normalization·LLM 최종 평가)

- `python-inference/scripts/evaluate_predict_endpoint.py` — 신규 생성. 실제 `/predict` 엔드포인트를 40건 데이터셋에 호출해 재측정하는 스크립트
- `python-inference/scripts/evaluate_llm_cache_only.py` — 신규 생성. LLM 캐시에 존재하는 항목만 검증하고 미시도 항목은 네트워크 호출 없이 건너뛰는 스크립트 (`OpenAICompatibleAdapter`의 `opener`를 로컬 스텁으로 교체)
- `python-inference/evaluation/predict_endpoint_full40_report.json`, `llm_sentiment_v1_reverify_report.json`, `aspect_taxonomy_reverify_report.json`, `llm_sentiment_v1_cacheonly_full40_report.json` — 신규 생성. 재측정 결과 산출물
- `docs/SENTITRACK_AI_ENHANCEMENT_LOG.md` — 재측정 수치, 기존 기록과의 비교, 원인 분석, 포트폴리오 인용 문단 기록

### 이유

- 오늘 오전 오분류 버그 수정으로 `/predict`가 clause split + MIXED 로직을 실제로 쓰게 됐으므로, 기존에 오프라인 실험 스크립트로만 측정했던 KoELECTRA/normalization 수치를 실제 엔드포인트 기준으로 재확정할 필요가 있었음
- 재측정 결과 MIXED Recall이 기존 기록(0.30, SIMPLE_DECLARATIVE 실험)이 아니라 0.20(RAW 실험과 동일)으로 나왔음 — `/predict`에는 절 텍스트 정규화 단계가 배선되지 않았기 때문. 프로덕션의 정직한 현재 수치로 기록
- LLM(OpenRouter) 12건/40건 재평가 과정에서 공유 캐시 파일(`llm_sentiment_cache.jsonl`)이 세션 간 last-write-wins로 덮어써져 aspect 이름 수준 재현성이 낮다는 문제를 발견 — taxonomy 정규화 코드 자체의 결함이 아니라 캐시 재사용의 재현성 한계임을 확인해 기록
- 이 환경에 LLM API 자격 증명이 전혀 없어(모든 스코프에서 미설정 확인) 실제 API 호출 없이 캐시만으로 안전하게 최대한의 실측치를 뽑아내는 방식(`evaluate_llm_cache_only.py`)을 새로 만들어 사용 — 가짜 자격증명으로 OpenRouter에 무의미한 요청을 보내지 않기 위함

### 변경 사항

- `.github/workflows/deploy.yml` — "Deploy to OCI via SSH" 스텝의 `docker image prune -f` 다음에 `gateway/migrations/*.sql`을 파일명 순서대로 순회하며 `sentitrack-db` 컨테이너에 적용하는 반복문 추가
- 위 반복문의 DB 접속 계정을 root가 아닌 `secrets.DB_USER`/`secrets.DB_PASSWORD`(앱 계정)로 사용

### 이유

- `gateway/migrations/002_add_users.sql`, `003_add_scent_category.sql`이 `docker-entrypoint-initdb.d`로 마운트되어 있는데, 이 방식은 MySQL 데이터 볼륨이 "처음" 생성될 때만 실행되어, 이미 존재하는 볼륨에는 신규 마이그레이션 파일이 자동 반영되지 않는 구조적 문제가 있었음
- 실제 운영 서버(OCI 운영 서버) 점검 결과 `sentitrack_reviews.user_id`, `sentitrack_products.scent_category` 컬럼은 이미 반영되어 있었으나(볼륨이 002/003 추가 이후 재생성됨), 향후 동일한 문제가 재발하지 않도록 배포 파이프라인에서 매 배포마다 마이그레이션을 직접 적용하도록 재발 방지 로직을 추가함
- 002, 003 SQL은 `IF NOT EXISTS`/stored procedure 가드로 이미 idempotent하게 작성되어 있어 매 배포마다 재실행해도 안전함
- root 계정 사용 시 인증 실패 확인: 운영 DB의 `MYSQL_ROOT_PASSWORD`는 볼륨 최초 생성 시에만 적용되는데, 이후 `.env`의 `DB_PASSWORD` 시크릿이 로테이션되면서 root 비밀번호와 어긋난 상태였음. 앱 계정(`sentitrack_user`)은 `sentitrack` 스키마에 대해 `ALL PRIVILEGES`를 보유하고 있고 마이그레이션 파일들도 스키마 범위 내 DDL만 사용해 앱 계정으로도 충분히 실행 가능하여, root 대신 앱 계정을 사용하도록 변경
- `python-inference/experiments/clause_sentiment.py` — `ENDING_CONNECTORS`에 `"인데"` 추가
- `python-inference/main.py` — `/predict`가 `analyze_clause_sentiment`를 통해 대조 문장을 clause 단위로 재분류하고 `POSITIVE`/`NEGATIVE`/`MIXED`를 반환하도록 변경, MLflow에 `contrast_detected` 태그 추가
- `python-inference/Dockerfile` — `COPY experiments ./experiments` 추가
- `frontend/lib/types.ts` — `sentimentLabel`에 `"MIXED"` 추가
- `frontend/app/globals.css` — `--color-mixed-*` 변수 및 `.ac-badge-mixed` 클래스 추가
- `frontend/components/ReviewCard.tsx`, `ArchiveCard.tsx` — `isPositive` 불리언 삼항 연산을 `sentimentLabel` 기반 매핑 테이블로 교체
- `frontend/app/me/page.tsx` — `negativeCount` 계산식을 `NEGATIVE` 직접 필터링으로 수정, `mixedCount` 통계 박스 추가
- `python-inference/scripts/reproduce_prod_mismatch.py`, `verify_prod_mismatch_fix.py` — 신규 생성 (운영 오분류 사례 재현/검증 스크립트)
- `docs/SENTITRACK_AI_ENHANCEMENT_LOG.md` — 원인 진단, 변경 내역, 재현 테스트 결과, 남은 문제 기록

### 이유 (감성 오분류 수정)

- "부정 리뷰가 긍정으로 표시되는 오류" 제보로 운영 DB(OCI)를 읽기 전용 점검한 결과, 리뷰 id=2 "제일 좋아하는 꽃향인데 조금 인공적인거 같아요ㅠㅠㅠ"가 `POSITIVE 0.6702`로 저장돼 있었음
- model_version/캐싱 불일치(케이스 A)는 재현 결과 저장값과 완전히 일치해 배제. KoELECTRA 이진 분류기가 대조/혼합 문장을 하나의 라벨로 압축하는 구조적 한계(케이스 B)로 확정
- 이미 구현돼 있던 `experiments/clause_sentiment.py`(clause split)를 실제 `/predict`에 연결하는 과정에서 `ENDING_CONNECTORS`에 "인데"가 빠져 있어 해당 사례가 clause split조차 안 되던 것을 추가로 발견해 같이 수정
- Dockerfile이 `main.py`만 복사하고 `experiments/`는 복사하지 않아, `main.py`의 신규 import가 배포 시 `ModuleNotFoundError`로 컨테이너를 죽였을 것을 배포 전에 발견해 같이 수정
- frontend의 `isPositive ? "POSITIVE" : "NEGATIVE"` 및 `negativeCount = total - positiveCount` 패턴은 POSITIVE가 아닌 모든 값(신규 MIXED 포함)을 NEGATIVE로 잘못 표시/집계하는 구조라 같이 수정
- 수정 전/후 재현 스크립트로 대상 사례(POSITIVE → MIXED)와 4개 합성 사례(회귀 없음)를 비교 검증, `python-inference` 147개 테스트 및 gateway/frontend 빌드 통과 확인

---

## 2026-06-30

### 변경 사항

- `docker-compose.prod.yml` — gateway의 `depends_on.inference` 조건을 `service_healthy` → `service_started`로 변경

### 이유

- inference(Python ML 서버)는 KoELECTRA 모델 로딩에 시간이 걸려 헬스체크를 통과하지 못하면 gateway가 아예 기동되지 않는 문제가 있었음
- `/api/products`(향수 목록), `/api/auth/*`(로그인/회원가입) 등은 inference와 무관한데도 gateway 미기동으로 전부 실패함
- gateway 코드는 이미 inference 미응답 시 502를 반환하도록 처리되어 있으므로, gateway를 먼저 띄우고 inference가 준비되면 리뷰 분석 기능이 활성화되는 방식으로 변경

---

## 2026-06-22

### 변경 사항

- `frontend/lib/fragranceProfile.ts` — 신규 생성. origin별 Top/Middle/Base 노트, Longevity/Sillage(1-5) 정적 매핑 데이터
- `frontend/lib/scentColor.ts` — `getScentColor`/`getCardColor` 제거 후 `getScentGradient` 단일 함수로 교체, origin별 135° 2색 CSS 그라데이션 값 반환
- `frontend/next.config.ts` — `images.remotePatterns`에 `images.unsplash.com`, `plus.unsplash.com` 추가
- `frontend/app/globals.css` — `.fp-*`(향 프로필), `.ind-*`(인디케이터 바), `.rc-*`(리뷰 카드), `.about-*`(어바웃 페이지), `.fp-note-badge*` CSS 클래스 추가; `.pc-swatch`에 `position: relative; overflow: hidden` 추가
- `frontend/components/Gnb.tsx` — ABOUT 메뉴 href `"#"` → `"/about"` 수정
- `frontend/components/ProductCard.tsx` — `getScentGradient` 기반 그라데이션 스와치 적용, `isHovered` 상태로 hover 시 `translateY(-2px)` + 그림자 전환 추가
- `frontend/components/ReviewCard.tsx` — `borderLeft` 복원, `marginBottom: 10px`, `boxShadow` 추가; `Number()` 명시 캐스팅으로 mysql2 DECIMAL 문자열 반환 버그 방어
- `frontend/components/ReviewForm.tsx` — 버튼 hover 상태(`isButtonHovered`) 추가, hover 시 `--color-text-primary` 전환; 글자 수 카운터 유지
- `frontend/app/page.tsx` — 히어로 섹션 제거, 인라인 스타일 기반 심플 헤더 + 그리드 레이아웃으로 교체
- `frontend/app/products/[id]/page.tsx` — Server Component + 2컬럼 그리드(4:5 비율 그라데이션 + 상품 헤더) 레이아웃으로 재설계; `useParams()` 기반 Client Component 시도 후 Server Component로 확정 (params Promise 바인딩 충돌 해결)
- `frontend/app/about/page.tsx` — 신규 생성. 브랜드 철학 정적 페이지
- `python-inference/main.py` — 모델 교체(`distilbert` → `jaehyeong/koelectra-base-v3-generalized-sentiment-analysis`), `normalize_label()` 추가로 `"0"`/`"1"`/`"LABEL_0"`/`"LABEL_1"` → `"NEGATIVE"`/`"POSITIVE"` 매핑 방어
- `python-inference/requirements.txt` — `sentencepiece==0.2.0` 추가 (KoELECTRA 토크나이저 의존성)
- `python-inference/tests/test_main.py` — 모델명 단언문 업데이트, `normalize_label` 단위 테스트 추가
- `gateway/src/server.ts` — `toReviewDto`에서 `confidence_score`, `latency_ms`를 `Number()`로 명시 변환 (mysql2 DECIMAL 문자열 반환 버그 수정)
- `python-inference/main.py` — `MODEL_REVISION = "370f325ce11aabd837b89bfb3ffdc26fde354689"` 추가, `pipeline()` 호출 시 `revision=MODEL_REVISION` 파라미터 전달
- `gateway/src/email.ts` — 발신 주소 기본값 `onboarding@resend.dev` → `onboarding@levelupseon.com`
- `gateway/.env` — `RESEND_FROM_ADDRESS` 값 동일하게 변경
- `gateway/src/server.ts` — `GET /api/reviews` 인라인 매핑에 `Number()` 캐스팅 추가 (`confidenceScore`, `latencyMs`)
- `frontend/lib/types.ts` — `userId` 필드 추가, `MyReview` 인터페이스 신규, `AuthUser` 인터페이스 신규
- `frontend/lib/AuthContext.tsx` — 신규 생성. `AuthProvider` + `useAuth` 훅 (localStorage 기반 JWT 관리)
- `frontend/app/layout.tsx` — `AuthProvider`로 children 감싸도록 수정
- `frontend/app/api/auth/signup/request/route.ts` — 신규 생성. Next.js API Route (gateway 프록시)
- `frontend/app/api/auth/signup/verify/route.ts` — 신규 생성. Next.js API Route (gateway 프록시)
- `frontend/app/api/auth/login/route.ts` — 신규 생성. Next.js API Route (gateway 프록시)
- `frontend/app/api/me/reviews/route.ts` — 신규 생성. Next.js API Route (Authorization 헤더 포워딩)
- `frontend/app/signup/page.tsx` — 신규 생성. 이메일 인증 2단계 회원가입 페이지
- `frontend/app/login/page.tsx` — 신규 생성. 로그인 페이지
- `frontend/app/me/page.tsx` — 신규 생성. My Archive 페이지 (내 리뷰 목록 + 선호 향 통계)
- `frontend/components/ReviewForm.tsx` — 미로그인 시 로그인 유도 UI, JWT Authorization 헤더 전송
- `frontend/app/archive/page.tsx` — `ArchiveReview` 로컬 타입 추가 (productName 포함)
- `frontend/components/ArchiveCard.tsx` — `ArchiveReview` 타입으로 수정
- `frontend/app/api/products/[id]/reviews/route.ts` — `Authorization` 헤더 gateway 포워딩 추가 (누락으로 인한 401 버그 수정)
- `frontend/components/HeroSection.tsx` — 신규 생성. Client Component. 히어로 섹션 (eyebrow, 타이틀, 설명, 4단계 플로우, 향수 둘러보기/MY ARCHIVE 버튼)
- `frontend/app/page.tsx` — HeroSection 추가, 상품 목록에 id="products" 앵커 추가 (스크롤 대상)
- `.github/workflows/deploy.yml` — 신규 생성. main 브랜치 push 시 EC2 SSH 자동 배포 (appleboy/ssh-action, git pull → docker compose prod up)
- `docker-compose.prod.yml` — 운영용 재작성. nginx-proxy, letsencrypt, restart:always, shared-net(external), JWT/Resend secrets 환경변수 주입, db 서비스 + 볼륨 포함
- `gateway/migrations/003_add_scent_category.sql` — `sentitrack_products`에 `scent_category` 컬럼 추가 및 10개 상품 카테고리 값 설정
- `gateway/src/server.ts` — `/api/me/reviews` 쿼리에 `p.scent_category` 추가, 응답에 `scentCategory` 필드 포함
- `frontend/lib/types.ts` — `MyReview`에 `scentCategory: string` 추가
- `frontend/app/me/page.tsx` — 선호하는 향 / 싫어하는 향 분리 표시, `scentCategory` 기반 집계, 빈 상태 "아직 기록이 없어요" 처리 — `sentitrack_products`에 `scent_category` 컬럼 추가 및 10개 상품 카테고리 값 설정
- `frontend/app/archive/` — 전체 공개 아카이브 페이지 삭제 (My Archive로 대체)
- `frontend/components/Gnb.tsx` — Client Component로 전환, `useAuth` 연동. 미로그인 시 로그인/회원가입, 로그인 시 MY ARCHIVE/로그아웃 표시 (EDITIONS, ABOUT 메뉴 제거)
- `gateway/migrations/002_add_users.sql` — `sentitrack_users`, `sentitrack_email_verifications` 테이블 생성; `sentitrack_reviews`에 `user_id` 컬럼 및 FK 추가
- `gateway/package.json` — `bcryptjs`, `jsonwebtoken`, `resend` 의존성 추가; `@types/bcryptjs`, `@types/jsonwebtoken` devDependencies 추가
- `gateway/src/jwt.ts` — 신규 생성. `signToken` / `verifyToken` (30일 만료 JWT 유틸)
- `gateway/src/email.ts` — 신규 생성. Resend API 기반 이메일 인증 코드 발송 유틸
- `gateway/src/authRoutes.ts` — 신규 생성. `POST /api/auth/signup/request`, `POST /api/auth/signup/verify`, `POST /api/auth/login` 엔드포인트
- `gateway/.env` — 신규 생성. 로컬 개발용 환경변수 (JWT_SECRET, RESEND_API_KEY, RESEND_FROM_ADDRESS)
- `docker-compose.yml` — gateway 서비스에 `env_file: ./gateway/.env` 추가
- `.gitignore` — 프로젝트 루트에 신규 생성. `.env`, `node_modules`, `dist`, `.next` 등 제외
- `gateway/src/server.ts` — `registerAuthRoutes` 등록, `getAuthenticatedUserId` 헬퍼 추가, 리뷰 작성에 JWT 인증 필수화 (`user_id` INSERT 포함), `GET /api/me/reviews` 엔드포인트 추가

### 이유

- **향수 브랜드 디자인 고도화**: 단색 스와치 → 그라데이션, 카드 hover 인터랙션, 2컬럼 상세 레이아웃으로 니치 향수 브랜드 감성 강화
- **한국어 감성 분석 지원**: 영어 전용 DistilBERT에서 한국어 최적화 KoELECTRA 모델로 교체하여 한국어 리뷰 정확도 개선
- **런타임 에러 수정**:
  - mysql2 DECIMAL 타입이 문자열로 반환되어 `.toFixed()` 호출 시 발생하던 "is not a function" 에러 수정
  - `reviews.map()` 호출 시 `undefined` 에러 방어 (`?? []` 처리)
  - Next.js App Router에서 `React.use(params)` 사용 시 발생하는 "Response bindings is not a function" 에러 해결 (Server Component `await params` 방식으로 확정)
- **About 페이지 및 GNB 완성**: 브랜드 소개 페이지 추가 및 GNB 링크 연결
