# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 언어 및 커뮤니케이션 규칙

- **기본 응답 언어**: 한국어
- **코드 주석**: 한국어로 작성
- **커밋 메시지**: 한국어로 작성
- **문서화**: 한국어로 작성
- **변수명/함수명**: 영어 (코드 표준 준수)

---

## 프로젝트 개요

**baseball-stats-mockup**은 Lahman Baseball Database(1871–2025)의 실제 MLB·니그로리그 기록으로
baseball-reference.com 스타일의 기록 열람 화면을 만든 Next.js 앱이다. 로컬 열람판에는 같은 화면 규칙의
**KBO 기록실**(`/kbo`, MyKBO Stats 원본 — 개인·비상업 열람 전용)이, 두 판 모두에 **NPB 기록실**(`/npb`, 일본어 위키백과)이 붙어 있고
여러 리그를 뛴 선수는 서로 연결된다.
외부 연구 자료(SABR·SABR 한국 챕터) 연결 검토와 이용 조건은 `docs/sabr.md` — 그중 1·2번(Lahman 안 쓰던 표: 감독·포스트시즌·구장 관중,
출생지·bbref/Retrosheet 링크)은 구현했고 SABR 링크는 아직 없다.

- **현재 상태와 남은 일**: `docs/status.md`. 일을 마치면 거기 상태도 고칠 것
- **모델 역할 분담**: `docs/model-roles.md`(총괄 Opus · 실행 Sonnet · 탐색 Haiku · 외부 검산 Gemini · 로컬 정제). 실행·탐색은 `.claude/agents/`의
  역할 파일이고, 앱 폴더에서 세션을 열어야 읽힌다. 일을 다른 모델에 맡기기 전에 '자료 경계'를 볼 것 —
  MyKBO·수집본·Savant와 그 파생값은 외부 모델로 보내지 않고, Baseball-Reference 페이지 내용은 어떤 모델에도 넣지 않는다
- **스택**: Next.js 16.5.0 (App Router, Turbopack) · React 19 · TypeScript · Tailwind CSS 4
- **데이터**: `data/lahman/*.csv` — 서버에서 직접 파싱, DB·API 없음
- **`AGENTS.md`도 함께 읽을 것**: 이 Next.js 16은 학습 데이터와 API가 다르다는 경고와
  `node_modules/next/dist/docs/` 참조 지침이 들어 있다.

---

## 개발 명령어

```bash
pipeline/.venv/Scripts/python -I pipeline/run_local.py  # 로컬에서 한 번에: 데이터 확인·수집 → 파이프라인 → 빌드 → 서버(:3000)
npm run dev     # 개발 서버
npm run build   # 프로덕션 빌드  ← 변경 후 반드시 실행
npm start       # 프로덕션 서버 (성능 측정은 여기서)
npx next typegen && npx tsc --noEmit  # 타입 체크 (typegen 먼저: LayoutProps 등 라우트 타입은 생성물이라
                                         # 새로 받은 저장소에서 tsc만 돌리면 'Cannot find name' 에러가 난다)
```

린트·테스트 스크립트는 없다. 검증은 `tsc --noEmit` + `next build` + 실제 HTTP 요청으로 한다.

**서버는 반드시 이 폴더를 작업 폴더로 띄울 것.** 데이터 경로가 `process.cwd()` 기준(`data/lahman`, `data/derived`)이라
워크스페이스 루트에서 `next start baseball-stats-mockup`처럼 띄우면 홈은 뜨지만 분석·파생 지표가 조용히 빈다
(로그: `analyses.json 이 없습니다`). 데스크톱 앱 브라우저용 설정은 워크스페이스 루트 `.claude/launch.json`의
`baseball-prod`(3001번, `npm --prefix baseball-stats-mockup start -- -p 3001` — npm 스크립트는 패키지 폴더에서 실행된다).

### ⚠️ `next dev`만 보고 끝내지 말 것

과거에 **dev에서는 모든 화면이 멀쩡한데 `next build`가 실패하는 상태**로 여러 턴을 진행한 적이 있다.
Next.js 16은 prerender 규칙 위반을 빌드 때만 잡아낸다. 코드를 바꿨으면 `next build`까지 통과시킬 것.

### ⚠️ 성능은 프로덕션에서 측정할 것

dev 모드 오버헤드가 실제 비용을 10배가량 가린다. 같은 페이지가 dev 144–490ms / prod 6–50ms다.
최적화 효과를 판단하려면 `npm start` 후 측정해야 한다.

---

## 아키텍처

```
data/lahman/*.csv
   ↓  src/lib/csv.ts        인코딩 자동 판별 · BOM·CRLF 처리 · 컬럼명→인덱스
   ↓  src/lib/lahman.ts     원본 → 도메인 타입, 지연 로딩 + 조회 축 색인
   ↓  src/lib/stats.ts      비율·합계 계산 (null 안전)
   ↓  src/lib/leaders.ts    연도·리그별 집계와 1위 판정
   ↓  src/components/*      표 렌더링
```

