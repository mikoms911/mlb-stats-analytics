# Lahman 분석 파이프라인

`data/lahman/*.csv`(원본)에서 리그 평균·구장 보정·득점 가중치가 필요한 파생 지표를 만들어
`data/derived/`로 내보낸다. 앱은 `src/lib/derived.ts`에서 이 파일을 읽어 선수 기록표·리더보드·용어집에 붙인다.

```
data/lahman/*.csv ──▶ sql/01_staging        타입 지정 적재 (쓰는 컬럼이 사라지면 여기서 실패)
                  ──▶ sql/02_league         리그 평균 · 득점 환경 묶음 · wOBA 가중치 · FIP 상수 · 구장 계수
                  ──▶ sql/03_batting_plus   OPS+ · wOBA · wRC+
                  ──▶ sql/04_pitching_plus  ERA+ · FIP
                  ──▶ metrics/*.json+.sql   사용자 지표 (metrics.py 틀)
                  ──▶ checks.py + 지표별 checks   무결성 + 공개 사이트 기준값 대조 ── 실패 시 출력 중단
                  ──▶ data/derived/*.csv, data/derived/custom/*  ──▶ 앱
                      build/lahman.duckdb  (탐색 분석용, git 제외)
```

## 실행

```bash
# 최초 1회
python -m venv pipeline/.venv
pipeline/.venv/Scripts/python -m pip install -r pipeline/requirements.txt

# 파이프라인 (앱 루트에서, 약 1.5초)
pipeline/.venv/Scripts/python -I pipeline/run.py
pipeline/.venv/Scripts/python -I pipeline/run.py --no-export   # 검증만

# 앱까지 확인
npx tsc --noEmit && npx next build
npx next start -p 3457                                   # 다른 터미널
pipeline/.venv/Scripts/python -I pipeline/smoke_pages.py # 화면 스모크 검증 (읽기 전용)
```

- 앱은 파생 파일을 첫 요청 때 읽어 캐시한다. **파이프라인을 다시 돌렸으면 서버를 재시작**할 것
- 용어집은 정적 페이지라 빌드 때 사용자 지표 목록을 읽는다. **지표를 추가했으면 다시 빌드**할 것
- `smoke_pages.py`는 상태 코드·기록표 값·1위 강조·리더보드 1위와 순서·페이지 문구를 확인한다.
  기대값은 검증 당시 파이프라인 출력과 공개 사이트 대조로 확인한 값이다

## 지표

| 지표 | 정의 | 기준 사이트 | 대조 결과 |
|---|---|---|---|
| OPS+ | 100 × (OBP/lgOBP\* + SLG/lgSLG\* − 1), lgX\* = lgX × √BPF | bbref | 31건, 평균 절대오차 1.19, 최대 +6 |
| ERA+ | 100 × lgERA × PPF / ERA | bbref | 11건, 평균 절대오차 0.27, 최대 +2 |
| wOBA | Σ(가중치 × 사건) / (AB + uBB + HBP + SF) | FanGraphs | 3건, 평균 +0.007 |
| wRC+ | 100 × (wRAA/PA + lgR/PA × (2 − PF)) / 투수 제외 리그 wRC/PA | FanGraphs | 4건, 평균 절대오차 2.5, 최대 +5 |
| FIP | (13·HR + 3·(BB+HBP) − 2·SO)/IP + cFIP | FanGraphs | 5건, **오차 0** |
| 2023 가중치 | wBB·w1B·w2B·w3B·wHR·배율 | FanGraphs Guts | 모두 ±0.022 |

여러 행을 묶을 때(2TM·리그 통합·통산)는 행마다 분자·분모나 기대값을 구해 합산한다.
**개별 행 지표를 평균 내면 구장·연도가 달라 틀린다.**

### OPS+ — 계산식을 고른 근거

bbref 표기값 22개 시즌과 대조해 조합을 골랐다.

