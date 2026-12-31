"""떠 있는 앱 서버에 대한 화면 스모크 검증 (읽기 전용, 표준 라이브러리만).

    npm run build && npx next start -p 3457      # 다른 터미널
    pipeline/.venv/Scripts/python -I pipeline/smoke_pages.py [--base http://localhost:3457]

파이프라인 값(data/derived)이 화면까지 제대로 왔는지 본다.
 - 상태 코드: 주요 경로 200, 없는 선수·구단 404
 - 선수 기록표: 특정 행의 지표 값과 1위 강조 여부
 - 리더보드: 부문별 1위 선수·값
기대값은 검증 당시 파이프라인 출력과 bbref 대조로 확인한 값이다(pipeline/README.md).
"""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

HIGHLIGHT_CLASS = "bg-amber-100"  # BattingStatsTable의 1위 강조 클래스

STATUS = {
    "/": 200, "/teams": 200, "/glossary": 200, "/leaders": 200,
    "/leaders?view=career": 200, "/leaders?group=pitching": 200,
    "/players/ruthba01": 200, "/players/gibsojo99": 200,
    "/players/__nope__": 404, "/teams/__nope__": 404, "/teams/BSN": 404,
    "/leaders?year=bogus": 200, "/leaders?lg=ZZZ": 200,
    # 분석 (pipeline/analyses)
    "/analysis": 200, "/analysis/team_wins": 200, "/analysis/hof_jaws": 200,
    "/analysis/three_outcomes": 200, "/analysis/starter_workload?view=bogus": 200,
    "/analysis/home_advantage": 200, "/analysis/rule_changes": 200, "/analysis/competitive_balance": 200,
    "/analysis/contact_rebound?view=power_obp": 200,
    "/analysis/submarine_history": 200,
    "/sitemap": 200,
    "/analysis/award_mvp?view=bogus": 200,   # 없는 뷰는 첫 뷰로 폴백
    "/analysis/__nope__": 404,
    # 포스트시즌·감독 (Lahman SeriesPost·Managers 등 — docs/sabr.md 1·2번)
    "/postseason": 200,
    "/fantasy": 200,
    "/players/mccarjo99": 200,                 # 선수 기록 없이 감독만 한 사람
}

# 분석 표 셀: (경로, 행 번호(0부터), 헤더, 기대 텍스트)
# 값은 검증 당시 파이프라인 출력이고, 순위 자체는 알려진 사례와 맞는지 확인한 것이다
ANALYSIS_CELLS = [
    ("/analysis/team_wins?view=lucky", 0, "팀", "Seattle Mariners"),      # 2021 SEA: 득실차 −51로 90승
    ("/analysis/team_wins?view=lucky", 0, "연도", "2021"),
    ("/analysis/team_wins?view=lucky", 2, "팀", "Texas Rangers"),         # 2016 TEX: 득실차 +8로 95승
    ("/analysis/hof_jaws?view=snubs", 0, "선수", "Barry Bonds"),
    ("/analysis/hof_jaws?view=low_inductees", 0, "선수", "Lloyd Waner"),  # 위원회 선출의 대표 사례
    ("/analysis/hof_jaws?view=snubs", 0, "데뷔", "1986"),                 # 연도는 쉼표 없이
    ("/analysis/award_mvp?view=missed", 0, "MVP", "George Burns"),        # 1926 AL — 이전 수상자 루스는 자격 없음
    ("/analysis/award_mvp?view=missed", 1, "WAR 1위", "Dwight Gooden"),   # 1985 NL 구든 vs MVP 맥기
    ("/analysis/award_mvp?view=missed", 3, "MVP", "Marty Marion"),        # 1944 NL, WAR 리그 49위
    ("/analysis/war_check?view=top", 0, "선수", "Babe Ruth"),             # bbref 통산 1위 (기준값 파일 적재)
    ("/analysis/award_cy?view=all", 0, "연도", "2025"),
    # 시계열 분석 — 기준값과 같은 값이 표에도 그대로 나오는지
    ("/analysis/three_outcomes?view=top_k", 0, "연도", "2020"),          # 삼진% 최고 시즌 (FanGraphs 23.4%)
    ("/analysis/three_outcomes?view=top_k", 0, "삼진%", "23.4%"),
    ("/analysis/three_outcomes?view=mlb", 0, "연도", "2025"),
    ("/analysis/starter_workload?view=mlb", 0, "선발 평균 이닝", "5.19"),  # Retrosheet 2025
    ("/analysis/starter_workload?view=negro", 0, "완투%", "—"),          # 1905 니그로리그: 투구 기록 공백 → 값 없음
    ("/analysis/home_advantage?view=high", 0, "연도", "1931"),           # 홈 승률 최고 .582
    ("/analysis/home_advantage?view=mlb", 0, "홈 승률", ".543"),         # 2025
    ("/analysis/rule_changes?view=recent", 2, "연도", "2023"),
    ("/analysis/rule_changes?view=recent", 2, "도루", "3,503"),          # 1987년 이후 최다 (기준값)
    ("/analysis/rule_changes?view=recent", 2, "도루 성공률", "80.2%"),
    ("/analysis/competitive_balance?view=unbalanced", 0, "연도", "1886"),  # NL Noll–Scully 4.12
    ("/analysis/contact_rebound?view=obp", 0, "선수", "John Olerud"),       # 출루형 반등 — 2000 wRC+ 134 → 117 → 135
    ("/analysis/contact_rebound?view=obp", 0, "결과", "반등"),
    ("/analysis/contact_rebound?view=obp", 0, "wRC+ 다음 해", "135"),
    ("/analysis/hof_vote", 0, "선수", "Chase Utley"),                     # 2027년 후보 가운데 예상 득표율 1위
    ("/analysis/hof_vote?view=y2026", 0, "실제 득표율", "84.2%"),          # 벨트란 2026년 358/425
    ("/analysis/hof_vote?view=elected", 2, "실제 득표율", "99.7%"),        # 이치로 2025년 393/394
    ("/analysis/fantasy_bat", 0, "선수", "Shohei Ohtani"),
    ("/analysis/fantasy_bat?view=c", 0, "선수", "Cal Raleigh"),
    ("/analysis/fantasy_pit", 0, "선수", "Tarik Skubal"),
    ("/analysis/fantasy_pit?view=rp", 0, "보직", "RP"),
    ("/analysis/fantasy_score", 1, "이긴 해", "11"),                       # 득점
    ("/analysis/fantasy_score", 5, "이 사이트의 오차", ".0273"),           # 타율
    ("/analysis/fantasy_draft", 2, "로티세리 점수", "87.3"),
    ("/analysis/fantasy_draft?view=same", 1, "주간 승률", "52.6%"),
    ("/analysis/fantasy_draft?view=market", 1, "로티세리 점수", "68.4"),
    ("/analysis/fantasy_risk", 0, "명단", "슬리퍼"),
    ("/analysis/fantasy_risk?view=bust", 0, "포지션", "SP"),
    ("/analysis/postseason_luck?view=denied", 0, "승", "116"),             # 1906 컵스: 우승 확률이 가장 높았는데 진 팀
    ("/analysis/postseason_luck?view=surprise", 0, "연도", "2023"),        # 텍사스: 우승 확률이 가장 낮았던 우승 팀
    ("/analysis/submarine_history", 0, "선수", "Jack Warhop"),            # 위키백과 명단, 1908 데뷔 선발형
    ("/analysis/submarine_history", 7, "세이브", "244"),                  # 퀴즌베리 (데뷔 순 8번째)
    # 베이지안 분석 (docs/bayes.md)
    ("/analysis/stat_reliability", 0, "구분", "타자 삼진율"),
    ("/analysis/stat_reliability", 0, "50% 지점", "51"),
    ("/analysis/stat_reliability", 9, "공개 기준값", "2,000"),            # 투수 BABIP (Carleton)
    ("/analysis/april_start", 0, "선수", "Hank Aaron"),                   # 1959년 4월 .508
    ("/analysis/april_start", 0, "시즌 타율", ".355"),
    ("/analysis/clutch_real", 0, "선수", "Freddie Freeman"),
    ("/analysis/clutch_real?view=raw", 0, "추정 강점", "+5.1"),           # 관측 +60.8 → 추정 +5.1
    ("/analysis/platoon_real", 0, "선수", "Jim Thome"),
    ("/analysis/platoon_real?view=reverse", 0, "선수", "Ichiro Suzuki"),  # 같은 손 투수에게 더 강했던 대표 사례
    ("/analysis/next_season_bat", 0, "선수", "Aaron Judge"),
    ("/analysis/next_season_bat", 2, "선수", "Shohei Ohtani"),            # 이도류가 타자 자료에서 빠지지 않는다
    ("/analysis/next_season_bat", 2, "지난 홈런", "55"),
    ("/analysis/next_season_bat?view=hr", 1, "선수", "Shohei Ohtani"),    # 예상 타석까지 곱한 홈런 (wRC+ 순으로는 3위). 출전 모형 v2 부터 저지 48.6 · 오타니 47.9
    ("/analysis/next_season_pit?view=starter", 0, "선수", "Paul Skenes"),
    ("/analysis/next_season_pit?view=starter", 0, "지난 이닝", "187.7"),
    # 예측 백테스트 (docs/forecast.md) — 모형 코드가 바뀌면 이 값도 바뀐다. 바꾼 이유를 문서에 남길 것
    ("/analysis/forecast_board", 0, "구분", "경기 승패"),
    ("/analysis/forecast_board", 0, "채점 수", "25,190"),
    ("/analysis/forecast_board", 2, "견준 방법", "마르셀"),
    ("/analysis/forecast_board", 2, "줄인 오차", "7.0%"),
    ("/analysis/forecast_board", 3, "이 사이트의 오차", "149.6"),          # 타자 출전 (2026-12-28 두 단계 모형으로 바꿈, 그 전 151.6)
    ("/analysis/forecast_board", 5, "이 사이트의 오차", "38.3"),           # 투수 출전 (그 전 38.6)
    ("/analysis/forecast_board?view=new", 0, "이 사이트의 오차", "680.6"),  # 2026년 시험 (reference/forecast_new_season.csv)
    ("/analysis/forecast_board?view=new", 1, "이 사이트의 오차", "8.7"),
    ("/analysis/forecast_transfer", 0, "판정", "가리기 어려움"),              # 포스트시즌 (reference/forecast_extra_tests.csv)
    ("/analysis/forecast_transfer", 1, "채점 수", "46,206"),                  # 1913–1949년 경기
    ("/analysis/forecast_transfer", 6, "줄인 오차", "3.1%"),                  # 일본 타자 성적
    ("/analysis/forecast_transfer?view=tough", 5, "판정", "뒤짐"),            # 일본 타자 출전
    ("/analysis/forecast_transfer?view=refit", 1, "이 사이트의 오차", "141.7"),   # 일본 타자 출전을 다시 맞춘 것 (reference/forecast_leagues.csv)
    ("/analysis/forecast_transfer?view=refit", 5, "판정", "앞섬"),
    ("/analysis/forecast_transfer?view=stale", 2, "남은 이득", "98.9%"),      # 경기 10년 묵힌 계수
    ("/analysis/game_forecast", 0, "연도", "2025"),
    ("/analysis/game_forecast", 3, "이 사이트", "60.0%"),                 # 2022년
    ("/analysis/game_calibration", 0, "실제 승률", "52.5%"),
    ("/analysis/forecast_signals", 0, "구분", "투수 (선발과 구원진)"),
    ("/analysis/forecast_signals?view=unused", 0, "판정", "보탬 없음"),
    ("/analysis/team_forecast?view=over", 0, "팀", "Seattle Mariners"),   # 2001년 116승
    ("/analysis/team_forecast?view=over", 0, "실제 승", "116"),
    ("/analysis/projection_score", 0, "구분", "타자 wRC+"),
    ("/analysis/projection_score", 0, "마르셀", "77.8%"),
    ("/analysis/milestone_hr", 0, "선수", "Aaron Judge"),
    ("/analysis/milestone_hr", 0, "지금 홈런", "368"),
    ("/analysis/milestone_hits", 0, "선수", "Freddie Freeman"),
    ("/analysis/milestone_hits", 0, "지금 안타", "2,431"),
    ("/analysis/milestone_score?view=target", 3, "구분", "홈런 500"),
    ("/analysis/milestone_score?view=target", 3, "실제 인원", "42"),
    ("/analysis/milestone_score?view=target", 14, "구분", "홈런 500 · 2010년 뒤"),
    ("/analysis/milestone_score?view=target", 14, "실제 인원", "7"),
]
# 로컬판 전용 분석 (Savant 팔 각도 — 공개판에는 페이지가 없다)
SAVANT_ANALYSIS_CELLS = [
    ("/analysis/arm_slot_trend", 1, "사이드암", "21"),                    # 2021
    ("/analysis/arm_slot_trend", 5, "사이드암", "54"),                    # 2025 — 줄지 않고 늘었다
    ("/analysis/arm_slot_compare", 0, "구분", "언더핸드"),
    ("/analysis/arm_slot_compare", 0, "ERA+", "133"),
    ("/analysis/arm_slot_compare", 3, "선발 비율", "26.8%"),              # 스리쿼터·오버핸드
    ("/analysis/forecast_statcast", 0, "선수", "Oneil Cruz"),              # 기대보다 못 친 타자
    ("/analysis/forecast_statcast", 0, "구분", "타자"),
    ("/analysis/arm_slot_pitchers?view=starters", 0, "선수", "Luis Castillo"),  # 2023 33선발 197이닝 — 선발 사이드암
]

