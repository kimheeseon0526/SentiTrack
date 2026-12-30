# SentiTrack

**[핵심 성과 한 페이지 요약](docs/PORTFOLIO_SUMMARY.md)**

## 향 탐색 카탈로그 개발

실제 향수 30종의 출처와 향 정보, 가격 없는 탐색 화면을 추가했습니다. [카탈로그 적용·검증 안내](docs/FRAGRANCE_CATALOG.md)와 [공식 출처 목록](docs/FRAGRANCE_SOURCES.md)을 참고하세요. 기존 DB에는 migration 004~006을 먼저 적용해야 합니다. 현재 개발 변경의 실제 DB 적용·운영 배포는 아직 수행하지 않았습니다.

글로벌 쇼핑몰(향수 커머스)용 실시간 리뷰 감성 모니터. 리뷰가 등록되는 즉시 감성(POSITIVE/NEGATIVE/MIXED/NEUTRAL)을 추론해 기록하고, 사용자별 아카이브에서 선호/비선호 향을 통계로 보여준다.

## 주요 기능

- 상품별 리뷰 작성과 감성 자동 분류 (POSITIVE / NEGATIVE / MIXED / NEUTRAL). KoELECTRA는 POSITIVE와 NEGATIVE만 판정하며, MIXED와 NEUTRAL은 Gemini 재판정에서만 나온다.
- 이메일 인증 기반 회원가입/로그인 (JWT)
- 로그인 사용자의 리뷰 아카이브 — 선호/비선호 향 카테고리 통계
- MLflow를 통한 추론 요청 로깅 (모델명, confidence, latency)
- (옵트인) confidence 90% 미만 리뷰는 Gemini API(`gemini-3.5-flash-lite`)로 재판정하고, 성공하면 그 라벨을 최종 라벨로 저장·표시. 키가 없거나 호출이 실패하면 KoELECTRA 라벨을 유지
- 판정 전 라벨, 판정 경로(`KOELECTRA` / `GEMINI` / `KOELECTRA_FALLBACK`), 판정 이유, 입력 절단 여부를 리뷰와 함께 저장
- 512토큰을 넘는 리뷰는 KoELECTRA가 앞부분만 분석하고 그 사실을 표시. 추론이 실패하면 라벨을 만들지 않고 오류로 처리

## 기술 스택과 서비스 구조

| 레이어 | 기술 |
|--------|------|
| 프론트엔드 | Next.js (App Router, TypeScript) |
| 게이트웨이 | Node.js (TypeScript, Fastify) |
| 추론 서버 | Python (FastAPI) + HuggingFace(KoELECTRA) + MLflow |
| DB | MySQL 8.0 |
| 인프라 | Docker Compose |

```
frontend (Next.js) → gateway (Fastify) → inference (FastAPI, KoELECTRA)
                            ↓
                          MySQL
```

- 외부 노출: Next.js만 `sentitrack.levelupseon.com`으로 노출
- 내부망 전용: 게이트웨이, 추론 서버는 외부 도메인 없이 `shared-net` 내부 통신만 사용
- OCI(Oracle Cloud) 인스턴스의 `nginx-proxy` + `acme-companion` + `shared-net` 구조를 재사용

## 실행 방법 (로컬 개발)

```bash
git clone <repo>
cd SentiTrack

# gateway/.env 파일을 직접 작성 (.env는 git에서 제외됨)
# 필요한 변수: JWT_SECRET, RESEND_API_KEY, RESEND_FROM_ADDRESS

# (옵트인) 저신뢰 리뷰 재분류 에이전트를 쓰려면 프로젝트 루트에 .env 파일을 만들고
# GEMINI_API_KEY=... 를 추가 (미설정 시 기본값은 빈 문자열이며 에이전트 경로는 자동 skip)

docker compose up --build
```

