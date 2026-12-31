# MLB 기록 분석 서비스

## In English

A baseball analytics project built on public MLB records (Lahman, 1871–2025, and Retrosheet play-by-play).
It calculates sabermetric metrics from raw data, checks them against published values, and answers one question per analysis.
The figures below come from the public edition, which uses no Statcast data.

| Question | Result |
|---|---|
| Are the metrics right? | OPS+ differs from Baseball-Reference by 1.06 points on average (34 published values). Career WAR correlates .936 for position players and .959 for pitchers (315 players with 50 or more career WAR) |
| How far can one season be trusted? | Beta-binomial estimates of how many plate appearances it takes before a player's own record counts as much as the league average: about 51 for strikeout rate, about 240 for on-base percentage |
| How well can next season be predicted? | Error 79.1 for my state-space model, 80.1 for Marcel, a widely used public baseline (repeating last season = 100, average of 12 statistics, 2015–2025). The 80% ranges covered 80% of actual results |
| Is clutch hitting a skill? | Mostly not. Even over whole careers, only 12.5% of the difference between hitters (batting average with runners in scoring position minus bases empty) was skill |

If a value falls outside its set tolerance from the published reference, the pipeline stops before writing any output.

**Who did what**: I chose the questions and metrics, reviewed the validation criteria, and interpreted the results. The code was written with an AI coding agent (Claude Code).  
**Stack**: Python, DuckDB SQL, Next.js, TypeScript

---

1871–2025년 MLB·니그로리그 공개 기록(Lahman Baseball Database, 약 38만 행)으로 만든 **기록 열람·분석 웹 서비스**입니다.
원본 데이터를 정제해 리그 평균·구장 보정·득점 가중치가 필요한 세이버메트릭스 지표를 직접 계산하고,
선수·팀 기록표와 리더보드로 보여 줍니다. 같은 화면 규칙으로 일본(NPB, 1936–2026년) 기록실이 있고,
한국(KBO) 기록실은 원 자료의 이용 조건 때문에 로컬 열람판에서만 켜집니다.

데이터 분석가가 **AI 코딩 에이전트(Claude Code)로 데이터 처리부터 웹 화면까지 직접 구현**해 본 프로젝트입니다.

**어디까지 됐고 무엇이 남았는지는 [`docs/status.md`](docs/status.md)** 한 장에 정리해 두었습니다.

## 무엇을 만들었나

| 화면 | 내용 |
|---|---|
| 선수 기록표 (`/players/[id]`) | 타격·투구·수비 시즌별 기록, 기본 · 세이버 · Statcast · 시대 보정 탭, 리그 1위 강조, 포스트시즌·감독 기록, 1969년~ 스플릿, 유사 선수 |
| 리더보드 (`/leaders`) | 시즌·통산 부문별 순위 (규정타석·규정이닝 적용, 리그 선택) |
| 팀 (`/teams`, `/teams/[franchID]`) | 프랜차이즈별 연도 기록, 감독·홈구장 관중 |
| 포스트시즌 (`/postseason`) | 역대 시리즈 결과와 구단별 월드시리즈 우승 |
| 분석 (`/analysis`) | 질문 하나에 결과 표 하나, 42개(공개판 35개) — 경기 승패·팀 승수·다음 시즌 예측과 채점, 판타지 야구 순위와 모의 드래프트, 명예의 전당 투표 예측, 득실점·WAR로 본 팀 승수, 명예의 전당 JAWS, MVP·사이영 투표 vs WAR 1위, 500홈런·3,000안타 도달 확률 |
| 판타지 모의 드래프트 (`/fantasy`) | 12팀 로티세리 리그에서 컴퓨터 11팀과 번갈아 뽑기. 다음 차례까지 남아 있을 확률, 슬리퍼·버스트 표시, 끝난 뒤의 예상 순위 |
| NPB 기록실 (`/npb`) | 일본프로야구 선수 7,308명의 기록표·리더보드·구단 |
| KBO 기록실 (`/kbo`) | 로컬 열람판에만 있습니다. MLB·NPB 기록과 같은 선수끼리 연결 |
| 용어집 (`/glossary`) | 지표 정의·계산식·표기 범례 |

## 구조