| 파일 | 역할 |
|---|---|
| `lib/csv.ts` | CSV 디코딩·파싱의 **유일한 입구**. 파일을 직접 `readFileSync`하지 말 것 |
| `lib/lahman.ts` | 원본 데이터 접근 계층. `lazy()`로 첫 요청에만 파싱하고 선수별·팀연도별 색인을 만든다 |
| `lib/stats.ts` | BA/OBP/SLG/OPS·ERA/WHIP·수비율, 합계(`compute*Totals`) |
| `lib/leaders.ts` | `(연도)`·`(연도+리그)`·`(커리어)` 3종 집계 캐시, `isSeasonLeadingValue` |
| `lib/seasonRows.ts` | 같은 해·같은 리그 여러 팀을 묶어 `2TM`/`3TM` TOTAL 행 생성 |
| `lib/similarity.ts` | 유사 선수 추천 (타자 HR·BA·OPS / 투수 ERA·WHIP·SV·등판당이닝) |
| `lib/glossary.ts` | 용어집·표기 범례. **표시 규칙을 바꾸면 여기도 같이 고칠 것** |
| `lib/derived.ts` | 분석 파이프라인 출력(`data/derived/`) 조회. OPS+·wOBA·wRC+·ERA+·FIP + 사용자 지표. 행 묶음 → 집계 범위 키 판정(`*ForStints`) |
| `lib/analysis.ts` · `app/analysis/*` | 분석 결과 표(`data/derived/analysis/`) 조회와 `/analysis` 페이지. 분석 정의만 추가하면 페이지가 생긴다 |
| `components/AnalysisLineChart.tsx` · `lib/analysisFormat.ts` | 분석 시계열 선 그래프(정의의 `charts[]`). 값 형식 함수는 `analysisFormat.ts`에 — `analysis.ts`는 fs를 읽어 클라이언트 컴포넌트가 가져올 수 없다 |
| `lib/columnGroups.ts` · `components/ColumnGroupTabs.tsx` | 기록표 컬럼 묶음 탭(기본·세이버·Statcast·시대 보정·전체). 아래 '컬럼 묶음 탭' 참고 |
| `lib/leagues.ts` | **리그 목록**(MLB·KBO·NPB). 아래 'KBO 기록실' 참고 |
| `lib/seo.ts` · `lib/seoPages.ts` | 검색·답변 엔진용 제목·설명·정규 주소·JSON-LD. 아래 '검색(SEO)·답변 엔진(AEO)' 참고 |
| `lib/careerSummary.ts` | 선수 통산 요약 값 — 통산 띠(`CareerSummary`)와 메타 설명·JSON-LD가 같이 쓴다 |
| `lib/postseason.ts` | 포스트시즌 라운드 이름·진행 순서·결과 문구, `/postseason` 요약(`getPostseasonOverview`) — 화면·메타 설명이 같이 쓴다 |
| `lib/places.ts` | 출생지·구장 위치 표기(국가 한국어 이름), bbref·Retrosheet 선수 주소 |
| `components/PostseasonTables.tsx` · `ManagerRecordTable.tsx` · `TeamSeasonInfo.tsx` | 선수 포스트시즌 기록, 감독 기록, 구단 시즌 정보(감독·홈구장 관중·시리즈) |
| `components/views/*View.tsx` | 선수·리더보드·구단 화면 본문. MLB 경로와 `/kbo` 경로의 page.tsx가 리그 id만 바꿔 같이 쓴다 |

### KBO 기록실 (리그 추상화)

설계·결정 이유·진행 상황은 `docs/kbo.md`, 데이터원 조사·이용 조건은 `docs/kbo-data.md`.
NPB(`/npb`)는 `fetch_npb.py`(일본어 위키백과·Wikidata → `data/raw/jawiki`) → `npb.py`(→ `data/npb`) → `run.py --league npb`(→ `data/derived/npb`)로 만든다.
범위·검산·NPB만 다른 규칙은 `docs/npb.md`. 원천이 CC BY-SA 4.0이라 **출처 표시를 빼면 안 되고**, 조건이 다른 KBO 자료와 한 표에 섞지 않는다.
`data/npb`가 있으면 두 판 모두에 켜진다. 공개판 파생값은 `run.py --league npb --public`으로 따로 만든다 — 안 돌리면 공개판의 OPS+·ERA+가 조용히 `—`가 된다.
베이지안 분석(표본 크기·4월 성적·클러치·좌우·다음 시즌 예측·통산 기록 도달 확률)의 모형·채점 결과·함정은 `docs/bayes.md` —
**`projection.py`·`milestones.py`를 고치기 전에 읽을 것**(도달 확률은 확인용 시점을 모두 써 버렸다 — 2026년 이후 기록으로만 다시 확인할 수 있다).
예측 백테스트(경기 승패·팀 승수·선수 다음 시즌, `pipeline/forecast.py`)의 채점 규칙·결과·버린 재료는 `docs/forecast.md` — **`forecast.py`를 고치기 전에 읽을 것**.
남겨 둔 2015–2025년과 2026년(경기·팀)은 2026-12-26에 이미 열었다. 그 결과를 보고 고치면 시험이 아니게 되고, 재료 계산을 고치면 `forecast.py --leak-test`로 미래 정보가 새는지 확인한다.
그때의 모형은 `pipeline/models/forecast_v1.*`에, 출전만 바꾼 지금 모형은 `forecast_v2.*`에 보관했다(코드 사본·계수·2026년 선수 예측 봉인본). **보관본은 고치지 말 것** — 꺼내 쓰기·채점은 `forecast_model.py`, 다른 자료 시험은 `forecast_tests.py`.
일본·한국의 다음 시즌 출전은 `forecast_leagues.py`가 그 리그 기록으로 해마다 다시 맞춘다(v1을 쓰면 안 된다). 남겨 둔 일본 2010–2025년·한국 2020–2026년은 12-28에 열었다.
판타지 야구(로티세리·헤드투헤드, `pipeline/fantasy.py`)의 방법·채점·한계는 `docs/fantasy.md`, 명예의 전당 투표 예측(`hof_vote.py`)은 `docs/bayes.md` 7번.
모의 드래프트 화면(`/fantasy`)의 자리 규칙은 `src/lib/draftEngine.ts`와 `fantasy.py`에 두 벌 있다 — 함께 고칠 것.
**2015–2025년 판타지 결과와 2015–2026년 투표는 이미 열었다.** `models/fantasy_2026.csv`·`hof_vote_2027.csv`는 봉인본이라 고치지 않는다

- `lahman.ts`·`derived.ts`·`leaders.ts`는 **폴더를 받는 공장 함수**(`createRecordSource`·`createDerivedSource`·`createLeaderSource`)다.
  파일 아래의 이름 붙은 함수(`getPlayerBio` 등)는 MLB 한 벌을 그대로 내보낸 것 → MLB 화면 코드는 그대로 쓴다.
  `lib/leagues.ts`의 `getLeague("mlb" | "kbo" | "npb")`가 리그 한 벌(원본·파생·리더·features·text)을 준다.
  **화면에서 리그 id로 가르지 말 것** — 있는 칸은 `features`, 제목·안내 문구는 `text`, 리그 코드의 이름은 `leagueLabels`에 둔다
