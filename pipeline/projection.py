"""다음 시즌 예측 — 해마다 변하는 실력을 따라가는 상태공간(칼만 필터) 모형. 표준 라이브러리만 쓴다.

    pipeline/.venv/Scripts/python -I pipeline/projection.py --fit     # 모수를 다시 추정해 reference/projection_params.json 에 쓴다 (몇 분, 거의 안 돌린다)

모형 (지표마다 따로)
  실력   θ(t+1) = θ(t) + 나이 변화 d(나이) + N(0, q)          첫 시즌 θ ~ N(m0, p0)
  기록   y(t)   = θ(t) + N(0, r0 + s2 / n)                    n = 그해 기회 수
  나이 변화 d(a) = c0 + c1 × (a − 27)  (a = 옮겨 간 해의 나이)
  θ·y 는 그해 리그 평균과의 차이다. 비율 지표는 asin(√비율)로 바꿔 쓴다 — 이항분포의 흩어짐이 비율 크기와 상관없이 1/(4n)이 된다(s2 = 1/4 고정).
  wRC+·ERA 비율(100 ÷ ERA+)은 이미 리그·구장 보정값이라 100(1.0)과의 차이를 그대로 쓰고 s2 도 추정한다.
모수 추정: {FIT_DEBUT}년 이후 데뷔한 선수의 {FIT_TO}년까지 기록으로 최대우도. 예측 시험은 그 뒤 해로 한다 → 겹치지 않는다.

만드는 표 (analyses/projection_*.sql 이 쓴다)
  proj_next   (role, stat, playerID, yearID, mean, sd, lg)     yearID 시즌을 그 전 해까지의 기록으로 예측한 실력(변환 척도)
  proj_state  (role, stat, playerID, yearID, mean, var)        yearID 시즌까지 본 뒤의 실력
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import time
from collections import defaultdict
from pathlib import Path

import duckdb

PIPELINE_DIR = Path(__file__).resolve().parent
PARAMS_FILE = PIPELINE_DIR / "reference" / "projection_params.json"
FIT_DEBUT = 1985
FIT_TO = 2014
RATE_STATS = {"k", "bb", "hr", "avg", "obp", "babip", "hpa"}     # 이항 비율 (asin√ 변환)
PARAM_NAMES = ["m0", "p0", "q", "r0", "s2", "c0", "c1"]


# ---------------------------------------------------------------- 자료

def load_series(con: duckdb.DuckDBPyConnection) -> dict[tuple[str, str], dict[str, list[tuple]]]:
    """(role, stat) → 선수 → [(연도, 나이, y, n)] 연도순. y 는 변환 척도의 리그 평균과의 차이"""
    out: dict[tuple[str, str], dict[str, list[tuple]]] = defaultdict(lambda: defaultdict(list))
    rows = con.execute("SELECT role, stat, playerID, yearID, age, y, n FROM proj_obs ORDER BY role, stat, playerID, yearID").fetchall()
    for role, stat, pid, year, age, y, n in rows:
        out[(role, stat)][pid].append((year, age, y, n))
    return out


OBS_SQL = """
-- 예측에 쓰는 선수 시즌 관측값 (메이저리그). bayes_ps·bayes_lg 는 analyses/bayes_base.sql
CREATE OR REPLACE TABLE proj_obs AS
WITH hpa AS (      -- 타석당 안타 (통산 안타 추첨용)
    SELECT '타자' AS role, 'hpa' AS stat, a.playerID, a.yearID, a.k, b.n
    FROM bayes_ps a JOIN bayes_ps b USING (role, playerID, yearID)
    WHERE a.role = '타자' AND a.stat = 'avg' AND b.stat = 'bb'
), r AS (
    SELECT * FROM bayes_ps UNION ALL SELECT * FROM hpa
), lg AS (
    SELECT role, stat, yearID, SUM(k) / SUM(n) AS mean FROM r GROUP BY ALL
), u AS (
    SELECT role, stat, playerID, yearID, ASIN(SQRT((k + 0.375) / (n + 0.75))) - ASIN(SQRT(mean)) AS y, n
    FROM r JOIN lg USING (role, stat, yearID)
    UNION ALL
    SELECT '타자', 'wrc', b.playerID, b.yearID, b.wRCplus - 100, p.n
    FROM batting_plus_season b JOIN bayes_ps p ON p.role = '타자' AND p.stat = 'bb' AND p.playerID = b.playerID AND p.yearID = b.yearID
    WHERE b.wRCplus IS NOT NULL
    UNION ALL
    -- ERA 비율 = 조정 평균자책점 ÷ 리그 (1 = 평균, 낮을수록 좋다). ERA+ 가 0·NULL(자책 0)인 시즌은 비율 0
    SELECT '투수', 'era', e.playerID, e.yearID,
           CASE WHEN x.er = 0 THEN 0 ELSE 100.0 / e.ERAplus END - 1, x.outs / 3.0
    FROM pitching_plus_season e
    JOIN (SELECT playerID, yearID, SUM(ER) AS er, SUM(IPouts) AS outs FROM pitching JOIN league_group USING (yearID, lgID)
          WHERE env = 'MLB' GROUP BY ALL) x USING (playerID, yearID)
    WHERE x.outs > 0 AND (x.er = 0 OR e.ERAplus > 0)
)
SELECT u.role, u.stat, u.playerID, u.yearID,
       COALESCE(season_age(p.birthYear, p.birthMonth, p.birthDay, u.yearID), 27) AS age, u.y::DOUBLE AS y, u.n::DOUBLE AS n
