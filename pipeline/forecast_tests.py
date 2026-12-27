"""보관한 예측 모형을 다른 자료로 시험한다 — 포스트시즌 · 1950년 전 경기와 선수 · 일본·한국 리그 · 묵힌 계수.

    pipeline/.venv/Scripts/python -I pipeline/forecast_tests.py            # 모두 (약 2분) → 화면 출력 + reference/forecast_extra_tests.csv
    pipeline/.venv/Scripts/python -I pipeline/forecast_tests.py --only npb # 하나만: post · old_games · old_players · npb · kbo · stale (파일은 안 쓴다)

모형은 models/forecast_v1 을 그대로 꺼내 쓴다. 무엇을 왜 시험하는지와 통과 기준은 docs/forecast.md '다른 자료로 시험' — 돌리기 전에 적었다.
KBO 자료는 로컬 열람판에만 있다(재배포 금지) → 화면에만 출력하고 결과 파일에는 넣지 않는다.
"""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path
from types import ModuleType

import duckdb
import numpy as np

PIPELINE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(PIPELINE_DIR))
import forecast_model as fm  # noqa: E402
import projection  # noqa: E402

RESULT = PIPELINE_DIR / "reference" / "forecast_extra_tests.csv"
COLS = ["test", "task", "part", "first", "last", "n", "err_naive", "err_rival", "err_ours", "gain", "gain_lo", "gain_hi", "years_won", "years", "cover80", "rival"]
WAR = (1942, 1946)
LAGS = (0, 5, 10, 20, 30)


class Rewrite:
    """보관한 코드의 SQL 조건 하나만 바꿔 부르는 연결 — 코드 사본을 고치지 않고 다른 경기를 읽힌다"""

    def __init__(self, con: duckdb.DuckDBPyConnection, old: str, new: str):
        self.con, self.old, self.new, self.used = con, old, new, 0

    def execute(self, sql: str, *a):
        self.used += self.old in sql
        return self.con.execute(sql.replace(self.old, self.new), *a)


def compare(test: str, task: str, part: str, rival: str, year: np.ndarray, w: np.ndarray, errs: tuple, squared: bool, inside: np.ndarray | None = None) -> dict:
    """성적표(forecast.board_table)와 같은 채점: 가중 평균 오차, 흔한 방법보다 줄인 비율과 해 단위 재추출 구간"""
    year, w = year.astype(int), w.astype(float)
    by = [np.bincount(year, w * e) for e in errs]
    wy = np.bincount(year, w)
    on = np.flatnonzero(wy)
    err = [b.sum() / wy.sum() for b in by]
    pick = np.random.default_rng(20261226).integers(0, len(on), (4000, len(on)))
    gain = 1 - by[2][on][pick].sum(1) / by[1][on][pick].sum(1)
    size = np.sqrt if squared else (lambda v: v)
    row = {"test": test, "task": task, "part": part, "first": int(on[0]), "last": int(on[-1]), "n": len(year), "err_naive": size(err[0]), "err_rival": size(err[1]), "err_ours": size(err[2]),
           "gain": 1 - err[2] / err[1], "gain_lo": np.quantile(gain, 0.025), "gain_hi": np.quantile(gain, 0.975), "years_won": int((by[2][on] < by[1][on]).sum()), "years": len(on),
           "cover80": np.nanmean(inside) if inside is not None else None, "rival": rival}
    cover = f" · 80% 범위 {row['cover80']:.0%}" if inside is not None else ""
    print(f"  {'✓' if row['gain'] > 0 else '✗'} {task:5s} {part:12s} {row['first']}–{row['last']} {row['n']:>7,}건  단순 {row['err_naive']:.2f} · {rival} {row['err_rival']:.2f} · 우리 {row['err_ours']:.2f}"
          f"   줄인 오차 {row['gain']:+.1%} ({row['gain_lo']:+.1%} ~ {row['gain_hi']:+.1%}) · {row['years_won']}/{row['years']}해{cover}")
    return row


# ---------------------------------------------------------------- 경기

