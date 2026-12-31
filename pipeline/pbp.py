"""Retrosheet 타석 단위 기록(plays) → 득점 기대값(RE24)·승리 확률(WE·WPA)·레버리지(LI)·구원 등판 레버리지(gmLI).

fetch_retrosheet.py가 받아 둔 data/raw/retrosheet/plays/<연도>.parquet 를 읽는다. 파일이 없으면 아무것도 만들지 않고
pbp_pitcher_gmli 는 빈 테이블로 둔다(war_pitching.sql이 늘 조인하므로) — WAR은 예전 근사(세이브 비율)로 돈다.

정의 (정규 시즌만, 한 행 = 한 플레이. pa = 1 인 행이 타석 결과)
  상태      = 아웃(0–2) × 주자(1루 1 · 2루 2 · 3루 4의 합, 0–7) → 24가지
  RE        = 그 상태(타석 시점)에서 이닝 끝까지 낸 득점의 평균. 연도별(득점 환경이 해마다 다르다).
              3아웃까지 간 이닝만 센다(끝내기로 끝난 이닝은 남은 득점이 잘려 있다)
  RE24      = RE(후) − RE(전) + 그 플레이 득점. 3아웃이면 RE(후) = 0. 타자 몫 = 합, 투수 몫 = −합
  WE        = 홈팀 승리 확률. 상태 + 이닝(9회 이상은 9) + 초/말 + 점수 차(홈 − 원정, ±7로 자름)의 실제 승률.
              전 시즌(1969–)을 묶어 센다. 표본이 적은 칸은 같은 이닝·초말·점수 차 칸 쪽으로 당긴다(가중 50경기)
  WPA       = 그 타석 뒤 WE − 전 WE (타자 팀 기준). 투수 몫 = −타자 몫. 도루·폭투 같은 타석 밖 플레이는 아무에게도 주지 않는다
  LI        = 그 상태에서 한 타석이 바꾸는 |WE 변화|의 기대값 ÷ 전체 평균 (Tango 정의, 평균 = 1)
  gmLI      = 구원 등판(그 경기 팀의 첫 투수가 아닌 등판)에서 처음 상대한 타석의 LI. 시즌 값 = 등판 평균
              FanGraphs WAR은 구원 몫에 (1 + gmLI) / 2 를 곱한다 → war_pitching.sql이 근사 대신 이 값을 쓴다

라이선스: Retrosheet 고지문(공개판에도 사용 가능, 화면에 눈에 띄게) — components/SiteFooter.tsx

캐시 (2026-12-14)
  계산이 파이프라인 시간의 대부분(약 20초, 2026-12-14 정렬 제거 전에는 약 59초)이라, 바깥(지표·분석·검사)에서 쓰는 작은 표(CACHED_TABLES)만
  pipeline/build/pbp_cache/<키>/*.parquet 로 저장해 두고 다음 실행에 그대로 읽는다.
  키 = 원본 타석 파일(이름·크기·수정 시각) + 쓰는 Lahman 파일 4개(People·Teams·Batting·Pitching) + 이 파일과 01_staging.sql 의 내용.
  하나라도 바뀌면 새 키가 되어 다시 계산한다(옛 캐시는 지운다). 강제로 다시 계산: run.py --rebuild-pbp
  Parquet 왕복은 DOUBLE 값을 그대로 보존한다 → 캐시에서 읽은 결과와 새로 계산한 결과가 같다
"""

from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

import duckdb

APP_DIR = Path(__file__).resolve().parent.parent
PLAYS_DIR = APP_DIR / "data" / "raw" / "retrosheet" / "plays"
LAHMAN_DIR = APP_DIR / "data" / "lahman"
CACHE_DIR = APP_DIR / "pipeline" / "build" / "pbp_cache"
# 캐시에 넣는 표: 지표(pbp_batting·pbp_pitching·war_pitching)·분석·check()가 쓰는 것만.
# 큰 중간 표(pbp_plays 1,500만 행·pbp_pa·pbp_wpa)는 넣지 않는다 — check()는 연도별 요약(pbp_pa_year)을 쓴다
CACHED_TABLES = [
    "pbp_re", "pbp_li", "pbp_pa_year", "pbp_batting", "pbp_pitching", "pbp_pitcher_gmli",
    "pbp_game_starters", "pbp_team_starters", "pbp_game_results", "pbp_hand_batting", "pbp_early_batting",
    "pbp_teammap",     # forecast·short_series 가 쓴다 — 빠져 있으면 DB 파일을 새로 만들 때 캐시만으로는 멈춘다
]
# 이번 실행에서 표를 어디서 얻었나 ("캐시" / "계산") — run.py 로그용
last_source = ""