FROM u JOIN people p USING (playerID) WHERE u.yearID >= 1950;

CREATE OR REPLACE TABLE proj_lg AS       -- 비율 지표의 리그 평균 (hpa 포함)
SELECT role, stat, yearID, SUM(k) / SUM(n) AS mean FROM (
    SELECT role, stat, yearID, k, n FROM bayes_ps
    UNION ALL
    SELECT '타자', 'hpa', a.yearID, a.k, b.n FROM bayes_ps a JOIN bayes_ps b USING (role, playerID, yearID)
    WHERE a.role = '타자' AND a.stat = 'avg' AND b.stat = 'bb')
GROUP BY ALL;
"""


# ---------------------------------------------------------------- 필터

def drift(par: dict, age0: int, age1: int) -> float:
    """age0 → age1 로 옮겨 갈 때의 나이 변화 합"""
    return sum(par["c0"] + par["c1"] * (a - 27) for a in range(age0 + 1, age1 + 1))


def neg_loglik(series: list[list[tuple]], v: list[float], fixed_s2: float | None) -> float:
    m0, p0, q, r0, c0, c1 = v[0], math.exp(v[1]), math.exp(v[2]), math.exp(v[3]), v[4], v[5]
    s2 = fixed_s2 if fixed_s2 is not None else math.exp(v[6])
    total = 0.0
    log = math.log
    for obs in series:
        m, p = m0, p0
        last = None
        for year, age, y, n in obs:
            if last is not None:
                gap = year - last
                # 나이 변화의 합 (등차수열)
                m += gap * c0 + c1 * (gap * (age - 27) - gap * (gap - 1) / 2)
                p += gap * q
            f = p + r0 + s2 / n
            e = y - m
            total += log(f) + e * e / f
            g = p / f
            m += g * e
            p *= 1 - g
            last = year
    return total / 2


def nelder_mead(f, x0: list[float], step: list[float], iters: int) -> tuple[list[float], float]:
    n = len(x0)
    pts = [x0] + [[x + (step[i] if i == j else 0) for j, x in enumerate(x0)] for i in range(n)]
    sim = sorted(((f(p), p) for p in pts), key=lambda t: t[0])
    for _ in range(iters):
        if sim[-1][0] - sim[0][0] < 1e-3:
            break
        cen = [sum(p[j] for _, p in sim[:-1]) / n for j in range(n)]
        worst = sim[-1][1]
        ref = [2 * c - w for c, w in zip(cen, worst)]
        fr = f(ref)
        if fr < sim[0][0]:
            ex = [3 * c - 2 * w for c, w in zip(cen, worst)]
            fe = f(ex)
            sim[-1] = (fe, ex) if fe < fr else (fr, ref)
        elif fr < sim[-2][0]:
            sim[-1] = (fr, ref)
        else:
            con_ = [(c + w) / 2 for c, w in zip(cen, worst)]
            fc = f(con_)
            if fc < sim[-1][0]:
                sim[-1] = (fc, con_)
            else:
                best = sim[0][1]
                sim = [sim[0]] + [(f(q), q) for q in ([(a + b) / 2 for a, b in zip(best, p)] for _, p in sim[1:])]
        sim.sort(key=lambda t: t[0])
    return sim[0][1], sim[0][0]


def fit_one(args: tuple) -> tuple:
    key, series = args
    stat = key[1]
    fixed = 0.25 if stat in RATE_STATS else None
    ys = [y for obs in series for _, _, y, n in obs if n >= 100]
    var = sum(y * y for y in ys) / len(ys)
    x0 = [0.0, math.log(var), math.log(var / 20), math.log(var / 20), 0.0, 0.0]
    sd = math.sqrt(var)
    step = [sd / 2, 0.7, 0.7, 0.7, sd / 20, sd / 100]
    if fixed is None:
        x0.append(math.log(var * 200))
        step.append(0.7)
    f = lambda v: neg_loglik(series, v, fixed)  # noqa: E731
    x, nll = nelder_mead(f, x0, step, 400)
    x, nll = nelder_mead(f, x, [s / 4 for s in step], 400)      # 다시 시작해 지역 최솟값을 피한다
    par = {"m0": x[0], "p0": math.exp(x[1]), "q": math.exp(x[2]), "r0": math.exp(x[3]),
           "s2": fixed if fixed is not None else math.exp(x[6]), "c0": x[4], "c1": x[5]}
    return key, par, nll, sum(len(o) for o in series)


def fit(con: duckdb.DuckDBPyConnection) -> dict:
    from multiprocessing import Pool
    jobs = []
    for key, players in load_series(con).items():
        series = []
        for obs in players.values():
            if obs[0][0] < FIT_DEBUT:
                continue
            o = [x for x in obs if x[0] <= FIT_TO]
            if o:
                series.append(o)
        jobs.append((key, series))
    out = {}
    with Pool(min(len(jobs), 12)) as pool:
        for key, par, nll, n in pool.imap_unordered(fit_one, jobs):
            out["/".join(key)] = par
            print(f"  {key}  선수 시즌 {n:,}  −로그우도 {nll:.1f}  " + "  ".join(f"{k}={par[k]:.5g}" for k in PARAM_NAMES), flush=True)
    return out


def filter_player(obs: list[tuple], par: dict) -> tuple[list[tuple], list[tuple]]:
    """→ (시즌 직전 예측 [(연도, 평균, 분산)], 시즌 뒤 상태 [(연도, 나이, 평균, 분산)])"""
    m, p = par["m0"], par["p0"]
    prior, post = [], []
    last = None
    for year, age, y, n in obs:
        if last is not None:
            m += drift(par, last[1], last[1] + year - last[0])
            p += (year - last[0]) * par["q"]
        prior.append((year, m, p))
        g = p / (p + par["r0"] + par["s2"] / n)
        m += g * (y - m)
        p *= 1 - g
        post.append((year, age, m, p))
        last = (year, age)
    return prior, post


def build(con: duckdb.DuckDBPyConnection) -> None:
    """proj_obs·proj_lg·proj_param·proj_prior·proj_state 표를 만든다"""
    base = (PIPELINE_DIR / "analyses" / "bayes_base.sql").read_text(encoding="utf-8")
    con.execute(base)
    con.execute(OBS_SQL)
    params = json.loads(PARAMS_FILE.read_text(encoding="utf-8"))["params"]
    pr, st = [], []
    for (role, stat), players in load_series(con).items():
        par = params[f"{role}/{stat}"]
        for pid, obs in players.items():
            prior, post = filter_player(obs, par)
            pr += [(role, stat, pid, y, m, v) for y, m, v in prior]
            st += [(role, stat, pid, y, a, m, v) for y, a, m, v in post]
    _bulk(con, "proj_prior", "role VARCHAR, stat VARCHAR, playerID VARCHAR, yearID INTEGER, mean DOUBLE, var DOUBLE", pr)
    _bulk(con, "proj_state", "role VARCHAR, stat VARCHAR, playerID VARCHAR, yearID INTEGER, age INTEGER, mean DOUBLE, var DOUBLE", st)
    _bulk(con, "proj_param", "role VARCHAR, stat VARCHAR, " + ", ".join(f"{k} DOUBLE" for k in PARAM_NAMES),
          [(*key.split("/"), *(p[k] for k in PARAM_NAMES)) for key, p in params.items()])


def _bulk(con: duckdb.DuckDBPyConnection, table: str, cols: str, rows: list[tuple]) -> None:
    """많은 행 넣기: 임시 CSV로 한 번에 읽는다 (executemany 는 수십만 행에서 몇 분 걸린다)"""
    tmp = PIPELINE_DIR / "build" / f"{table}.tmp.csv"
    with tmp.open("w", encoding="utf-8", newline="\n") as f:
        f.writelines(",".join(repr(x) if isinstance(x, float) else str(x) for x in r) + "\n" for r in rows)
    names = ", ".join(f"'{c.split()[0]}': '{c.split()[1]}'" for c in cols.split(", "))
    con.execute(f"CREATE OR REPLACE TABLE {table} AS SELECT * FROM read_csv('{tmp.as_posix()}', header = false, columns = {{{names}}})")
    tmp.unlink()


def main() -> int:
    ap = argparse.ArgumentParser(description="다음 시즌 예측 모형의 모수 추정")
    ap.add_argument("--fit", action="store_true", required=True)
    ap.parse_args()
    con = duckdb.connect()
    con.execute(f"ATTACH '{(PIPELINE_DIR / 'build' / 'lahman.duckdb').as_posix()}' AS src (READ_ONLY)")
    for t in ("batting", "pitching", "league_group", "war_hitter_stints", "people", "batting_plus_season", "pitching_plus_season"):
        con.execute(f"CREATE TABLE {t} AS SELECT * FROM src.{t}")
    staging = (PIPELINE_DIR / "sql" / "01_staging.sql").read_text(encoding="utf-8")
    i = staging.index("CREATE OR REPLACE MACRO season_age")
    con.execute(staging[i:staging.index(";", i)])
    con.execute((PIPELINE_DIR / "analyses" / "bayes_base.sql").read_text(encoding="utf-8"))
    con.execute(OBS_SQL)
    t0 = time.perf_counter()
    params = fit(con)
    PARAMS_FILE.write_text(json.dumps({
        "comment": f"projection.py --fit 출력. {FIT_DEBUT}년 이후 데뷔 선수의 {FIT_TO}년까지 기록으로 추정(최대우도). 비율 지표는 asin√ 척도, wrc 는 점, era 는 리그 대비 비율",
        "fit_debut": FIT_DEBUT, "fit_to": FIT_TO, "params": dict(sorted(params.items()))}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"→ {PARAMS_FILE.name}  ({time.perf_counter() - t0:.0f}s)")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
