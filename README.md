# MLB 기록 분석 서비스

1871~2025년 MLB·니그로리그 공개 기록(Lahman Baseball Database, 약 38만 행)으로 만든 **기록 열람·분석 웹 서비스**입니다.
원본 데이터를 정제해 리그 평균·구장 보정·득점 가중치가 필요한 세이버메트릭스 지표를 직접 계산하고,
선수·팀 기록표와 리더보드로 보여 줍니다.

데이터 분석가가 **AI 코딩 에이전트(Claude Code)로 데이터 처리부터 웹 화면까지 직접 구현**해 본 프로젝트입니다.

## 무엇을 만들었나

| 화면 | 내용 |
|---|---|
| 선수 기록표 (`/players/[id]`) | 타격·투구·수비 시즌별 기록, 기본 · 세이버 · Statcast · 시대 보정 탭, 리그 1위 강조, 유사 선수 |
| 리더보드 (`/leaders`) | 시즌·통산 부문별 순위 (규정타석·규정이닝 적용, 리그 선택) |
| 팀 (`/teams`, `/teams/[franchID]`) | 프랜차이즈별 연도 기록 |
| 분석 (`/analysis`) | 질문 하나에 결과 표 하나 — 득실점·WAR로 본 팀 승수, 명예의 전당 JAWS, MVP·사이영 투표 vs WAR 1위 |
| 용어집 (`/glossary`) | 지표 정의·계산식·표기 범례 |

## 구조

```
 data/lahman/*.csv (원본)
   │
   ├─▶ pipeline/ (Python + DuckDB, 1회 약 8초)
   │     01_staging       타입 지정 적재 — 쓰는 컬럼이 사라지면 여기서 실패
   │     02_league        리그 평균 · 득점 환경 · wOBA 가중치 · FIP 상수
   │     03~06            OPS+ · wOBA · wRC+ · ERA+ · FIP · WAR 성분
   │     metrics/*.json+.sql  사용자 지표 (시대 보정 · 압도도 · WAR …)
   │     analyses/*.json+.sql 분석 (팀 승수 · 명예의 전당 · 수상 투표) — 알려진 값 대조 검사 필수
   │     checks           공개 사이트 대조 · 매핑 검사 — 실패하면 출력하지 않음
   │     ▼
   │   data/derived/*.csv
   │
   └─▶ Next.js 앱 (src/lib → 화면)
         csv.ts       인코딩 자동 판별 · BOM · CRLF 처리
         lahman.ts    지연 로딩 + 조회 색인 (콜드 1회 약 0.5초, 이후 재파싱 없음)
         leaders.ts   연도·리그별 1회 집계 캐시 — 기록표 강조와 리더보드가 같은 집계로 판정
```

## 지표와 검증

계산식은 공개 사이트(Baseball-Reference·FanGraphs) 표기값과 **대조 실험으로 골랐습니다.**

| 지표 | 기준 사이트 | 대조 결과 |
|---|---|---|
| OPS+ | bbref | 31건, 평균 절대오차 1.19 |
| ERA+ | bbref | 11건, 평균 절대오차 0.27 |
| wOBA | FanGraphs | 3건, 평균 +0.007 |
| wRC+ | FanGraphs | 4건, 평균 절대오차 2.5 |
| FIP | FanGraphs | 5건, **오차 0** |
| WAR (통산) | bbref | 50 WAR 이상 315명, 상관 야수 .935 · 투수 .960 (`/analysis/war_check`) |
| WAR (팀 합) | 득실점 피타고라스 승수 | 2,722 팀-시즌, 상관 .979 · 평균 오차 2.2승 (`/analysis/team_wins`) |

- **OPS+**: 리그 평균에 투수 타격을 넣느냐, 구장 계수를 어떻게 쓰느냐에 따라 오차가 8.2~9.5 → 1.4까지 달라졌습니다.
  투수 타격 제외 + √BPF 조합을 택했습니다 (득점은 대략 OPS²에 비례하므로 OBP·SLG에는 제곱근).
- **wOBA 가중치**: Lahman에는 타석별 기록이 없어 연도마다 BaseRuns 득점 추정식의 편미분으로 유도했습니다.
  아웃 가치에 이닝 비용을 더하는 보정 전에는 홈런 가중치가 2.26으로 FanGraphs(2.00)보다 컸고, 보정 후 ±0.02 안으로 들어왔습니다.