# (선수, 표 종류[0=타격,1=투구], 연도칸, 팀칸, 컬럼, 기대값, 강조 기대: True/False/None=안 봄)
# 표 종류는 순서가 아니라 data-stat-table 속성으로 찾는다 — 투수는 투구표가 먼저 나온다
TABLE_KIND = {0: "batting", 1: "pitching"}

# (선수, 첫 기록표 종류) — 주 포지션이 투수면 투구표가 먼저
FIRST_TABLE = [("riverma01", "pitching"), ("ryanno01", "pitching"), ("ruthba01", "batting")]
TABLE_CELLS = [
    ("troutmi01", 0, "2018", "LAA", "OPS+", "200", True),     # 2018 AL OPS+ 1위
    ("henderi01", 0, "1989", "NYA", "OPS+", "112", False),    # 이적 시즌 팀별 행은 강조 금지
    ("henderi01", 0, "1989", "OAK", "OPS+", "148", False),
    ("henderi01", 0, "1989", "2TM", "OPS+", "133", None),     # 팀별 값의 평균(130)이 아님
    ("piazzmi01", 0, "1998", "3TM", "OPS+", "152", None),
    ("ruthba01", 0, "1920", "NYA", "OPS+", "255", True),
    ("ruthba01", 0, "통산", "", "OPS+", "207", None),
    ("martipe02", 1, "2000", "BOS", "ERA+", "291", None),
    ("riverma01", 1, "통산", "", "ERA+", "204", None),
    # wOBA · wRC+ · FIP
    ("troutmi01", 0, "2018", "LAA", "wOBA", ".453", True),
    ("troutmi01", 0, "2018", "LAA", "wRC+", "193", True),     # FanGraphs 191
    ("henderi01", 0, "1989", "OAK", "wRC+", "154", False),    # 팀별 행 강조 금지
    ("henderi01", 0, "1989", "2TM", "wRC+", "141", None),
    ("martipe02", 1, "2000", "BOS", "FIP", "2.17", None),      # FanGraphs 2.17
    # 사용자 지표: 시대 보정 성적 (기준 2025)
    ("ruthba01", 0, "1920", "NYA", "보정 HR", "68", None),
    ("ruthba01", 0, "1920", "NYA", "보정 OPS", "1.325", None),
    ("bondsba01", 0, "2001", "SFN", "보정 OPS", "1.342", True),  # 2001 NL 1위
    ("judgeaa01", 0, "2022", "NYA", "보정 HR", "64", None),       # 현대 선수는 거의 그대로
    # 사용자 지표: 압도도 (season_level — 이적 시즌 팀별 행은 비고 합계 행에만)
    ("bondsba01", 0, "2004", "SFN", "압도도", "4.36", True),     # 역대 시즌 1위, 2004 NL 1위
    ("henderi01", 0, "1989", "OAK", "압도도", "—", False),
    ("henderi01", 0, "1989", "2TM", "압도도", "1.29", None),
    ("judgeaa01", 0, "통산", "", "압도도", "3.15", None),
    ("martipe02", 1, "2000", "BOS", "압도도", "5.43", None),
    # 사용자 지표: 투수 시대 보정 (보정 ERA = 2025 ERA × 100 / ERA+)
    ("martipe02", 1, "2000", "BOS", "보정 ERA", "1.43", None),
    ("martipe02", 1, "2000", "BOS", "보정 K%", "41.2%", None),
    ("ryanno01", 1, "1973", "CAL", "보정 SO", "505", None),
    ("skenepa01", 1, "2025", "PIT", "보정 SO", "218", None),     # 기준 연도 투수는 거의 그대로(216)
    # WAR (2016년 이전 수비 = Total Zone이라 Savant 없이도 같은 값)
    ("martipe02", 1, "2000", "BOS", "WAR", "12.8", None),        # 대표 WAR = RA9 판(수비 보정). 평균 시절 11.4, bbref 11.7. 실측 gmLI 전 12.9(대체 수준 배율 재보정)
    ("martipe02", 1, "2000", "BOS", "WAR(FIP)", "10.2", None),
    ("martipe02", 1, "2000", "BOS", "WAR(RA9)", "12.8", None),   # 수비 보정 전 12.5 — 2000 BOS 수비가 평균 아래라 되돌릴 몫이 음수
    ("riverma01", 1, "2004", "NYA", "WAR", "3.6", None),       # 실측 gmLI 1.47 + RA9 판 (세이브 근사 1.8 시절 4.1, 평균 시절 3.2, 레버리지 전 2.3)
    ("riverma01", 1, "통산", "", "WAR", "51.4", None),         # bbref 56.3. 실측 gmLI(통산 1.54) — 세이브 근사(마무리 1.8) 시절 55.2, 평균 시절 46.4
    # 상황 기록 (Retrosheet 타석 단위) — pbp.py
    ("bondsba01", 0, "2004", "SFN", "RE24", "123.9", None),
    # 12.47 → 12.48: 원정 구장에서 홈으로 치른 경기의 점수 방향을 바로잡아 승리 확률 표가 조금 바뀌었다 (pbp.py, 2026-12-12)
    ("bondsba01", 0, "2004", "SFN", "WPA", "12.48", None),
    ("riverma01", 1, "2004", "NYA", "gmLI", "1.47", None),
    ("mayswi01", 0, "통산", "", "WAR", "150.4", None),         # 중견수 보정 + Total Zone + 통산 축소 + 시즌 배율 + 통산 리그 보정 (125.4 → 138.0 → 144.1 → 151.0 → 150.6 → 150.4)
    ("smithoz01", 0, "1985", "SLN", "수비 WAR", "0.6", None),  # 2016년 이전 수비 = Total Zone 근사 (시즌은 시즌 축소 그대로)
    ("smithoz01", 0, "통산", "", "수비 WAR", "15.4", None),    # 통산 축소 배율 약 2.07 (시즌 축소 합이면 7.5)
    ("jeterde01", 0, "통산", "", "수비 WAR", "-21.5", None),   # 음수 쪽도 같은 배율로 벌어진다
]