```
 data/lahman/*.csv (원본)
   │
   ├─▶ pipeline/ (Python + DuckDB, 첫 실행 때 계산 캐시를 만들어 그 뒤로는 빠르다)
   │     01_staging       타입 지정 적재 — 쓰는 컬럼이 사라지면 여기서 실패
   │     02_league        리그 평균 · 득점 환경 · wOBA 가중치 · FIP 상수
   │     03~06            OPS+ · wOBA · wRC+ · ERA+ · FIP · WAR 성분
   │     pbp              Retrosheet 타석 기록 → RE24 · WPA · 레버리지
   │     projection · milestones · forecast   다음 시즌 · 통산 기록 · 경기 예측과 채점
   │     metrics/*.json+.sql  사용자 지표 (시대 보정 · 압도도 · WAR …)
   │     analyses/*.json+.sql 분석 (예측 성적표 · 팀 승수 · 명예의 전당 …) — 알려진 값 대조 검사 필수
   │     checks           공개 사이트 대조 · 매핑 검사 — 실패하면 출력하지 않음
   │     ▼
   │   data/derived/*.csv
   │
   └─▶ Next.js 앱 (src/lib → 화면)
         csv.ts       인코딩 자동 판별 · BOM · CRLF 처리
         lahman.ts    지연 로딩 + 조회 색인 (콜드 1회 약 0.5초, 이후 재파싱 없음)
         leaders.ts   연도·리그별 1회 집계 캐시 — 기록표 강조와 리더보드가 같은 집계로 판정
         leagues.ts   MLB · NPB · KBO 한 벌씩 — 세 리그가 같은 화면 규칙을 쓴다
```

NPB·KBO는 `npb.py`·`kbo.py`가 원 자료를 Lahman과 같은 모양으로 바꾼 뒤 같은 SQL로 계산합니다.

## 지표와 검증

계산식은 공개 사이트(Baseball-Reference·FanGraphs) 표기값과 **대조 실험으로 골랐습니다.**

| 지표 | 기준 사이트 | 대조 결과 |
|---|---|---|
| OPS+ | bbref | 34건, 평균 절대오차 1.06 |
| ERA+ | bbref | 11건, 평균 절대오차 0.27 |
| wOBA | FanGraphs | 3건, 평균 +0.007 |
| wRC+ | FanGraphs | 7건, 평균 절대오차 1.86 |
| FIP | FanGraphs | 5건, **오차 0** |
| WAR (통산) | bbref | 50 WAR 이상 315명, 상관 야수 .935 · 투수 .958 (`/analysis/war_check`) |
| WAR (팀 합) | 득실점 피타고라스 승수 | 2,722 팀-시즌, 상관 .978 · 평균 오차 2.3승 (`/analysis/team_wins`) |

- **OPS+**: 리그 평균에 투수 타격을 넣느냐, 구장 계수를 어떻게 쓰느냐에 따라 오차가 8.2–9.5 → 1.4까지 달라졌습니다.
  한 번이라도 등판한 야수까지 투수로 빼던 것을 고친 뒤 루스 1920년이 261 → 255로 bbref와 같아졌습니다.
  투수 타격 제외 + √BPF 조합을 택했습니다 (득점은 대략 OPS²에 비례하므로 OBP·SLG에는 제곱근).
- **wOBA 가중치**: Lahman에는 타석별 기록이 없어 연도마다 BaseRuns 득점 추정식의 편미분으로 유도했습니다.
  아웃 가치에 이닝 비용을 더하는 보정 전에는 홈런 가중치가 2.26으로 FanGraphs(2.00)보다 컸고, 보정 후 ±0.02 안으로 들어왔습니다.
- **WAR 검증**: 팀 WAR 합을 득실점 기대 승수와 맞춰 보니 1960년 이전 팀 WAR이 덜 퍼져 있었습니다(기울기 1.12–1.26).
  투수 WAR을 FIP·RA9 평균으로 두면 팀 실점의 인플레이 타구 몫 절반이 아무에게도 배분되지 않는 것이 원인이어서,
  bbref처럼 야수 수비 몫을 보정한 RA9 기반으로 바꾸고 투수의 타격도 넣었습니다(기울기 0.93–1.05, 오차 3.18 → 2.23승).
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
- **모델 역할 분담**: 총괄·실행·탐색·외부 검산·로컬 정제로 나눈 설계와 자료 경계는 [`docs/model-roles.md`](docs/model-roles.md)에 있습니다

## 실행

데이터는 저장소에 포함하지 않습니다. 로컬 열람 전용이며 공개 배포는 하지 않습니다(아래 데이터 출처의 이용 조건).
필요한 것: Python 3.11+, Node.js LTS.