WE_FROM_YEAR = 1969    # 승리 확률 표를 세는 범위 (전 경기 타석 기록이 있는 시대)
SHRINK_GAMES = 50      # 표본이 적은 WE·LI 칸을 거친 칸 쪽으로 당기는 가중
MIN_COVERAGE = 0.9     # 구원 등판의 이만큼 이상을 타석 기록으로 찾은 투수-시즌만 gmLI를 WAR에 쓴다


def available() -> bool:
    return any(PLAYS_DIR.glob("*.parquet"))


def _placeholder(con: duckdb.DuckDBPyConnection) -> None:
    con.execute("""CREATE OR REPLACE TABLE pbp_pitcher_gmli (
        playerID VARCHAR, yearID INTEGER, teamID VARCHAR, gmli DOUBLE, relief_apps INTEGER, coverage DOUBLE)""")
    # 분석 starter_workload 가 쓴다 — 타석 기록이 없으면 빈 표(선발 이닝 칸만 '—', 기준값 검사는 건너뜀)
    con.execute("""CREATE OR REPLACE TABLE pbp_game_starters (
        yearID INTEGER, gid VARCHAR, pitteam VARCHAR, sp VARCHAR, starter_outs INTEGER, outs INTEGER)""")
    con.execute("""CREATE OR REPLACE TABLE pbp_team_starters (
        yearID INTEGER, teamID VARCHAR, lgID VARCHAR, games INTEGER, starter_outs INTEGER, outs INTEGER)""")
    # 분석 home_advantage·rule_changes 가 쓴다 (없으면 빈 표 — 그 칸만 '—')
    con.execute("""CREATE OR REPLACE TABLE pbp_game_results (
        yearID INTEGER, gid VARCHAR, home_team VARCHAR, home_lg VARCHAR, away_team VARCHAR, final_h INTEGER, final_v INTEGER)""")
    con.execute("""CREATE OR REPLACE TABLE pbp_early_batting (
        playerID VARCHAR, yearID INTEGER, ab_apr BIGINT, h_apr BIGINT, ab_rest BIGINT, h_rest BIGINT, h45 BIGINT)""")
    con.execute("""CREATE OR REPLACE TABLE pbp_hand_batting (
        yearID INTEGER, teamID VARCHAR, lgID VARCHAR, bathand VARCHAR,
        pa INTEGER, ab INTEGER, h INTEGER, hr INTEGER, k INTEGER, sf INTEGER)""")


def _cache_key() -> str:
    """원본·Lahman 입력 파일의 이름·크기·수정 시각과 계산 코드(이 파일·01_staging.sql)의 내용으로 만든 키"""
    files = sorted(PLAYS_DIR.glob("*.parquet")) + [LAHMAN_DIR / n for n in ("People.csv", "Teams.csv", "Batting.csv", "Pitching.csv")]
    parts = [[f.name, f.stat().st_size, f.stat().st_mtime_ns] for f in files]
    code = [Path(__file__).read_text(encoding="utf-8"),
            (Path(__file__).resolve().parent / "sql" / "01_staging.sql").read_text(encoding="utf-8")]
    return hashlib.sha256(json.dumps([parts, code]).encode("utf-8")).hexdigest()[:16]


def load(con: duckdb.DuckDBPyConnection, rebuild: bool = False) -> bool:
    """pbp_* 테이블을 만든다. 코어 SQL 단계(batting·pitching·teams) 뒤, 사용자 지표 앞에 부른다.
    입력이 그대로면 캐시에서 읽는다(rebuild=True면 무시하고 다시 계산)."""
    global last_source
    _placeholder(con)
    if not available():
        last_source = ""
        return False
    cache = CACHE_DIR / _cache_key()
    if not rebuild and (cache / "done").exists():
        for t in CACHED_TABLES:
            con.execute(f"CREATE OR REPLACE TABLE {t} AS SELECT * FROM read_parquet('{(cache / f'{t}.parquet').as_posix()}')")
        last_source = "캐시"
        return True
    _compute(con)
    # 원자적으로 쓴다: 임시 폴더에 다 쓴 뒤 이름을 바꾸고, 다 썼다는 표시(done)를 마지막에 둔다
    tmp = cache.with_name(cache.name + ".tmp")
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)
    for t in CACHED_TABLES:
        con.execute(f"COPY {t} TO '{(tmp / f'{t}.parquet').as_posix()}' (FORMAT parquet)")
    (tmp / "done").write_text("ok", encoding="utf-8")
    for old in CACHE_DIR.iterdir():       # 옛 키의 캐시는 지운다 (입력이 바뀐 것)
        if old != tmp:
            shutil.rmtree(old, ignore_errors=True)
    tmp.rename(cache)
    last_source = "계산"
    return True


