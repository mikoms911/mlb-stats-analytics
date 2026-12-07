# 화면 디자인 진행 기록

개선안 원본: [`design-proposal.html`](design-proposal.html) (결함 6건, 화면별 제안 7가지, 색·글꼴 기준, 3단계 진행 순서).
지켜야 할 규칙은 `CLAUDE.md`의 "화면 공통 규칙" 절에 있다. 이 문서는 **무엇을 언제 했고 무엇이 남았는지**를 적는다.

## 진행 상황

| 단계 | 내용 | 상태 |
|---|---|---|
| 1. 결함 고치기 | 다크 모드·`lang`·글꼴·숫자 폭·연도 열 고정·내비 현재 위치 | **완료 (2026-12-06)** |
| 2. 얼굴 세우기 | 사이트 이름·점수판 내비·검색, 홈 분석, 통산 요약 띠, 범례·통산 행, 리더보드 칩 | **완료 (2026-12-07)** |
| 3. 깊이 더하기 | 필요할 때 하나씩 (개선안 참고) | 남음 |

## 1단계에서 한 일 (2026-12-06)

| 결함 | 조치 | 파일 |
|---|---|---|
| OS 다크 모드에서 글자가 배경에 묻힘 | 라이트 고정(`color-scheme: light`), 다크 변수 제거 | `src/app/globals.css` |
| `lang="en"` | `lang="ko"`, 한글 어절 줄바꿈(`word-break: keep-all`) | `src/app/layout.tsx`, `globals.css` |
| Geist를 받고도 `Arial`로 덮어씀 | 본문 Noto Sans KR, 숫자 칸 Barlow Condensed (`next/font`) | `layout.tsx`, `globals.css` |
| 기록표 숫자 폭이 자릿수마다 다름 | `tabular-nums` (기록표 5종 + 리더보드 목록) | `globals.css`, `leaders/page.tsx` |
| 모바일에서 가로로 밀면 연도 열이 사라짐 | `stat-table` 첫 열 `position: sticky` | `globals.css`, `components/*Table.tsx` |
| 내비에 현재 위치 없음 | `MainNav` 클라이언트 컴포넌트, `aria-current="page"` | `src/components/MainNav.tsx` |

검증: `tsc`·`next build`·`smoke_pages.py` 통과, 375px·다크 모드 브라우저에서 루스 페이지로 확인
(연도 열 400px 가로 스크롤 후에도 고정, 통산 행 배경 유지, `/leaders`에서 "리더보드"만 현재 표시).

## 2단계에서 한 일 (2026-12-07)

| 항목 | 조치 | 파일 |
|---|---|---|
| 사이트 이름 "야구 기록 목업" | **기록실** (`<title>` 템플릿 `%s · 기록실`, 선수 페이지는 선수 이름) | `src/lib/site.ts`, `layout.tsx`, `players/[id]/page.tsx` |
| 회색 내비 | 점수판 초록 내비 + 이름 + 호박색 현재 위치 밑줄 + 선수 검색(홈 제외) | `components/MainNav.tsx`, `PlayerSearch.tsx`(`variant="nav"`) |
| 홈에 분석이 없음 | 바로가기 4칸(분석 추가) + "분석에서": 분석마다 대표 수치 한 줄 | `src/app/page.tsx` |
| 통산 값이 표 맨 아래에만 | 이름 아래 통산 요약 띠 — 타격 WAR·OPS+·홈런·타율·안타·타점 / 투구 WAR·ERA+·승–패·이닝·삼진·FIP | `components/CareerSummary.tsx` |
| 호박색 칸 뜻을 모름 | 타격 기록표 탭 오른쪽 범례("그해 리그 1위 · — 미기록") | `BattingStatsTable.tsx`, `ColumnGroupTabs.tsx`(`aside`) |
| 통산 행 파란 바탕 | 배경 빼고 굵은 윗줄만 (타격·투구·팀) | `*StatsTable.tsx` |
| 리더보드 카드가 길게 이어짐 | 위에 고정되는 부문 칩 줄(누르면 그 카드로), WAR 카드 맨 앞 | `src/app/leaders/page.tsx` |

검증: `tsc`·`next build`·`smoke_pages.py` 통과. 1366px·375px 브라우저 확인 — 루스 띠(타격 183.9·208·714·.342·2,873·2,217 /
투구 26.5·122·94–46·1221.1·488·2.81), 리베라는 투구 띠만, 통산 리더보드 첫 칩·첫 카드 WAR, 스크롤 중 칩 줄 고정, 내비 검색 드롭다운.

## 2단계 이후 (2026-12-08)

| 항목 | 조치 | 파일 |
|---|---|---|
| 투수인데 타격 기록표가 먼저 나옴(리베라 등) | 주 포지션이 투수면 투구 → 타격 → 수비 순서 (요약 띠와 같은 기준) | `players/[id]/page.tsx` |
| 홈의 분석이 바로가기 아래에 묻힘 | "분석: 기록으로 답한 질문"을 검색 바로 아래 주 단으로, 제목 키우고 "전체 보기" 링크 | `src/app/page.tsx` |

- 스모크는 선수 기록표를 순서가 아니라 `data-stat-table`(batting·pitching·fielding) 속성으로 찾는다.
  첫 기록표 종류도 검사한다(리베라·라이언 투구, 루스 타격)
- 검증: `tsc`·`next build`·`smoke_pages.py` 통과, 375px 브라우저로 홈·리베라 확인

## 결정과 이유

- **다크 모드는 지원이 아니라 잠금**: 화면 전체가 `bg-white`·`text-gray-*` 같은 밝은 색 유틸리티라
  변수만 바꾸면 다시 깨진다. 3단계에서 색을 토큰으로 바꾼 뒤에 켠다
- **분석 표는 첫 열 고정 안 함**: 첫 열이 순위(#)라 고정해도 이름이 사라진다
- **숫자 글꼴은 `text-right` 칸에만**: 연도·팀·이름 칸은 본문 글꼴 유지
- **한글 글꼴 preload는 latin 조각만**: `next/font`에 korean 서브셋이 없고, Google CSS가 한글을
  unicode-range 조각으로 나눠 쓰일 때만 받는다
- **색은 `@theme` 두 개만 추가**: `--color-board`(#0f3d2e)·`--color-amber-board`(#f5b301). 나머지는 아직 Tailwind 기본색 —
  전체를 토큰으로 옮기는 일은 다크 모드와 함께 3단계
- **통산 요약 띠 표시 조건**: 타격 띠는 주 포지션이 투수가 아닐 때, 투구 띠는 투수이거나 100이닝(300아웃) 이상일 때
  (루스처럼 둘 다 의미 있으면 둘 다). WAR은 타격 `warBat`·투구 `warPit` 따로 — 합친 값은 아직 없다
- **홈 대표 수치**: 분석의 첫 요약 값은 대개 표본 수라, 정수(`int`)가 아닌 첫 값을 고른다.
  홈이 분석 결과를 읽으므로 `force-dynamic`(파이프라인 재실행 후 빌드 없이 반영, 서버 재시작은 필요)
- **사이트 이름 "기록실"**은 개선안의 예시를 그대로 썼다. 바꾸려면 `src/lib/site.ts` 한 곳

## 남은 일 (3단계 후보)

- 색 토큰화 + 다크 모드 정식 지원
- 명예의 전당 배지(파이프라인 `hof_jaws` 출력 사용), 인물 정보 한 줄 요약
- 분석 표 칸 안 막대, 분석 목록 카드 숫자 크게
- 용어집 절 색인·검색, 기록표 머리글 → 용어 링크
- 팀 연도별 승률 띠
