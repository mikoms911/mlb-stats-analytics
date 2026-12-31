"""선수의 주별 판타지 기록 — Retrosheet 타석 기록에서 다시 센다 (헤드투헤드 시험용).

주는 월요일에 시작한다. 타석 기록에 바로 적힌 것(타수·안타·홈런·타점·삼진·볼넷·아웃)은 그대로 더하고, 나머지는 플레이에서 읽어 낸다.
  도루   사건 코드의 SB2·SB3·SBH → 그때 그 베이스에 있던 주자
  득점   진루 표시(3-H 등)와 홈런·홈스틸 → 그 주자
  자책   득점한 주자를 내보낸 투수에게. 그 플레이의 자책점이 실점보다 적으면 비율로 나눈다
  승     이긴 팀이 마지막으로 앞서 나간 순간의 투수. 선발이 5이닝을 못 채웠으면 구원 투수 가운데 가장 오래 던진 투수
  세이브 이긴 팀의 마지막 투수가 승리 투수가 아니고, 3점 차 이내에서 1이닝 이상 던졌거나 동점 주자가 대기 타석 안이었거나 3이닝 이상 던졌을 때
공식 기록원의 판단이 들어가는 승과 자책은 어림이다 → check() 가 시즌 합계를 Lahman 과 견준다.

만드는 표: fan_week (role, playerID, yearID, week, r, hr, rbi, sb, h, ab, w, sv, so, er, wh, ip)
"""

from __future__ import annotations

from pathlib import Path

import duckdb

PLAYS_DIR = Path(__file__).resolve().parent.parent / "data" / "raw" / "retrosheet" / "plays"