def _compute(con: duckdb.DuckDBPyConnection) -> None:
    plays = (PLAYS_DIR / "*.parquet").as_posix()
    people = (LAHMAN_DIR / "People.csv").as_posix()
    teams_csv = (LAHMAN_DIR / "Teams.csv").as_posix()
    con.execute(f"""
        -- 플레이 (정규 시즌). 순서 = 파일 이름(연도) + 파일 안 행 번호 (Retrosheet가 경기·플레이 순으로 적어 둔다)
        -- seq는 정렬·같음 비교에만 쓴다(창 함수는 모두 경기·반 이닝 안). 예전엔 ROW_NUMBER로 1,500만 행 전체를
        -- 정렬해 이 단계만 17초였다 → 정렬 없이 '연도 × 1억 + 파일 행 번호'(파일당 행 수는 수십만)로 같은 순서를 낸다
        CREATE OR REPLACE TABLE pbp_plays AS
        SELECT
            regexp_extract(filename, '([0-9]+)[.]parquet$', 1)::BIGINT * 100000000 + file_row_number AS seq,
            SUBSTR(gid, 4, 4)::INTEGER AS yearID, gid,
            inning::INTEGER AS inning, top_bot::INTEGER AS tb,          -- tb 0 = 초(원정 공격) · 1 = 말(홈 공격)
            batteam, pitteam, batter, pitcher,
            -- 플레이 전 점수. sv = 초 공격 팀, sh = 말 공격 팀 점수로 맞춘다.
            -- Retrosheet의 score_v/score_h는 '경기 목록상' 원정·홈(경기 ID 앞 3자 = 홈) 기준이라,
            -- 원정 구장에서 홈 팀으로 치른 경기(2020년 토론토가 워싱턴에서 말 공격 등)는 말 공격 팀과 어긋난다.
            -- 그대로 쓰면 그 경기 승패가 뒤집힌다(2020 TOR 실제 32승 → 36승으로 셌다)
            CASE WHEN bot_team <> SUBSTR(gid, 1, 3) THEN score_h ELSE score_v END::INTEGER AS sv,
            CASE WHEN bot_team <> SUBSTR(gid, 1, 3) THEN score_v ELSE score_h END::INTEGER AS sh,
            COALESCE(pa::INTEGER, 0) AS pa,
            outs_pre::INTEGER AS o0, outs_post::INTEGER AS o1,
            (br1_pre IS NOT NULL)::INTEGER + 2 * (br2_pre IS NOT NULL)::INTEGER + 4 * (br3_pre IS NOT NULL)::INTEGER AS b0,
            (br1_post IS NOT NULL)::INTEGER + 2 * (br2_post IS NOT NULL)::INTEGER + 4 * (br3_post IS NOT NULL)::INTEGER AS b1,
            COALESCE(runs::INTEGER, 0) AS r,
            -- 타자 좌우별 집계(pbp_hand_batting)용 — 원본 파일을 두 번 읽지 않도록 여기서 같이 남긴다
            bathand, pithand,
            COALESCE(ab::INTEGER, 0) AS ab,
            COALESCE(single::INTEGER, 0) + COALESCE(double::INTEGER, 0)
                + COALESCE(triple::INTEGER, 0) + COALESCE(hr::INTEGER, 0) AS h,
            COALESCE(hr::INTEGER, 0) AS hr, COALESCE(k::INTEGER, 0) AS k, COALESCE(sf::INTEGER, 0) AS sf
        FROM (
            SELECT *, MAX(CASE WHEN top_bot = '1' THEN batteam END) OVER (PARTITION BY gid) AS bot_team
            FROM read_parquet('{plays}', filename = true, file_row_number = true)
            WHERE gametype = 'regular'
        );

        -- 반 이닝: 남은 득점(이 플레이 포함)과 3아웃까지 갔는지
        CREATE OR REPLACE TABLE pbp_half AS
        SELECT seq,
            SUM(r) OVER (PARTITION BY gid, inning, tb ORDER BY seq ROWS BETWEEN CURRENT ROW AND UNBOUNDED FOLLOWING) AS runs_rest,
            MAX(o1) OVER (PARTITION BY gid, inning, tb) = 3 AS complete
        FROM pbp_plays;

        -- 득점 기대값 표 (연도 × 아웃 × 주자), 타석 시점 상태로 센다
        CREATE OR REPLACE TABLE pbp_re AS
        SELECT p.yearID, p.o0 AS outs, p.b0 AS bases, AVG(h.runs_rest) AS re, COUNT(*) AS n
        FROM pbp_plays p JOIN pbp_half h USING (seq)
        WHERE p.pa = 1 AND h.complete AND p.o0 < 3
        GROUP BY ALL;

        -- 경기 결과 (홈팀 승리). 무승부·중단 경기는 빼서 WE 계산에 쓰지 않는다
        CREATE OR REPLACE TABLE pbp_games AS
        SELECT gid,
            ARG_MAX(sv + CASE WHEN tb = 0 THEN r ELSE 0 END, seq) AS final_v,
            ARG_MAX(sh + CASE WHEN tb = 1 THEN r ELSE 0 END, seq) AS final_h
        FROM pbp_plays GROUP BY gid;

        -- 상태 키 (WE·LI용): 이닝 9회 이상 = 9, 점수 차 ±7로 자름
        CREATE OR REPLACE MACRO pbp_inn(i) AS LEAST(i, 9);
        CREATE OR REPLACE MACRO pbp_diff(d) AS GREATEST(-7, LEAST(7, d));

        -- 승리 확률 표: 촘촘한 칸(이닝·초말·아웃·주자·점수 차)을 거친 칸(이닝·초말·점수 차) 쪽으로 당긴다
        CREATE OR REPLACE TABLE pbp_we AS
        WITH obs AS (
            SELECT pbp_inn(p.inning) AS inn, p.tb, p.o0 AS outs, p.b0 AS bases, pbp_diff(p.sh - p.sv) AS diff,
                   (g.final_h > g.final_v)::DOUBLE AS home_win
            FROM pbp_plays p JOIN pbp_games g USING (gid)
            WHERE p.yearID >= {WE_FROM_YEAR} AND p.pa = 1 AND g.final_h <> g.final_v AND p.o0 < 3
        ), coarse AS (
            SELECT inn, tb, diff, AVG(home_win) AS we_c FROM obs GROUP BY ALL
        ), fine AS (
            SELECT inn, tb, outs, bases, diff, SUM(home_win) AS wins, COUNT(*) AS n FROM obs GROUP BY ALL
        )
        SELECT f.inn, f.tb, f.outs, f.bases, f.diff, f.n,
               (f.wins + {SHRINK_GAMES} * c.we_c) / (f.n + {SHRINK_GAMES}) AS we
        FROM fine f JOIN coarse c USING (inn, tb, diff);

        -- 플레이별 WE 전/후. 후 = 같은 경기 다음 플레이의 전 WE, 마지막 플레이면 경기 결과
        CREATE OR REPLACE TABLE pbp_wpa AS
        WITH w AS (
            SELECT p.seq, p.gid, p.yearID, p.tb, p.pa, p.batter, p.pitcher, p.batteam, p.pitteam,
                   p.inning, p.o0, p.b0, p.sh - p.sv AS diff0,
                   COALESCE(we.we, CASE WHEN p.sh > p.sv THEN 1.0 WHEN p.sh < p.sv THEN 0.0 ELSE 0.5 END) AS we0,
                   (g.final_h > g.final_v)::DOUBLE AS home_win, g.final_h <> g.final_v AS decided
            FROM pbp_plays p
            JOIN pbp_games g USING (gid)
            LEFT JOIN pbp_we we ON we.inn = pbp_inn(p.inning) AND we.tb = p.tb AND we.outs = p.o0
                 AND we.bases = p.b0 AND we.diff = pbp_diff(p.sh - p.sv)
        )
        SELECT *,
            COALESCE(LEAD(we0) OVER (PARTITION BY gid ORDER BY seq), home_win) AS we1
        FROM w WHERE decided;

        -- 레버리지 표: 상태별 한 타석의 |WE 변화| 기대값 ÷ 전체 평균 (WE 표와 같은 범위·같은 당김)
        CREATE OR REPLACE TABLE pbp_li AS
        WITH obs AS (
            SELECT pbp_inn(inning) AS inn, tb, o0 AS outs, b0 AS bases, pbp_diff(diff0) AS diff, ABS(we1 - we0) AS swing
            FROM pbp_wpa WHERE pa = 1 AND yearID >= {WE_FROM_YEAR} AND o0 < 3
        ), coarse AS (SELECT inn, tb, diff, AVG(swing) AS s_c FROM obs GROUP BY ALL),
        fine AS (SELECT inn, tb, outs, bases, diff, SUM(swing) AS s, COUNT(*) AS n FROM obs GROUP BY ALL),
        shrunk AS (
            SELECT f.inn, f.tb, f.outs, f.bases, f.diff, f.n,
                   (f.s + {SHRINK_GAMES} * c.s_c) / (f.n + {SHRINK_GAMES}) AS swing
            FROM fine f JOIN coarse c USING (inn, tb, diff)
        )
        -- 당긴 뒤에 나눈다: 당기면 타석 가중 평균이 1에서 벗어나므로(0.92) 당긴 값의 타석 가중 평균으로 맞춘다
        SELECT inn, tb, outs, bases, diff, n, swing / (SUM(swing * n) OVER () / SUM(n) OVER ()) AS li
        FROM shrunk;

        -- Retrosheet ID → Lahman playerID (retrosplits.py와 같은 규칙: 중복 retroID는 그해 기록이 있는 후보 하나일 때만)
        CREATE OR REPLACE TEMP TABLE pbp_people AS
        SELECT playerID, retroID FROM read_csv('{people}', header = true, all_varchar = true, nullstr = '')
        WHERE retroID IS NOT NULL;
        CREATE OR REPLACE TABLE pbp_idmap AS
        WITH cand AS (
            SELECT DISTINCT p.retroID, y.yearID, p.playerID FROM pbp_people p
            JOIN (SELECT playerID, yearID FROM batting UNION SELECT playerID, yearID FROM pitching) y USING (playerID)
        )
        SELECT retroID, yearID, ANY_VALUE(playerID) AS playerID FROM cand GROUP BY ALL HAVING COUNT(*) = 1;

        -- Retrosheet 팀 코드 → Lahman teamID (Teams.csv teamIDretro)
        CREATE OR REPLACE TABLE pbp_teammap AS
        SELECT yearID::INTEGER AS yearID, teamIDretro AS retro_team, teamID
        FROM read_csv('{teams_csv}', header = true, all_varchar = true, nullstr = '')
        WHERE teamIDretro IS NOT NULL;

        -- 타석별 RE24·WPA (타자 팀 기준)
        CREATE OR REPLACE TABLE pbp_pa AS
        SELECT w.yearID, w.gid, w.seq, w.batter, w.pitcher, w.batteam, w.pitteam,
               COALESCE(ra.re, 0) * (p.o1 < 3)::INTEGER - rb.re + p.r AS re24,
               CASE WHEN w.tb = 1 THEN w.we1 - w.we0 ELSE w.we0 - w.we1 END AS wpa
        FROM pbp_wpa w
        JOIN pbp_plays p USING (seq)
        JOIN pbp_re rb ON rb.yearID = p.yearID AND rb.outs = p.o0 AND rb.bases = p.b0
        LEFT JOIN pbp_re ra ON ra.yearID = p.yearID AND ra.outs = p.o1 AND ra.bases = p.b1
        WHERE w.pa = 1 AND p.o0 < 3;

        -- check() 용 연도별 요약 (pbp_pa 자체는 캐시하지 않는다)
        CREATE OR REPLACE TABLE pbp_pa_year AS
        SELECT yearID, COUNT(*) AS n, SUM(re24) AS re24, SUM(wpa) AS wpa FROM pbp_pa GROUP BY ALL;

        -- 선수 × 연도 × 팀 (Lahman 팀으로) 합계
        CREATE OR REPLACE TABLE pbp_batting AS
        SELECT m.playerID, a.yearID, t.teamID, SUM(a.re24) AS re24, SUM(a.wpa) AS wpa, COUNT(*) AS pa
        FROM pbp_pa a
        JOIN pbp_idmap m ON m.retroID = a.batter AND m.yearID = a.yearID
        JOIN pbp_teammap t ON t.yearID = a.yearID AND t.retro_team = a.batteam
        GROUP BY ALL;
        CREATE OR REPLACE TABLE pbp_pitching AS
        SELECT m.playerID, a.yearID, t.teamID, -SUM(a.re24) AS re24, -SUM(a.wpa) AS wpa, COUNT(*) AS bf
        FROM pbp_pa a
        JOIN pbp_idmap m ON m.retroID = a.pitcher AND m.yearID = a.yearID
        JOIN pbp_teammap t ON t.yearID = a.yearID AND t.retro_team = a.pitteam
        GROUP BY ALL;

        -- 구원 등판 레버리지: 등판마다 처음 상대한 타석의 LI. 그 경기 팀의 첫 투수(선발)는 뺀다
        CREATE OR REPLACE TABLE pbp_pitcher_gmli AS
        WITH first_pa AS (
            SELECT w.gid, w.yearID, w.pitcher, w.pitteam, ARG_MIN(w.seq, w.seq) AS seq
            FROM pbp_wpa w WHERE w.pa = 1 GROUP BY ALL
        ), starter AS (
            SELECT gid, pitteam, ARG_MIN(pitcher, seq) AS sp FROM pbp_plays GROUP BY ALL
        ), relief AS (
            SELECT f.yearID, f.pitcher, f.pitteam, li.li
            FROM first_pa f
            JOIN starter s ON s.gid = f.gid AND s.pitteam = f.pitteam AND s.sp <> f.pitcher
            JOIN pbp_wpa w ON w.seq = f.seq
            JOIN pbp_li li ON li.inn = pbp_inn(w.inning) AND li.tb = w.tb AND li.outs = w.o0
                 AND li.bases = w.b0 AND li.diff = pbp_diff(w.diff0)
        ), agg AS (
            SELECT m.playerID, r.yearID, t.teamID, AVG(r.li) AS gmli, COUNT(*)::INTEGER AS relief_apps
            FROM relief r
            JOIN pbp_idmap m ON m.retroID = r.pitcher AND m.yearID = r.yearID
            JOIN pbp_teammap t ON t.yearID = r.yearID AND t.retro_team = r.pitteam
            GROUP BY ALL
        )
        -- 찾은 구원 등판 ÷ Lahman 구원 등판(G − GS). 타석 기록이 일부뿐인 옛 시즌은 비율이 낮다
        SELECT a.playerID, a.yearID, a.teamID, a.gmli, a.relief_apps,
               a.relief_apps / NULLIF(p.G - COALESCE(p.GS, 0), 0)::DOUBLE AS coverage
        FROM agg a JOIN (SELECT playerID, yearID, teamID, SUM(G) AS G, SUM(GS) AS GS FROM pitching GROUP BY ALL) p
             USING (playerID, yearID, teamID);

        -- 경기별 선발 투수 몫: 그 팀의 첫 투수가 잡은 아웃과 팀 수비 아웃 전체.
        -- 아웃 = 플레이 전후 아웃 수 차이(도루 실패·견제사 포함 — 그때 마운드에 있던 투수 몫)
        CREATE OR REPLACE TABLE pbp_game_starters AS
        WITH g AS (
            SELECT yearID, gid, pitteam, ARG_MIN(pitcher, seq) AS sp, SUM(o1 - o0) AS outs
            FROM pbp_plays GROUP BY ALL
        )
        SELECT g.yearID, g.gid, g.pitteam, g.sp,
               SUM(CASE WHEN p.pitcher = g.sp THEN p.o1 - p.o0 ELSE 0 END)::INTEGER AS starter_outs,
               ANY_VALUE(g.outs)::INTEGER AS outs
        FROM g JOIN pbp_plays p ON p.gid = g.gid AND p.pitteam = g.pitteam
        GROUP BY ALL;

        -- 팀 시즌별 합계 (Lahman 팀·리그로)
        CREATE OR REPLACE TABLE pbp_team_starters AS
        SELECT s.yearID, t.teamID, tm.lgID, COUNT(*)::INTEGER AS games,
               SUM(s.starter_outs)::INTEGER AS starter_outs, SUM(s.outs)::INTEGER AS outs
        FROM pbp_game_starters s
        JOIN pbp_teammap t ON t.yearID = s.yearID AND t.retro_team = s.pitteam
        JOIN teams tm ON tm.yearID = s.yearID AND tm.teamID = t.teamID
        GROUP BY ALL;

        -- 경기 결과를 Lahman 팀으로: 홈 = 말 공격 팀, 원정 = 초 공격 팀. 리그는 홈 팀 기준
        CREATE OR REPLACE TABLE pbp_game_results AS
        WITH sides AS (
            SELECT gid, ANY_VALUE(yearID) AS yearID,
                   MAX(CASE WHEN tb = 1 THEN batteam END) AS home_retro,
                   MAX(CASE WHEN tb = 0 THEN batteam END) AS away_retro
            FROM pbp_plays GROUP BY gid
        )
        SELECT s.yearID, s.gid, th.teamID AS home_team, tm.lgID AS home_lg, ta.teamID AS away_team,
               g.final_h, g.final_v
        FROM sides s JOIN pbp_games g USING (gid)
        JOIN pbp_teammap th ON th.yearID = s.yearID AND th.retro_team = s.home_retro
        JOIN pbp_teammap ta ON ta.yearID = s.yearID AND ta.retro_team = s.away_retro
        JOIN teams tm ON tm.yearID = s.yearID AND tm.teamID = th.teamID;

        -- 타자 좌우(그 타석에 선 쪽)별 타격 합계. BABIP 등에 쓴다
        CREATE OR REPLACE TABLE pbp_hand_batting AS
        WITH r AS (
            SELECT yearID, batteam,
                   -- 스위치 타자는 Retrosheet가 'B'로만 적는다(타석의 약 10%) → 투수 반대쪽에 섰다고 본다
                   CASE WHEN bathand = 'B' THEN CASE pithand WHEN 'R' THEN 'L' WHEN 'L' THEN 'R' END ELSE bathand END AS bathand,
                   SUM(pa) AS pa, SUM(ab) AS ab, SUM(h) AS h, SUM(hr) AS hr, SUM(k) AS k, SUM(sf) AS sf
            FROM pbp_plays   -- 정규 시즌만 담겨 있다
            WHERE bathand IN ('L', 'R') OR (bathand = 'B' AND pithand IN ('L', 'R'))
            GROUP BY ALL
        )
        SELECT r.yearID, t.teamID, tm.lgID, r.bathand,
               SUM(r.pa)::INTEGER AS pa, SUM(r.ab)::INTEGER AS ab, SUM(r.h)::INTEGER AS h,
               SUM(r.hr)::INTEGER AS hr, SUM(r.k)::INTEGER AS k, SUM(r.sf)::INTEGER AS sf
        FROM r JOIN pbp_teammap t ON t.yearID = r.yearID AND t.retro_team = r.batteam
        JOIN teams tm ON tm.yearID = r.yearID AND tm.teamID = t.teamID
        GROUP BY ALL;

        -- 시즌 초 타격: 4월까지(3월 경기 포함)와 5월부터의 타수·안타, 5월 안에 채운 첫 45타수의 안타(Efron–Morris 대조용)
        CREATE OR REPLACE TABLE pbp_early_batting AS
        WITH p AS (
            SELECT m.playerID, p.yearID, p.seq, SUBSTR(p.gid, 4, 9) AS d, SUBSTR(p.gid, 8, 2)::INTEGER AS mo, p.h
            FROM pbp_plays p JOIN pbp_idmap m ON m.retroID = p.batter AND m.yearID = p.yearID
            WHERE p.ab = 1
        ), f45 AS (
            SELECT playerID, yearID, SUM(h) AS h45 FROM (
                SELECT playerID, yearID, h, ROW_NUMBER() OVER (PARTITION BY playerID, yearID ORDER BY d, seq) AS i
                FROM p WHERE mo <= 5) WHERE i <= 45
            GROUP BY ALL HAVING COUNT(*) = 45
        ), s AS (
            SELECT playerID, yearID, COUNT(*) FILTER (WHERE mo <= 4) AS ab_apr, COALESCE(SUM(h) FILTER (WHERE mo <= 4), 0) AS h_apr,
                   COUNT(*) FILTER (WHERE mo > 4) AS ab_rest, COALESCE(SUM(h) FILTER (WHERE mo > 4), 0) AS h_rest
            FROM p GROUP BY ALL
        )
        SELECT s.*, f45.h45 FROM s LEFT JOIN f45 USING (playerID, yearID);
    """)