- 프론트엔드: http://localhost:3000
- 게이트웨이: http://localhost:4000 (내부용)
- 추론 서버: http://localhost:8000 (내부용, `/health`로 상태 확인)
- DB: `localhost:3307` (MySQL, 로컬 전용 자격증명)

운영 배포는 `docker-compose.prod.yml` + `.github/workflows/deploy.yml`(OCI 서버로 SSH 배포)로 자동화되어 있다. 배포 전에 `eval-harness.yml` 평가와 `pre-deploy-checks.yml` 점검을 먼저 실행하며, 하나라도 실패하면 이미지 빌드와 배포를 시작하지 않는다.

## CI — 평가와 배포 전 점검

세 워크플로로 분리되어 있다.

- **`.github/workflows/eval-harness.yml`** — `main` 배포 때마다 배포의 선행 조건으로 실행되고, `python-inference/**` 변경이 있는 `feat/**` push와 PR에서도 자동 실행. `GEMINI_API_KEY`를 절대 주입하지 않아 에이전트 경로는 항상 skip되고, KoELECTRA 단독 결정론적 결과만 검증한다. 단위 테스트를 먼저 실행하고, `scripts/evaluate_clause_normalization.py` + `scripts/evaluate_predict_endpoint.py`를 실행한 뒤 `scripts/check_regression.py`로 `python-inference/evaluation/baseline.json`과 비교해 정확도 하락·회귀 증가 시 실패(exit 1)한다.
- **`.github/workflows/pre-deploy-checks.yml`** — 배포의 선행 조건이며 `feat/**` push와 PR에서도 자동 실행. 게이트웨이 테스트, 이미지 3개의 빌드와 응답 확인, MySQL 8.0 migration 점검을 병렬로 실행한다. migration은 현재 운영 스키마에서 시작해 전체 SQL을 두 번 적용하고, 기존 리뷰가 보존되는지와 두 번째 적용 후 DB가 바뀌지 않는지 확인한다.
- **`.github/workflows/eval-harness-agent.yml`** — `workflow_dispatch`(수동 실행)만. GitHub Secrets의 `GEMINI_API_KEY`를 주입해 에이전트를 포함한 전체 평가를 실행하고, `agent_invoked_count`/`agent_correction_count`/`agent_regression_count`를 Job Summary에 출력한다. Gemini 응답은 매 실행마다 달라질 수 있어 baseline과 비교해 빌드를 실패시키지 않는다(순수 리포트용).

**`evaluation/baseline.json` 갱신 정책**: 이 파일은 CI가 비교하는 회귀 기준선이며, 의도적인 개선(예: 정규화 규칙 추가, 새 clause 패턴 대응)으로 수치가 실제로 좋아졌을 때만 담당자가 `scripts/evaluate_predict_endpoint.py` + `scripts/evaluate_clause_normalization.py`를 재실행해 새 수치를 직접 확인한 뒤 수동으로 갱신한다 — CI가 자동으로 덮어쓰지 않는다.

## 운영 주소

- 서비스: `sentitrack.levelupseon.com` (Next.js만 외부 노출)
- 실제 운영 서버: OCI 인스턴스 (내부망 전용, 주소는 비공개 secrets로 관리)
- 과거 사용됐던 EC2 인스턴스는 더 이상 서비스에 쓰이지 않는다.

## AI 고도화 — 최종 확정 지표

### 현재 방식: 확신도 90% 미만을 Gemini로 재판정

**새 최종 확인용 100건 정확도: 0.76 (76/100)**, KoELECTRA 단독 0.42 (42/100). 2026-12-30에 503 재시도를 포함한 현재 방식을 새 리뷰로 한 번 측정했다(95% 신뢰구간 약 0.67~0.83).

| 정답 라벨 | 맞힘 | precision | recall |
|---|---|---|---|
| POSITIVE | 22/24 | 0.61 | 0.92 |
| NEGATIVE | 20/25 | 0.77 | 0.80 |
| MIXED | 17/23 | 0.89 | 0.74 |
| NEUTRAL | 17/28 | 0.89 | 0.61 |