# Savant 데이터(fetch_external.py)가 있어야 하는 항목 — Statcast 지표, 2016년 이후 수비(FRV)가 섞인 WAR.
# data/derived/custom/metrics.json에 Savant 지표가 없으면 건너뛴다(없어도 앱·파이프라인은 정상 동작하는 설계)
SAVANT_TABLE_CELLS = [
    # Statcast (Savant 리더보드 원본 값이 그대로 와야 한다)
    ("judgeaa01", 0, "2022", "NYA", "xwOBA", ".466", None),
    ("judgeaa01", 0, "2022", "NYA", "Barrel%", "26.5%", None),
    ("judgeaa01", 0, "2022", "NYA", "EV", "95.9", None),
    ("ruthba01", 0, "1920", "NYA", "xwOBA", "—", None),          # 2015년 이전은 없음
    ("skenepa01", 1, "2025", "PIT", "xERA", "2.65", None),
    # WAR — 2016년 이후 수비는 Savant FRV
    ("judgeaa01", 0, "2022", "NYA", "WAR", "11.3", None),
    ("judgeaa01", 0, "2022", "NYA", "수비 WAR", "0.5", None),
]

# (URL, 부문 라벨, 상위 선수 순서) — 1위만 보면 정렬이 중간에서 깨진 것을 놓친다
# (값이 undefined로 섞여 NaN 비교가 되면서 루스·본즈가 순위에서 빠졌던 버그)
LEADER_ORDER = [
    ("/leaders?view=career", "보정 HR",
     ["Babe Ruth", "Hank Aaron", "Barry Bonds", "Willie Mays", "Albert Pujols"]),
    ("/leaders?view=career", "홈런",
     ["Barry Bonds", "Hank Aaron", "Babe Ruth", "Albert Pujols"]),
    # 규정 시즌 5개 미만(스넬·윌헬름)이 통산 1·2위로 올라오지 않는지
    ("/leaders?view=career&group=pitching", "압도도",
     ["Pedro Martinez", "Lefty Grove", "Clayton Kershaw"]),
    ("/leaders?view=career", "WAR",
     ["Babe Ruth", "Ty Cobb", "Tris Speaker", "Barry Bonds", "Willie Mays"]),  # 통산 축소 후 (전: 콥·루스·본즈·스피커)
    # BFP < 아웃 행을 미기록으로 읽은 뒤에도 통산 피안타율 순위가 그대로인지 (영향은 10위 밖 8명)
    ("/leaders?view=career&group=pitching", "피안타율",
     ["Sandy Koufax", "Nolan Ryan", "Sid Fernandez"]),
]

# (경로, 페이지에 반드시 있어야 할 문구) — 사용자 지표가 자동으로 붙었는지
PAGE_TEXT = [
    ("/fantasy", "드래프트 시작</button>"),
    ("/fantasy", "Shohei Ohtani</a>"),                                    # 예상 지명 1–3라운드 표
    ("/sitemap", 'href="/fantasy"'),
    ("/glossary", "시대 보정 성적"),
    ("/glossary", "보정 OPS"),
    ("/leaders?view=career", "사용자"),
    # 기록표 컬럼 묶음 탭: 서버가 기본 탭(기본)으로 그리고, 셀마다 묶음 속성이 붙어 있어야 한다
    ("/players/judgeaa01", 'data-col-active="standard"'),
    ("/players/judgeaa01", ">세이버</button>"),
    ("/players/martipe02", ">시대 보정</button>"),
    ("/analysis", "팀 승수"),
    ("/analysis/hof_jaws", "기준값"),        # 검증 목록이 페이지에 보인다
    # 분석 주제 묶음(정의의 topic)과 사이트맵
    ("/analysis", "topic-시대의-흐름"),
    ("/sitemap", "언더핸드 투수 100년"),       # 분석 목록이 주제별로
    ("/sitemap", "/teams/NYY"),                # 팀 30개
    ("/sitemap", "/glossary#pitching"),        # 용어집 절
    # 분석 시계열 그래프 (정의의 charts[] → AnalysisLineChart). 값은 표 셀로 본다
    ("/analysis/three_outcomes", 'data-analysis-chart="rates"'),
    ("/analysis/three_outcomes", 'data-analysis-chart="tto"'),
    ("/analysis/starter_workload", 'data-analysis-chart="innings"'),
    ("/analysis/home_advantage", 'data-analysis-chart="wpct"'),
    ("/analysis/rule_changes", 'data-analysis-chart="babip"'),
    ("/analysis/competitive_balance", 'data-analysis-chart="ns"'),
    # 수상·영예 (Lahman AwardsPlayers·AllstarFull·HallOfFame) — 연속 연도는 범위로 묶는다
    ("/players/mayswi01", "1957–68"),         # 골드글러브 12회
    ("/players/bondsba01", "1992–93, 2001–04"),  # MVP 7회
    ("/players/riverma01", "명예의 전당"),
    # 스플릿 (Chadwick retrosplits, 1969~) — 값은 표 셀로 따로 본다(SPLIT_CELLS). 고지문은 필수
    ("/players/judgeaa01", "obtained free of charge from and is copyrighted by Retrosheet"),
]