- KBO 원본은 `pipeline/kbo.py`가 MyKBO 선수 페이지를 **Lahman과 같은 모양**(`data/kbo/*.csv`)으로 바꾼 것이다.
  리그마다 다른 컬럼(KBO 홀드·한글 이름·공식 타석, MLB 수비·수상)은 `csv.ts`의 `has()`로 있으면 읽는다 — 새 리그 전용 값을 넣을 때도 같은 방식
- 화면 컴포넌트(기록표·통산 띠·팀 링크·로스터·팀 성적표)는 `league` 속성(기본 `"mlb"`)을 받는다. 새 컴포넌트가 원본·파생을 읽으면
  `lib/lahman` 직접 import가 아니라 `requireLeague(league)`로 읽을 것(그래야 KBO에서도 맞는 데이터를 본다)
- **KBO는 로컬 열람판 + `data/kbo`가 있을 때만 켜진다**(`isKboEnabled`). 공개판에서는 `/kbo/*`가 404, 내비·홈·사이트맵·용어집에서 빠진다.
  KBO 화면은 데이터가 실행 중에 생기므로 `force-dynamic`이거나 동적 경로다 — 정적으로 굳히지 말 것
- **시즌 수준**(`data/kbo/Seasons.csv`): full(2014–) · core(2000–13, Hugging Face KBO 기록실 수집본으로 리그 전체를 채운 **보강 시즌** —
  일부 칸 없음) · partial(1982–99, 일부 선수). 리더보드·1위 강조는 **시즌·부문별**로 정한다(`createLeaderSource`의 `seasonRankable(year, key)`,
  KBO는 `lib/leagues.ts`의 `REQUIRED_COLUMNS` — 그 부문 원본 칸이 모든 선수에게 있을 때만). 리그 평균은 투구 full·core, 타격 full만
  (`sql_kbo/02b_batting_full_only.sql`). 통산 파생값도 같은 기준(`run.py --league kbo`) — 평균이 없는 시즌을 빼고 낸 '통산'은 경력 일부의 값이라서
- **KBO 팀 성적은 선수 기록을 더하지 않는다**: 원본(MyKBO·수집본)이 이적 선수의 한 해를 마지막 팀 한 행으로 싣는다 → 선수 합 팀 승패가 틀린다
  (2021 LG 66–56, 공식 72–58–14). 승·패·무·순위는 MyKBO 구단 쪽(`fetch_kbo.py --teams`), 팀 득점·실점과 구장 계수는 구단별 경기 합계(`--splits`, `kbo_splits.py`, 2014–). 경기가 빠진 7개 팀 시즌은 비운다. **구장이 바뀌면 `PARK_CHANGES`에 더할 것**(2027년 LG·두산). 로스터도 이적 선수는 마지막 팀에만
- **2014–2025 MyKBO 오류는 수집본으로 바로잡는다**(가짜 행·두 출처가 섞인 행·야수 투구 누락, `docs/kbo-data.md` 'MyKBO 원본 품질'). 2026은 수집본이 없어
  타자 쪽은 공식 리그 합계로 확인하고, 투수 쪽은 1이닝 미만 이닝 표기만 고친다(`kbo.py` `fix_short_innings`). 남은 차이(`Seasons.csv` `pitGap`)는
  정상인 자책점 차이다. MyKBO에 없는 홍민기 한 줄은 로컬 파일 `data/raw/kbo_manual/pitching.csv`로 채운다(`docs/kbo.md` '2026 투수 기록 대조')
- **'이 자료에 없음'은 0이 아니다**: 보강 행의 볼넷·선발·완투·완봉, 2013년까지의 팀 득실점은 `null`이다. 합계는 하나라도 비면 비우고(`sumAll`·`addAll`),
  볼넷이 없으면 출루율·OPS도 `null`이다(`computeRates`). '그 시대 미기록'(Lahman 옛 시즌, 일부만 더함)과 규칙이 다르니 섞지 말 것
- **KBO·MLB 비교 분석**(`analyses/kbo_mlb_*`, `requires: ["kbo"]`): MLB `run.py`가 KBO 출력을 `kbo_*` 테이블로 올릴 때만 생긴다 → `run.py --league kbo`를 먼저.
  공개판에는 없다(`/analysis/kbo_mlb_*` 404). 결과·한계는 `docs/kbo.md` 'KBO·MLB 비교 분석'
- MLB↔KBO 연결: KBO `People.csv`의 `lahmanID`(Wikidata 공식 ID 대응 → 없으면 생년월일 + 성). 선수 페이지 `CrossLeagueLink`.
  공개판은 KBO 기록 대신 MLB 파이프라인이 만든 `kbo_links.csv`(Wikidata CC0)로 KBO 공식 기록실 링크만 단다

### 기록표 컬럼 묶음 탭

타격·투구 기록표는 컬럼이 40개 가까이 되어 묶음 탭으로 나눠 보여 준다(기본 탭 = 표준 기록).

- **서버가 모든 컬럼을 그리고**, 셀마다 `data-col-group`(fixed·standard·advanced·statcast·era·custom)을 단다.
  클라이언트 컴포넌트는 감싼 div의 `data-col-active`만 바꾸고, 숨김은 `globals.css` 규칙이 한다
  → 탭 전환에 재요청이 없고, HTML에 전 컬럼이 있어 `smoke_pages.py`가 그대로 동작한다
- 사용자 지표는 정의 JSON의 `column_group`으로 탭이 정해진다. 데이터가 없는 탭(예: Savant 미수집 시 Statcast)은 안 보인다
- 묶음 목록은 세 곳이 같아야 한다: `pipeline/metrics.py`의 `COLUMN_GROUPS`, `lib/columnGroups.ts`, `globals.css` 규칙
- `"use client"` 파일에서 내보낸 일반 함수는 서버 컴포넌트에서 호출할 수 없다(클라이언트 참조가 됨) → 탭 목록 계산은 `lib/columnGroups.ts`에
- 새 코어 컬럼을 추가하면 `COLUMNS`에 `group`을 반드시 지정할 것 (없으면 탭 전환 때 항상 보이거나 어긋난다)