SQL = """
CREATE OR REPLACE TEMP TABLE fw_p AS
SELECT ROW_NUMBER() OVER () AS seq, gid, STRPTIME(date, '%Y%m%d')::DATE AS day, inning::INT AS inning, top_bot::INT AS tb, batteam, pitteam, batter, pitcher, event,
       score_v::INT AS sv0, score_h::INT AS sh0, pa::INT AS pa, ab::INT AS ab, (single::INT + double::INT + triple::INT + hr::INT) AS h, hr::INT AS hr, rbi::INT AS rbi,
       walk::INT AS bb, k::INT AS k, outs_pre::INT AS o0, outs_post::INT AS o1, runs::INT AS runs, er::INT AS er, br1_pre AS b1, br2_pre AS b2, br3_pre AS b3
FROM (SELECT * FROM read_parquet('{file}')) WHERE gametype = 'regular';

-- 득점한 주자: B(타자) · 1 · 2 · 3
CREATE OR REPLACE TEMP TABLE fw_run AS
WITH e AS (
    SELECT *, CASE WHEN POSITION('.' IN event) > 0 THEN SUBSTR(event, POSITION('.' IN event) + 1) ELSE '' END AS adv FROM fw_p WHERE runs > 0
), s AS (
    SELECT *, REGEXP_MATCHES(adv, '(^|;)3(-H|XH\\([^)]*E)') OR event LIKE '%SBH%' AS s3, REGEXP_MATCHES(adv, '(^|;)2(-H|XH\\([^)]*E)') AS s2,
           REGEXP_MATCHES(adv, '(^|;)1(-H|XH\\([^)]*E)') AS s1, REGEXP_MATCHES(adv, '(^|;)B(-H|XH\\([^)]*E)') OR hr = 1 AS s0 FROM e
)
SELECT seq, gid, day, inning, tb, pitcher, runs, er, UNNEST([CASE WHEN s3 THEN b3 END, CASE WHEN s2 THEN b2 END, CASE WHEN s1 THEN b1 END, CASE WHEN s0 THEN batter END]) AS runner
FROM s;
DELETE FROM fw_run WHERE runner IS NULL;

-- 주자를 내보낸 투수 = 그 반 이닝에서 그 주자의 마지막 타석을 던진 투수
CREATE OR REPLACE TEMP TABLE fw_charge AS
SELECT r.day, COALESCE(p.pitcher, r.pitcher) AS pitcher, r.er::DOUBLE / r.runs AS er
FROM fw_run r ASOF LEFT JOIN (SELECT gid, inning, tb, batter, pitcher, seq FROM fw_p WHERE pa = 1) p
  ON p.gid = r.gid AND p.inning = r.inning AND p.tb = r.tb AND p.batter = r.runner AND r.seq >= p.seq;

-- 등판: 투수가 들어온 순간과 던진 아웃
CREATE OR REPLACE TEMP TABLE fw_app AS
SELECT gid, pitteam AS team, pitcher, MIN(seq) AS s0, MAX(seq) AS s1, SUM(o1 - o0) AS outs, ANY_VALUE(day) AS day, ANY_VALUE(1 - tb) AS bats,
       ARG_MIN(CASE WHEN tb = 0 THEN sh0 - sv0 ELSE sv0 - sh0 END, seq) AS lead0,
       ARG_MIN((b1 IS NOT NULL)::INT + (b2 IS NOT NULL)::INT + (b3 IS NOT NULL)::INT, seq) AS on0
FROM fw_p GROUP BY ALL;
CREATE OR REPLACE TEMP TABLE fw_app2 AS SELECT *, ROW_NUMBER() OVER (PARTITION BY gid, team ORDER BY s0) AS nth, COUNT(*) OVER (PARTITION BY gid, team) AS n FROM fw_app;

-- 이긴 팀과 마지막으로 앞서 나간 플레이
CREATE OR REPLACE TEMP TABLE fw_win AS
WITH s AS (
    SELECT gid, seq, tb, batteam, sv0 + CASE WHEN tb = 0 THEN runs ELSE 0 END AS v, sh0 + CASE WHEN tb = 1 THEN runs ELSE 0 END AS h, sv0, sh0 FROM fw_p
), f AS (SELECT gid, ARG_MAX(v, seq) AS v, ARG_MAX(h, seq) AS h FROM s GROUP BY 1)
SELECT s.gid, s.batteam AS team, MAX(s.seq) AS seq
FROM s JOIN f USING (gid)
WHERE f.v <> f.h AND s.tb = (f.h > f.v)::INT
  AND CASE WHEN f.h > f.v THEN s.sh0 <= s.sv0 AND s.h > s.v ELSE s.sv0 <= s.sh0 AND s.v > s.h END
GROUP BY ALL;

CREATE OR REPLACE TEMP TABLE fw_w AS
WITH rec AS (      -- 앞서 나간 플레이 전에 마지막으로 던진 이긴 팀 투수. 아직 던지지 않았으면(원정 1회초) 선발
    SELECT w.gid, w.team, COALESCE(ARG_MAX(a.nth, a.s0) FILTER (WHERE a.s0 < w.seq), 1) AS nth FROM fw_win w JOIN fw_app2 a ON a.gid = w.gid AND a.team = w.team GROUP BY ALL
), c AS (
    SELECT r.gid, r.team, a.nth, a.pitcher, a.outs, a.n, a.day,
           CASE WHEN r.nth = 1 AND s.outs < 15 AND a.n > 1 THEN (a.nth > 1)::INT * (1000 + a.outs) ELSE (a.nth = r.nth)::INT END AS pick
    FROM rec r JOIN fw_app2 a USING (gid, team) JOIN fw_app2 s ON s.gid = r.gid AND s.team = r.team AND s.nth = 1
)
SELECT gid, team, day, ARG_MAX(pitcher, pick - nth / 100.0) AS pitcher FROM c GROUP BY ALL;

CREATE OR REPLACE TEMP TABLE fw_sv AS
SELECT a.gid, a.day, a.pitcher FROM fw_app2 a JOIN fw_w w USING (gid, team)
WHERE a.nth = a.n AND a.n > 1 AND a.pitcher <> w.pitcher AND a.outs >= 1
  AND ((a.lead0 BETWEEN 1 AND 3 AND a.outs >= 3) OR (a.lead0 >= 1 AND a.lead0 <= a.on0 + 2) OR (a.lead0 >= 1 AND a.outs >= 9));

CREATE OR REPLACE TEMP TABLE fw_long AS
          SELECT '타자' AS role, batter AS id, day, 0 AS r, hr, rbi, 0 AS sb, h, ab, 0 AS w, 0 AS sv, 0 AS so, 0.0 AS er, 0 AS wh, 0 AS outs FROM fw_p
UNION ALL SELECT '타자', runner, day, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 FROM fw_run
UNION ALL SELECT '타자', b, day, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0 FROM (SELECT day, UNNEST([CASE WHEN event LIKE '%SB2%' THEN b1 END, CASE WHEN event LIKE '%SB3%' THEN b2 END, CASE WHEN event LIKE '%SBH%' THEN b3 END]) AS b FROM fw_p WHERE event LIKE '%SB%') WHERE b IS NOT NULL
UNION ALL SELECT '투수', pitcher, day, 0, 0, 0, 0, 0, 0, 0, 0, k, 0, h + bb, o1 - o0 FROM fw_p
UNION ALL SELECT '투수', pitcher, day, 0, 0, 0, 0, 0, 0, 0, 0, 0, er, 0, 0 FROM fw_charge
UNION ALL SELECT '투수', pitcher, day, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0 FROM fw_w
UNION ALL SELECT '투수', pitcher, day, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0 FROM fw_sv;

INSERT INTO fan_week
SELECT l.role, m.playerID, {year}, DATEDIFF('week', (SELECT DATE_TRUNC('week', MIN(day)) FROM fw_p), DATE_TRUNC('week', l.day)) + 1 AS week,
       SUM(r), SUM(hr), SUM(rbi), SUM(sb), SUM(h), SUM(ab), SUM(w), SUM(sv), SUM(so), SUM(er), SUM(wh), SUM(outs) / 3.0
FROM fw_long l JOIN (SELECT retroID, playerID FROM people_retro) m ON m.retroID = l.id GROUP BY ALL;
"""