- Gemini 호출 53건 중 6건 실패. 고친 건수 36건, 망가뜨린 건수 2건.
- 가장 약한 부분은 NEUTRAL이다. 오답 24건 중 12건은 KoELECTRA 확신도가 90% 이상이라 Gemini에 전달되지 않았다.
- 한 사람이 판정한 합성 리뷰다. 실제 사용자 리뷰의 성능을 뜻하지 않는다.

#### 채택하지 않은 개선안: 지시문 수정과 95% 기준 (2026-12-30)

개선용 100건의 오답을 분석해 Gemini 지시문을 두 번 고치고 호출 기준을 95%로 올렸다. 개선용에서는 83건에서 91건으로 늘었지만, 새 최종 확인용 100건에서는 늘지 않았다.

| 새 최종 확인용 100건 | 정답 | 호출 | 실패 |
|---|---|---|---|
| **현재 방식 (최초 지시문, 90%)** | **76** | 53 | 6 |
| 개선안 (수정 지시문, 95%) | 75 | 65 | 18 |

- 점수가 높지 않으면 되돌린다고 측정 전에 정했으므로, 호출이 적은 현재 방식을 유지했다.
- 두 방식 모두 Gemini의 답을 받은 32건은 정답 수가 28건으로 같았다. 개선용에서 보인 지시문의 효과가 새 리뷰에서는 확인되지 않았다.
- 개선안은 호출 실패가 많았다. 길어진 지시문 때문인지, 일시적인 현상인지는 확인하지 못했다.
- 개선용 점수는 실패한 호출을 한 번 더 시도한 결과라 실패의 영향이 드러나지 않았다.
- 비교에 쓴 코드는 커밋 `26ab976`에 있다.

#### 이전 최종 확인 (2026-12-28)

**최종 확인용 100건 정확도: 0.72 (72/100)**, KoELECTRA 단독 0.42 (42/100). 호출 기준을 정할 때 쓰지 않은 데이터를 서비스와 같은 방식으로 한 번 측정했다(95% 신뢰구간 약 0.63~0.80).

| 정답 라벨 | 맞힘 | precision | recall |
|---|---|---|---|
| POSITIVE | 22/25 | 0.56 | 0.88 |
| NEGATIVE | 22/25 | 0.71 | 0.88 |
| MIXED | 16/25 | 0.94 | 0.64 |
| NEUTRAL | 12/25 | 0.92 | 0.48 |

- Gemini 호출 54건 중 6건 실패(모두 Google 서버의 일시적 503 오류). 측정 당시에는 재시도가 없었고, 이후 503만 1초 뒤 한 번 재시도하도록 바꿨다. 0.72는 재시도 추가 전 점수다. 고친 건수 32건, 망가뜨린 건수 2건.
- 가장 약한 부분은 NEUTRAL이다. MIXED와 NEUTRAL은 Gemini만 판정할 수 있어, KoELECTRA 확신도가 90% 이상이거나 호출이 실패하면 놓친다.
- 한 사람이 판정한 합성 리뷰이며 네 라벨을 같은 비율로 맞춘 데이터다. 실제 사용자 리뷰의 성능을 뜻하지 않는다.

#### 호출 기준을 정한 과정

직접 판정한 합성 리뷰 200건을 개선용 100건과 최종 확인용 100건으로 나눴다. 개선용 100건의 Gemini 답을 한 번씩 받아 두고 호출 기준별 정답 수를 비교했다.

| Gemini 호출 기준 | 호출 | 문장 분리 규칙 사용 | 규칙 제거 |
|---|---|---|---|
| 호출 안 함 | 0 | 43 | 45 |
| 70% 미만 (이전 방식) | 20 | **57** | 61 |
| 80% 미만 | 33 | 66 | 70 |
| **90% 미만 (현재 방식)** | 50 | 77 | **83** |
| 95% 미만 | 63 | 81 | 87 |
| 98% 미만 | 82 | 84 | 86 |
| 전부 호출 | 100 | 86 | 86 |