| 리그 평균 | 구장 보정 | 평균 절대오차 |
|---|---|---|
| 투수 타격 포함 | 어떤 방식이든 | 8.2 ~ 9.5 |
| 투수 타격 제외 | 없음 / BPF 그대로 | 4.5 / 5.1 |
| **투수 타격 제외** | **√BPF** | **1.4** |

BPF·PPF는 '득점' 단위 계수이고 득점은 대략 OPS²에 비례하므로 OBP·SLG에는 제곱근을 쓴다.
ERA는 득점 단위 그대로라 PPF를 그대로 곱한다.

### wOBA 가중치 — Lahman만으로 유도하기

FanGraphs는 타석별 기록(득점 기대값, RE24)에서 가중치를 뽑는다. Lahman에는 그 기록이 없어서
연도마다 **BaseRuns 득점 추정식의 편미분**으로 유도한다(`sql/02_league.sql`).

1. BaseRuns의 B 계수를 그 해 실제 득점에 맞게 보정한다(닫힌 식)
2. 리그 합계 지점에서 사건별 편미분을 구해 득점 가치를 얻는다
3. **아웃 가치에 이닝 비용(리그 득점 ÷ 아웃)을 더한다.** 편미분 아웃 가치(약 −0.09)는 이닝 안의 효과만 담고,
   RE24 아웃 가치(약 −0.27)는 이닝을 끝내 가는 비용까지 담는다. 이 보정 전에는 홈런 가중치가 2.26으로
   FanGraphs(2.00)보다 컸고, 보정 후 ±0.02 안으로 들어왔다
4. 아웃 대비 가치에 배율을 곱한다. 배율은 리그 wOBA가 리그 출루율과 같아지도록 정한다

FanGraphs 방식과 맞춘 세부 규칙은 대조 실험으로 정했다.

- **고의사구는 wOBA에서 뺀다**(분자·분모 모두). 포함했더니 본즈 2004 wOBA가 +.041 어긋났다(볼넷 232개 중 120개가 고의사구)
- **가중치·FIP 상수는 연도별 '메이저리그 전체'로 낸다**(AL·NL 따로가 아님). wRC+ 분모만 리그별
- **FIP는 고의사구를 빼지 않는다.** '고의사구 차감 × 리그별 상수' 4개 조합 가운데 이 조합만 기준 5건과 정확히 일치했다
- 득점 환경 묶음은 MLB(NA·NL·AA·UA·PL·AL·FL)와 그 외(니그로리그·독립 클럽)로 나눈다.
  같은 해의 니그로리그를 AL·NL과 같은 득점 환경으로 섞지 않기 위해서다
- **홈런 가중치 ≤ 3루타 가중치인 묶음은 버린다.** 경기당 10점 넘게 나던 1871–73년 NA에서 BaseRuns가 무너진다.
  이 3시즌은 wOBA·wRC+가 비고(OPS+는 있음), 버린 사실이 실행 로그에 남는다

## 시대 보정 정리

지표마다 '무엇을 기준으로 보정하는가'가 다르다.

| 지표 | 리그 평균 | 구장 | 득점 환경 | 결과의 의미 |
|---|---|---|---|---|
| OPS+ | 같은 해·같은 리그(투수 제외) | √BPF | — | 그 시즌 리그 대비 몇 % (100 = 평균) |
| ERA+ | 같은 해·같은 리그 | PPF | — | 그 시즌 리그 대비 몇 % |
| wOBA | 리그 출루율에 눈금 맞춤 | — | 그 해 MLB 가중치 | 출루율 눈금의 득점 가치 (보정 아님) |
| wRC+ | 같은 해·같은 리그(투수 제외) | BPF | 그 해 MLB 가중치 | 그 시즌 리그 대비 득점 창출 % |
| FIP | 그 해 MLB ERA에 눈금 맞춤 | — | 그 해 MLB 상수 | ERA 눈금의 수비 무관 실점 (구장 보정 없음) |
| **보정 HR·BA·OBP·SLG·OPS** | 같은 해·같은 리그(투수 제외) | √BPF | **기준 연도로 옮김** | **"그 시즌을 2025년에 쳤다면"의 실제 기록 눈금** |

