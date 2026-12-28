# 검색(SEO)·답변 엔진(AEO) 구조

검색엔진(구글·네이버·빙)과 답변 엔진(구글 AI 개요, ChatGPT 검색, Perplexity 같은 LLM 검색)이
이 사이트를 **정확히 읽고 인용하게** 만드는 규칙이다. 2026-12-18 도입.

## 원칙

1. **색인은 공개판만.** 로컬 열람판에는 공개 배포가 금지된 자료(Savant·MyKBO·수집본)가 섞여 있다
   → 판이 `full`이면 `robots.txt`가 전부 막고, 모든 화면에 `noindex, nofollow`가 붙는다. 실수로 띄워도 색인되지 않는다
2. **답이 먼저.** 제목은 질문, 설명(meta description)과 첫 화면은 그 답(대표 수치)이다.
   답변 엔진은 페이지 첫머리의 짧은 문장·숫자를 인용한다
3. **화면과 같은 값.** 메타 설명·JSON-LD의 숫자는 화면을 그리는 함수에서 가져온다(따로 계산하지 않는다).
   검색 결과에 나온 숫자와 화면 숫자가 다르면 신뢰를 잃는다
4. **보기 하나에 주소 하나.** 같은 내용의 다른 보기(탭·잘못된 파라미터)는 정규 주소(canonical)로 모은다
5. **출처와 이용 조건을 기계가 읽게.** 분석은 Lahman(CC BY-SA 3.0)을 `isBasedOn`·`license`로 적는다

## 사이트 주소 — `SITE_URL`

정규 주소·sitemap·JSON-LD는 절대 주소가 필요하다. 호스팅이 아직 정해지지 않아 **환경 변수 `SITE_URL`**(예: `https://example.org`)로 받는다.

- 빌드와 실행에 **같은 값**을 줄 것(`robots.txt`·`sitemap.xml`은 빌드 때 굳는 정적 경로다)
- 없으면: 정규 주소는 상대 경로(`/players/ruthba01`), `robots.txt`에 sitemap 줄이 없고 `sitemap.xml`은 빈 목록
- 공개판 예: `SITE_URL=https://example.org npm run build:public` → `SITE_URL=https://example.org npm run start:public`

## 구성 요소

| 무엇 | 파일 | 내용 |
|---|---|---|
| 공통 규칙 | `src/lib/seo.ts` | `SITE_URL`·`INDEXABLE`(공개판만 true)·`pageMetadata`(제목·설명·정규 주소·OG·트위터 카드)·`breadcrumbLd` |
| 페이지별 생성 | `src/lib/seoPages.ts` | 선수·구단·분석·용어집의 메타데이터와 JSON-LD |
| JSON-LD 출력 | `src/components/JsonLd.tsx` | `<script type="application/ld+json">`, `<`를 `<`로 (Next 16 `guides/json-ld.md` 권고) |
| 기본값 | `src/app/layout.tsx` | `metadataBase`, 제목 템플릿, 색인 정책(robots meta), 사이트 전체 `WebSite` JSON-LD |
| robots.txt | `src/app/robots.ts` | 공개판: 전부 허용, `/api/`만 막음, sitemap 주소. 로컬판: 전부 막음. AI 크롤러도 막지 않는다(자료가 CC BY-SA) |
| sitemap.xml | `src/app/sitemap.ts` | 공개판 + `SITE_URL`일 때만. 고정 화면 7(`/postseason` 포함) + 분석 + 구단 30 + 선수(데뷔 기록이 있는 약 2만 1천 명 + 선수 기록 없이 감독만 한 165명) + NPB 7,323개(첫 화면·리더보드·구단·선수). 모두 28,926개로 5만 개 상한 안이라 한 파일 |
| llms.txt | `src/app/llms.txt/route.ts` | 답변 엔진용 사이트 안내(llmstxt.org 제안 형식): 원 자료·계산 방식 주의, 주요 화면, 분석마다 '질문 → 대표 수치·요약' |
| 선수 요약 | `src/lib/careerSummary.ts` | 통산 요약 띠와 메타 설명이 같이 쓰는 값(`buildCareerStrips`·`describePlayer`) |

## 페이지 종류별

