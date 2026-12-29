# 향 탐색 카탈로그 v1

2026-12-17. 실제 향수 30종의 공식 제품 페이지를 확인하여 작성한 첫 카탈로그다. 한국 내 판매·재고 여부를 확인한 목록이나 시장 전체를 대표하는 표본은 아니다. Jo Malone London, Diptyque, Maison Margiela 각 10종이며 향의 차이를 비교하는 개발용 초기 범위다.

## 데이터 기준

- 원본: `gateway/catalog/fragrances.json`. 제품별 공식 URL, 확인일, 농도, 공개된 주요 노트, 한국어 요약, 분류 근거를 보존한다.
- 공식 설명을 그대로 복제하지 않고 짧게 요약한다. 제품 사진·리뷰·가격은 수집하지 않았다. 카드 색상은 서비스 자체 표현이다.
- 계열: 우디, 플로럴, 시트러스, 프루티, 그린, 아로마틱, 머스크, 앰버, 아쿠아틱, 시프레, 구르망. 복수 계열을 허용한다.
- 특징: 달콤한, 스파이시한, 파우더리한, 스모키한, 산뜻한, 크리미한, 흙내음, 깨끗한, 짭조름한.
- 위 분류는 공식 국제 표준이라고 주장하지 않는 서비스용 편집 분류다. 공식 브랜드 분류가 있으면 참고하되, 모든 태그를 `EDITORIAL_FROM_OFFICIAL`로 명시한다. `classificationBasis`에서 판단 근거를 확인할 수 있다.
- 노트는 공식 페이지에서 확인한 일부 주요 노트다. 전체 원료·알레르기 성분 목록이 아니며, top/middle/base가 확인되지 않은 제품에는 그 단계를 임의 배정하지 않는다.
- 바닐라 등의 노트가 존재한다는 사실만으로 단맛 수치를 만들지 않는다. 특징의 부재는 그 특징이 없다는 뜻이 아니라 이번 편집에서 확인·부여하지 않았다는 뜻이다.
- 농도가 다른 동명 제품은 별개 제품이다. 안정적인 slug를 사용하고 용량별로 개수를 늘리지 않는다.
- 지속력과 발향 수치는 null이다. 현재 화면은 향 탐색과 리뷰 기록이며 개인화 추천은 아직 구현하지 않았다.

## 저장·조회 방식

`004_add_fragrance_catalog.sql`은 기존 상품에 nullable `catalog_key`(unique), `fragrance_profile`(JSON)을 추가하고 가격 컬럼을 nullable로 바꾼다. 기존 값과 리뷰 FK는 보존한다.

`005_seed_verified_fragrances.sql`은 JSON 원본에서 생성된다. 고유 키로 upsert하므로 재실행해도 같은 상품 ID를 유지한다. 기존 샘플 10종의 이름·ID·가격·리뷰를 실제 제품으로 덮어쓰지 않는다. 신규 제품 가격은 알 수 없는 값인 NULL이며 API와 화면에서 가격을 제외했다.

목록 API는 카탈로그 키와 프로필이 있는 제품만 반환한다. 기존 샘플 상세와 내 리뷰는 유지되며 샘플 상세에는 출처 미확인을 표시한다. 기존 프로필 하드코딩 파일 `frontend/lib/fragranceProfile.ts`는 사용처가 없어 2026-12-29에 삭제했다.

## 검증 명령

저장소 루트에서:

```powershell
node gateway/scripts/catalog.mjs
node gateway/scripts/catalog.mjs --write # 데이터 편집 후 seed 재생성할 때만
```

게이트웨이 디렉터리에서 `npm.cmd run build`, `npm.cmd test`, `npm.cmd run catalog:check`. 프론트엔드 디렉터리에서 `npm.cmd run build`.

## 기존 DB에 적용

초기 migration 001~003이 적용된 MySQL 8 DB가 필요하다. 기존 볼륨에서는 Compose 재시작만으로 004~006이 실행되지 않는다. 변경 전 대상 DB와 백업을 확인하고, 004 → 005 → 006 → 게이트웨이/프론트 배포 순서로 적용한다. 새 API를 DB보다 먼저 배포하면 조회가 실패한다. 반대로 005 적용 후 앱을 교체하기 전까지는 구버전 홈이 가격 NULL인 신규 상품을 표시하다 오류를 낼 수 있으므로, 두 단계를 연달아 실행한다.

`main` push 시 `deploy.yml`이 DB 준비 → 전체 migration → 앱 교체 순서로 자동 실행한다. migration이 실패하면 배포를 중단하고 기존 앱 컨테이너를 유지한다.

게이트웨이 의존성이 설치된 환경에서 실제 대상에 맞는 `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME`을 환경변수로 설정한다. 도구에는 운영 DB 기본값이 없고, 비밀값을 문서나 명령 이력에 직접 쓰지 않는다.

```powershell
node gateway/scripts/migrate-catalog.mjs         # 상태 조회만
node gateway/scripts/migrate-catalog.mjs --apply # 지정한 DB에 004, 005 적용
```

새 로컬 DB는 기존 Compose 초기화 마운트를 통해 SQL을 순서대로 적용한다. 기존 볼륨을 삭제해서 적용하지 않는다. DDL은 MySQL의 암묵적 commit 특성을 갖는다. seed는 별도 transaction이다. 실패 시 상태를 확인한 뒤 재실행할 수 있도록 작성했지만 이번 환경에서는 실제 MySQL 재실행 검증을 하지 못했다.

## 읽기 전용 화면 미리보기

DB 없이 UI 확인만 할 수 있는 별도 fixture다. 로그인·리뷰 저장은 작동하지 않는다. fixture ID는 DB의 제품 ID가 아니며 절대로 운영 seed나 리뷰에 사용하지 않는다.

터미널 A, 루트:

```powershell
node gateway/scripts/preview-catalog.mjs
```

터미널 B, frontend:

```powershell
$env:GATEWAY_URL='http://127.0.0.1:4100'
npm.cmd run dev -- --hostname 127.0.0.1 --port 3100
```

접속: `http://127.0.0.1:3100`. 실제 게이트웨이로 테스트할 때는 GATEWAY_URL을 실제 로컬 주소로 되돌린다.

## 이번 확인 결과

2026-12-18 로컬 데이터 품질 점검: `FRAGRANCE_AUDIT.md`에 판단·코드 설명·후속 과제, `FRAGRANCE_COVERAGE.md`에 자동 집계를 기록했다. gateway 테스트 11개·build·catalog:check·집계 문서 일치 검사 통과. DB·Docker와 공식 페이지 재조회는 이번 점검에 포함되지 않는다. 아래는 2026-12-17 초기 구현 당시 검증 기록이다.

- frontend production build, gateway TypeScript build 통과.
- 테스트 8개 통과: 출처/분류 검증, SQL 분리, seed의 키 기반 생성, JSON DTO, 검색·교차 필터·빈 결과·미확인 데이터 처리.
- 생성된 seed와 JSON 원본 일치 확인.
- 읽기 전용 fixture를 통한 홈·상세 2개 HTTP 200, 가격 기호 미노출, 상세 공식 출처 링크 확인.
- 미검증: 실제 MySQL 신규/기존 DB 적용 및 재실행, 실제 로그인/리뷰 저장 회귀, 화면 시각·모바일·브라우저 입력 검증. Docker/MySQL 명령을 찾지 못했고 브라우저 호스트 및 Chrome 접근이 실패했다.
- 운영 DB 적용, 커밋, push, 배포는 수행하지 않았다.

제품별 출처 목록은 `FRAGRANCE_SOURCES.md` 참조.