def build(con: duckdb.DuckDBPyConnection, years: range) -> None:
    lahman = (PLAYS_DIR.parents[2] / "lahman" / "People.csv").as_posix()
    con.execute(f"""CREATE OR REPLACE TEMP TABLE people_retro AS SELECT retroID, MIN(playerID) AS playerID
        FROM read_csv('{lahman}', header = true, all_varchar = true, nullstr = '') WHERE retroID IS NOT NULL GROUP BY 1 HAVING COUNT(*) = 1""")
    con.execute("""CREATE OR REPLACE TABLE fan_week (role VARCHAR, playerID VARCHAR, yearID INTEGER, week INTEGER, r DOUBLE, hr DOUBLE, rbi DOUBLE, sb DOUBLE,
        h DOUBLE, ab DOUBLE, w DOUBLE, sv DOUBLE, so DOUBLE, er DOUBLE, wh DOUBLE, ip DOUBLE)""")
    for y in years:
        con.execute(SQL.replace("{file}", (PLAYS_DIR / f"{y}.parquet").as_posix()).replace("{year}", str(y)))
    check(con, years)


def check(con: duckdb.DuckDBPyConnection, years: range) -> None:
    """시즌 합계가 Lahman 과 맞는지. 승·세이브·자책은 우리가 어림한 것이라 1.5%, 나머지는 0.3% 안이어야 한다 (2020년은 7이닝 경기가 있어 뺀다)"""
    home = PLAYS_DIR.parents[2] / "lahman"
    for file, role, cols in (("Batting.csv", "타자", {"r": "R", "hr": "HR", "rbi": "RBI", "sb": "SB", "h": "H", "ab": "AB"}),
                             ("Pitching.csv", "투수", {"so": "SO", "wh": "H + BB", "ip": "IPouts / 3.0", "w": "W", "sv": "SV", "er": "ER"})):
        for name, src in cols.items():
            ours = f"SELECT yearID, SUM({name}) AS a FROM fan_week WHERE role = '{role}' GROUP BY 1"
            real = f"SELECT yearID, SUM({src}) AS b FROM read_csv('{(home / file).as_posix()}', header = true, nullstr = '') GROUP BY 1"
            limit = 0.015 if name in ("w", "sv", "er") else 0.003
            bad = con.execute(f"SELECT yearID, a / b FROM ({ours}) JOIN ({real}) USING (yearID) WHERE yearID <> 2020 AND ABS(a / b - 1) > {limit}").fetchall()
            if bad:
                raise ValueError(f"주별 판타지 기록이 공식 합계와 다르다: {role} {name} {bad[:3]}")
