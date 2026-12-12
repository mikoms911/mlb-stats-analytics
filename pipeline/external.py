"""외부 데이터 적재 (fetch_external.py가 받아 둔 data/raw → DuckDB 테이블).

파일이 없으면 해당 테이블을 만들지 않는다. 그 테이블이 필요한 사용자 지표는
정의의 `requires`로 표시해 두고, 틀(metrics.py)이 건너뛴다 — 네트워크 없이도 파이프라인은 돈다.

만드는 테이블
  player_ids   Lahman playerID ↔ MLBAM ID (Lahman People.bbrefID → Chadwick key_bbref → key_mlbam)
  savant_bat   타자 시즌: xwOBA·xBA·xSLG·Savant wOBA·타구 수·평균 타구 속도·강한 타구%·배럴%·스프린트 속도
  savant_pit   투수 시즌(피): xwOBA·xERA·타구 수·평균 타구 속도·강한 타구%·배럴%
  savant_fld   수비 시즌: OAA·FRV(Fielding Run Value, 득점 단위 — WAR 수비 성분)
  savant_arm   투수 시즌 팔 각도(2020~): 0° = 사이드암, 90° = 정 오버핸드, 음수 = 언더핸드 (분석 arm_slot_*)
               + 직구 평균 구속(포심·싱커 중 빠른 쪽, pitch_speed 보드 — 없으면 NULL)

원본 함정
  - Savant CSV는 헤더가 **BOM 바로 뒤에 따옴표로 시작**하고 첫 필드에 쉼표가 있다(\\ufeff"last_name, first_name").
    DuckDB CSV 리더는 BOM 때문에 따옴표를 못 알아봐 필드가 쪼개지고, 구분자·따옴표를 지정해도 방언 감지에서
    실패한다(첫 필드에 쉼표가 없는 frv만 통과). 그래서 Savant 파일은 파이썬 csv 모듈(utf-8-sig)로 읽어
    DuckDB 테이블에 넣는다. 크기가 작아(보드당 수천 행) 속도 문제는 없다
  - 숫자가 따옴표로 감싸여 오기도 한다 → 전부 VARCHAR로 넣고 TRY_CAST
  - 일부 보드(statcast·frv)에는 연도 컬럼이 없다 → 파일 이름(<연도>.csv)에서 꺼낸다
"""

from __future__ import annotations

import csv
from pathlib import Path

import duckdb

APP_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = APP_DIR / "data" / "raw"
LAHMAN_DIR = APP_DIR / "data" / "lahman"
NORM_DIR = APP_DIR / "pipeline" / "build" / "raw_norm"   # 정규화한 Savant CSV (git 제외 폴더)


def _raw_table(con: duckdb.DuckDBPyConnection, board: str, columns: list[str]) -> str | None:
    """data/raw/savant/<board>/<연도>.csv 를 읽어 raw_<board>(year, 컬럼들 VARCHAR) 테이블로.
    파일이 없으면 None. 필요한 컬럼이 빠진 파일이 있으면 예외(형식이 바뀐 것)."""
    files = sorted((RAW_DIR / "savant" / board).glob("*.csv"))
    if not files:
        return None
    # 파이썬 csv로 읽어 필요한 컬럼만, BOM 없는 깨끗한 CSV로 다시 쓴 뒤 DuckDB가 한 번에 읽는다.
    # (처음엔 executemany로 한 행씩 넣었는데 9천 행에 2.3초, 외부 적재 전체가 25초 걸렸다)
    NORM_DIR.mkdir(parents=True, exist_ok=True)
    norm = NORM_DIR / f"{board}.csv"
    with norm.open("w", encoding="utf-8", newline="") as out:
        writer = csv.writer(out)
        writer.writerow(["year", *columns])
        for f in files:
            with f.open(encoding="utf-8-sig", newline="") as fh:   # utf-8-sig: BOM 제거
                reader = csv.DictReader(fh)
                missing = [c for c in columns if c not in (reader.fieldnames or [])]
                if missing:
                    raise ValueError(f"{f.relative_to(APP_DIR)}: 컬럼 없음 {missing} — Savant 형식이 바뀌었을 수 있음")
                for r in reader:
                    writer.writerow([int(f.stem), *[r[c] for c in columns]])
    table = f"raw_{board}"
    types = {"year": "INTEGER", **{c: "VARCHAR" for c in columns}}
    con.execute(f"""
        CREATE OR REPLACE TEMP TABLE {table} AS
        SELECT * FROM read_csv('{norm.as_posix()}', header = true, nullstr = '', columns = {types})""")
    return table