```bash
# 최초 1회
python -m venv pipeline/.venv
# (Linux·macOS에서는 .venv/Scripts/python 대신 .venv/bin/python)
pipeline/.venv/Scripts/python -m pip install -r pipeline/requirements.txt

# (선택, 최초 1회) Retrosheet 타석 기록(약 25분, 136MB)과 스플릿(30MB)
pipeline/.venv/Scripts/python -I pipeline/fetch_retrosheet.py
pipeline/.venv/Scripts/python -I pipeline/fetch_retrosplits.py

# 한 번에 띄우기: 데이터 확인·수집 → 파이프라인 → npm install → 빌드 → 서버 (http://localhost:3000)
pipeline/.venv/Scripts/python -I pipeline/run_local.py
```

> Retrosheet 자료가 없어도 사이트는 뜹니다. 경기 예측·홈 어드밴티지 같은 분석과 RE24·WPA, 스플릿이 빠지고 구원 투수 WAR은 근사값이 됩니다.
> NPB·KBO 기록실을 만드는 명령은 [`docs/npb.md`](docs/npb.md)와 [`pipeline/README.md`](pipeline/README.md)에 있습니다.

`run_local.py`가 하는 일과 옵션:
- 빠진 Lahman CSV(20개)는 [SABR 배포처](https://sabr.org/lahman-database/)에서 받습니다(`pipeline/fetch_lahman.py`). 이미 있는 파일은 건드리지 않습니다
- Baseball Savant·Chadwick 데이터는 `data/raw`가 없을 때만 받습니다(처음 약 4분). 최신 시즌을 다시 받으려면 `--refresh-savant`, 건너뛰려면 `--no-savant`
- 파이프라인 검증이 실패하면 거기서 멈춥니다. 매번 다시 빌드하므로 파이프라인 결과가 화면에 그대로 반영됩니다
- 포트가 이미 쓰이고 있으면(예전 서버가 남아 있으면 옛 빌드가 응답합니다) 띄우지 않고 확인 방법을 알려 줍니다. 다른 포트는 `--port 3001`
- 빌드까지만: `--no-start` · 파이프라인 생략: `--skip-pipeline`

## 문서

| 알고 싶은 것 | 문서 |
|---|---|
| 지금 상태와 남은 일 | [`docs/status.md`](docs/status.md) |
| 일을 어떤 모델에 맡기나 | [`docs/model-roles.md`](docs/model-roles.md) |
| 가진 자료, 이용 조건, 다시 만드는 법, 한계 | [`docs/data.md`](docs/data.md) |
| 계산식·검증·지표와 분석 추가법 | [`pipeline/README.md`](pipeline/README.md) |
| 예측 모형과 채점 | [`docs/forecast.md`](docs/forecast.md) · [`docs/bayes.md`](docs/bayes.md) · [`docs/fantasy.md`](docs/fantasy.md) |
| KBO · NPB | [`docs/kbo.md`](docs/kbo.md) · [`docs/kbo-data.md`](docs/kbo-data.md) · [`docs/npb.md`](docs/npb.md) |
| 공개판·호스팅·검색 | [`docs/public-edition.md`](docs/public-edition.md) · [`docs/seo.md`](docs/seo.md) |
| 화면 디자인, SABR 자료 검토 | [`docs/design.md`](docs/design.md) · [`docs/sabr.md`](docs/sabr.md) |

## 스택

Python · DuckDB · SQL · Next.js 16 (App Router) · React 19 · TypeScript · Tailwind CSS 4

## 데이터 출처

- 기록: SABR Lahman Baseball Database (1871–2025) — CC BY-SA 3.0 (출처 표시·동일조건 변경허락)
- 타석 기록·스플릿: Retrosheet, Chadwick retrosplits(ODbL 1.0) — The information used here was obtained free of charge from and is copyrighted by Retrosheet. Interested parties may contact Retrosheet at www.retrosheet.org.
- NPB: 일본어 위키백과 — CC BY-SA 4.0. 리그 사이 선수 연결은 Wikidata(CC0)
- KBO: MyKBO Stats와 KBO 기록실 수집본 — 개인·비상업 열람 전용이라 자료를 저장소에 넣지 않고 로컬 열람에만 씁니다
- 선수 ID 연결: Chadwick Baseball Bureau Register — ODC-By 1.0
- Statcast: Baseball Savant (MLB Advanced Media) — MLB.com 이용약관상 개인적·비상업적 이용만 허용되고 자동 수집도 금지돼 있어,
  이 저장소는 Savant 데이터와 그 파생 파일을 커밋하지 않고 로컬 열람에만 씁니다
- 대조 기준: Baseball-Reference, FanGraphs 공개 수치
