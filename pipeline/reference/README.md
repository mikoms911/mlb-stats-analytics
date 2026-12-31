# 기준값 파일

파이프라인 검증에 쓰는 공개 사이트 값. 분석 SQL에서 `'{reference_dir}/<파일>.csv'`로 읽는다.
**계산에는 쓰지 않는다** — 우리 값이 공개 값과 얼마나 다른지 보고 검사(checks)로 하한을 거는 데만 쓴다.

## `bwar_career.csv` — Baseball-Reference 통산 WAR (bWAR)

| 항목 | 내용 |
|---|---|
| 출처 | Wikipedia "List of Major League Baseball career WAR leaders" (본문: "using the Baseball Reference calculation") |
| 시점 | 페이지 표기 "Stats updated as of September 27, 2026", 통산 50 WAR 이상 |
| 범위 | 표에서 원문 그대로 받은 1~316위(315명). 그 아래는 받아 온 본문이 잘려 넣지 않았다 |
| 값 | 통산 WAR(투구 + 타격 합). **현역 선수는 표에 괄호로 적힌 2026 WAR을 빼서 2025년까지 값으로 맞췄다**(우리 데이터가 2025년까지) |
| ID | 이름(악센트 제거)을 Lahman `nameFirst nameLast`에 맞추고, 같은 이름이 여럿이면 우리 통산 WAR이 가장 큰 선수. 수동 지정 5명: Grover Cleveland Alexander → `alexape01`, Ferguson Jenkins → `jenkife01`, Charles Radbourn → `radboch01`, John Montgomery Ward → `wardjo01`, Jimmy Wynn → `wynnji01` |

bbref는 자동 요청을 막아(403) 원 사이트에서 직접 받지 못했다. 값이 의심되면 bbref 선수 페이지에서 확인할 것.

## `submarine_pitchers.csv` — 언더핸드(잠수함) 투수 명단

| 항목 | 내용 |
|---|---|
| 출처 | Wikipedia "Submarine (baseball)" 문서의 'Submarine pitchers' 절(현역 MLB + 은퇴 선수). CC BY-SA 4.0 |
| 시점 | 2026-12-12 받음 |
| 범위 | 메이저리그 등판 기록이 있는 27명. NPB·KBO·CPBL에서만 뛴 선수(다카하시 레이·박종훈 등 11명)는 Lahman에 없어 뺐다 |
| ID | 이름을 Lahman `nameFirst nameLast`에 맞췄다. 동명이인은 투구 연도로 가렸다: Ted Abernathy → `abernte02`(1955–72, `abernte01`은 1942–44의 다른 투수), Joe Smith → `smithjo05`(2007–22) |
| 쓰는 곳 | 분석 `submarine_history`(명단 투수의 시대별 쓰임새). 이름이 알려진 투수만 실려 있어 **전체 대비 비율에는 쓰지 않는다** |
| 대조 | 2020년 이후 뛴 6명(로저스·톰프슨·힐·심버·오데이·조 스미스)은 Savant 팔 각도가 모든 시즌 음수(언더핸드) — 분석 `arm_slot_*`의 0° 경계 근거 |

## `kbo_wikidata_links.csv` — KBO 선수 ID ↔ Baseball-Reference 메이저리그 ID

| 항목 | 내용 |
|---|---|
| 출처 | Wikidata SPARQL — `P4370`(KBO 타자 ID)·`P4371`(KBO 투수 ID) ↔ `P1825`(bbref 메이저리그 ID). **CC0** (저장소에 둘 수 있다) |
| 시점 | 2026-12-14 받음 (`fetch_kbo.py --links` 가 다시 만든다) |
| 범위 | KBO ID가 있는 인물 2,177명 중 bbref 메이저리그 ID도 있는 331행(역할별). 한 KBO ID에 bbref ID가 여럿인 행은 뺀다 |
| 값 | `kboID`(koreabaseball.com playerId) · `kboRole`(hitter·pitcher — 공식 선수 페이지 주소가 다르다) · `bbrefID`(Lahman `People.bbrefID`) · `wikidata`(QID) |
| 쓰는 곳 | `kbo.py`(KBO 선수 ↔ Lahman 선수 연결 1순위) · `run.py`가 `data/derived*/kbo_links.csv`로 내보내 **공개판** MLB 선수 페이지에 KBO 공식 기록실 링크를 단다(KBO 기록 자체는 공개판에 없다) |

## `hof_ballots.csv` — Lahman에 아직 없는 명예의 전당 기자단 투표

| 항목 | 내용 |
|---|---|
| 출처 | Wikipedia "2026 Baseball Hall of Fame balloting" · "2027 Baseball Hall of Fame balloting". CC BY-SA 4.0 |
| 시점 | 2026-12-31 옮김 |
| 범위 | 2026년 결과 27명(425장, 모두 2,452표 — 문서의 합계와 같다)과 2027년에 처음 나온 후보 14명(`votes`가 빈 칸). 남은 후보 13명은 2026년 득표에서 자동으로 나온다 |
| 쓰는 곳 | `hof_vote.py`(계산에 쓴다). Lahman에 들어온 해의 줄은 자동으로 건너뛴다 |

## `projection_params.json` — 다음 시즌 예측 모형의 모수

위 파일들과 달리 외부 값이 아니라 **우리가 추정해 고정한 값이고 계산에 쓴다**. `projection.py --fit`이 1985년 이후 데뷔한 선수의 2014년까지 기록으로 낸다.
2015년 이후 자료로 다시 추정하면 `projection_score`의 채점이 무의미해진다. 상세는 `docs/bayes.md`.
