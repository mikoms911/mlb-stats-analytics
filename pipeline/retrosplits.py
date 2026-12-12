"""Chadwick retrosplits 스플릿 적재·검증·출력 (fetch_retrosplits.py가 받아 둔 data/raw/retrosplits).

만드는 테이블
  rs_batting   타자 × 시즌 × 스플릿 (정규 시즌만)
  rs_pitching  투수 × 시즌 × 스플릿 (상대 타자 기록)
스플릿: vsL·vsR(상대 투수/타자 손) · empty(주자 없음)·menon(주자 있음)·scoring(득점권)·loaded(만루)

ID 연결: Retrosheet ID → Lahman People.retroID. People에 retroID 하나가 두 선수에 붙은 경우가 21건 있다
(예: mille001 → millebu02·milleed04). 그런 ID는 '그해 Lahman 기록이 있는 후보가 하나'일 때만 그 선수로 붙인다.

라이선스: ODbL 1.0 + Retrosheet 고지문 → 공개판에도 쓴다(화면에 고지문 필수, components/SiteFooter.tsx)
파일이 없으면 테이블을 만들지 않고, 출력도 건너뛴다 — 앱은 스플릿 칸만 안 보인다.
"""

from __future__ import annotations

from pathlib import Path

import duckdb

APP_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = APP_DIR / "data" / "raw" / "retrosplits"
LAHMAN_DIR = APP_DIR / "data" / "lahman"

# (출력 테이블, Lahman 기록 테이블, 플래툰 파일, 손 컬럼, 주자 파일, 선수 ID 컬럼)
GROUPS = [
    ("rs_batting", "batting", "batting-platoon", "RESP_PIT_HAND_CD", "batting-byrunners", "RESP_BAT_ID"),
    ("rs_pitching", "pitching", "pitching-platoon", "RESP_BAT_HAND_CD", "pitching-byrunners", "RESP_PIT_ID"),
]

# 합칠 숫자 컬럼 (retrosplits 이름 → 출력 이름). TB가 있어 2B·3B 없이도 장타율을 낸다
STATS = {
    "B_PA": "PA", "B_AB": "AB", "B_H": "H", "B_TB": "TB", "B_2B": "b2", "B_3B": "b3", "B_HR": "HR",
    "B_BB": "BB", "B_IBB": "IBB", "B_SO": "SO", "B_HP": "HBP", "B_SH": "SH", "B_SF": "SF", "B_GDP": "GDP",
}

EXPORT_COLUMNS = "playerID, yearID, split, PA, AB, H, b2, b3, HR, BB, SO, HBP, SF, TB"


def available() -> bool:
    return all(list((RAW_DIR / g[2]).glob("*.csv")) and list((RAW_DIR / g[4]).glob("*.csv")) for g in GROUPS)


def load(con: duckdb.DuckDBPyConnection) -> bool:
    """rs_batting·rs_pitching 테이블을 만든다. 파일이 없으면 False"""
    if not available():
        return False
    con.execute(f"""
        CREATE OR REPLACE TEMP TABLE rs_people AS
        SELECT playerID, retroID
        FROM read_csv('{(LAHMAN_DIR / "People.csv").as_posix()}', header = true, all_varchar = true, nullstr = '')
        WHERE retroID IS NOT NULL""")
    sums = ", ".join(f"SUM({src})::INTEGER AS {dst}" for src, dst in STATS.items())
    for table, lahman, platoon, hand_col, runners, id_col in GROUPS:
        con.execute(f"""
            CREATE OR REPLACE TABLE {table} AS
            WITH raw AS (
                SELECT {id_col} AS retroID, YEAR::INTEGER AS yearID, 'vs' || {hand_col} AS split, *
                FROM read_csv('{(RAW_DIR / platoon).as_posix()}/*.csv', header = true, union_by_name = true)
                WHERE PHASE = 'R'
                UNION ALL BY NAME
                SELECT {id_col} AS retroID, YEAR::INTEGER AS yearID, SITUATION AS split, *
                FROM read_csv('{(RAW_DIR / runners).as_posix()}/*.csv', header = true, union_by_name = true)
                WHERE PHASE = 'R'
            ), cand AS (
                -- retroID 후보 중 그해 Lahman {lahman} 기록이 있는 선수. 후보가 하나일 때만 붙인다
                SELECT DISTINCT p.retroID, l.yearID, p.playerID
                FROM rs_people p JOIN {lahman} l USING (playerID)
            ), idmap AS (
                SELECT retroID, yearID, ANY_VALUE(playerID) AS playerID
                FROM cand GROUP BY ALL HAVING COUNT(*) = 1
            )
            SELECT m.playerID, r.retroID, r.yearID, r.split, {sums}
            FROM raw r LEFT JOIN idmap m USING (retroID, yearID)
            GROUP BY ALL""")
    return True


