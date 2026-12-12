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