# (경로, 표 종류 data-stat-table, 구분 칸, 컬럼, 기대값) — 저지 2022: 타석 696 = 좌투 167 + 우투 529 (retrosplits 원본)
SPLIT_CELLS = [
    ("/players/judgeaa01?splitYear=2022", "splits-batting", "상대 좌투수", "PA", "167"),
    ("/players/judgeaa01?splitYear=2022", "splits-batting", "상대 우투수", "HR", "48"),
    ("/players/judgeaa01?splitYear=2022", "splits-batting", "상대 좌투수", "BA", ".274"),   # 37/135
    ("/players/riverma01", "splits-pitching", "상대 좌타자", "PA", None),                    # 표가 있는지만
]

# 포스트시즌·감독·구장·출생지·외부 링크 (2026-12-22 추가). 기대값은 원본 CSV를 직접 합산한 값 —
# 양키스 27회·지터 200안타·리베라 42세이브(ERA 0.70)·맥 3,731승 3,948패·매카시 .615는 MLB 공식 집계와도 같다.
# 토레는 Lahman 2,322승 1,995패(bbref 2,326–1,997 — 데이터셋 차이)
# (경로, 표 종류 data-stat-table, 행 조건 {헤더: 칸 텍스트}, 컬럼, 기대값)
EXTRA_CELLS = [
    ("/players/jeterde01", "post-batting", {"연도": "통산"}, "H", "200"),
    ("/players/jeterde01", "post-batting", {"연도": "통산"}, "HR", "20"),
    ("/players/jacksre01", "post-batting", {"연도": "통산"}, "HR", "18"),
    ("/players/riverma01", "post-pitching", {"연도": "통산"}, "SV", "42"),
    ("/players/riverma01", "post-pitching", {"연도": "통산"}, "ERA", "0.70"),
    ("/players/jeterde01", "post-fielding", {"연도": "통산", "Pos": "SS"}, "G", "157"),
    ("/players/torrejo01", "managing", {"연도": "통산"}, "W", "2322"),
    ("/players/torrejo01", "managing", {"연도": "통산"}, "L", "1995"),
    ("/players/torrejo01", "managing", {"연도": "1996"}, "포스트시즌", "WS 우승"),
    ("/players/mackco01", "managing", {"연도": "통산"}, "W", "3731"),
    ("/players/mackco01", "managing", {"연도": "통산"}, "L", "3948"),
    ("/players/mccarjo99", "managing", {"연도": "통산"}, "W-L%", ".615"),
    ("/teams/NYY", "team", {"연도": "1927 🏆"}, "포스트시즌", "WS 우승"),
    ("/teams/NYY", "team", {"연도": "1927 🏆"}, "감독", "Miller Huggins"),
    ("/postseason", "ws-titles", {"구단": "New York Yankees"}, "우승", "27"),
    ("/postseason", "ws-titles", {"구단": "Los Angeles Dodgers"}, "우승", "9"),
    ("/postseason", "postseason", {"연도": "1927"}, "승리 팀", "New York Yankees"),   # 그해 첫 행 = 월드시리즈
    ("/postseason", "postseason", {"연도": "1927"}, "전적", "4–0"),
]
EXTRA_PAGE_TEXT = [
    ("/players/ruthba01", "Baltimore, MD · 미국"),
    ("/players/parkch01", "Gongju, South Chungcheong Province · 대한민국"),
    ("/players/ruthba01", 'href="https://www.baseball-reference.com/players/r/ruthba01.shtml"'),
    ("/players/ruthba01", 'href="https://www.retrosheet.org/boxesetc/R/Pruthb101.htm"'),
    ("/players/ruthba01", '"sameAs":["https://www.baseball-reference.com/players/r/ruthba01.shtml"'),   # JSON-LD
    ("/players/torrejo01", "올해의 감독 (BBWAA)"),
    ("/players/mccarjo99", "감독 기록 (Managerial Record)"),
    ("/postseason", "2025 월드시리즈 우승 Los Angeles Dodgers(4–3, 상대 Toronto Blue Jays)"),
    ("/postseason", "월드시리즈 최다 우승 New York Yankees 27회"),
    ("/teams/NYY?rosterYear=1927", "Yankee Stadium I"),
    ("/teams/NYY?rosterYear=1927", "관중 1,442,141"),                 # HomeGames (Teams 공식 관중과 다를 수 있다)
    ("/teams/LAD?rosterYear=2024", "Gocheok Sky Dome"),               # 2024 서울 개막전
    ("/sitemap", 'href="/postseason"'),
    ("/glossary", 'id="postseason"'),
    ("/glossary", 'id="managing"'),
]

SAVANT_PAGE_TEXT = [
    ("/players/judgeaa01", 'data-col-group="statcast"'),
    ("/players/judgeaa01", ">Statcast</button>"),
]

# (URL, 부문 라벨, 1위 선수, 1위 값)
LEADERS = [
    ("/leaders?view=career", "OPS+", "Babe Ruth", "207"),
    ("/leaders?view=career&group=pitching", "ERA+", "Mariano Rivera", "204"),
    ("/leaders?year=2000&lg=AL&group=pitching", "ERA+", "Pedro Martinez", "291"),
    ("/leaders?year=2018", "OPS+", "Mike Trout", "200"),
    ("/leaders?view=career", "wRC+", "Babe Ruth", "203"),
    ("/leaders?view=career", "wOBA", "Babe Ruth", ".507"),
    ("/leaders?view=career&group=pitching", "FIP", "Ed Walsh", "2.02"),
    ("/leaders?view=career", "보정 HR", "Babe Ruth", "927"),
    ("/leaders?view=career", "압도도", "Aaron Judge", "3.15"),
    ("/leaders?view=career&group=pitching", "압도도", "Pedro Martinez", "2.47"),
    ("/leaders?view=career&group=pitching", "보정 SO", "Nolan Ryan", "7,594"),
    ("/leaders?view=career", "WAR", "Babe Ruth", "183.9"),  # 투수 시절(1914–17) 타격 포함 + 통산 리그 보정(184.4 → 183.9). 투수 타격 반영 전 178.1, 통산 축소 전: 콥 173.5
    ("/leaders?view=career&group=pitching", "WAR", "Cy Young", "181.6"),  # 실측 gmLI 전 182.1 (옛 시즌 대체 수준 배율 재보정)  # RA9 판(수비 보정). 평균 시절 162.8, bbref 163.6 (19세기 투수 과대 — README 'WAR 검증')
]

SAVANT_LEADERS = [
    ("/leaders?view=career", "xwOBA", "Aaron Judge", ".439"),
    ("/leaders?year=2025", "WAR", "Aaron Judge", "10.4"),      # 2025 수비 = FRV
]

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
MANIFEST = DATA_DIR / "derived" / "custom" / "metrics.json"   # --edition public 이면 derived-public