- 문장 분리 규칙은 확신도 90% 미만인 4건을 고치고 95% 이상인 6건을 틀리게 바꿨다. 앞의 4건은 이제 Gemini가 다시 판정하므로 규칙을 서비스에서 제거했다.
- 이 표로 기준을 골랐으므로 83은 최종 성능이 아니다. 최종 성능은 최종 확인용 데이터의 점수를 사용한다.
- 규칙 제거 열은 규칙이 있을 때 받은 Gemini 답으로 계산한 근사치다. 실패한 6건은 한 번 더 호출해 답을 받았다.

### 과거 기록: 문장 분리 규칙 사용 시기

이 아래의 수치와 "실제 `/predict`" 표기는 규칙을 제거하기 전 측정이다.

> **2026-12-28 평가 라벨 수정**: 라벨 기준과 맞지 않던 평가 데이터 3건(`eval-008`, `eval-023`, `eval-030`)의 정답을 고쳤다. 모델과 코드는 그대로이며 정답만 바뀌었다. KoELECTRA 단독 기준으로 다시 측정한 결과는 아래와 같고, 이 절의 나머지 표와 수치는 모두 수정 전 라벨 기준의 과거 기록이다.
>
> | 지표 (실제 `/predict`, KoELECTRA 단독) | 수정 전 라벨 | 수정 후 라벨 |
> |---|---|---|
> | 전체 정확도 | 0.60 (24/40) | **0.525 (21/40)** |
> | POSITIVE/NEGATIVE 정확도 | 1.0 (20/20) | **0.905 (19/21)** |
> | MIXED Recall | 0.40 (4/10) | **0.25 (2/8)** |
> | MIXED Precision | 1.0 (4/4) | **0.50 (2/4)** |

KoELECTRA 이진 분류기는 대조/혼합 문장을 문장 전체 단위로 판단하는 구조적 한계가 있어, clause split(절 분리) + 절 텍스트 정규화를 실제 `/predict`에 배선해 MIXED 라벨을 도입했다. 아래 KoELECTRA 표는 오프라인 실험 수치가 아니라 **로컬 FastAPI `/predict` 엔드포인트를 40건 평가셋 전체에 실제로 호출하여 측정한 최종 프로덕션 수치**다 — 외부 LLM API 호출과는 무관하다 (2026-07-21 기준, 커밋 `f4e0a09` → `8b5e869`).

| 지표 (실제 `/predict` 기준) | 값 |
|---|---|
| MIXED Recall (clause split + normalization 연결 후) | **0.30** (연결 전 0.20) |
| MIXED Precision | 1.0 |
| POSITIVE/NEGATIVE 정확도 | 1.0 (회귀 없음) |
| False MIXED (신규 오탐) | 0건 |
| 코드 테스트 | 160 passed (성능 지표가 아니라 테스트 스위트 전체 결과) |

LLM structured output 경로는 2026-07-28에 `google/gemma-4-26b-a4b-it:free` 고정 모델 한 종류만 사용해 40건 전체를 별도 캐시로 평가했다. 실행 조건은 `prompt_version=sentiment-aspect-v2-taxonomy`, `schema_version=llm-sentiment-schema-v2-taxonomy`, 평가 데이터 `SYNTHETIC` 40건(POSITIVE/NEGATIVE/MIXED/NEUTRAL 각 10건)이다. 최초 live 평가는 실제 API 호출 40건으로 40건 모두 성공했고, 동일 캐시 cache-only 재평가는 외부 API 호출 0건으로 같은 예측과 지표를 재현했다.