def _glob(*parts: str) -> str | None:
    pattern = RAW_DIR.joinpath(*parts)
    return pattern.as_posix() if list(pattern.parent.glob(pattern.name)) else None


def load(con: duckdb.DuckDBPyConnection, savant: bool = True) -> set[str]:
    """만든 테이블 이름 집합을 돌려준다.
    savant=False(공개판)면 data/raw를 전혀 읽지 않고 같은 스키마의 빈 테이블만 둔다."""
    made: set[str] = set()
    if not savant:
        _placeholders(con, made)
        return made

    # Chadwick register: BOM 없는 큰 파일(66MB) → DuckDB로 바로 읽는다
    chadwick = _glob("chadwick", "people-*.csv")
    if chadwick:
        con.execute(f"""
            CREATE OR REPLACE TABLE player_ids AS
            WITH reg AS (
                SELECT key_bbref, TRY_CAST(key_mlbam AS INTEGER) AS mlbam
                FROM read_csv('{chadwick}', header = true, all_varchar = true, union_by_name = true, nullstr = '')
                WHERE key_bbref IS NOT NULL AND key_mlbam IS NOT NULL
            ), people AS (
                SELECT playerID, bbrefID
                FROM read_csv('{(LAHMAN_DIR / "People.csv").as_posix()}', header = true, all_varchar = true, nullstr = '')
                WHERE bbrefID IS NOT NULL
            )
            SELECT p.playerID, r.mlbam
            FROM people p JOIN reg r ON r.key_bbref = p.bbrefID
            WHERE r.mlbam IS NOT NULL
            -- 한쪽이 여러 개로 매핑되는 쌍은 버린다 (잘못 붙느니 비우는 편이 낫다)
            QUALIFY COUNT(*) OVER (PARTITION BY p.playerID) = 1
                AND COUNT(*) OVER (PARTITION BY r.mlbam) = 1
        """)
        made.add("player_ids")

    xb = _raw_table(con, "xstats_bat", ["player_id", "pa", "est_woba", "est_ba", "est_slg", "woba"])
    eb = _raw_table(con, "ev_bat", ["player_id", "attempts", "avg_hit_speed", "ev95percent", "brl_percent"])
    sp = _raw_table(con, "sprint", ["player_id", "sprint_speed", "competitive_runs"])
    if xb and eb:
        sprint_src = sp or "(SELECT NULL::INTEGER AS year, NULL AS player_id, NULL AS sprint_speed, NULL AS competitive_runs WHERE false)"
        con.execute(f"""
            CREATE OR REPLACE TABLE savant_bat AS
            WITH x AS (
                SELECT TRY_CAST(player_id AS INTEGER) AS mlbam, year,
                       TRY_CAST(pa AS INTEGER) AS sv_pa, TRY_CAST(est_woba AS DOUBLE) AS xwoba,
                       TRY_CAST(est_ba AS DOUBLE) AS xba, TRY_CAST(est_slg AS DOUBLE) AS xslg,
                       TRY_CAST(woba AS DOUBLE) AS sv_woba
                FROM {xb}
            ), e AS (
                SELECT TRY_CAST(player_id AS INTEGER) AS mlbam, year,
                       TRY_CAST(attempts AS INTEGER) AS bbe, TRY_CAST(avg_hit_speed AS DOUBLE) AS avg_ev,
                       TRY_CAST(ev95percent AS DOUBLE) / 100 AS hardhit_pct,
                       TRY_CAST(brl_percent AS DOUBLE) / 100 AS barrel_pct
                FROM {eb}
            ), s AS (
                SELECT TRY_CAST(player_id AS INTEGER) AS mlbam, year,
                       TRY_CAST(sprint_speed AS DOUBLE) AS sprint,
                       TRY_CAST(competitive_runs AS INTEGER) AS sprint_runs
                FROM {sprint_src}
            )
            SELECT * FROM x FULL JOIN e USING (mlbam, year) LEFT JOIN s USING (mlbam, year)
        """)
        made.add("savant_bat")

    xp = _raw_table(con, "xstats_pit", ["player_id", "pa", "est_woba", "xera", "woba"])
    ep = _raw_table(con, "ev_pit", ["player_id", "attempts", "avg_hit_speed", "ev95percent", "brl_percent"])
    if xp and ep:
        con.execute(f"""
            CREATE OR REPLACE TABLE savant_pit AS
            WITH x AS (
                SELECT TRY_CAST(player_id AS INTEGER) AS mlbam, year,
                       TRY_CAST(pa AS INTEGER) AS sv_pa, TRY_CAST(est_woba AS DOUBLE) AS xwoba,
                       TRY_CAST(xera AS DOUBLE) AS xera, TRY_CAST(woba AS DOUBLE) AS sv_woba
                FROM {xp}
            ), e AS (
                SELECT TRY_CAST(player_id AS INTEGER) AS mlbam, year,
                       TRY_CAST(attempts AS INTEGER) AS bbe, TRY_CAST(avg_hit_speed AS DOUBLE) AS avg_ev,
                       TRY_CAST(ev95percent AS DOUBLE) / 100 AS hardhit_pct,
                       TRY_CAST(brl_percent AS DOUBLE) / 100 AS barrel_pct
                FROM {ep}
            )
            SELECT * FROM x FULL JOIN e USING (mlbam, year)
        """)
        made.add("savant_pit")

    arm = _raw_table(con, "arm_angle", ["pitcher", "pitch_hand", "n_pitches", "ball_angle"])
    speed = _raw_table(con, "pitch_speed", ["pitcher", "ff_avg_speed", "si_avg_speed"])
    if arm:
        speed_sql = (f"""SELECT TRY_CAST(pitcher AS INTEGER) AS mlbam, year,
                                GREATEST(TRY_CAST(ff_avg_speed AS DOUBLE), TRY_CAST(si_avg_speed AS DOUBLE)) AS fb_velo
                         FROM {speed}""" if speed else
                     "SELECT NULL::INTEGER AS mlbam, NULL::INTEGER AS year, NULL::DOUBLE AS fb_velo WHERE false")
        con.execute(f"""
            CREATE OR REPLACE TABLE savant_arm AS
            WITH a AS (
                SELECT TRY_CAST(pitcher AS INTEGER) AS mlbam, year, pitch_hand AS throws,
                       TRY_CAST(n_pitches AS INTEGER) AS n_pitches, TRY_CAST(ball_angle AS DOUBLE) AS arm_angle
                FROM {arm}
            ), v AS ({speed_sql})
            SELECT a.*, v.fb_velo FROM a LEFT JOIN v USING (mlbam, year)
        """)
        made.add("savant_arm")

    frv = _raw_table(con, "frv", ["id", "total_runs"])
    oaa = _raw_table(con, "oaa", ["player_id", "outs_above_average"])
    if frv:
        oaa_src = oaa or "(SELECT NULL::INTEGER AS year, NULL AS player_id, NULL AS outs_above_average WHERE false)"
        con.execute(f"""
            CREATE OR REPLACE TABLE savant_fld AS
            SELECT * FROM (
                SELECT TRY_CAST(id AS INTEGER) AS mlbam, year, TRY_CAST(total_runs AS DOUBLE) AS frv
                FROM {frv}
            ) f FULL JOIN (
                SELECT TRY_CAST(player_id AS INTEGER) AS mlbam, year,
                       TRY_CAST(outs_above_average AS INTEGER) AS oaa
                FROM {oaa_src}
            ) o USING (mlbam, year)
        """)
        made.add("savant_fld")

    _placeholders(con, made)
    return made