### 화면 공통 규칙

디자인 개선 진행 상황·결정 이유는 `docs/design.md`(개선안 원본 `docs/design-proposal.html`).

- **라이트 고정**(`globals.css`의 `color-scheme: light`): 화면이 `bg-white`·`text-gray-*` 유틸리티로 짜여 있어
  배경 변수만 어둡게 하면 글자가 묻힌다(실제 결함). 다크 모드는 색을 토큰으로 바꾼 뒤에 켤 것
- 글꼴: 본문 Noto Sans KR, 기록표 숫자 칸(`text-right`)은 Barlow Condensed + `tabular-nums` (`next/font`, `layout.tsx`)
- 기록표 `<table>`에 `stat-table`을 달면 숫자 글꼴과 **첫 열 고정**(sticky)이 붙는다. 규칙은 `@layer components`라
  행의 `bg-*` 유틸리티가 이기고, 고정 칸은 행 배경을 물려받는다 — 첫 열 셀에 따로 배경을 주지 말 것
- 상단 내비는 `components/MainNav.tsx`(점수판 초록, 현재 위치 `aria-current="page"`, 홈 밖에서는 선수 검색). 사이트 이름은 `lib/site.ts`
- 사이트맵 `/sitemap`(`app/sitemap/page.tsx`)은 분석 주제·팀·용어집 절을 데이터에서 읽어 그린다 — 새 최상위 화면을 만들면 여기에도 링크할 것.
  검색엔진용 `/sitemap.xml`(`app/sitemap.ts`)은 따로다 — 새 최상위 화면은 거기 `fixed` 목록에도 넣을 것
  분석 목록·홈·사이트맵은 정의의 `topic`(주제 묶음)과 `headline`(대표 수치)을 같이 쓴다
- 선수 통산 요약 띠(`components/CareerSummary.tsx`)는 기록표 통산 행과 **같은 함수**로 값을 만든다 — 따로 계산하지 말 것
- 홈(`/`)은 분석 결과를 읽어 `force-dynamic`이다(정적 페이지 아님)
- 선수 페이지 수상·영예 줄(`components/PlayerHonors.tsx`)은 앱이 Lahman `AwardsPlayers`·`AllstarFull`·`HallOfFame`을 직접 읽는다(`lahman.ts`의 `getPlayerHonors`).
  표시할 상은 `MAJOR_AWARDS`. 올스타는 경기 단위로 센다(1959–62년 두 경기 → 애런 25회, 공식 집계와 같다). 파일이 없으면 줄만 안 보인다
- 스플릿 표(`components/SplitsTable.tsx`, `lib/splits.ts`)는 1969년~ Chadwick retrosplits(Retrosheet 기반) → 파이프라인 `splits_*.csv`.
  **Retrosheet 고지문을 화면에 눈에 띄게 달아야 한다**(이용 조건) — 표 아래와 `SiteFooter`. 1969년 전에도 뛴 선수가 있어 기본 범위는 '통산'이 아니라 '합계' 
- 선수 페이지 기록표 순서는 주 포지션으로 정한다(투수면 투구표 먼저). 각 표의 `<table>`에 `data-stat-table`(batting·pitching·fielding·
  post-batting·post-pitching·post-fielding·managing, 구단 team, `/postseason` postseason·ws-titles)이 있고
  `smoke_pages.py`는 순서가 아니라 이 속성으로 표를 찾는다 — 표를 새로 만들면 속성을 달 것
- **포스트시즌·감독·구장**(Lahman `SeriesPost`·`BattingPost`·`PitchingPost`·`FieldingPost`·`Managers`·`AwardsManagers`·`HomeGames`·`Parks`, `docs/sabr.md` '구현 기록'):
  선수 페이지 포스트시즌 표(시리즈마다 한 줄, 1위 강조 없음)·감독 표, 구단 표의 포스트시즌·감독 칸과 시즌 정보 상자, `/postseason`(정적 화면).
  월드시리즈 **우승 횟수는 1903년~만** 센다(MLB 공식 집계 — 양키스 27회). 감독 표의 순위는 팀 최종 순위이고 포스트시즌 결과는 그해 마지막 감독 행에만.
  구장별 관중(HomeGames)은 경기별 합이라 시즌 공식 관중(Teams)과 다르다 — 시즌 표는 Teams 값 그대로, 1910년대 이전 관중 0은 미기록(null).
  파일이 없으면(KBO 포함) 그 칸·표만 안 보인다. 선수 기록 없이 감독만 한 사람(165명)은 감독 표가 본문이고 `sitemap.xml`에도 들어간다
- 선수 머리의 출생지·외부 기록 링크는 People의 `birthCity·birthState·birthCountry`·`bbrefID`·`retroID`(`lib/places.ts`).
  bbref 링크는 **playerID가 아니라 bbrefID**로(499명이 다르다). 링크만 달고 그쪽 데이터는 가져오지 않는다 — 두 사이트 링크 조건은 `docs/sabr.md`

### 검색(SEO)·답변 엔진(AEO)

설계·이유·페이지별 표는 `docs/seo.md`.

- **색인은 공개판만**(`lib/seo.ts`의 `INDEXABLE`). 로컬 열람판은 `robots.txt`가 전부 막고 모든 화면이 `noindex, nofollow` — 바꾸지 말 것(공개 배포 금지 자료)
- 절대 주소(정규 주소·`sitemap.xml`·JSON-LD)는 환경 변수 **`SITE_URL`** — 빌드·실행에 같은 값. 없으면 정규 주소는 상대 경로, sitemap은 빈 목록
- 새 화면은 `pageMetadata({ title, description, path })`로 제목·설명·정규 주소를 줄 것. `path`에는 내용이 달라지는 쿼리만(분석 `?view`·선수 `?splitYear`·구단 `?rosterYear`는 뺀다)
- 메타 설명·JSON-LD의 숫자는 **화면과 같은 함수**에서 가져온다(`seoPages.ts` — 선수는 `describePlayer`, 리더보드는 `resolveLeadersSelection`)
- 분석은 제목 = 질문, `headline` = 답이 되는 수치. 메타 설명·`/llms.txt`가 이 둘로 만들어진다
- JSON-LD는 `components/JsonLd.tsx`로만 출력한다(`<` 이스케이프). 페이지 종류: 선수 `ProfilePage`+`Person`, 구단 `SportsTeam`, 분석 `Dataset`, 용어집 `DefinedTermSet`, 모든 화면 `WebSite`, 깊은 화면 `BreadcrumbList`
- 화면마다 `<h1>`은 하나. `smoke_pages.py`가 제목·설명·정규 주소·robots meta·JSON-LD 종류·h1·`robots.txt`·`llms.txt`를 판마다 본다

