# 화면 디자인 진행 기록

개선안 원본: [`design-proposal.html`](design-proposal.html) (결함 6건, 화면별 제안 7가지, 색·글꼴 기준, 3단계 진행 순서).
지켜야 할 규칙은 `CLAUDE.md`의 "화면 공통 규칙" 절에 있다. 이 문서는 **무엇을 언제 했고 무엇이 남았는지**를 적는다.

## 진행 상황

| 단계 | 내용 | 상태 |
|---|---|---|
| 1. 결함 고치기 | 다크 모드·`lang`·글꼴·숫자 폭·연도 열 고정·내비 현재 위치 | **완료 (2026-12-06)** |
| 2. 얼굴 세우기 | 사이트 이름·내비 정리, 선수 페이지 요약 띠(통산 WAR·OPS+ 등) | 남음 |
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

## 결정과 이유

- **다크 모드는 지원이 아니라 잠금**: 화면 전체가 `bg-white`·`text-gray-*` 같은 밝은 색 유틸리티라
  변수만 바꾸면 다시 깨진다. 2단계에서 색을 토큰으로 바꾼 뒤에 켠다
- **분석 표는 첫 열 고정 안 함**: 첫 열이 순위(#)라 고정해도 이름이 사라진다
- **숫자 글꼴은 `text-right` 칸에만**: 연도·팀·이름 칸은 본문 글꼴 유지
- **한글 글꼴 preload는 latin 조각만**: `next/font`에 korean 서브셋이 없고, Google CSS가 한글을
  unicode-range 조각으로 나눠 쓰일 때만 받는다
