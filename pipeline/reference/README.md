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