### 분석 파이프라인 (`pipeline/`)

리그 평균·구장 보정·득점 가중치가 필요한 지표는 앱에서 계산하지 않고 Python + DuckDB 파이프라인이 미리 만든다.
상세(계산식 근거, 시대 보정 정리, 사용자 지표 추가법, 데이터 함정)는 **`pipeline/README.md`**를 볼 것.

```bash
# (Linux·macOS는 .venv/bin/python)
pipeline/.venv/Scripts/python -I pipeline/fetch_lahman.py   # 빠진 Lahman CSV만 SABR 배포처에서 받기 (덮어쓰지 않음)
pipeline/.venv/Scripts/python -I pipeline/fetch_external.py  # Savant 리더보드·Chadwick ID → data/raw (네트워크, 가끔만)
pipeline/.venv/Scripts/python -I pipeline/run.py          # data/lahman(+raw) → data/derived (검증 실패 시 출력 안 함)
pipeline/.venv/Scripts/python -I pipeline/smoke_pages.py  # next start -p 3457 후 화면 스모크 검증
```

- 2TM·리그 통합·통산 행의 파생값은 **개별 행 값을 평균 내지 말고** 파이프라인 값(stint 0 / lgID TOT / career)을 쓴다
- 리더보드 집계는 `get*DerivedForStints`로 같은 값을 찾는다 → 기록표 강조와 리더보드가 같은 값으로 판정된다
- **KBO**: `fetch_kbo.py`(MyKBO 선수 페이지 → `data/raw/mykbo`, 5초 간격·캐시, `--teams`는 구단 시즌 성적·상대 전적표, `--links`는 Wikidata 연결표) → `kbo.py`(→ `data/kbo`, 수집본 `data/raw/hf_juhonov`와 병합)
  → `run.py --league kbo`(→ `data/derived/kbo`, 검증 `kbo_checks.py` — 2014년~ 완전성·공식 기록실 기준값). 상세는 `pipeline/README.md` 'KBO'
- **외부 데이터**(Baseball Savant·Chadwick)는 수집(`fetch_external.py` → `data/raw`, git 제외)과 계산(`run.py`)이 분리돼 있다.
  Savant·Chadwick·Retrosheet가 없어도 파이프라인은 돌고 그 자료를 쓰는 지표·분석만 빠진다(2016년~ WAR 수비는 Total Zone, 구원 레버리지는 세이브 근사).
  **자료가 있어야 하는 정의에는 `requires`를 꼭 적을 것** — 빠뜨리면 자료가 없는 새 환경에서 검사에 걸려 전체가 멈춘다(실제로 있었던 문제, `docs/status.md`). Savant 데이터는 MLB 소유 — 커밋 금지.
  MLB.com 이용약관은 개인적·비상업적 이용만 허용하고 자동 수집도 금지한다 → **사이트는 로컬 열람 전용, 공개 배포하지 않는다**(2026-12 결정).
  공개는 **공개판**으로만 한다: `run.py --public` → `data/derived-public`, `npm run build:public` → `.next-public`
  (Savant·Chadwick 미사용, WAR 수비는 전 기간 Total Zone). 상세·값 비교·라이선스는 `docs/public-edition.md`
- **공개판 자료를 밖으로 옮길 때는 `pack_public.py`가 만든 `dist-public`만 쓴다**(`data/`에는 공개 금지 자료가 같이 있다).
  설명문에 로컬 전용 자료 이야기를 쓰면 `description_public`도 적을 것. 앱이 새 Lahman 파일을 읽게 하면 `fetch_lahman.py`의 `APP_FILES`에 넣을 것 —
  빠지면 앱은 멈추지 않고 그 칸만 숨긴다. 가진 자료 전체와 이용 조건은 `docs/data.md`
- **판**(`lib/edition.ts`): 환경 변수 `BASEBALL_EDITION`이 파생 데이터 폴더와 빌드 폴더를 함께 정한다. 빌드·실행에 같은 값을 줄 것
  (`scripts/edition.mjs`). 데이터 폴더를 직접 `data/derived`로 적지 말고 `DERIVED_DIR`을 쓸 것
- **투수 타격을 가르는 규칙은 `02_league.sql`의 `pitcher_batting_stints` 하나다**(타격 경기 ≤ 투구 경기 × 2). '투구 기록이 있으면 투수'로 되돌리지 말 것:
  오타니와 대패 경기에 던진 야수가 리그 평균에서 빠져 2020년대 OPS+가 평균 1점 낮아진다(`pipeline/README.md` 'OPS+'). `checks.py`가 지명타자만 있던 시즌으로 잡는다
- 수비 출처는 `fld_source.frv_from`(Savant FRV 있으면 2016, 없으면 9999)로 정한다 — SQL에 2016을 직접 쓰지 말 것
- **사용자 지표**(현재: 시대 보정·압도도·Statcast·WAR, 타격·투구 각각)는 `pipeline/metrics/<id>.json + .sql`만 추가하면 기록표 컬럼·리더보드 부문·용어집에 자동으로 붙는다.
  앱 코드를 고치지 말 것. 용어집은 정적 페이지라 지표 추가 후 **다시 빌드**해야 보인다