def games(m: ModuleType, where: str, first: int, teams: str = "TRUE") -> tuple[duckdb.DuckDBPyConnection, dict, dict, dict]:
    """조건에 맞는 경기를 읽어 재료를 만든다"""
    con = fm.connect(("pbp_teammap", "teams"))
    con.execute(f"DELETE FROM teams WHERE NOT ({teams})")
    keep, m.FIRST_YEAR = m.FIRST_YEAR, first
    try:
        r = Rewrite(con, "WHERE gametype = 'regular'", f"WHERE {where}")
        g, bat, pit = m.load_games(r)
        assert r.used == 1, "보관한 코드에서 경기 조건을 찾지 못했습니다"
    finally:
        m.FIRST_YEAR = keep
    f = m.build_features(g, bat, pit)
    return con, g, f, m.game_columns(f)


def score_games(m: ModuleType, test: str, part: str, g: dict, pick: np.ndarray, home: np.ndarray, elo: np.ndarray, ours: np.ndarray) -> dict:
    win = (g["rh"] > g["rv"]).astype(float)[pick]
    p = [x[pick] for x in (home, elo, ours)]
    hit = [((x > 0.5) == (win == 1)).mean() for x in p]
    loss = [m.log_loss(x, win) * 1000 for x in p]
    row = compare(test, "game", part, "Elo", g["y"][pick], np.ones(pick.sum()), tuple(loss), False)
    gap = loss[1] - loss[2]
    print(f"          적중률 {hit[0]:.1%} · {hit[1]:.1%} · {hit[2]:.1%}   Elo와의 차이 {gap.mean():.1f} (경기 단위 표준오차 {gap.std() / np.sqrt(len(gap)):.1f})")
    return row


def test_post(m: ModuleType, model: dict) -> list[dict]:
    print("\n[가. 포스트시즌] 계수는 해마다 그 전 30년 정규 시즌으로")
    con, g, _, cols = games(m, "(gametype = 'regular' OR (gametype IN ('wildcard', 'divisionseries', 'lcs', 'worldseries') AND SUBSTR(gid, 4, 4)::INTEGER >= 1950))", m.FIRST_YEAR)
    kind = dict(con.execute(f"SELECT DISTINCT gid, gametype FROM read_parquet('{(m.PLAYS_DIR / '*.parquet').as_posix()}', union_by_name = true) WHERE gametype <> 'regular'").fetchall())
    type_ = np.array([kind.get(i, "") for i in g["gid"]])
    # 학습에는 정규 시즌만: 포스트시즌 경기를 무승부처럼 표시하면 game_fit 이 건너뛴다
    train = {**g, "rh": np.where(type_ == "", g["rh"], 0), "rv": np.where(type_ == "", g["rv"], 0)}
    p = np.full((3, len(g["y"])), np.nan)
    for year in range(1965, int(g["y"].max()) + 1):
        at = g["y"] == year
        for i, c in enumerate(({}, {"elo": cols["elo"]}, cols)):
            fit = fm.game_fit(m, c, train, year)
            p[i, at] = fm.game_prob(fit, c)[at] if c else 1 / (1 + np.exp(-fit["home"]))
    ok = (g["y"] >= 1965) & (g["rh"] != g["rv"])
    rows = [score_games(m, "post", "전체", g, ok & (type_ != ""), *p)]
    for part, names in (("월드시리즈", ["worldseries"]), ("그 앞 시리즈", ["wildcard", "divisionseries", "lcs"])):
        rows.append(score_games(m, "post", part, g, ok & np.isin(type_, names), *p))
    rows.append(score_games(m, "post", "같은 틀 정규 시즌", g, ok & (type_ == ""), *p))
    return rows