def check(con: duckdb.DuckDBPyConnection) -> bool:
    ok = True
    for table, lahman, *_ in GROUPS:
        # 1) ID 연결률 (타석 기준)
        unmapped = con.execute(f"""
            SELECT COALESCE(SUM(PA) FILTER (WHERE playerID IS NULL), 0) / SUM(PA) FROM {table} WHERE split IN ('vsL', 'vsR')
        """).fetchone()[0]
        # 2) 같은 타석을 두 번 나눈 것이므로 좌/우 합 = 주자 없음/있음 합 (선수-시즌마다 정확히)
        mismatch = con.execute(f"""
            WITH s AS (
                SELECT retroID, yearID,
                       SUM(PA) FILTER (WHERE split IN ('vsL', 'vsR'))      AS by_hand,
                       SUM(PA) FILTER (WHERE split IN ('empty', 'menon'))  AS by_runners
                FROM {table} GROUP BY ALL)
            SELECT COUNT(*) FROM s WHERE by_hand IS DISTINCT FROM by_runners""").fetchone()[0]
        # 3) Lahman 공식 기록과 대조: 타석(타자)·상대 타자 수(투수), 홈런
        if lahman == "batting":
            lahman_pa = "SUM(AB + BB + COALESCE(HBP, 0) + COALESCE(SH, 0) + COALESCE(SF, 0))"
        else:
            lahman_pa = "SUM(BFP)"
        total_rs, total_l, seasons, off2, hr_diff = con.execute(f"""
            WITH r AS (
                SELECT playerID, yearID, SUM(PA) AS pa, SUM(HR) AS hr FROM {table}
                WHERE split IN ('vsL', 'vsR') AND playerID IS NOT NULL GROUP BY ALL
            ), l AS (
                SELECT playerID, yearID, {lahman_pa} AS pa, SUM(HR) AS hr FROM {lahman}
                WHERE yearID BETWEEN 1969 AND (SELECT MAX(yearID) FROM {table}) GROUP BY ALL
            )
            SELECT SUM(r.pa), SUM(l.pa), COUNT(*),
                   COUNT(*) FILTER (WHERE ABS(r.pa - l.pa) > 2),
                   COUNT(*) FILTER (WHERE r.hr <> l.hr)
            FROM r JOIN l USING (playerID, yearID)""").fetchone()
        rel = abs(total_rs - total_l) / total_l
        status = unmapped <= 0.001 and mismatch == 0 and rel <= 0.002 and off2 / seasons <= 0.01
        mark = "✓" if status else "✗"
        label = "타자" if lahman == "batting" else "투수"
        print(f"  {mark} retrosplits {label}: 미연결 타석 {unmapped:.3%} · 좌우/주자 합 불일치 {mismatch}건 · "
              f"Lahman 대조 타석 합 차 {rel:.3%} · ±2 넘는 시즌 {off2}/{seasons:,} · 홈런 다른 시즌 {hr_diff}")
        ok &= status
    return ok


def export_queries() -> dict[str, str]:
    return {
        f"splits_{'batting' if t == 'rs_batting' else 'pitching'}.csv":
            f"SELECT {EXPORT_COLUMNS} FROM {t} WHERE playerID IS NOT NULL ORDER BY playerID, yearID, split"
        for t, *_ in GROUPS
    }