- **분석**(`pipeline/analyses/<id>.json + .sql`)은 질문 하나에 결과 표 하나 → `/analysis/<id>`. 행 단위(grain: player_season·player_career·team_season·league_season·category)가
  키 컬럼을 정하고, **알려진 값과 대조하는 `reference: true` 검사가 없으면 정의가 거부된다**. 앱 코드를 고치지 말 것.
  시계열은 정의에 `charts[]`를 쓰면 표 위에 선 그래프가 붙는다(선 3개까지, 한 그래프 안 같은 단위만 — 이중 축 금지). 상세는 `pipeline/README.md` '그래프'
- 파생값이 없으면 키마다 `null`을 돌려준다. `{}`(→ undefined)를 돌려주면 리더보드 정렬이 NaN 비교로 깨진다(실제 버그)
- 파생 파일이 없으면 앱은 정상 동작하고 해당 칸만 `—`가 된다
- 파생 CSV에는 ID·숫자만 넣는다(`csv.ts`가 따옴표를 해석하지 않음). 이름·설명은 `custom/metrics.json`에
- 앱은 파생 파일을 첫 요청에 캐시하므로 파이프라인을 다시 돌렸으면 서버를 재시작할 것 (리더보드 순위·분석 그래프도 첫 계산 뒤 캐시)
- Retrosheet 계산(`pbp.py`)은 결과를 `pipeline/build/pbp_cache`에 캐시한다 — 입력·코드가 바뀌면 자동으로 다시 계산, 강제는 `run.py --rebuild-pbp`.
  `pbp.py`가 만드는 표를 지표·분석에서 새로 쓰면 `CACHED_TABLES`에 넣을 것(안 넣으면 캐시로 돈 실행에서 그 표가 없다)
- 파이프라인 출력이 바뀌지 않았는지 볼 때는 **바이트가 아니라 값으로** 비교할 것: 반올림하지 않은 소수는 병렬 합산 순서로 끝자리가 실행마다 다르다
  (성능 정리 기록·비교 방법은 `pipeline/README.md` '성능 정리')

### 성능 설계

데이터가 25MB·38만 행이라 두 가지를 전제로 짜여 있다.

- **지연 + 1회 캐싱**: `lazy()`로 감싼 모듈 수준 캐시. 콜드 1회 약 0.5초, 이후 요청은 재파싱 없음
- **컬럼 인덱스 파싱**: 행마다 객체를 만들지 않는다(객체 생성 방식보다 2.5배 빠름)
- **집계 캐시**: 셀마다 그해 전체를 재집계하면 선수 1명 렌더에 15만 회 집계가 돈다.
  `leaders.ts`가 연도·리그별로 한 번만 집계하도록 돼 있으니, 셀 단위로 집계 함수를 호출하지 말 것

---

## 데이터 다루기 — 반드시 지킬 것

### 1. 빈 값(미기록)과 0은 다르다

Lahman은 "그 시대에 공식 기록되지 않음"을 **빈 값**으로, 실제 0은 `0`으로 구분해 둔다.
빈 값을 0으로 바꾸면 도루가 1886년 전에도 "0개"인 것처럼 되고, **전원 0인 부문이 "전원 1위"로
강조되는 버그**가 생긴다(실제로 발생했음).

- 빈 값 가능 컬럼 → `toIntOrNull`로 읽어 `Stat = number | null`로 둔다
  - 타격: `RBI SB CS SO HBP SH SF`
  - 투구: `HR`
  - 수비: `GS InnOuts PO A E DP`
- 화면에는 `—`로 표시, 순위 집계에서는 제외
- 합계는 기록이 있는 값만 더하고, 전 구간 미기록이면 합계도 `null`
- 비율 계산(OBP 등)에서는 null을 0으로 본다 (bbref와 동일)

### 2. 1위 강조와 리더보드는 같은 집계·같은 규정으로 판정한다

`leaders.ts`의 부문 정의(`BATTING_CATEGORIES`·`PITCHING_CATEGORIES`)와 범위별 집계(`stores`)를
리더보드와 기록표 강조가 **함께** 쓴다. 부문 키는 기록표 컬럼 키와 같게 둔다(`doubles`, `IPouts` 등).

- 기록표 강조는 `isSeasonBattingLeader(year, lgID, key, playerID, value)`.
  **선수의 그 리그 시즌 전체 행(단일 팀 시즌 또는 2TM 합계)에서만** 부른다(`seasonRows.ts`의 `isGroupTotal`).
  시즌 중 트레이드된 선수의 팀별 부분 행은 합계와 달라 강조하면 안 된다(실제로 발생했던 버그) —
  예전에 "선수 ID로 판정 금지" 규칙이 있었던 이유다. 지금은 호출 행이 집계 범위와 같으므로
  "규정을 채운 1위 선수 + 표시 값이 1위 값과 같음"으로 판정한다
- **규정(bbref 기준)**: 시즌 규정타석 = 소속 팀 경기 수 × 3.1, 규정이닝 = 팀 경기 수 × 1이닝,
  통산 3,000타석·1,000이닝. 리그 단위가 아니라 **팀 경기 수**로 본다 — 니그로리그는 같은 리그에서도
  36–70경기로 편차가 크다. 이적 시즌은 경기 수가 많은 팀 기준
- 누적 부문의 0은 순위에서 제외(세이브가 없던 시대에 "0세이브 1위" 방지). 비율 부문은 `lowerIsBetter`로 방향을 정한다
- 리그가 다르면 합치지 않는다. 수비는 포지션까지 같아야 합친다
- 투구 기록표의 1위 강조는 아직 없다(리더보드에만 투구 부문이 있음)

### 3. 리그 구분 기준

| 화면 | 기준 |
|---|---|
| 기록표 1위 강조 | **리그별** (같은 해 같은 리그) |
| 리더보드 — 시즌 | 전체 / 리그 선택 (`?lg=AL`) |
| 리더보드 — 통산 | **리그 통합** (커리어가 여러 리그에 걸치므로 나누지 않음) |

2025판부터 니그로리그(NNL·NAL·NN2·ECL 등)가 포함되어 리그 코드가 19종이다.
MLB가 2024년 공식 편입한 기록이므로 집계에 포함하는 것이 맞다.