def check(con: duckdb.DuckDBPyConnection) -> bool:
    ok = True
    # 1) 득점 기대값: 주자 많을수록·아웃 적을수록 크다(같은 아웃에서 빈 베이스 < 만루), 연도별 0아웃 무주자 0.3–0.7
    bad_order = con.execute("""
        SELECT COUNT(*) FROM pbp_re a JOIN pbp_re b ON a.yearID = b.yearID AND a.bases = b.bases AND a.outs + 1 = b.outs
        WHERE a.n >= 200 AND b.n >= 200 AND b.re >= a.re""").fetchone()[0]
    lo, hi, years = con.execute("""
        SELECT MIN(re), MAX(re), COUNT(*) FROM pbp_re WHERE outs = 0 AND bases = 0 AND n >= 1000""").fetchone()
    re_ok = bad_order == 0 and 0.3 <= lo and hi <= 0.7
    # 2) 타석 RE24 합 ≈ 0 (연도별): 평균 상태에서 낸 득점이 곧 RE이므로 합은 0 근처여야 한다
    worst = con.execute("""
        SELECT MAX(ABS(re24 / n)) FROM pbp_pa_year WHERE n >= 50000
    """).fetchone()[0] or 0
    # 3) 타자 타석당 RE24 ↔ 우리 wOBA 상관 (같은 '타석의 득점 가치'를 다른 길로 잰 것 — 400타석+ 시즌)
    corr = con.execute("""
        WITH r AS (SELECT playerID, yearID, SUM(re24) AS re24, SUM(pa) AS pa FROM pbp_batting GROUP BY ALL HAVING SUM(pa) >= 400),
        w AS (SELECT playerID, yearID, wOBA FROM batting_plus WHERE scope IN ('stint', 'season_total')
              QUALIFY ROW_NUMBER() OVER (PARTITION BY playerID, yearID ORDER BY CASE scope WHEN 'season_total' THEN 0 ELSE 1 END) = 1)
        SELECT CORR(r.re24 / r.pa, w.wOBA) FROM r JOIN w USING (playerID, yearID) WHERE r.yearID >= 1969""").fetchone()[0]
    # 4) WPA: 경기마다 홈팀 타자 WPA 합 − 원정 타자 WPA 합 ≈ 결과 − 첫 WE (타석 밖 플레이 몫만큼 어긋남) → 리그 전체 평균은 0 근처
    wpa_mean = con.execute("""SELECT SUM(wpa) / SUM(n) FROM pbp_pa_year WHERE yearID >= 1969""").fetchone()[0]
    # 5) 레버리지: 타석 평균 1, 구원 등판 평균은 1 근처(0.8–1.3), 30세이브 이상 투수의 gmLI 중앙값 > 1.4
    li_mean = con.execute("""
        SELECT SUM(li * n) / SUM(n) FROM pbp_li""").fetchone()[0]
    relief_mean, closer_med, coverage = con.execute("""
        WITH g AS (SELECT * FROM pbp_pitcher_gmli WHERE yearID >= 1969)
        SELECT SUM(gmli * relief_apps) / SUM(relief_apps),
               (SELECT MEDIAN(g2.gmli) FROM g g2 JOIN pitching p USING (playerID, yearID, teamID) WHERE p.SV >= 30),
               SUM(relief_apps) / (SELECT SUM(G - COALESCE(GS, 0)) FROM pitching WHERE yearID >= 1969 AND yearID <= (SELECT MAX(yearID) FROM g))
        FROM g""").fetchone()
    li_ok = abs(li_mean - 1) < 0.02 and 0.8 <= relief_mean <= 1.3 and closer_med > 1.4
    # 6) 기준값: 팀-시즌 WPA(타자 + 투수) ≈ (승 − 패) / 2 — Lahman 실제 승패와 대조. 기울기는 타석 밖 플레이 몫(약 3%)만큼 1보다 작다
    team_corr, team_slope, team_err = con.execute("""
        WITH bat AS (SELECT yearID, teamID, SUM(wpa) AS w FROM pbp_batting GROUP BY ALL),
        pit AS (SELECT yearID, teamID, SUM(wpa) AS w FROM pbp_pitching GROUP BY ALL)
        SELECT CORR(b.w + p.w, (t.W - t.L) / 2.0), REGR_SLOPE(b.w + p.w, (t.W - t.L) / 2.0),
               AVG(ABS(b.w + p.w - (t.W - t.L) / 2.0))
        FROM teams t JOIN bat b USING (yearID, teamID) JOIN pit p USING (yearID, teamID)
        WHERE t.yearID >= 1969""").fetchone()
    team_ok = team_corr >= 0.98 and 0.9 <= team_slope <= 1.0 and team_err <= 1.5
    wpa_ok = abs(wpa_mean) < 0.002
    status = re_ok and worst < 0.01 and corr >= 0.9 and wpa_ok and li_ok and coverage >= 0.95 and team_ok
    print(f"  {'✓' if status else '✗'} Retrosheet: RE 0아웃 무주자 {lo:.3f}–{hi:.3f}({years}시즌) · 순서 위반 {bad_order} · "
          f"타석 RE24 합/타석 최대 {worst:.4f} · RE24/타석 ↔ wOBA 상관 {corr:.3f} · WPA 평균 {wpa_mean:+.4f} · "
          f"LI 평균 {li_mean:.3f} · 구원 gmLI 평균 {relief_mean:.2f} · 30세이브+ 중앙값 {closer_med:.2f} · "
          f"구원 등판 찾은 비율(1969–) {coverage:.1%} · 팀 WPA ↔ (승−패)/2 상관 {team_corr:.3f} 기울기 {team_slope:.3f} 오차 {team_err:.2f}승")
    ok &= status
    return ok