# 공개판(--edition public): Savant 자료가 HTML에 새어 나오면 안 된다 — 아래 문구가 어디에도 없어야 한다
PUBLIC_FORBIDDEN = [
    ("/players/judgeaa01", "xwOBA"), ("/players/judgeaa01", "Barrel%"), ("/players/judgeaa01", ">Statcast</button>"),
    ("/players/skenepa01", "xERA"), ("/glossary", "xwOBA"), ("/leaders?view=career", "xwOBA"),
    ("/", "로컬 열람판"),
    ("/analysis", "팔 각도 분포"), ("/analysis", "팔 슬롯 유형별 비교"),
    # 공개판 독자에게 맞지 않는 말 (정의의 description_public · 칸의 requires 가 빠지면 다시 나온다)
    ("/glossary", "로컬 열람판"), ("/glossary", "공개판"), ("/analysis/war_check", "공개판"),
    ("/analysis/submarine_history", "로컬판"), ("/analysis/submarine_history", "팔 각도</th>"), ("/sitemap", "공개판"),
]
# 공개판 기대값: 2016년 이후 수비도 Total Zone (로컬판 FRV 값과 다르다)
PUBLIC_TABLE_CELLS = [
    ("judgeaa01", 0, "2022", "NYA", "WAR", "11.0", None),       # 로컬판(FRV) 11.3
    ("judgeaa01", 0, "2022", "NYA", "수비 WAR", "0.1", None),   # 로컬판(FRV) 0.5
]
PUBLIC_PAGE_TEXT = [("/", "Baseball Savant 자료는 싣지 않는다")]

# ---------------------------------------------------------------- KBO 기록실 (로컬 열람판 + data/kbo 가 있을 때만)
# 기대값은 KBO 공식 기록실 '역대 기록'(2026-12-14 열람)의 연도별 1위 — pipeline/kbo_checks.py 와 같은 출처.
# 선수 ID는 KBO 공식 선수 ID, MLB 쪽은 Lahman ID (Wikidata 연결표 pipeline/reference/kbo_wikidata_links.csv)
KBO_STATUS = {
    "/kbo": 200, "/kbo/leaders": 200, "/kbo/leaders?view=career&group=pitching": 200,
    "/kbo/leaders?year=bogus": 200, "/kbo/teams": 200, "/kbo/teams/SS": 200,
    "/kbo/teams/SS?rosterYear=bogus": 200,
    "/kbo/players/71564": 200,                 # 이대호
    "/kbo/players/__nope__": 404, "/kbo/teams/__nope__": 404,
    "/kbo/teams/HD": 404,                      # 해체 구단(현대) — MLB와 같은 규칙
}
# (URL, 부문 라벨, 1위 선수, 1위 값)
KBO_LEADERS = [
    ("/kbo/leaders?year=2026", "타율", "구자욱", ".371"),
    ("/kbo/leaders?year=2026", "홈런", "김도영", "45"),
    ("/kbo/leaders?year=2015", "홈런", "박병호", "53"),
    ("/kbo/leaders?year=2014", "안타", "서건창", "201"),
    ("/kbo/leaders?year=2026&group=pitching", "평균자책점", "곽빈", "2.24"),
    ("/kbo/leaders?year=2026&group=pitching", "세이브", "김재윤", "35"),
    # 보강 시즌(2000–13, KBO 기록실 수집본) — 원본 칸이 모든 선수에게 있는 부문은 리그 전체 기준 순위
    ("/kbo/leaders?year=2001", "타율", "양준혁", ".355"),
    ("/kbo/leaders?year=2005", "홈런", "서튼", "35"),
    ("/kbo/leaders?year=2010", "타율", "이대호", ".364"),
    ("/kbo/leaders?year=2007&group=pitching", "승", "리오스", "22"),
    ("/kbo/leaders?year=2007&group=pitching", "평균자책점", "리오스", "2.07"),
    ("/kbo/leaders?year=2010&group=pitching", "평균자책점", "류현진", "1.82"),
]
# (KBO 선수 ID, 표 종류, 연도칸, 팀칸, 컬럼, 기대값, 강조 기대) — 표는 MLB와 같은 BattingStatsTable·PitchingStatsTable
KBO_TABLE_CELLS = [
    ("75125", 0, "2015", "NEX", "HR", "53", True),     # 박병호 2015 홈런 1위
    ("75125", 0, "2014", "NEX", "HR", "52", True),
    ("71564", 0, "2010", "LOT", "H", "174", None),     # 이대호 2010 타격왕 (타수 478)
    ("71564", 0, "2010", "LOT", "AB", "478", None),
    ("76715", 1, "2010", "HH", "ERA", "1.82", None),   # 류현진 2010 평균자책점 1위
    ("71564", 0, "2010", "LOT", "HR", "44", True),     # 보강 시즌도 원본 칸이 다 있는 부문은 1위 강조
    ("71564", 0, "2010", "LOT", "BA", ".364", True),
    ("75333", 0, "2005", "HD", "HR", "35", True),      # 서튼: 수집본에만 있는 선수
    ("75333", 0, "2005", "HD", "BB", "—", False),      # 수집본에 없는 칸은 0이 아니라 —
    ("75333", 0, "2005", "HD", "OBP", "—", False),     # 볼넷이 없으면 출루율도 내지 않는다
    # 2014–25 MyKBO 오류를 수집본으로 바로잡은 행 — 밴헤켄 2015: MyKBO는 1경기·피안타 5(섞인 행), 공식 32경기·피안타 190
    ("62322", 1, "2015", "NEX", "G", "32", None),
    ("62322", 1, "2015", "NEX", "H", "190", None),
]
KBO_PAGE_TEXT = [
    ("/kbo/players/71564", 'href="/players/leeda02"'),     # KBO → MLB 연결 (이대호)
    ("/players/leeda02", 'href="/kbo/players/71564"'),     # MLB → KBO 연결
    ("/players/ryuhy01", 'href="/kbo/players/76715"'),     # 류현진
    ("/kbo/players/76715", ">HLD</th>"),                   # KBO 투구표에는 홀드 칸
    ("/glossary", 'id="kbo"'),
    ("/sitemap", "/kbo/teams/SS"),
    ("/", 'href="/kbo"'),
    ("/kbo", "MLB와 KBO를 모두 뛴 선수"),
    ("/kbo/leaders?year=2005", "원본 기록이 모든 선수에게 있지 않아"),   # 보강 시즌 볼넷·도루 등은 순위 없음
    ("/kbo/players/87760", "이전 기록이 없어 통산은"),                  # 장종훈: 2000년 이전 기록 없음 → 통산 순위 제외 안내
    ("/kbo/players/75333", "보강 자료"),
    ("/kbo/teams/LG", ">득실마진</th>"),                   # 구단별 경기 합계에서 읽은 득점·실점 (kbo_splits.py)
    ("/kbo/teams/LG", "MyKBO 구단 시즌 기록"),            # 팀 승패는 구단 쪽 값(선수 합은 트레이드로 틀린다)
]
KBO_FORBIDDEN = [
    ("/players/ryuhy01", ">HLD</th>"),                     # MLB 투구표에는 홀드 칸이 없다
    ("/kbo/teams/LG", ">감독</th>"),                       # KBO에는 감독·포스트시즌 자료가 없다 → 칸도 없다
    ("/kbo/players/71564", "외부 기록:"),                  # bbref·Retrosheet 링크는 MLB(Lahman) 선수만
]
# 공개판: KBO 기록실이 없고, MLB 선수 페이지에는 KBO 공식 기록실 링크만 (Wikidata CC0 연결표)
# KBO·MLB 비교 분석(analyses/kbo_mlb_*, requires kbo) — 로컬 열람판에만 있다
KBO_ANALYSIS_CELLS = [
    ("/analysis/kbo_mlb_environment", 0, "연도", "2026"),                 # 기본 뷰 = KBO 연도별
    ("/analysis/kbo_mlb_hitters?view=to_kbo", 0, "선수", "Shin-Soo Choo"),  # 비교 타석 1843 — 가장 많다
    ("/analysis/kbo_mlb_hitters?view=to_kbo", 1, "KBO 첫해", "2014"),     # 테임즈
    ("/analysis/kbo_mlb_pitchers?view=to_mlb", 0, "선수", "Hyun Jin Ryu"),
    ("/analysis/kbo_mlb_pitchers?view=to_mlb", 0, "KBO 첫해", "2006"),
]
PUBLIC_KBO_STATUS = {"/kbo": 404, "/kbo/players/71564": 404, "/kbo/leaders": 404, "/kbo/teams": 404,
                     "/analysis/kbo_mlb_hitters": 404, "/analysis/kbo_mlb_environment": 404}