KBO는 리그 코드 `KBO` 하나다. MLB와 섞지 않는다 — 리더보드·1위 강조·리그 평균은 리그 한 벌(`lib/leagues.ts`) 안에서만 낸다.
같은 해 여러 팀 행(트레이드)은 MLB와 같은 `2TM` 규칙이지만, KBO 원본에는 팀별 행이 없어 실제로는 생기지 않는다(이적 선수는 마지막 팀 한 행). 규정은 MLB와 같은 식(팀 경기 수 × 3.1 / × 1)이고 타석은 원본의 공식 타석을 쓴다(`plateAppearances`).

### 4. `cacheComponents: false`는 의도된 설정

`next.config.ts`에서 끈 상태다. 켜면 모든 동적 라우트가 스트리밍되어 **응답 헤더가 먼저 나가고
`notFound()`가 상태 코드를 바꿀 수 없다** → 없는 선수·구단에도 HTTP 200이 나간다.
켜야 할 이유가 생기면 404 처리 방법(미들웨어 등)을 함께 마련할 것.

---

## 데이터셋 교체 절차

SABR가 매년 새 릴리스를 낸다. **스키마가 조용히 바뀌므로 덮어쓰기 전에 확인할 것.**
2023→2025 교체 때 실제로 세 가지가 바뀌어 있었다.

1. **인코딩**: Latin-1 → UTF-8 전환. `csv.ts`가 바이트를 보고 판별하므로 보통은 그대로 동작하지만,
   새 인코딩이 나오면 `decodeCsv`를 손봐야 한다
2. **BOM**: People.csv·Teams.csv에 UTF-8 BOM 추가. Teams.csv는 첫 컬럼이 `yearID`라
   BOM을 안 벗기면 컬럼 조회가 **예외로 죽는다**
3. **컬럼 삭제**: Batting.csv에서 `G_batting`·`G_old` 제거

교체 순서:

```bash
# 1) 헤더 비교 — 컬럼명 변경·BOM 확인
head -1 <새경로>/Teams.csv | od -c | head -2

# 2) 인코딩·개행 확인 (UTF-8 유효성, BOM, CRLF)

# 3) 쓰는 파일만 복사
#    People / Batting / Pitching / Fielding / Teams / TeamsFranchises + readme
#    + Appearances · FieldingOFsplit (파이프라인 WAR 포지션 보정·Total Zone 전용 — 앱은 읽지 않는다)
#    + HallOfFame · AwardsSharePlayers (파이프라인 분석 전용)
#    + BattingPost · PitchingPost (파이프라인 분석 + 선수 페이지 포스트시즌 표)
#    + AwardsPlayers · AllstarFull (선수 페이지 수상·올스타 — 배포 파일 이름이 readme의 AllStarFull과 대소문자가 다르다)
#    + Managers · AwardsManagers · SeriesPost · FieldingPost · Parks · HomeGames (감독·포스트시즌·구장 관중 — 앱이 읽는다)
#    목록은 pipeline/fetch_lahman.py의 APP_FILES·PIPELINE_FILES와 같게 둘 것

# 4) pipeline/.venv/Scripts/python -I pipeline/run.py   ← 파생 지표 재생성 + bbref 대조
#    (01_staging.sql이 쓰는 컬럼이 사라졌으면 여기서 실패한다)
#    npx next typegen && npx tsc --noEmit && npx next build
# 5) 과거 기록이 그대로인지 확인 (루스 714홈런, 로즈 4256안타 등)
# 6) src/app/page.tsx·lib/lahman.ts의 연도 표기 갱신
```

`data/lahman`은 git에 넣지 않는다(`.gitignore`). 새로 받은 저장소에서는 `pipeline/fetch_lahman.py`로 받는다.

---

## 알려진 한계

- **파생 지표는 공개 사이트 재현값**: OPS+·ERA+는 bbref와 평균 1점 안팎(최대 4점), wRC+는 FanGraphs와 평균 2점,
  FIP는 일치. wOBA 가중치는 타석별 기록이 없어 BaseRuns로 유도하므로 FanGraphs와 소수 셋째 자리에서 다를 수 있다.
  니그로리그는 구장 계수가 없어 중립으로 계산하고, 1–3팀 규모 리그 시즌은 `—`, 1871–73 NA는 wOBA·wRC+만 `—`
- 투구 기록표는 파생 지표·사용자 지표도 1위 강조가 없다(코어 투구 부문과 같은 상태)
- **구원 투수 레버리지(gmLI)는 Retrosheet 실측**(`pipeline/pbp.py`): 구원 등판의 90% 이상을 타석 기록에서 찾은 투수-팀-시즌만, 나머지(옛 시즌·미수집)는 세이브 근사.
  세이브 근사가 모든 풀타임 마무리에게 1.8을 주던 것보다 낮아 리베라 통산 WAR이 55.2 → 51.4가 됐다(실측 gmLI 1.54, bbref 56.3). 에커슬리는 68.5 → 67.0으로 bbref 62.1에 가까워졌다.
  LI 표는 Tango 기준 상태값과 맞는다(9회말 1점 뒤 무사 무주자 3.14·9회초 1점 앞 2.34). 되돌리려면 `war_pitching.json`의 `pbp_min_coverage`를 1보다 크게
- **투수 WAR 대표값 = RA9 판(수비 보정)**: 실점에 뒤에 선 야수들의 수비 득점 몫(인플레이 타구 비율)을 되돌려 계산한다(bbref 구조).
  예전의 FIP·RA9 평균은 팀 실점의 인플레이 타구 몫 절반을 아무에게도 배분하지 못했다(팀 승수 검증 `analyses/team_wins`).
  `war_pitching.json`의 `fip_weight`(기본 0)로 되돌릴 수 있다. 투수의 타격은 타격 기록표 WAR(`bat_role = 'P'`, 투수 타격 평균 대비)에 있다
- **WAR은 bbref와 수비 크기가 다르다**: 수비를 Savant FRV 눈금에 맞춰 bbref(TZ·DRS)보다 작다 → 명수비 야수는 bbref보다 낮고,
  좋은 수비 뒤 투수는 덜 깎여 높다. `/analysis/war_check`(bbref 통산 315명 대조)가 이 차이를 상시 보여 준다