def _placeholders(con: duckdb.DuckDBPyConnection, made: set[str]) -> None:
    # 파일이 없을 때도 같은 스키마의 빈 테이블을 둔다. WAR처럼 '있으면 쓰고 없으면 0'인 지표가
    # 테이블 존재 여부와 상관없이 같은 SQL로 돌게 하기 위함. 실제로 데이터가 있는지는 made로 판단한다
    placeholders = {
        "player_ids": "playerID VARCHAR, mlbam INTEGER",
        "savant_bat": ("mlbam INTEGER, year INTEGER, sv_pa INTEGER, xwoba DOUBLE, xba DOUBLE, xslg DOUBLE, "
                       "sv_woba DOUBLE, bbe INTEGER, avg_ev DOUBLE, hardhit_pct DOUBLE, barrel_pct DOUBLE, "
                       "sprint DOUBLE, sprint_runs INTEGER"),
        "savant_pit": ("mlbam INTEGER, year INTEGER, sv_pa INTEGER, xwoba DOUBLE, xera DOUBLE, sv_woba DOUBLE, "
                       "bbe INTEGER, avg_ev DOUBLE, hardhit_pct DOUBLE, barrel_pct DOUBLE"),
        "savant_fld": "mlbam INTEGER, year INTEGER, frv DOUBLE, oaa INTEGER",
        "savant_arm": "mlbam INTEGER, year INTEGER, throws VARCHAR, n_pitches INTEGER, arm_angle DOUBLE, fb_velo DOUBLE",
    }
    for table, schema in placeholders.items():
        if table not in made:
            con.execute(f"CREATE OR REPLACE TABLE {table} ({schema})")