PUBLIC_KBO_PAGE_TEXT = [
    ("/players/leeda02", "koreabaseball.com/Record/Player/HitterDetail/Basic.aspx?playerId=71564"),
    ("/players/ryuhy01", "koreabaseball.com/Record/Player/PitcherDetail/Basic.aspx?playerId=76715"),
]
PUBLIC_KBO_FORBIDDEN = [("/players/leeda02", 'href="/kbo/'), ("/", 'href="/kbo"'), ("/sitemap", "MyKBO"), ("/glossary", "MyKBO")]
SAVANT_METRICS = {"savant_batting", "savant_pitching"}

# ---------------------------------------------------------------- NPB 기록실 (data/npb 가 있을 때, 두 판 모두)
# 기대값은 널리 알려진 기록이다(1968 에나쓰 401탈삼진, 1964 오 55홈런, 1985 두 리그 3관왕 등). 선수 ID는 NPB 공식 선수 ID
NPB_STATUS = {
    "/npb": 200, "/npb/leaders": 200, "/npb/leaders?view=career&group=pitching": 200, "/npb/leaders?year=bogus": 200,
    "/npb/leaders?year=1985&lg=ZZZ": 200, "/npb/teams": 200, "/npb/teams/YOM": 200, "/npb/teams/SBH?rosterYear=1938": 200,
    "/npb/players/81383808": 200,              # 오 사다하루
    "/npb/players/__nope__": 404, "/npb/teams/__nope__": 404,
    "/npb/teams/KIN": 404,                     # 해체 구단(긴테쓰) — MLB·KBO와 같은 규칙
}
NPB_LEADERS = [
    ("/npb/leaders?year=1985&lg=CL", "홈런", "랜디 바스", "54"),
    ("/npb/leaders?year=1985&lg=CL", "타율", "랜디 바스", ".350"),
    ("/npb/leaders?year=1985&lg=PL", "타율", "오치아이 히로미쓰", ".367"),
    ("/npb/leaders?year=1985&lg=PL", "타점", "오치아이 히로미쓰", "146"),
    ("/npb/leaders?year=2013", "홈런", "블라디미르 발렌틴", "60"),
    ("/npb/leaders?year=1968&lg=CL&group=pitching", "탈삼진", "에나쓰 유타카", "401"),
    ("/npb/leaders?year=1961&lg=PL&group=pitching", "승", "이나오 가즈히사", "42"),
    ("/npb/leaders?view=career", "홈런", "오 사다하루", "868"),
    ("/npb/leaders?view=career", "안타", "장훈", "3,085"),
    ("/npb/leaders?view=career&group=pitching", "승", "가네다 마사이치", "400"),
    ("/npb/leaders?view=career&group=pitching", "세이브", "이와세 히토키", "407"),
    ("/npb/leaders?view=career&group=pitching", "평균자책점", "후지모토 히데오", "1.90"),
]
NPB_TABLE_CELLS = [
    ("81383808", 0, "1964", "요미우리", "HR", "55", True),
    ("81383808", 0, "1973", "요미우리", "OPS+", "263", True),       # 파이프라인 값 (리그 평균 기준, 구장 보정 없음)
    ("81383808", 0, "통산", "", "HR", "868", False),
    ("41343824", 1, "1968", "한신", "SO", "401", None),
    ("41343824", 1, "1968", "한신", "SV", "—", None),               # 세이브는 1974년부터 — 0이 아니라 미기록
    ("41343824", 1, "통산", "", "SV", "193", None),
    ("21023872", 1, "1937 봄", "교진", "W", "24", None),            # 봄·가을 시즌이 따로던 해
    ("21023872", 1, "1937", "합계", "W", "33", None),
    ("11613872", 0, "1938 가을", "교진", "HR", "10", False),        # 시즌별 행은 강조하지 않고
    ("11613872", 0, "1938", "합계", "HR", "11", True),              # 한 해 합계 행만 강조한다
    ("11515139", 0, "2018", "2TM", "G", None, None),                # 시즌 중 이적(닛폰햄 → 롯데)
]
NPB_PAGE_TEXT = [
    ("/npb/players/61865135", 'href="/players/leeda02"'),           # 이대호: NPB → MLB·KBO
    ("/npb/players/61865135", 'href="/kbo/players/71564"'),
    ("/kbo/players/71564", 'href="/npb/players/61865135"'),         # KBO → NPB
    ("/players/ohtansh01", 'href="/npb/players/01305137"'),         # MLB → NPB
    ("/npb/players/81383808", "https://npb.jp/bis/players/81383808.html"),
    ("/npb/players/81383808", "https://ja.wikipedia.org/w/index.php?oldid="),   # 옮겨 온 문서의 판 (CC BY-SA 출처)
    ("/npb", "CC BY-SA 4.0"), ("/", 'href="/npb"'), ("/sitemap", "/npb/teams/HAN"), ("/glossary", 'id="npb"'),
    ("/npb/teams/YOM", "일본시리즈 우승"),
    ("/npb/teams/YOM", 'data-stat-table="roster-pitching"'),
    ("/npb/leaders?year=1941", "기록이 조금 빠진 시즌"),
    ("/npb/leaders?year=1985", "센트럴"),
    ("/api/players/search?q=" + urllib.parse.quote("王貞治"), "/npb/players/81383808"),
    ("/api/players/search?q=" + urllib.parse.quote("에나쓰"), "/npb/players/41343824"),
]
NPB_FORBIDDEN = [
    ("/npb/teams/YOM", ">감독</th>"), ("/npb/teams/YOM", "MyKBO 구단"),   # 다른 리그의 안내 문구가 섞이지 않는지
    ("/npb/players/81383808", "보강 시즌"), ("/npb/leaders", "보강 시즌"),
]
NPB_SEO_PAGES = [
    ("/npb/players/81383808", "/npb/players/81383808", "오 사다하루 NPB 기록", "홈런 868", ["ProfilePage", "BreadcrumbList"]),
    ("/npb/teams/YOM?rosterYear=1973", "/npb/teams/YOM", "요미우리 자이언츠 NPB 구단 기록", "승", ["SportsTeam", "BreadcrumbList"]),
    ("/npb/leaders?view=season&group=batting&year=1985&lg=CL", "/npb/leaders?view=season&group=batting&year=1985&lg=CL",
     "1985시즌 센트럴 타격", "타율", []),
]
# 공개판에는 KBO 기록실이 없다 → NPB 화면이 KBO를 있는 것처럼 말하거나 링크하지 않는지
PUBLIC_NPB_FORBIDDEN = [("/npb", "MLB·KBO"), ("/npb", 'href="/kbo'), ("/", "MLB·KBO"), ("/sitemap", "MLB·KBO"),
                        ("/npb/players/61865135", 'href="/kbo'), ("/glossary", "MLB / KBO / NPB")]

# 검색(SEO)·답변 엔진(AEO) 구조 (docs/seo.md): (경로, 정규 주소 경로, 제목에 있어야 할 말, 설명에 있어야 할 말, JSON-LD 종류)
# 정규 주소는 SITE_URL이 있으면 절대 주소라 경로+쿼리만 비교한다. 잘못된·보기용 파라미터는 기본 주소로 모여야 한다
SEO_PAGES = [
    ("/", "/", "기록실", "니그로리그", ["WebSite"]),
    ("/players/ruthba01?splitYear=1927", "/players/ruthba01", "Babe Ruth 기록", "홈런 714", ["ProfilePage", "BreadcrumbList"]),
    ("/teams/NYY?rosterYear=1927", "/teams/NYY", "New York Yankees 구단 기록", "승", ["SportsTeam", "BreadcrumbList"]),
    ("/leaders?year=bogus", "/leaders", "리더보드", "부문별 상위 10명", []),
    ("/leaders?view=season&group=pitching&year=2000&lg=AL", "/leaders?view=season&group=pitching&year=2000&lg=AL",
     "2000시즌 AL 투구", "평균자책점", []),
    ("/analysis/three_outcomes?view=zzz", "/analysis/three_outcomes", "세 가지 결과", "삼진% (최근 시즌)", ["Dataset", "BreadcrumbList"]),
    ("/glossary", "/glossary", "용어집", "wRC+", ["DefinedTermSet"]),
    ("/postseason", "/postseason", "역대 포스트시즌 결과", "월드시리즈 우승 Los Angeles Dodgers", ["BreadcrumbList"]),
    ("/players/mccarjo99", "/players/mccarjo99", "Joe McCarthy 기록", "감독 1926–1950 통산 2,125승", ["ProfilePage", "BreadcrumbList"]),
]
KBO_SEO_PAGES = [
    ("/kbo/players/71564", "/kbo/players/71564", "이대호 KBO 기록", "홈런 374", ["ProfilePage", "BreadcrumbList"]),
    ("/analysis/kbo_mlb_environment", "/analysis/kbo_mlb_environment", "리그 환경", "%p", ["Dataset"]),
]