- **통산 야수 WAR·수비 WAR은 시즌 값의 합이 아니다**: 2016년 이전 수비(Total Zone)는 통산에서 축소를 덜 한다(10시즌이면 약 2배, `06_total_zone.sql`의 통산 배율). 기록표 통산 행이 시즌 합과 다른 것은 의도된 동작. 대신 리그 시즌별로 되돌려(통산 리그 보정) 전체 합은 승리 풀과 같다.
  리더보드 통산 집계는 행 모양이 아니라 범위로 통산 값을 고른다(`forStints`의 `career`) — 한 해만 뛴 선수도 통산 값을 쓴다
- **데이터에 없어 못 만드는 부문**: 홀드(컬럼 없음), 피장타율·피OPS(투수가 허용한 2B·3B 없음)
- 피안타율·피출루율은 BFP 기반. SH·SF가 1969년 이전 미기록이라 그 시기는 근사값, BFP가 빈 구간(1922–25 일부)이 섞이면 미기록 처리
  - BFP가 빈 칸 대신 `0`이거나 아웃보다 작은 행이 84개 있다(1914–15 FL 선발들, 1925 NNL·ECL).
    `lahman.ts`의 `validBfp`가 **읽을 때 미기록(null)으로 바꾼다** → 그 시즌이 섞인 통산·시즌 합계는 `—`.
    그대로 합산하면 통산 분모가 작아져 피안타율이 부풀었다(통산 1,000이닝+ 8명, 리더보드 10위 밖). 파이프라인도 같은 규칙
- **Lahman과 bbref 수치가 다른 항목이 있다**: 예) 루스 통산 타점 Lahman 2217 / bbref 2214.
  화면 값이 bbref와 다르면 먼저 원본 CSV를 직접 합산해 검산할 것 — 대개 데이터셋 차이다
- 시즌 나이는 bbref 기준(그해 6월 30일 현재 만 나이, `lib/age.ts`). 월·일 미기록 선수만 연도 차이로 어림.
  인물 정보 나이는 생존=오늘 기준·사망=향년. 사망일이 없는데 100세 이상이면 "사망 미기록"으로 보고 숨긴다
- 선수 기록표의 팀 링크는 현존 프랜차이즈만(`getTeamSeasonHref`). 해체 구단 페이지는 404라 링크하지 않는다
- PA는 미기록 구성요소를 0으로 보고 계산하므로 옛 시즌은 근사값

---

## 검증 관례

변경 후에는 아래를 돌린다. 과거 QA에서 실제로 잡힌 항목들이다.

1. `npx next typegen` → `npx tsc --noEmit` → `npx next build`
2. `npm start` 후 주요 경로: 홈·`/teams`·`/glossary`·`/leaders`(전체/AL/NL/옛 시즌)·
   선수 상세(타격+투구+수비 모두 있는 `ruthba01`, 트레이드 시즌 `henderi01`,
   3팀 시즌 `piazzmi01`, 리그 이동 `machama01`, 투수 `riverma01`, 니그로리그 `gibsojo99`)
3. **404 확인**: `/players/__nope__`·`/teams/__nope__`·`/teams/BSN`(해체 구단)이 모두 404여야 한다
4. **잘못된 파라미터**: `?year=bogus`·`?lg=ZZZ`·`?rosterYear=bogus`가 기본값으로 폴백되는지
5. **기록 정확성 스팟 체크**: 루스 1927년 60홈런·통산 714, 본즈 762, 로즈 4256안타,
   라이언 5714삼진, 사이영 511승, 오지 스미스 1980년 621어시스트.
   포스트시즌·감독: 양키스 월드시리즈 우승 27회, 지터 포스트시즌 200안타, 리베라 42세이브·ERA 0.70, 맥 감독 3,731승 3,948패
6. **강조 회귀**: 헨더슨 1989년 개별 행 미강조 + `2TM` 합계 77도루 강조,
   1884년 도루 `—` 미강조, 리더보드 리그 1위와 기록표 강조 일치
7. **파생 지표 스모크**: `npx next start -p 3457` 후 `pipeline/.venv/Scripts/python -I pipeline/smoke_pages.py`.
   `data/kbo`가 있으면 KBO 항목(경로·404·공식 기록실 1위 값·기록표 강조·MLB↔KBO 연결 링크)도 함께 본다. 공개판(`--edition public`)은 `/kbo`가 404이고
   MLB 선수 페이지에 KBO 공식 기록실 링크만 있는지 본다.
   상태 코드·기록표 값과 1위 강조(헨더슨 1989 팀별 행 미강조 포함)·리더보드 1위와 상위 순서·용어집 사용자 지표를 본다.
   새 지표·분석을 붙이면 여기에 기대값을 추가할 것(분석은 `ANALYSIS_CELLS`: 뷰의 n번째 행 값).
   스모크는 HTML만 보므로 **컬럼 탭의 실제 숨김(CSS·클라이언트 동작)은 못 본다** — 탭을 손댔으면 브라우저에서
   탭마다 보이는 헤더 수와 행별 칸 수가 맞는지 확인할 것(2026-12-11: 타격 기본 21·세이버 12(RE24·WPA 추가)·Statcast 10·시대 보정 9·전체 40, 공개판은 Statcast 없이 전체 34 — 탭마다 고정 4칸 포함)
8. **리더보드 스팟 체크**: 2000 AL 페드로 ERA 1.74·WHIP 0.74·피안타율 .167·피출루율 .213,
   2023 타율 디아스 .330 / 아라에스 .354, 통산 리베라 652세이브·월시 ERA 1.82·윌리엄스 출루율 .482
9. 테스트용 임시 파일·백그라운드 서버 정리 (Windows에서는 백그라운드 작업을 멈춰도 `next start`의
   node 자식 프로세스가 포트를 잡고 남는 경우가 있다 — 포트가 비었는지 확인할 것.
   Linux도 같다: `next start`를 죽여도 `next-server` 프로세스가 남아 새 서버가 EADDRINUSE로 죽고 **옛 빌드가 계속 응답한다**)