OPS+·wRC+는 "그 시대에서 얼마나 잘했나"를 %로 답한다. 시대 보정 성적은 같은 질문을
**하나의 기준 시대의 기록 눈금**(홈런 개수·타율)으로 답한다.

### 시대 보정 성적 — 방법을 고른 근거

사건(1루타·2루타·3루타·홈런·볼넷+사구)마다 기준 환경으로 옮기는 방법 3가지를 비교했다. 기준은 2025년 MLB다.

| 선수·시즌 | 원본 HR | 비율법 | **차이법** | z점수법 |
|---|---|---|---|---|
| 루스 1920 (리그의 12.3배, +6.2σ) | 54 | **235** | 69 | 76 |
| 크라바스 1915 (데드볼) | 24 | 140 | 40 | 64 |
| 본즈 2001 | 73 | 75 | 74 | **60** |
| 저지 2022 | 62 | 67 | 64 | 61 |

- 비율법('리그의 몇 배'를 옮김)은 홈런이 드물던 시대에 폭주한다
- z점수법('몇 표준편차'를 옮김)은 기준 시대와 비슷한 현대 선수까지 깎는다
- **차이법('타석당 리그보다 더 친 만큼'을 옮김)을 택했다.** 현대 선수는 거의 그대로 두고 옛 선수만 옮긴다

결과 예시: 루스 1920 → 69홈런·보정 OPS 1.345, 본즈 2001 → 74홈런·1.344(둘이 거의 같다),
통산 보정 홈런 1위는 루스 933(원본 714), 2위 애런 872, 3위 본즈 837.

한계: 사건별 구장 계수가 없어 모든 사건에 같은 √BPF를 쓴다(홈런 구장 효과는 덜 반영된다).
1~3팀 규모 리그 시즌은 리그 기준이 없어 비운다.

## 사용자 지표 추가하기

`pipeline/metrics/`에 **JSON 정의 + SQL** 한 쌍을 두면 파이프라인 출력부터 선수 기록표 컬럼,
리더보드 부문('사용자' 표시), 1위 강조, 용어집 항목까지 자동으로 붙는다. 앱 코드는 고치지 않는다.
예시는 `metrics/era_translation.json` / `.sql`이다.

**SQL** — `{id}_stint` 테이블을 만든다.
- 키 컬럼: `playerID, yearID, stint, lgID`
- 성분: 팀별 행 단위의 **더할 수 있는 값**(합계·분자·분모). 비율을 행 단위로 만들면 집계에서 평균이 되어 틀린다
- 코어 테이블을 쓸 수 있다: `batting · pitching · teams · park · league_seasons · league_group ·
  league_batting · league_pitching · league_weights · league_fip · pitcher_batting_stints`
- 정의의 `params`는 SQL과 checks 안의 `{이름}` 자리에 치환된다

**JSON** — 필드:

| 필드 | 설명 |
|---|---|
| `id` | 파일 이름과 같게. 소문자·숫자·밑줄 |
| `group` | `batting` 또는 `pitching` |
| `title`, `description` | 용어집·툴팁에 그대로 나온다 |
| `outputs[]` | `key`(소문자 시작, 코어 키와 겹치면 거부) · `label` · `format`(`int`/`avg`/`rate2`) · `expr`(성분의 SUM으로 쓴 집계식) · `rate`(규정타석/이닝 적용) · `lowerIsBetter` · `description` |
| `checks[]` | `description` + 위반 행을 돌려주는 `sql`. 1행이라도 나오면 출력이 막힌다 |

틀(`metrics.py`)이 `expr`로 개별 행 / 같은 리그 이적 합계 / 리그 통합 / 통산 4범위를 만들고,
반올림·키 중복 검사·CSV 출력·지표 목록(`data/derived/custom/metrics.json`) 갱신을 한다.
정의 파일을 지우면 다음 실행 때 옛 출력도 지워진다.

## 출력 파일