| 화면 | 제목 | 설명(답) | 정규 주소 | JSON-LD |
|---|---|---|---|---|
| 홈 `/` | `기록실 — MLB·니그로리그 기록과 세이버메트릭스 분석` | 사이트 설명 | `/` | `WebSite` |
| 선수 `/players/[id]` | `{이름} 기록` | `{이름} — {첫해–마지막 해} MLB {포지션}. 통산 타격 WAR … · OPS+ … · 홈런 …` (통산 띠와 같은 값). 감독 기록이 있으면 `감독 {기간} 통산 W승 L패(승률)`을 덧붙이고, 감독만 한 사람은 역할이 '감독'. 끝에 화면에 실제로 있는 표(시즌별·포스트시즌·감독) | `?splitYear` 뺌 | `ProfilePage` + `Person`(생몰일·출생지·사망지(`Place`)·키·몸무게·요약, `sameAs` = 화면의 bbref·Retrosheet 링크), `BreadcrumbList` |
| 구단 `/teams/[id]` | `{구단} 구단 기록` | `{첫해–마지막 해} MLB 구단. 통산 W승 L패(승률)` (화면 머리와 같은 집계) | `?rosterYear` 뺌 | `SportsTeam`, `BreadcrumbList` |
| 포스트시즌 `/postseason` | `역대 포스트시즌 결과 — 월드시리즈 우승 팀` | `{최근 해} 월드시리즈 우승 {팀}({전적}, 상대 {팀}). 월드시리즈 최다 우승 {팀} {n}회.` — 화면 첫 줄과 같은 함수(`postseasonAnswer`) | `/postseason` | `BreadcrumbList` |
| 리더보드 `/leaders` | `리더보드 — 2000시즌 AL 투구 부문별 순위` | 부문 예시 + 규정 안내 | 기본 보기는 `/leaders`, 그 밖은 정리한 파라미터(`view·group·year·lg`). 잘못된 값은 기본 보기로 | — |
| 분석 `/analysis/[id]` | 정의의 `title`(질문) | `{대표 수치 이름} {값}. {summary}` | `?view` 뺌 | `Dataset`(요약 수치·컬럼 → `variableMeasured`, Lahman `isBasedOn`, CC BY-SA), `BreadcrumbList` |
| 용어집 `/glossary` | `용어집 — OPS+·wRC+·ERA+·FIP·WAR 뜻과 계산` | 다루는 지표 나열 | `/glossary` | `DefinedTermSet` — 용어마다 `DefinedTerm`과 행 앵커(`#batting-composite-ops-plus`) |
| 분석 목록·구단 목록·사이트맵 | 고정 | 고정 문장 | 경로 그대로 | — |
| NPB 화면 `/npb/*` | 같은 규칙(`… NPB 기록`) | 같은 규칙 | 같은 규칙 | 같은 규칙 — 공개판에서 색인한다 |
| KBO 화면 `/kbo/*` | 같은 규칙(`… KBO 기록`) | 같은 규칙 | 같은 규칙 | 같은 규칙 — 다만 로컬판에만 있어 늘 `noindex` |

## 답변 엔진(AEO)을 위해 화면에 둔 것

- **질문형 제목 + 바로 아래 답**: 분석은 제목이 질문이고, 그 아래 요약 한 줄과 요약 수치 카드(`<dl>`)가 먼저 나온다.
  새 분석도 정의의 `title`을 질문으로, `headline`을 그 답이 되는 수치로 고를 것 — 메타 설명·llms.txt가 이 두 값으로 만들어진다
- **정의 목록**: 통산 요약 띠·분석 카드·선수 머리는 `<dl>/<dt>/<dd>`라 '이름 → 값' 쌍으로 읽힌다. 용어는 `<dfn>`과 행 앵커로 바로 가리킬 수 있다
- **표 머리**: 분석 결과 표의 머리 칸에 `scope="col"`
- **미기록 표기**: llms.txt에 '— 는 0이 아니라 미기록'과 '자체 계산이라 bbref·FanGraphs와 조금 다를 수 있음'을 적었다 — 인용될 때 오해를 막는다

## 하지 않은 것과 이유

- **`FAQPage`**: 구글이 2023년부터 정부·의료 사이트에만 FAQ 결과를 보여 주고, 질문-답이 화면에 실제로 있어야 한다. 분석의 질문형 제목 + `Dataset`으로 충분하다
- **검색 `SearchAction`**: 선수 검색은 API(`/api/players/search`)를 부르는 상자뿐이라 검색 결과 주소가 없다
- **OG 이미지**: 공유 카드 그림은 아직 없다(`twitter: summary`). 필요하면 `opengraph-image.tsx`로 분석 대표 수치를 그린다
- ~~`sameAs`(bbref 등 외부 선수 페이지)~~ → **넣었다**(2026-12-22): 화면의 bbref·Retrosheet 링크, NPB 선수는 NPB 공식 페이지까지 `Person.sameAs`에 들어간다(`seoPages.ts`)
- **리더보드 연도별 주소를 sitemap에**: 시즌 150여 개 × 리그 × 타격·투구라 양이 많고 내용이 선수 페이지와 겹친다. 정규 주소만 정리해 두었다

## 검증

- `smoke_pages.py`: 공개판은 `robots.txt` 허용·`noindex` 없음·주요 화면의 정규 주소와 JSON-LD 종류, 로컬판은 `robots.txt` 전부 막음·`noindex`를 본다
- 수동 점검(2026-12-18, `SITE_URL=https://example.org` 공개판): sitemap 21,288개, 선수·구단·분석·용어집 JSON-LD가 JSON으로 읽히고
  제목·설명·정규 주소가 위 표대로 나옴. 잘못된 파라미터(`/leaders?year=bogus`, `/analysis/…?view=x`)의 정규 주소가 기본 보기로 모임
- 실제 호스팅 뒤에는 구글 [리치 결과 테스트](https://search.google.com/test/rich-results)와 [Schema Markup Validator](https://validator.schema.org/)로 한 번씩 볼 것