def test_old_games(m: ModuleType, model: dict) -> list[dict]:
    print("\n[나. 옛날 경기] v1 고정 계수, 평가는 1908년부터 쌓는다")
    _, g, _, cols = games(m, "gametype = 'regular' AND SUBSTR(gid, 4, 4)::INTEGER < 1950", 1908, "lgID IN ('AL', 'NL', 'FL')")
    fit = model["game"]
    home = np.full(len(g["y"]), 1 / (1 + np.exp(-fit["home_only"]["home"])))
    elo, ours = fm.game_prob(fit["elo"], cols), fm.game_prob(fit["ours"], cols)
    ok = (g["y"] >= 1913) & (g["rh"] != g["rv"])
    rows = [score_games(m, "old_games", "전체", g, ok, home, elo, ours)]
    for part, a, b in (("1913–1919", 1913, 1919), ("1920–1941", 1920, 1941), ("1942–1949", 1942, 1949)):
        rows.append(score_games(m, "old_games", part, g, ok & (g["y"] >= a) & (g["y"] <= b), home, elo, ours))
    top = np.maximum(ours, 1 - ours)
    won = np.where(ours >= 0.5, g["rh"] > g["rv"], g["rh"] < g["rv"])
    for a in range(50, 75, 5):
        b = ok & (top >= a / 100) & (top < (a + 5) / 100 if a < 70 else True)
        print(f"          눈금 {a}%{'–' + str(a + 5) + '%' if a < 70 else ' 이상'}: {b.sum():,}경기 예측 {top[b].mean():.1%} → 실제 {won[b].mean():.1%}")
    return rows


# ---------------------------------------------------------------- 선수

def observations(db: Path, env: str, first: int, last: int) -> duckdb.DuckDBPyConnection:
    """그 리그의 proj_obs (선수 시즌별 리그 대비 값). 식은 MLB 와 같은 것(bayes_base.sql · projection.OBS_SQL)을 쓰고 리그와 시작 해만 바꾼다"""
    con = fm.connect(("batting", "pitching", "people", "teams", "league_group", "pitcher_batting_stints", "batting_plus_season", "pitching_plus_season"), db)
    con.execute("CREATE TABLE war_hitter_stints AS SELECT playerID, yearID, stint FROM batting ANTI JOIN pitcher_batting_stints USING (playerID, yearID, stint)")
    staging = (PIPELINE_DIR / "sql" / "01_staging.sql").read_text(encoding="utf-8")
    i = staging.index("CREATE OR REPLACE MACRO season_age")
    con.execute(staging[i:staging.index(";", i) + 1])
    base = (PIPELINE_DIR / "analyses" / "bayes_base.sql").read_text(encoding="utf-8")
    base = base[: base.index("CREATE OR REPLACE TABLE bayes_prior")]                     # 사전 표본 크기는 2000–2014년 MLB 용이라 쓰지 않는다
    for sql, old, new in ((base, "g.env = 'MLB'", f"g.env = '{env}'"), (projection.OBS_SQL, "u.yearID >= 1950", f"u.yearID >= {first}")):
        assert old in sql
        con.execute(sql.replace(old, new).replace("env = 'MLB'", f"env = '{env}'"))
    con.execute(f"DELETE FROM proj_obs WHERE yearID > {last}")
    return con