| 파일 | 키 | 값 |
|---|---|---|
| `batting_plus.csv` | playerID, yearID, lgID, stint | OPSplus, wOBA, wRCplus, parkAdjusted |
| `batting_plus_career.csv` | playerID | 〃 |
| `pitching_plus.csv` | playerID, yearID, lgID, stint | ERAplus, FIP, parkAdjusted |
| `pitching_plus_career.csv` | playerID | 〃 |
| `league_context.csv` | yearID, lgID | lgOBP, lgSLG, lgOPS, lgERA, lgwOBA, wOBAscale, lgRperPA, wBB, w1B, w2B, w3B, wHR, cFIP |
| `custom/metrics.json` | — | 사용자 지표 목록(앱이 읽음) |
| `custom/<id>.csv`, `<id>_career.csv` | 위와 같은 키 | 지표 출력 키들 |

- `stint = 0` + 실제 lgID: 같은 해·같은 리그 2팀 이상 합계(앱의 `2TM` 행)
- `stint = 0` + `lgID = TOT`: 같은 해 2개 리그 이상 통합(리더보드 '전체' 보기)
- 빈 칸 = 값 없음(앱에서 `—`). `parkAdjusted = 0`: 구장 계수가 없어 중립(100)으로 계산
- **앱의 `csv.ts`는 따옴표를 해석하지 않는다.** CSV에는 ID·숫자만 넣는다(이름·설명은 JSON 목록에)

## 데이터 처리 규칙 (지키지 않으면 조용히 틀린다)

- **리그 코드 `NA`**(1871–75)를 결측으로 읽지 말 것. DuckDB는 `nullstr=''`로 막았다. pandas는 `keep_default_na=False`가 필요하다
- **리그 평균은 `Batting.csv`·`Pitching.csv` 합계에서 낸다.** `Teams.csv` 팀 합계는 27개 연도·리그에서 선수 합계와 어긋난다
- **1~3팀 규모 리그(IND·EAS·WES 등)는 리그 평균을 만들지 않는다.** 평균이 그 팀 자신이 된다(1907 WES 리그 ERA 0.00)
- **구장 계수가 없는 팀**(니그로리그 전체 등 509개 팀-시즌)은 중립 100으로 계산하고 `parkAdjusted = 0`으로 표시한다
- 가중치가 없는 시즌은 wOBA 분자뿐 아니라 **분모도 NULL**로 둔다. 분모만 남으면 통산 wOBA가 희석된다
- 0타수 → OPS+ 없음, 자책점 0 → ERA+ 없음. 안타·볼넷이 0이면 OPS+ −100(bbref와 같음)
- DuckDB 2.0은 관계 객체의 `fetchone()`을 없앴다. `con.execute(...).fetchone()`을 쓸 것

## 앱 연결 시 주의 (실제로 겪은 버그)

- **값이 없는 선수는 `{}`가 아니라 키마다 `null`을 돌려준다.** `undefined`가 리더보드 정렬에 섞이면
  NaN 비교로 순위 전체가 뒤틀린다. 통산 보정 HR 1위가 루스가 아니라 애런으로 나온 적이 있다.
  `smoke_pages.py`가 1위뿐 아니라 상위 순서까지 보는 이유다

## 기준값 관리

`checks.py`의 `*_REF`는 bbref·FanGraphs 표기값을 옮겨 적은 것이다. 대조가 실패하면 **코드를 고치기 전에
기대값부터 의심한다.** 처음 적은 오타니 2023 wOBA .412는 FanGraphs가 공개한 그해 가중치를 대입한 값(.434)과도
맞지 않아 뺐다. Lahman 새 릴리스로 교체한 뒤에는 파이프라인을 다시 돌려 대조 결과가 유지되는지 본다.

## 다음 단계 후보

- 시즌 압도도: 같은 해 규정 타자 사이의 z점수. 시대 보정에서 기각한 z점수법이 재는 '동료 대비 압도도'를 별도 지표로
- 투수 시대 보정(삼진·볼넷·피홈런을 기준 환경으로)
- 간이 WAR: wRAA + 구장 + 포지션 보정 + 대체 선수 수준