def check(con: duckdb.DuckDBPyConnection, made: set[str]) -> bool:
    """매핑이 제대로 됐는지 — 잘못 붙으면 값은 그럴듯해 보여도 전부 남의 기록이 된다."""
    if not made:
        print("  · 외부 데이터 없음 (fetch_external.py 미실행) — Savant 지표는 건너뜀")
        return True
    if "player_ids" not in made:
        print("  ✗ Chadwick ID 매핑이 없어 Savant 데이터를 Lahman 선수에 붙일 수 없음")
        return False
    ok = True

    if "savant_bat" in made:
        # 1) 매핑률: Savant 100타석 이상 타자 중 Lahman 선수로 붙는 비율
        cov = con.execute("""
            SELECT AVG((i.playerID IS NOT NULL)::INTEGER) FROM savant_bat s
            LEFT JOIN player_ids i USING (mlbam) WHERE s.sv_pa >= 100""").fetchone()[0]
        # 2) 같은 선수인지: Savant가 계산한 wOBA와 우리가 Lahman으로 계산한 wOBA의 상관·평균 차
        #    매핑이 어긋나면 상관이 무너진다. 가중치 방식 차이로 수준 차는 조금 있다
        corr, diff, n = con.execute("""
            WITH ours AS (
                SELECT playerID, yearID AS year, wOBA FROM batting_plus
                WHERE scope IN ('stint', 'season_total', 'season_all')
                QUALIFY ROW_NUMBER() OVER (PARTITION BY playerID, yearID
                    ORDER BY CASE scope WHEN 'season_all' THEN 0 WHEN 'season_total' THEN 1 ELSE 2 END) = 1
            )
            SELECT CORR(s.sv_woba, o.wOBA), AVG(ABS(s.sv_woba - o.wOBA)), COUNT(*)
            FROM savant_bat s JOIN player_ids i USING (mlbam)
            JOIN ours o ON o.playerID = i.playerID AND o.year = s.year
            WHERE s.sv_pa >= 300""").fetchone()
        status = cov >= 0.97 and corr is not None and corr >= 0.97 and diff <= 0.012
        mark = "✓" if status else "✗"
        print(f"  {mark} Savant 타자 매핑: 100타석+ 매핑률 {cov:.1%} · Savant wOBA ↔ 우리 wOBA "
              f"상관 {corr:.3f} · 평균 차 {diff:.4f} ({n:,}시즌)")
        ok &= status

    if "savant_pit" in made:
        cov = con.execute("""
            SELECT AVG((i.playerID IS NOT NULL)::INTEGER) FROM savant_pit s
            LEFT JOIN player_ids i USING (mlbam) WHERE s.sv_pa >= 100""").fetchone()[0]
        status = cov >= 0.97
        print(f"  {'✓' if status else '✗'} Savant 투수 매핑: 상대 100타석+ 매핑률 {cov:.1%}")
        ok &= status

    if "savant_arm" in made:
        cov = con.execute("""
            SELECT AVG((i.playerID IS NOT NULL)::INTEGER) FROM savant_arm s
            LEFT JOIN player_ids i USING (mlbam) WHERE s.n_pitches >= 300""").fetchone()[0]
        status = cov >= 0.97
        print(f"  {'✓' if status else '✗'} Savant 팔 각도 매핑: 300구+ 매핑률 {cov:.1%}")
        ok &= status

    if "savant_fld" in made:
        cov = con.execute("""
            SELECT AVG((i.playerID IS NOT NULL)::INTEGER) FROM savant_fld s
            LEFT JOIN player_ids i USING (mlbam) WHERE s.frv IS NOT NULL""").fetchone()[0]
        status = cov >= 0.97
        print(f"  {'✓' if status else '✗'} Savant 수비 매핑: FRV 매핑률 {cov:.1%}")
        ok &= status
    return ok