| 지표 (LLM 고정 모델 v2 taxonomy 전체 평가, 40/40건) | 값 |
|---|---|
| 모델 | `google/gemma-4-26b-a4b-it:free` 단일 고정 모델 |
| Overall 정확도 | **1.0000 (40/40)** |
| 클래스별 정확도 | POSITIVE 10/10, NEGATIVE 10/10, MIXED 10/10, NEUTRAL 10/10 |
| Aspect name Precision / Recall / F1 | 0.8679 / 0.8846 / **0.8762** |
| Aspect name+sentiment pair Precision / Recall / F1 | 0.8545 / 0.8868 / **0.8704** |
| Evidence validation | **1.0000** |
| Taxonomy violations | 0 |
| Missing / additional aspect rows | 6 / 7 |
| resolved_model_distribution | `google/gemma-4-26b-a4b-it:free` = 40 |
| cache-only 재평가 외부 API 호출 | 0건 |

한계도 함께 해석해야 한다. 이 결과는 모두 합성 데이터 40건으로 만든 균형 잡힌 소규모 평가셋 기준이며, 실제 사용자 리뷰에 대한 일반화 성능을 보장하지 않는다. `exact_match_accuracy=1.0`은 Overall 라벨 exact match만 의미하고 Aspect 완전 일치를 의미하지 않는다. Aspect 수준에서는 missing aspect row 6건과 additional aspect row 7건이 남아 있으며, 무료 모델의 향후 가용성은 변할 수 있다.

과거 v1 cache-only 기록은 별도 부분 평가로 보존한다. 아래 수치는 `openrouter/free`/`sentiment-aspect-v1` 조합으로 40건 중 캐시에 있던 31건만 네트워크 호출 없이 검증한 결과이며, 최신 v2 고정 모델 40건 전체 평가와 모델·prompt·schema·평가 범위가 달라 직접적인 전후 성능 비교가 아니다.

| 지표 (LLM 캐시 전용 평가, 31/40건) | 값 |
|---|---|
| MIXED Precision / Recall / F1 | 1.0 / 1.0 / 1.0 |
| Overall 정확도 | 0.9677 (30/31) |

> Overall 정확도는 이전에 `0.9355(29/31)`로 기록됐으나, 이는 캐시 선택 정책이 last-write-wins(같은 키에 나중에 쓴 값이 이전 값을 덮어씀)였을 때 읽힌 값이다. 캐시를 write-once/first-write-wins(같은 키의 최초 응답을 항상 보존)로 고친 뒤 같은 31/40건 cache-only 평가를 다시 실행하면 `0.9677(30/31)`이 나온다. **모델·프롬프트·평가 데이터셋은 변경되지 않았으며, 중복 캐시 중 어느 과거 예측 응답을 평가 입력으로 사용하는지가 변경된 결과다.** LLM 성능이 개선된 것이 아니다. 상세 원인과 재현 절차는 [`docs/SENTITRACK_AI_ENHANCEMENT_LOG.md`](docs/SENTITRACK_AI_ENHANCEMENT_LOG.md)에 기록되어 있다.

수치의 산출 과정, 오프라인 실험값과의 차이, 원인 분석은 [`docs/SENTITRACK_AI_ENHANCEMENT_LOG.md`](docs/SENTITRACK_AI_ENHANCEMENT_LOG.md)에 날짜별로 누적 기록되어 있다.

## 현재 한계