def score_players(m: ModuleType, model: dict, test: str, con: duckdb.DuckDBPyConnection, y0: int, first: int, last: int, war: bool = False) -> list[dict]:
    rows = []
    for role, tasks, scale, regular in (("타자", ("bat", "pa"), 1, 300), ("투수", ("pit", "ip"), 100, 70)):
        spec, fit = m.PLAYER[role], model["player"][role]
        d = fm.panel(m, con, role, y0, last)
        r = fm.rate_rows(m, d, first)
        use, act, n = fm.rate_use(m, role, fit["rate"], r), spec["level"] + r["y"][:, 0], r["n"][:, 0]
        k = (n > 0) & np.isfinite(use["prev"]) & (r["T"] <= last)
        inside = np.where(n[k] >= regular, np.abs(act - use["exp"])[k] <= use["half80"][k], np.nan)
        errs = tuple(((act[k] - e) * scale) ** 2 for e in (spec["level"], use["marcel"][k], use["exp"][k]))
        rows.append(compare(test, tasks[0], "전체", "마르셀", r["T"][k], n[k], errs, True, inside))
        # 더 센 상대(결과를 본 뒤에 더한 확인): 마르셀의 평균 치우침을 미리 안다고 치고 빼 준다 — 다른 리그에서는 나이 보정 때문에 높게 치우친다
        bias = ((use["marcel"] - act)[k] * n[k]).sum() / n[k].sum()
        rows.append(compare(test, tasks[0], "더 센 상대", "치우침 뺀 마르셀", r["T"][k], n[k], (errs[0], ((act[k] - use["marcel"][k] + bias) * scale) ** 2, errs[2]), True))

        t = fm.time_rows(m, d, y0 + 1)
        k = (t["T"] >= first) & (t["T"] <= last)
        name = "prev" if role == "타자" else "marcel"
        label, exp = "작년 그대로" if role == "타자" else "마르셀", fm.time_use(fit["time"], t)

        # 더 센 상대: 그 리그의 지난 해들로 맞춘 직선 (1·2·3년 전 출전 → 올해). 리그 사정을 아는 단순한 방법이다
        line = np.full(len(t["T"]), np.nan)
        L = np.column_stack([np.ones(len(t["T"])), t["X"][:, 1:4]])
        for y in range(first, last + 1):
            line[t["T"] == y] = L[t["T"] == y] @ np.linalg.lstsq(L[t["T"] < y], t["act"][t["T"] < y], rcond=None)[0]

        def time_errors(at: np.ndarray, other: np.ndarray) -> tuple:
            act, y = t["act"][at], t["T"][at]
            s, c = np.bincount(y, act), np.bincount(y)
            so_far = np.array([s[:v].sum() / c[:v].sum() if c[:v].sum() else act.mean() for v in range(len(c))])[y]
            return tuple((act - e) ** 2 for e in (so_far, other[at], exp[at]))

        if war:
            quiet = k & ~((t["T"] >= WAR[0]) & (t["T"] <= WAR[1]))
            rows.append(compare(test, tasks[1], "전쟁 기간 제외", label, t["T"][quiet], np.ones(quiet.sum()), time_errors(quiet, t[name]), True))
        rows.append(compare(test, tasks[1], "전체", label, t["T"][k], np.ones(k.sum()), time_errors(k, t[name]), True))
        rows.append(compare(test, tasks[1], "더 센 상대", "그 리그에서 맞춘 직선", t["T"][k], np.ones(k.sum()), time_errors(k, line), True))
        print(f"          출전: 실제 평균 {t['act'][k].mean():.0f} · 우리 예측 평균 {exp[k].mean():.0f} · {label} 평균 {t[name][k].mean():.0f}")
    return rows


def test_old_players(m: ModuleType, model: dict) -> list[dict]:
    print("\n[다. 옛날 선수] v1 고정 계수, 1924–1953년")
    return score_players(m, model, "old_players", observations(fm.DB_FILE, "MLB", 1920, 1953), 1920, 1924, 1953, war=True)


def test_npb(m: ModuleType, model: dict) -> list[dict]:
    print("\n[라. 일본] v1 고정 계수, NPB 1955–2025년")
    return score_players(m, model, "npb", observations(fm.DB_FILE.with_name("npb.duckdb"), "NPB", 1936, 2025), 1936, 1955, 2025)


def test_kbo(m: ModuleType, model: dict) -> list[dict]:
    db = fm.DB_FILE.with_name("kbo.duckdb")
    print("\n[마. 한국] v1 고정 계수, KBO 2017–2026년")
    if not db.is_file():
        print("  KBO 자료가 없어 건너뜁니다 (로컬 전용)")
        return []
    return score_players(m, model, "kbo", observations(db, "KBO", 2014, 2026), 2014, 2017, 2026)


# ---------------------------------------------------------------- 묵힌 계수