def check_seo(base: str, edition: str, extra_pages: list, failures: list[str]) -> int:
    """제목·설명·정규 주소·색인 정책·JSON-LD·h1 하나, robots.txt·llms.txt. 확인한 항목 수를 돌려준다"""
    indexable = edition == "public"
    pages = SEO_PAGES + extra_pages
    for path, canon, title_part, desc_part, ld_types in pages:
        code, page = fetch(base, path)
        head = page[: page.find("</head>")]
        label = f"SEO {path}"
        if code != 200:
            failures.append(f"{label}: 상태 {code}")
            continue
        title = re.search(r"<title>(.*?)</title>", head)
        desc = re.search(r'<meta name="description" content="(.*?)"', head)
        link = re.search(r'<link rel="canonical" href="(.*?)"', head)
        robots = re.search(r'<meta name="robots" content="(.*?)"', head)
        if not title or title_part not in html.unescape(title.group(1)):
            failures.append(f"{label}: 제목에 '{title_part}' 없음 ({title and html.unescape(title.group(1))})")
        if not desc or desc_part not in html.unescape(desc.group(1)):
            failures.append(f"{label}: 설명에 '{desc_part}' 없음")
        got = urllib.parse.urlsplit(html.unescape(link.group(1))) if link else None
        got_path = (got.path or "/") + (f"?{got.query}" if got and got.query else "") if got else None
        if got_path != canon:
            failures.append(f"{label}: 정규 주소 {got_path} (기대 {canon})")
        want = "index, follow" if indexable else "noindex, nofollow"
        if not robots or robots.group(1) != want:
            failures.append(f"{label}: robots meta {robots and robots.group(1)} (기대 {want})")
        types: list[str] = []
        for raw in re.findall(r'<script type="application/ld\+json">(.*?)</script>', page, re.S):
            try:
                data = json.loads(raw)
            except json.JSONDecodeError:
                failures.append(f"{label}: JSON-LD를 읽을 수 없음")
                continue
            types += [o.get("@type") for o in (data if isinstance(data, list) else [data])]
        for t in ["WebSite", *ld_types]:
            if t not in types:
                failures.append(f"{label}: JSON-LD {t} 없음 ({types})")
        if len(re.findall(r"<h1[ >]", page)) != 1:
            failures.append(f"{label}: h1이 하나가 아님")
    code, robots_txt = fetch(base, "/robots.txt")
    if indexable and ("Allow: /" not in robots_txt or "Disallow: /api/" not in robots_txt):
        failures.append(f"robots.txt: 공개판인데 허용 규칙이 없음 ({robots_txt.strip()!r})")
    if not indexable and ("Disallow: /\n" not in robots_txt + "\n" or "Allow" in robots_txt):
        failures.append(f"robots.txt: 로컬판인데 전부 막지 않음 ({robots_txt.strip()!r})")
    code, llms = fetch(base, "/llms.txt")
    if (DATA_DIR / "npb" / "Batting.csv").exists() and "/npb/players/" not in llms:
        failures.append("llms.txt: NPB 기록실 안내가 없음")
    if code != 200 or "# 기록실" not in llms or "/analysis/three_outcomes" not in llms:
        failures.append(f"llms.txt: 상태 {code} 또는 내용 없음")
    return len(pages) + 2


def savant_available() -> bool:
    """파이프라인이 Savant 지표를 만들었는지 (만들었으면 앱도 그 컬럼을 그린다)."""
    try:
        ids = {d["id"] for d in json.loads(MANIFEST.read_text(encoding="utf-8"))}
    except (OSError, ValueError):
        return False
    return SAVANT_METRICS <= ids


def fetch(base: str, path: str) -> tuple[int, str]:
    try:
        with urllib.request.urlopen(base + path, timeout=30) as res:
            return res.status, res.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        return e.code, ""