- **LLM 캐시 재현성**: 캐시가 세션 간 last-write-wins로 덮어써지던 버그는 write-once 정책 + 충돌 감지로 코드 레벨에서 수정됐다(상세: [`docs/SENTITRACK_AI_ENHANCEMENT_LOG.md`](docs/SENTITRACK_AI_ENHANCEMENT_LOG.md) 기술 부채 1번). 다만 이미 드리프트됐던 과거 캐시 파일의 값 자체를 자동으로 복구하지는 않는다.
- **LLM 평가 범위**: 최신 고정 모델 평가는 40건 전체를 완료했지만 모두 합성 데이터 기반의 소규모 균형 평가셋이다. 실제 사용자 리뷰 기반 별도 검증셋은 아직 없다.
- **DB 계정 정합성**: 운영 DB의 root 계정 비밀번호와 `.env`의 `DB_PASSWORD`가 불일치한다 (앱 계정은 정상 동작하며 마이그레이션 수행에는 지장 없음).
- **기존 데이터 미재채점**: 버그 수정 이전에 저장된 리뷰(예: id=2)는 재분석하지 않아 여전히 이전 라벨로 남아있다.
- **Gemini 의존**: 키가 없거나 호출이 실패하면 MIXED와 NEUTRAL 리뷰도 POSITIVE 또는 NEGATIVE로 저장된다. confidence_score는 최종 라벨이 아니라 KoELECTRA의 확신도다.
- **저신뢰 리뷰 재분류 에이전트**: 최종 라벨·DB·화면까지 연결했다. 현재 모델 `gemini-3.5-flash-lite`의 2026-12-24 측정 결과(합성 40건, 1회 실행): 저신뢰 9건 호출, 실패 0건, correction 7건 / regression 0건, 정확도 0.60 → 0.775(24/40 → 31/40). 2026-12-28에 수정한 라벨로 같은 실행 결과를 다시 채점하면 0.525 → 0.70(21/40 → 28/40)이다(Gemini를 다시 호출하지 않고 기록된 건수로 계산). 수정 전 라벨 기준으로 남은 오답 9건은 모두 confidence 70% 이상이라 Gemini로 전달되지 않았다. 표본이 작고, `NEUTRAL` 선택지는 이 평가 결과를 본 뒤 추가했으므로 실제 리뷰 성능으로 일반화할 수 없다. 과거 `gemini-2.5-flash`로 측정한 40건 결과: 저신뢰 9건 중 5건 성공 응답(4건은 재시도 후에도 실패해 안전하게 KoELECTRA 라벨로 폴백), correction 2건 / regression 0건, 정확도 0.60 → 0.65. 이 과거 수치는 `NEUTRAL` 선택지 추가와 지시문 한글화 전 결과이며, 모델과 호출 실패 건수도 달라 직접 비교하지 않는다. 호출은 최대 10초(연결·읽기 단계별 제한)이며, 503 오류만 1초 뒤 한 번 재시도한다(최악의 경우 약 21초). 무료 등급은 입력 내용이 Google 제품 개선에 쓰일 수 있어 입력 화면에 안내한다. 운영 키 등록과 배포는 아직 하지 않았다. 이전에 쓰던 Anthropic(Claude) 구현은 `python-inference/agent/anthropic_agent_runner.py`에 완전히 동작하는 상태로 보존(현재는 비활성, 향후 provider 비교용).
- 보안/운영 점검에서 발견된 나머지 항목은 [`DEPLOYMENT_FIXES.md`](DEPLOYMENT_FIXES.md) 체크리스트로 별도 관리한다.

- **긴 리뷰**: KoELECTRA는 앞 512토큰만 읽으므로 결론이 끝에 있으면 놓칠 수 있다. 수정 전에는 한도를 넘으면 오류를 숨기고 `NEGATIVE`, 확신도 `0`으로 저장했다. 운영 DB에 이런 리뷰가 있는지는 확인하지 않았다.

## 상세 문서

- [`docs/sessions/2026-07-21-summary.md`](docs/sessions/2026-07-21-summary.md) — 2026-07-21 작업 요약 (버그 수정, 배포 장애 대응, 최종 평가)
- [`docs/SENTITRACK_AI_ENHANCEMENT_LOG.md`](docs/SENTITRACK_AI_ENHANCEMENT_LOG.md) — AI 고도화 전 과정 누적 기록 (진단 → 실험 → 운영 반영)
- [`CHANGELOG.md`](CHANGELOG.md) — 날짜별 코드 변경 이력
- [`DEPLOYMENT_FIXES.md`](DEPLOYMENT_FIXES.md) — 배포/보안 점검 체크리스트