def test_stale(m: ModuleType, model: dict) -> list[dict]:
    print("\n[바. 묵힌 계수] 0 = 해마다 다시 맞춤")
    rows = []
    con, g, _, cols = games(m, "gametype = 'regular'", m.FIRST_YEAR)
    last, tie, win = int(g["y"].max()), g["rh"] == g["rv"], (g["rh"] > g["rv"]).astype(float)
    fits = {y: fm.game_fit(m, cols, g, y) for y in range(1965, last + 1)}
    elo = {y: fm.game_fit(m, {"elo": cols["elo"]}, g, y) for y in range(1995, last + 1)}
    home = {y: fm.game_fit(m, {}, g, y)["home"] for y in range(1995, last + 1)}
    k = (g["y"] >= 1995) & ~tie

    def by_year(f) -> np.ndarray:
        out = np.full(len(g["y"]), np.nan)
        for y in range(1995, last + 1):
            at = g["y"] == y
            out[at] = f(y, at)
        return m.log_loss(out[k], win[k]) * 1000

    part = lambda x, at: {c: v[at] for c, v in x.items()}  # noqa: E731
    e0 = by_year(lambda y, at: 1 / (1 + np.exp(-home[y])))
    e1 = by_year(lambda y, at: fm.game_prob(elo[y], part({"elo": cols["elo"]}, at)))
    for lag in LAGS:
        rows.append(compare("stale", "game", str(lag), "Elo", g["y"][k], np.ones(k.sum()), (e0, e1, by_year(lambda y, at: fm.game_prob(fits[y - lag], part(cols, at)))), False))  # noqa: B023

    con = fm.connect(("teams", "people", "proj_obs"))
    for role, tasks, scale in (("타자", ("bat", "pa"), 1), ("투수", ("pit", "ip"), 100)):
        spec = m.PLAYER[role]
        d = fm.panel(m, con, role, m.Y0, last)
        r, t = fm.rate_rows(m, d, 1954), fm.time_rows(m, d, 1954)
        fits, act, n = fm.rate_fit(m, role, r, last), spec["level"] + r["y"][:, 0], r["n"][:, 0]
        k, kt = (n > 0) & (r["nn"][:, 0, 0] > 0) & (r["T"] >= 2000) & (r["T"] <= last), (t["T"] >= 2000) & (t["T"] <= last)
        name = "prev" if role == "타자" else "marcel"
        for lag in LAGS:
            exp, pt = np.full(len(r["T"]), np.nan), np.full(len(t["T"]), np.nan)
            for y in range(2000, last + 1):
                use = fm.rate_use(m, role, fits[y - lag], r)
                exp[r["T"] == y], marcel = use["exp"][r["T"] == y], use["marcel"]
                pt[t["T"] == y] = fm.time_use(fm.time_fit(t, y - lag), t)[t["T"] == y]
            rows.append(compare("stale", tasks[0], str(lag), "마르셀", r["T"][k], n[k], tuple(((act[k] - e) * scale) ** 2 for e in (spec["level"], marcel[k], exp[k])), True))
            rows.append(compare("stale", tasks[1], str(lag), "작년 그대로" if role == "타자" else "마르셀", t["T"][kt], np.ones(kt.sum()),
                                tuple((t["act"][kt] - e) ** 2 for e in (t["act"][kt].mean(), t[name][kt], pt[kt])), True))
    print("\n  흔한 방법보다 나아진 몫을 얼마나 잃나 (해마다 다시 맞춘 것 = 100%)")
    for task in ("game", "bat", "pa", "pit", "ip"):
        g0 = next(r["gain"] for r in rows if r["task"] == task and r["part"] == "0")
        print(f"    {task:5s} " + " · ".join(f"{r['part']}년 {r['gain'] / g0:.0%}" for r in rows if r["task"] == task))
    return rows


TESTS = {"post": test_post, "old_games": test_old_games, "old_players": test_old_players, "npb": test_npb, "kbo": test_kbo, "stale": test_stale}


def main() -> int:
    ap = argparse.ArgumentParser(description="보관한 예측 모형을 다른 자료로 시험")
    ap.add_argument("--only", choices=TESTS)
    ap.add_argument("--model", default="v1")
    a = ap.parse_args()
    m, model = fm.load(a.model)
    if a.only:
        TESTS[a.only](m, model)
        return 0
    rows = [r for f in TESTS.values() for r in f(m, model)]
    with RESULT.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(COLS)
        w.writerows([[f"{r[c]:.6g}" if isinstance(r[c], float) else "" if r[c] is None else r[c] for c in COLS] for r in rows if r["test"] != "kbo"])     # KBO 는 로컬 전용
    print(f"\n  → {RESULT.relative_to(PIPELINE_DIR.parent).as_posix()}")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