- **WAR 검증**: 팀 WAR 합을 득실점 기대 승수와 맞춰 보니 1960년 이전 팀 WAR이 덜 퍼져 있었습니다(기울기 1.12~1.26).
  투수 WAR을 FIP·RA9 평균으로 두면 팀 실점의 인플레이 타구 몫 절반이 아무에게도 배분되지 않는 것이 원인이어서,
  bbref처럼 야수 수비 몫을 보정한 RA9 기반으로 바꾸고 투수의 타격도 넣었습니다(기울기 0.93~1.05, 오차 3.18 → 2.23승).
- **시대 보정**: "그 시즌을 2025년에 쳤다면"을 비율법·차이법·z점수법으로 비교해, 타격은 차이법, ERA는 비율법을 택했습니다
  (근거와 예시는 [`pipeline/README.md`](pipeline/README.md)).

계산 근거와 실험 기록은 [`pipeline/README.md`](pipeline/README.md)에 있습니다.

## 데이터 함정과 처리

| 문제 | 처리 |
|---|---|
| 미기록(빈 값)과 실제 0이 섞임 — 0으로 바꾸면 도루가 없던 시대에 "전원 0개 → 전원 1위" 강조 버그 (실제 발생) | 빈 값은 `null`로 두고 화면 `—`, 순위에서 제외 |
| 시즌 중 이적한 선수의 팀별 행을 강조하면 합계와 어긋남 (실제 발생) | 리그 시즌 전체 행(단일 팀 또는 2TM 합계)에서만 1위 판정 |
| 상대 타자 수(BFP)가 아웃보다 적은 행 | 미기록으로 처리, 유효 행이 적은 리그 시즌은 비율 미산출 |
| 데이터셋 교체 때 인코딩(Latin-1 → UTF-8)·BOM·컬럼 삭제가 조용히 바뀜 | 바이트로 인코딩 판별, BOM 제거, 적재 단계에서 컬럼 누락 시 실패 |
| 니그로리그는 같은 리그에서도 팀 경기 수 편차가 큼 | 규정타석·규정이닝을 리그가 아니라 **팀 경기 수** 기준으로 |

## 지표를 추가하는 방법

`pipeline/metrics/`에 **JSON 정의 + SQL** 한 쌍만 두면 파이프라인 출력, 기록표 컬럼, 리더보드 부문, 1위 강조, 용어집까지 자동으로 붙습니다.
앱 코드는 고치지 않습니다. 성분은 행 단위의 더할 수 있는 값(합계·분자·분모)으로 두어, 이적 시즌·통산 집계에서 비율을 평균 내는 오류를 막습니다.

## AI 코딩 에이전트 활용 범위

- **직접 한 것**: 어떤 지표를 만들지, 계산식 후보와 선택 근거, 공개 사이트 대조 기준, 데이터 함정 판단, 화면 구성
- **에이전트에 맡긴 것**: 파이프라인 SQL·Python, Next.js 화면과 데이터 계층 구현, 검증 스크립트 작성
- **확인 방법**: 공개 사이트 수치 대조(파이프라인 `checks`), 검증 실패 시 출력 중단, 프로덕션 빌드 + 화면 스모크 테스트(`smoke_pages.py`)

## 실행

데이터는 저장소에 포함하지 않습니다.

1. [SABR Lahman Baseball Database](https://sabr.org/lahman-database/)에서 2025년판 CSV를 받아 `data/lahman/`에 둡니다
   (People · Batting · Pitching · Fielding · Teams · TeamsFranchises · Appearances · FieldingOFsplit ·
   HallOfFame · AwardsSharePlayers · BattingPost · PitchingPost)
2. 파이프라인과 앱:

```bash
python -m venv pipeline/.venv
# (Linux·macOS에서는 .venv/Scripts/python 대신 .venv/bin/python)
pipeline/.venv/Scripts/python -m pip install -r pipeline/requirements.txt
pipeline/.venv/Scripts/python -I pipeline/run.py      # data/derived 생성 (검증 실패 시 출력 안 함)

npm install
npm run build && npm start                             # http://localhost:3000
```

- Statcast 지표는 Baseball Savant 데이터를 따로 받아야 합니다(`pipeline/fetch_external.py`). MLB 소유 데이터라 저장소에 넣지 않으며, 없어도 나머지는 동작합니다.

## 스택

Python · DuckDB · SQL · Next.js 16 (App Router) · React 19 · TypeScript · Tailwind CSS 4

## 데이터 출처

- 기록: SABR Lahman Baseball Database (1871–2025) — 이용 조건은 원 배포처를 따릅니다
- 대조 기준: Baseball-Reference, FanGraphs 공개 수치