def strip(fragment: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", "", fragment)).strip()


def parse_tables(page: str, kind: str | None = None) -> list[tuple[list[str], list[list[tuple[str, bool]]]]]:
    """표마다 (헤더, [행 → [(셀 텍스트, 강조 여부)]]).
    kind를 주면 data-stat-table="kind"인 표만 (선수 페이지는 주 포지션에 따라 표 순서가 바뀐다)."""
    tables = []
    for t in re.findall(r"<table.*?</table>", page, re.S):
        if kind is not None and f'data-stat-table="{kind}"' not in t[: t.index(">")]:
            continue
        head = [strip(h) for h in re.findall(r"<th.*?</th>", t, re.S)]
        rows = []
        for r in re.findall(r"<tr.*?</tr>", t, re.S):
            cells = re.findall(r"<td.*?</td>", r, re.S)
            if cells:
                rows.append([(strip(c), HIGHLIGHT_CLASS in c) for c in cells])
        tables.append((head, rows))
    return tables


def leader_rows(page: str, label: str) -> list[tuple[str, str]]:
    """부문 섹션의 (이름, 값) 목록. 섹션 텍스트: [라벨, (표시들), 🥇, 이름, 팀, 값, 2, 이름, 팀, 값, ...]"""
    for section in re.findall(r"<section.*?</section>", page, re.S):
        parts = [p.strip() for p in html.unescape(re.sub(r"<[^>]+>", "|", section)).split("|") if p.strip()]
        if parts and parts[0] == label and "🥇" in parts:
            body = parts[parts.index("🥇"):]
            return [(body[i + 1], body[i + 3]) for i in range(0, len(body) - 3, 4)]
    return []


def leader_top(page: str, label: str) -> tuple[str, str] | None:
    rows = leader_rows(page, label)
    return rows[0] if rows else None


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", default="http://localhost:3457")
    parser.add_argument("--edition", choices=["full", "public"], default="full",
                        help="public: npm run start:public 서버 — Savant 문구가 없는지와 공개판 기대값을 본다")
    args = parser.parse_args()
    base = args.base.rstrip("/")
    failures: list[str] = []

    global MANIFEST
    forbidden: list[tuple[str, str]] = []
    table_cells, leaders, page_text = TABLE_CELLS, LEADERS, PAGE_TEXT
    analysis_cells = ANALYSIS_CELLS
    if args.edition == "public":
        MANIFEST = DATA_DIR / "derived-public" / "custom" / "metrics.json"
        if savant_available():
            print("  ✗ 공개판 파생 데이터에 Savant 지표가 있다 — run.py --public 으로 다시 만들 것")
            return 1
        print("  · 공개판: Savant 검사 대신 노출 금지 문구·공개판 기대값을 본다")
        table_cells = TABLE_CELLS + PUBLIC_TABLE_CELLS
        page_text = PAGE_TEXT + PUBLIC_PAGE_TEXT
        forbidden = PUBLIC_FORBIDDEN
    elif savant_available():
        table_cells = TABLE_CELLS + SAVANT_TABLE_CELLS
        leaders = LEADERS + SAVANT_LEADERS
        page_text = PAGE_TEXT + SAVANT_PAGE_TEXT
        analysis_cells = ANALYSIS_CELLS + SAVANT_ANALYSIS_CELLS
    else:
        skipped = len(SAVANT_TABLE_CELLS) + len(SAVANT_LEADERS) + len(SAVANT_PAGE_TEXT) + len(SAVANT_ANALYSIS_CELLS)
        print(f"  · Savant 지표 없음 (fetch_external.py 미실행) — Savant 의존 검사 {skipped}건 건너뜀")

    status = dict(STATUS)
    kbo_data = (DATA_DIR / "kbo" / "Batting.csv").exists()
    if args.edition == "public":
        status |= PUBLIC_KBO_STATUS
        page_text = page_text + PUBLIC_KBO_PAGE_TEXT
        forbidden = forbidden + PUBLIC_KBO_FORBIDDEN
    elif kbo_data:
        status |= KBO_STATUS
        leaders = leaders + KBO_LEADERS
        analysis_cells = analysis_cells + KBO_ANALYSIS_CELLS
        page_text = page_text + KBO_PAGE_TEXT
        forbidden = forbidden + KBO_FORBIDDEN
        print("  · KBO 기록실: 상태·리더보드·기록표·연결 검사 포함 (data/kbo)")
    else:
        print("  · KBO 정규화 결과 없음 (pipeline/kbo.py 미실행) — KBO 검사 건너뜀")
    npb_on = (DATA_DIR / "npb" / "Batting.csv").exists()
    if npb_on:
        kbo_room = kbo_data and args.edition == "full"
        status |= NPB_STATUS
        leaders = leaders + NPB_LEADERS
        # KBO 기록실이 꺼져 있으면 KBO와 잇는 줄은 뺀다
        page_text = page_text + [t for t in NPB_PAGE_TEXT if kbo_room or "/kbo/" not in t[0] + t[1]]
        forbidden = forbidden + NPB_FORBIDDEN + ([] if kbo_room else PUBLIC_NPB_FORBIDDEN)
        print("  · NPB 기록실: 상태·리더보드·기록표·연결 검사 포함 (data/npb)")
    else:
        print("  · NPB 정규화 결과 없음 (pipeline/npb.py 미실행) — NPB 검사 건너뜀")

    try:
        fetch(base, "/")
    except urllib.error.URLError:
        print(f"서버에 연결할 수 없습니다: {base}  (npx next start -p 3457 먼저 실행)")
        return 2

    for path, expected in status.items():
        code, _ = fetch(base, path)
        if code != expected:
            failures.append(f"상태 {path}: {code} (기대 {expected})")
    print(f"  상태 코드 {len(status)}건 확인")

    pages: dict[str, str] = {}
    kbo_on = args.edition == "full" and (DATA_DIR / "kbo" / "Batting.csv").exists()
    cells = [("/players/", c) for c in table_cells] + ([("/kbo/players/", c) for c in KBO_TABLE_CELLS] if kbo_on else [])
    cells += [("/npb/players/", c) for c in NPB_TABLE_CELLS] if npb_on else []
    for prefix, (pid, table_idx, year, team, column, value, highlight) in cells:
        if prefix + pid not in pages:
            pages[prefix + pid] = fetch(base, prefix + pid)[1]
        page_of_pid = pages[prefix + pid]
        found = parse_tables(page_of_pid, TABLE_KIND[table_idx])
        if not found:
            failures.append(f"{prefix}{pid} {TABLE_KIND[table_idx]} 기록표 없음")
            continue
        head, rows = found[0]
        label = f"{prefix}{pid} {year} {team or '통산'} {column}"
        if column not in head:
            # 컬럼이 없으면 예외로 멈추지 말고 실패로 기록한다 (나머지 검사는 계속)
            failures.append(f"{label}: 컬럼 없음")
            continue
        col, year_col, team_col = head.index(column), head.index("연도"), head.index("Tm")
        row = next((r for r in rows if r[year_col][0] == year and r[team_col][0] == team), None)
        if row is None:
            failures.append(f"{label}: 행 없음")
            continue
        text, marked = row[col]
        if value is not None and text != value:   # None이면 행이 있는지만 본다
            failures.append(f"{label}: {text} (기대 {value})")
        if highlight is not None and marked != highlight:
            failures.append(f"{label}: 강조 {marked} (기대 {highlight})")
    print(f"  기록표 셀 {len(cells)}건 확인" + (f" (KBO {len(KBO_TABLE_CELLS)}건 포함)" if kbo_on else "")
          + (f" (NPB {len(NPB_TABLE_CELLS)}건 포함)" if npb_on else ""))

    for pid, kind in FIRST_TABLE:
        page = pages.get("/players/" + pid) or fetch(base, f"/players/{pid}")[1]
        first = re.search(r'<table data-stat-table="(\w+)"', page)
        if not first or first.group(1) != kind:
            failures.append(f"{pid} 첫 기록표: {first and first.group(1)} (기대 {kind})")
    print(f"  기록표 순서 {len(FIRST_TABLE)}건 확인")

    for path, label, name, value in leaders:
        top = leader_top(fetch(base, path)[1], label)
        if top != (name, value):
            failures.append(f"리더 {path} {label}: {top} (기대 {(name, value)})")
    print(f"  리더보드 {len(leaders)}건 확인")

    for path, label, names in LEADER_ORDER:
        got = [name for name, _ in leader_rows(fetch(base, path)[1], label)[: len(names)]]
        if got != names:
            failures.append(f"순위 {path} {label}: {got} (기대 {names})")
    print(f"  리더보드 순서 {len(LEADER_ORDER)}건 확인")

    for path, row_idx, column, value in analysis_cells:
        tables = parse_tables(fetch(base, path)[1])
        label = f"분석 {path} {row_idx + 1}행 {column}"
        if not tables or column not in tables[0][0]:
            failures.append(f"{label}: 표·컬럼 없음")
            continue
        head, rows = tables[0]
        # 순번 칸(#)도 th·td로 그려지므로 헤더 위치와 칸 위치가 같다
        got = rows[row_idx][head.index(column)][0] if row_idx < len(rows) else None
        if got != value:
            failures.append(f"{label}: {got} (기대 {value})")
    print(f"  분석 표 {len(analysis_cells)}건 확인")

    for path, kind, label, column, value in SPLIT_CELLS:
        found = parse_tables(fetch(base, path)[1], kind)
        if not found or column not in found[0][0]:
            failures.append(f"스플릿 {path} {kind}: 표·컬럼 없음")
            continue
        head, rows = found[0]
        row = next((r for r in rows if r[0][0] == label), None)
        got = row[head.index(column)][0] if row else None
        if row is None or (value is not None and got != value):
            failures.append(f"스플릿 {path} {label} {column}: {got} (기대 {value})")
    print(f"  스플릿 {len(SPLIT_CELLS)}건 확인")

    for path, kind, match, column, value in EXTRA_CELLS:
        found = parse_tables(fetch(base, path)[1], kind)
        label = f"{path} {kind} {match} {column}"
        if not found or column not in found[0][0]:
            failures.append(f"{label}: 표·컬럼 없음")
            continue
        head, rows = found[0]
        if any(h not in head for h in match):
            failures.append(f"{label}: 조건 컬럼 없음")
            continue
        row = next((r for r in rows if all(r[head.index(h)][0] == v for h, v in match.items())), None)
        got = row[head.index(column)][0] if row else None
        # 감독 칸은 시즌 중 교체되면 여러 이름이 붙는다 → 첫 이름만 본다
        ok = got is not None and (got.startswith(value) if column == "감독" else got == value)
        if not ok:
            failures.append(f"{label}: {got} (기대 {value})")
    print(f"  포스트시즌·감독 표 {len(EXTRA_CELLS)}건 확인")

    for path, text in page_text + EXTRA_PAGE_TEXT:
        if text not in html.unescape(fetch(base, path)[1]):
            failures.append(f"문구 {path}: '{text}' 없음")
    print(f"  페이지 문구 {len(page_text) + len(EXTRA_PAGE_TEXT)}건 확인")

    for path, text in forbidden:
        if text in html.unescape(fetch(base, path)[1]):
            failures.append(f"공개판 노출 {path}: '{text}' 있음")
    if forbidden:
        print(f"  노출 금지 문구 {len(forbidden)}건 확인")

    n_seo = check_seo(base, args.edition, (KBO_SEO_PAGES if kbo_on else []) + (NPB_SEO_PAGES if npb_on else []), failures)
    print(f"  검색·답변 엔진 구조 {n_seo}건 확인")

    for f in failures:
        print(f"  ✗ {f}")
    print("통과" if not failures else f"실패 {len(failures)}건")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
