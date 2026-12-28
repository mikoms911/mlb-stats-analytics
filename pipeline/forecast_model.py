"""예측 모형 보관소 — 지금 모형을 파일로 고정하고, 나중에 시험할 때 그대로 꺼내 쓴다.

    pipeline/.venv/Scripts/python -I pipeline/forecast_model.py --save v1     # 지금 모형을 pipeline/models/ 에 보관 (이미 있으면 거부)
    pipeline/.venv/Scripts/python -I pipeline/forecast_model.py --check       # 보관본이 원래 예측을 그대로 내는지 확인
    pipeline/.venv/Scripts/python -I pipeline/forecast_model.py --score       # 봉인해 둔 선수 예측을 실제 기록으로 채점 (Lahman 새 판을 넣고 run.py 를 돌린 뒤)

보관하는 것 (pipeline/models/)
  forecast_v1.py            재료 계산까지 담긴 코드 사본. forecast.py 를 고쳐도 이 파일은 고치지 않는다
  forecast_v1.json          설정값과 맞춰 둔 계수 (2025년까지로 학습). 코드 없이 읽어도 무엇을 얼마나 보는지 알 수 있다
  forecast_v1_players.csv   2026년 선수 예측 봉인본. Lahman 이 옛 기록을 고쳐 다시 내도 예측이 흔들리지 않는다
  forecast_v2.*             2026-12-28. 선수 출전만 바꾼 모형(뛸 확률 × 뛴다면 얼마나, 쓰임새 재료). 나머지는 v1 과 같다

    module, model = forecast_model.load("v1")      # 코드 사본(모듈)과 계수
    p = game_prob(model["game"]["ours"], module.game_columns(module.build_features(*module.load_games(con))))

계수를 두 벌로 쓸 수 있다: 보관한 계수를 그대로 쓰거나(계수 고정), 코드 사본으로 해마다 다시 맞추거나(원래 규칙). 차이는 forecast_tests.py 의 '묵힌 계수' 시험.
"""

from __future__ import annotations

import argparse
import csv
import datetime
import hashlib
import importlib.util
import json
import sys
from pathlib import Path
from types import ModuleType

import duckdb
import numpy as np

PIPELINE_DIR = Path(__file__).resolve().parent
MODEL_DIR = PIPELINE_DIR / "models"
DB_FILE = PIPELINE_DIR / "build" / "lahman.duckdb"
PLAYS_DIR = PIPELINE_DIR.parent / "data" / "raw" / "retrosheet" / "plays"
PLAYER_COLS = ["role", "playerID", "yearID", "exp", "marcel", "prev", "half80_typical", "pt_exp", "pt_marcel", "pt_prev"]


def digest(path: Path) -> str:
    """줄바꿈(CRLF·LF)에 흔들리지 않는 지문"""
    return hashlib.sha256(path.read_text(encoding="utf-8").encode("utf-8")).hexdigest()


def _module(path: Path) -> ModuleType:
    spec = importlib.util.spec_from_file_location(path.stem, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    m.PLAYS_DIR, m.CACHE_DIR = PLAYS_DIR, PIPELINE_DIR / "build" / f"{path.stem}_cache"        # 사본은 한 폴더 아래에 있어 기본 경로가 어긋난다
    return m


def load(version: str = "v1") -> tuple[ModuleType, dict]:
    """보관본을 꺼낸다. 코드 사본이 보관할 때와 다르면 멈춘다"""
    model = json.loads((MODEL_DIR / f"forecast_{version}.json").read_text(encoding="utf-8"))
    code = MODEL_DIR / f"forecast_{version}.py"
    if digest(code) != model["code_sha256"]:
        raise SystemExit(f"✗ {code.name} 가 보관할 때와 다릅니다 — 보관본은 고치지 않습니다. git 에서 되돌리세요")
    return _module(code), model


def connect(tables: tuple[str, ...] = ("pbp_teammap", "teams", "people", "proj_obs", "batting", "pitching", "fc_game", "fc_team", "fc_player"), db: Path = DB_FILE) -> duckdb.DuckDBPyConnection:
    """메모리 DB 에 필요한 표만 옮긴다 (원본은 읽기 전용)"""
    con = duckdb.connect()
    con.execute(f"ATTACH '{db.as_posix()}' AS src (READ_ONLY)")
    for t in tables:
        con.execute(f"CREATE TABLE {t} AS SELECT * FROM src.{t}")
    return con


# ---------------------------------------------------------------- 능형 회귀: forecast.ridge 와 같은 식, 계수를 돌려준다

def ridge_fit(X: np.ndarray, y: np.ndarray, w: np.ndarray, l2: float) -> dict:
    mu, sd = X.mean(0), X.std(0)
    mu[0], sd[0] = 0, 1
    sd[sd == 0] = 1
    Z = (X - mu) / sd
    reg = np.eye(Z.shape[1]) * w.sum() * l2
    reg[0, 0] = 0
    c = np.linalg.solve((Z * w[:, None]).T @ Z + reg, (Z * w[:, None]).T @ y)
    return {"mean": mu.tolist(), "sd": sd.tolist(), "coef": c.tolist()}


def ridge_use(fit: dict, X: np.ndarray) -> np.ndarray:
    return ((X - np.array(fit["mean"])) / np.array(fit["sd"])) @ np.array(fit["coef"])


# ---------------------------------------------------------------- 경기

def game_fit(m: ModuleType, cols: dict[str, np.ndarray], g: dict, year: int) -> dict:
    """year 년을 예측하는 계수: 직전 WINDOW 년으로 맞춘다 (forecast.walk 의 한 해). 재료 값에 바로 곱하는 단위로 적는다"""
    y, tie = g["y"], g["rh"] == g["rv"]
    tr = ~tie & (y < year) & (y >= max(1950, year - m.WINDOW))
    X = np.column_stack([np.ones(len(y))] + list(cols.values()))[tr]
    sd = X.std(0)
    sd[0] = 1
    b = m.logistic(X / sd, (g["rh"] > g["rv"])[tr].astype(float)) / sd
    return {"home": float(b[0]), "coef": {k: float(v) for k, v in zip(cols, b[1:])}, "trained": [int(y[tr].min()), int(y[tr].max())], "n": int(tr.sum())}


def game_prob(fit: dict, cols: dict[str, np.ndarray]) -> np.ndarray:
    """홈 승리 확률"""
    n = len(next(iter(cols.values())))
    return 1 / (1 + np.exp(-(fit["home"] + sum((b * cols[k] for k, b in fit["coef"].items()), np.zeros(n)))))


# ---------------------------------------------------------------- 팀

def team_inputs(m: ModuleType, g: dict, f: dict) -> dict[str, np.ndarray]:
    """팀-시즌마다 개막 TEAM_GAMES 경기의 재료와 남은 시즌의 결과 (forecast.team_table 의 앞부분과 같다)"""
    years = np.repeat(g["y"], 2)
    team_id = np.stack([g["away"], g["home"]], 1).reshape(-1)
    u, first, inv = np.unique(np.char.add(years.astype(str), team_id.astype(str)), return_index=True, return_inverse=True)
    gno, win = f["gno"].reshape(-1), f["win"].reshape(-1)
    early, late = gno <= m.TEAM_GAMES, gno > m.TEAM_GAMES

    def mean(x: np.ndarray, mask: np.ndarray) -> np.ndarray:
        return np.bincount(inv[mask], x.reshape(-1)[mask], len(u)) / np.maximum(np.bincount(inv[mask], minlength=len(u)), 1)

    y = years[first]
    raw = {"line": mean(f["line"], early), "staff": mean(-(f["sp"] * f["share"] + f["pen"] * (1 - f["share"])), early), "def": -mean(f["def"], early),
           "new": mean(f["new"], early), "elo": mean(f["elo"], gno == m.TEAM_GAMES + 1)}
    k = np.maximum(np.bincount(y), 1)
    X = np.column_stack([np.ones(len(y))] + [c - (np.bincount(y, c) / k)[y] for c in raw.values()])
    return {"yearID": y, "teamID": team_id[first], "X": X, "rest": mean(win, late), "n_rest": np.bincount(inv[late], minlength=len(u)), "names": list(raw)}


def team_fit(t: dict, year: int) -> dict:
    y, n = t["yearID"], t["n_rest"]
    tr = (y < year) & (y >= max(1950, year - 25)) & (n >= 60)
    return {"features": ["const", *t["names"]], **ridge_fit(t["X"][tr], t["rest"][tr], n[tr].astype(float), 0.01), "trained": [int(y[tr].min()), int(y[tr].max())]}


# ---------------------------------------------------------------- 선수

RATE_EXTRA = ["log(본 기회+50)", "대표 지표 × log(본 기회+50)", "나이", "나이²", "log(지난해 기회+30)"]
TIME_NAMES = ["const", "1년 전", "2년 전", "3년 전", "1년 전²", "2년 전²", "√1년 전", "실력", "실력×1년 전", "실력×최대", "최대", "나이", "나이²", "나이×1년 전",
              "31세 뒤", "31세 뒤×1년 전", "31세 뒤×실력", "신인", "신인×1년 전", "신인×나이", "통산 출전"]


def panel(m: ModuleType, con: duckdb.DuckDBPyConnection, role: str, y0: int, last: int) -> dict:
    """선수 × 연도 표 (Y: 리그 평균과의 차이, N: 기회 수). y0 년부터 last + 1 년까지"""
    keep, m.Y0 = m.Y0, y0
    try:
        ids, Y, N = m._panel(con, role, m.PLAYER[role]["stats"], last)
        extra = {"G": m.games_played(con, role, ids, last)} if hasattr(m, "usage") else {}        # v2 부터: 나온 경기 수
    finally:
        m.Y0 = keep
    birth = dict(con.execute("SELECT playerID, birthYear FROM people WHERE birthYear IS NOT NULL").fetchall())
    games = np.full(last + 2 - y0, 162.0)
    for year, n in con.execute(f"SELECT yearID, MAX(G) FROM teams WHERE yearID BETWEEN {y0} AND {last + 1} GROUP BY ALL").fetchall():
        games[year - y0] = min(n, 162)
    born = np.array([birth.get(i, 0) for i in ids], float)
    year = np.arange(y0, last + 2)[None, :] * np.ones((len(ids), 1))
    return {"role": role, "ids": np.array(ids), "Y": Y, "N": N, "born": born, "year": year, "age": year - born[:, None], "games": games, "y0": y0, **extra}


def rate_rows(m: ModuleType, d: dict, first: int) -> dict:
    """성적 예측에 쓰는 행: 최근 3년에 뛴 선수 × 예측할 해"""
    lag, lag_y = [m._lag(d["N"], j) for j in range(1, 5)], [m._lag(d["Y"], j) for j in range(1, 5)]
    ix = np.where((d["born"][:, None] > 0) & (d["year"] >= first) & ((lag[0] + lag[1] + lag[2])[:, :, 0] > 0))
    return {"ix": ix, "T": d["year"][ix].astype(int), "age": d["age"][ix], "nn": np.stack([x[ix] for x in lag], 1), "yy": np.stack([x[ix] for x in lag_y], 1),
            "y": d["Y"][ix], "n": d["N"][ix]}


def _shrunk(r: dict, s: int, rho: float, k: float) -> np.ndarray:
    w = rho ** np.arange(4)[None, :] * r["nn"][:, :, s]
    a = (r["age"] - 28) / 10
    return np.column_stack([np.ones(len(a)), a, a * a, (w * r["yy"][:, :, s]).sum(1) / (w.sum(1) + k)])


def _combine(r: dict, est: np.ndarray) -> np.ndarray:
    seen, a = r["nn"][:, :, 0].sum(1), (r["age"] - 28) / 10
    return np.column_stack([np.ones(len(a)), est, np.log(seen + 50), est[:, 0] * np.log(seen + 50), a, a * a, np.log(r["nn"][:, 0, 0] + 30)])


def rate_fit(m: ModuleType, role: str, r: dict, last: int) -> dict[int, dict]:
    """예측할 해마다의 계수 (forecast._rate_forecast 와 같은 순서: 지표별 추정 → 묶기 → 범위)"""
    spec, T, out = m.PLAYER[role], r["T"], {}
    est = np.full((len(T), len(spec["stats"])), np.nan)
    y0 = int(T.min())
    for s, name in enumerate(spec["stats"]):
        ys, ws, fits = r["y"][:, s], r["n"][:, s], []
        for rho, k in m.SHRINK_GRID:
            X = _shrunk(r, s, rho, k)
            Xw, size = X * ws[:, None], last + 2 - y0
            A = np.stack([[np.bincount(T - y0, Xw[:, p] * X[:, q], size) for q in range(4)] for p in range(4)]).transpose(2, 0, 1).cumsum(0)
            B = np.stack([np.bincount(T - y0, Xw[:, p] * ys, size) for p in range(4)], 1).cumsum(0)
            fits.append((X, A, B, np.bincount(T - y0, ws * ys * ys, size).cumsum(), rho, k))
        for target in range(1964, last + 2):
            i, best = target - 1 - y0, None
            for X, A, B, C, rho, k in fits:
                c = np.linalg.solve(A[i] + np.eye(4) * 1e-6, B[i])
                err = C[i] - c @ B[i]
                if best is None or err < best[0]:
                    best = (err, X, c, rho, k)
            est[T == target, s] = best[1][T == target] @ best[2]
            out.setdefault(target, {"stats": {}})["stats"][name] = {"decay": best[3], "prior_n": best[4], "coef": best[2].tolist()}
    X, y, w, exp = _combine(r, est), r["y"][:, 0], r["n"][:, 0], np.full(len(T), np.nan)
    seen = r["nn"][:, :, 0].sum(1)
    for target in range(1970, last + 2):
        tr = (T < target) & (T >= max(1964, target - 30)) & (w > 0)
        out[target]["combine"] = {"features": ["const", *spec["stats"], *RATE_EXTRA], **ridge_fit(X[tr], y[tr], w[tr], 2e-3)}
        exp[T == target] = ridge_use(out[target]["combine"], X[T == target])
        if target < 1975:
            continue
        tr = (T < target) & (T >= max(1970, target - 30)) & (w >= 20)
        V, u = np.column_stack([np.ones(tr.sum()), 1 / w[tr], 1 / (seen[tr] + 200)]), 1 / (1 / w[tr] + 1 / 400) ** 2
        out[target]["variance"] = np.linalg.solve((V * u[:, None]).T @ V, (V * u[:, None]).T @ (y[tr] - exp[tr]) ** 2).tolist()
    return out


def rate_use(m: ModuleType, role: str, fit: dict, r: dict) -> dict[str, np.ndarray]:
    """성적 예측: exp(우리) · marcel · prev(지난해 그대로) · half80(실제 기회 수로) · half80_typical(주전 한 시즌으로)"""
    spec = m.PLAYER[role]
    est = np.column_stack([_shrunk(r, s, f["decay"], f["prior_n"]) @ np.array(f["coef"]) for s, f in enumerate(fit["stats"][n] for n in spec["stats"])])
    c, seen = fit.get("variance"), r["nn"][:, :, 0].sum(1)
    size = lambda n: 1.2816 * np.sqrt(np.maximum(c[0] + c[1] / np.maximum(n, 1) + c[2] / (seen + 200), 1e-6)) if c else np.full(len(seen), np.nan)  # noqa: E731
    w = np.array(spec["marcel"], float)[None, :] * r["nn"][:, :3, 0]
    young = 29 - r["age"]
    marcel = (spec["level"] + (w * r["yy"][:, :3, 0]).sum(1) / (w.sum(1) + spec["marcel_n"])) * (1 + spec["better"] * young * np.where(young > 0, 0.006, 0.003))
    return {"exp": spec["level"] + ridge_use(fit["combine"], _combine(r, est)), "marcel": marcel,
            "prev": np.where(r["nn"][:, 0, 0] > 0, spec["level"] + r["yy"][:, 0, 0], np.nan), "half80": size(r["n"][:, 0]), "half80_typical": size(np.full(len(seen), spec["typical"]))}


def time_rows(m: ModuleType, d: dict, first: int) -> dict:
    """출전 예측에 쓰는 행: 전 해에 한 번이라도 뛴 모든 선수. 162경기 시즌으로 환산한 출전"""
    spec, N, Y = m.PLAYER[d["role"]], d["N"][:, :, 0], d["Y"][:, :, 0]
    n = N * (162 / d["games"])[None, :]
    past = [m._lag(n, j) for j in (1, 2, 3)]
    ix = np.where((past[0] > 0) & (d["born"][:, None] > 0) & (d["year"] >= first))
    a, L = (d["age"][ix] - 28) / 5, [p[ix] / spec["cap"] for p in past]
    num = sum(0.7 ** (j - 1) * m._lag(N * Y, j) for j in (1, 2, 3))
    den = sum(0.7 ** (j - 1) * m._lag(N, j) for j in (1, 2, 3)) + 350
    skill = (num / den)[ix] * spec["better"] * 100 / spec["level"] / 10
    top, old = np.maximum.reduce(L), np.maximum(d["age"][ix] - 31, 0) / 5
    rookie = (L[1] + L[2] == 0).astype(float)
    career = np.minimum(m._lag(n.cumsum(1), 1)[ix] / spec["cap"], 8)
    X = np.column_stack([np.ones(len(a)), *L, L[0] ** 2, L[1] ** 2, np.sqrt(L[0]), skill, skill * L[0], skill * top, top, a, a * a, a * L[0],
                         old, old * L[0], old * skill, rookie, rookie * L[0], rookie * a, career])
    p1, p2 = past[0][ix], past[1][ix]
    base = 200.0 if spec["cap"] == 600 else np.where(p1 > 120, 60.0, 25.0)
    out = {"ix": ix, "T": d["year"][ix].astype(int), "X": X, "act": n[ix], "prev": p1, "marcel": 0.5 * p1 + 0.1 * p2 + base}
    if hasattr(m, "usage"):          # v2 부터: 쓰임새 재료와 두 단계(뛸 확률 × 뛴다면 얼마나)
        out |= {"X": np.column_stack([X, m.usage(spec, N, d["G"], d["games"])[ix]]), "two_step": m}
    return out


def time_fit(t: dict, target: int) -> dict:
    tr = (t["T"] < target) & (t["T"] >= target - 25)
    if "two_step" in t:
        return {"features": TIME_NAMES + t["two_step"].TIME_EXTRA, **t["two_step"].two_step_fit(t["X"][tr], t["act"][tr])}
    return {"features": TIME_NAMES, **ridge_fit(t["X"][tr], t["act"][tr], np.ones(tr.sum()), 1e-3)}


def time_use(fit: dict, t: dict) -> np.ndarray:
    if "two_step" in t:
        return t["two_step"].two_step_use(fit, t["X"])[1]
    return np.maximum(ridge_use(fit, t["X"]), 0)


# ---------------------------------------------------------------- 보관 · 확인 · 채점

def fit_all(m: ModuleType, con: duckdb.DuckDBPyConnection) -> tuple[dict, dict]:
    """지금 자료로 모든 계수를 맞추고, 원래 예측(fc_*)과의 가장 큰 차이를 잰다"""
    last = con.execute("SELECT MAX(yearID) FROM teams").fetchone()[0]
    g, bat, pit = m.load_games(con)
    f = m.build_features(g, bat, pit)
    cols = m.game_columns(f)
    elo = {"elo": cols["elo"]}
    model: dict = {"game": {"ours": game_fit(m, cols, g, last + 1), "elo": game_fit(m, elo, g, last + 1), "home_only": game_fit(m, {}, g, last + 1)}}
    worst = {}

    want = dict(zip(*con.execute(f"SELECT gid, p_ours FROM fc_game WHERE yearID = {last}").fetchnumpy().values()))
    now, here = game_prob(game_fit(m, cols, g, last), cols), (g["y"] == last) & (g["rh"] != g["rv"])
    worst[f"경기 {last}년"] = max(abs(p - want[i]) for i, p in zip(g["gid"][here], now[here]))

    t = team_inputs(m, g, f)
    model["team"] = team_fit(t, last + 1)
    want = dict(con.execute(f"SELECT teamID, ours FROM fc_team WHERE yearID = {last}").fetchall())
    now, here = ridge_use(team_fit(t, last), t["X"]), t["yearID"] == last
    worst[f"팀 {last}년"] = max(abs(p - want[i]) for i, p in zip(t["teamID"][here], now[here]))
    half = con.execute(f"SELECT 1.2816 * SQRT(SUM(n_rest * POWER(act - ours, 2)) / SUM(n_rest)) FROM (SELECT * FROM fc_team WHERE yearID > {last - 25} AND n_rest >= 60)").fetchone()[0]
    model["team"]["half80"] = half

    # 견줄 선수 예측은 그 코드로 새로 만든다 — DB 의 fc_player 는 지금 forecast.py 가 만든 것이라 옛 보관본과 다를 수 있다 (경기·팀 모형은 v1 뒤로 바뀌지 않았다)
    m.player_table(con)
    model["player"] = {}
    for role in m.PLAYER:
        d = panel(m, con, role, m.Y0, last)
        r, t = rate_rows(m, d, 1954), time_rows(m, d, 1954)
        fit = rate_fit(m, role, r, last)
        model["player"][role] = {"rate": fit[last + 1], "time": time_fit(t, last + 1)}
        want = {(p, y): row for p, y, *row in con.execute(f"SELECT playerID, yearID, exp, marcel, half80_typical, pt_exp FROM fc_player WHERE role = '{role}'").fetchall()}
        gap = np.zeros(4)
        for target in (1985, 2005, last, last + 1):
            use, at = rate_use(m, role, fit[target], r), r["T"] == target
            got: dict = {}
            for i, p in enumerate(d["ids"][r["ix"][0][at]]):
                got[p] = [float(use[k][at][i]) for k in ("exp", "marcel", "half80_typical")]
            for p, v in got.items():
                if (p, target) in want and want[p, target][0] is not None:
                    gap[:3] = np.maximum(gap[:3], np.abs(np.array(v) - np.array(want[p, target][:3], float)))
            pt, at = time_use(time_fit(t, target), t), t["T"] == target
            for p, v in zip(d["ids"][t["ix"][0][at]], pt[at]):
                gap[3] = max(gap[3], abs(v - want[p, target][3]))
        worst[f"{role} 성적·범위"], worst[f"{role} 출전"] = gap[:3].max(), gap[3]
    return model, worst


def _report(worst: dict[str, float], limit: float = 1e-6) -> bool:
    for k, v in worst.items():
        print(f"  {'✓' if v < limit else '✗'} {k}: 원래 예측과의 가장 큰 차이 {v:.1e}")
    return max(worst.values()) < limit


def save(version: str) -> int:
    out = MODEL_DIR / f"forecast_{version}.json"
    if out.exists():
        print(f"✗ {out.name} 가 이미 있습니다. 보관본은 덮어쓰지 않습니다 — 새 모형은 새 이름(v2 …)으로 보관하세요")
        return 1
    source = PIPELINE_DIR / "forecast.py"
    m, con = _module(source), connect()
    model, worst = fit_all(m, con)
    if not _report(worst):
        print("✗ 꺼낸 계수가 원래 예측과 달라 보관하지 않았습니다")
        return 1
    last = con.execute("SELECT MAX(yearID) FROM teams").fetchone()[0]
    MODEL_DIR.mkdir(exist_ok=True)
    (MODEL_DIR / f"forecast_{version}.py").write_text(source.read_text(encoding="utf-8"), encoding="utf-8", newline="\n")
    sealed = MODEL_DIR / f"forecast_{version}_players.csv"
    cols = PLAYER_COLS + (["pt_play"] if hasattr(m, "usage") else [])
    rows = con.execute(f"SELECT {', '.join(cols)} FROM fc_player WHERE yearID = {last + 1} ORDER BY role, playerID").fetchall()
    with sealed.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(cols)
        w.writerows([[round(v, 5) if isinstance(v, float) else v for v in r] for r in rows])
    board = {}
    for task, period, n, *err in con.execute(f"SELECT task, period, n, err_naive, err_rival, err_ours FROM (SELECT * FROM src.fc_board) ORDER BY ord, period").fetchall():
        board.setdefault(task, {})[period] = {"n": n, **dict(zip(("naive", "rival", "ours"), (round(e, 4) for e in err)))}
    model = {
        "version": version, "saved": datetime.date.today().isoformat(), "trained_through": last, "predicts": last + 1,
        "code_sha256": digest(source), "players_sha256": digest(sealed),
        "note": "보관본 — 고치지 않는다. 쓰는 법은 pipeline/forecast_model.py, 채점 규칙은 docs/forecast.md",
        "settings": {"rating": m.RATING, "elo": {"k": m.ELO_K, "home": m.ELO_HOME, "carry": m.ELO_CARRY}, "woba_weight": m.WEIGHT, "window_years": m.WINDOW, "team_games": m.TEAM_GAMES},
        "data": {"games": con.execute("SELECT COUNT(*) FROM fc_game").fetchone()[0], "player_seasons": con.execute("SELECT COUNT(*) FROM proj_obs WHERE stat IN ('wrc', 'era')").fetchone()[0]},
        "board": board, **model,
    }
    out.write_text(json.dumps(model, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    print(f"  → pipeline/models/forecast_{version}.py · .json · _players.csv (선수 {len(rows):,}명)")
    return 0


def check(version: str) -> int:
    """보관본을 꺼내 다시 맞춰 보고(코드 사본), 저장한 계수·봉인본과 같은지 본다"""
    m, model = load(version)
    if digest(MODEL_DIR / f"forecast_{version}_players.csv") != model["players_sha256"]:
        print("✗ 선수 예측 봉인본이 보관할 때와 다릅니다")
        return 1
    con = connect()
    if con.execute("SELECT MAX(yearID) FROM teams").fetchone()[0] != model["trained_through"]:
        print(f"  지금 자료는 보관할 때({model['trained_through']}년까지)와 달라 계수 비교는 건너뜁니다. 코드·봉인본은 그대로입니다")
        return 0
    now, worst = fit_all(m, con)

    def flat(x, at="") -> dict[str, float]:
        if isinstance(x, dict):
            return {k: v for a, b in x.items() for k, v in flat(b, f"{at}/{a}").items()}
        if isinstance(x, list):
            return {k: v for a, b in enumerate(x) for k, v in flat(b, f"{at}/{a}").items()}
        return {at: float(x)} if isinstance(x, (int, float)) else {}

    for part in ("game", "team", "player"):
        a, b = flat(model[part]), flat(now[part])
        worst[f"저장한 계수 ({part}, {len(a)}개)"] = max(abs(a[k] - b[k]) / max(abs(a[k]), 1) for k in a) if a.keys() == b.keys() else np.inf
    return 0 if _report(worst) else 1


def score(version: str, sealed: Path | None = None) -> int:
    """봉인해 둔 선수 예측 → 실제 기록으로 채점. 실제 값은 새 Lahman 으로 다시 만든 fc_player 에서 읽는다"""
    _, model = load(version)
    sealed = sealed or MODEL_DIR / f"forecast_{version}_players.csv"
    con = connect(("fc_player",))
    con.execute(f"CREATE TABLE s AS SELECT * FROM read_csv('{sealed.as_posix()}', header = true)")
    year = con.execute("SELECT MAX(yearID) FROM s").fetchone()[0]
    if not con.execute(f"SELECT COUNT(*) FROM fc_player WHERE yearID = {year} AND n_act > 0").fetchone()[0]:
        print(f"  {year}년 실제 기록이 아직 없습니다 — Lahman 새 판을 넣고 run.py 를 돌린 뒤 다시 부르세요")
        return 1
    ok = True
    for role, scale, unit in (("타자", 1, "wRC+"), ("투수", 100, "평균자책점 지수")):
        level = 100.0 if role == "타자" else 1.0
        n, naive, rival, ours, cover = con.execute(f"""
            SELECT COUNT(*), SQRT(SUM(a.n_act * POWER(a.act - {level}, 2)) / SUM(a.n_act)) * {scale}, SQRT(SUM(a.n_act * POWER(a.act - s.marcel, 2)) / SUM(a.n_act)) * {scale},
                   SQRT(SUM(a.n_act * POWER(a.act - s.exp, 2)) / SUM(a.n_act)) * {scale}, AVG(CASE WHEN a.n_act >= {300 if role == '타자' else 70} THEN (ABS(a.act - s.exp) <= a.half80)::INTEGER END)
            FROM s JOIN fc_player a USING (role, playerID, yearID) WHERE role = '{role}' AND s.prev IS NOT NULL AND a.n_act > 0 AND a.act IS NOT NULL""").fetchone()
        print(f"  {'✓' if ours < rival else '✗'} {role} {unit} {n:,}명: 리그 평균 {naive:.2f} · 마르셀 {rival:.2f} · 우리 {ours:.2f}   80% 범위 적중 {cover:.0%}")
        # 못 나온 선수는 0 (봉인본에 있으면 모두 채점한다)
        name = "pt_prev" if role == "타자" else "pt_marcel"
        n, rival2, ours2 = con.execute(f"""
            SELECT COUNT(*), SQRT(AVG(POWER(COALESCE(a.pt_act, 0) - s.{name}, 2))), SQRT(AVG(POWER(COALESCE(a.pt_act, 0) - s.pt_exp, 2)))
            FROM s LEFT JOIN fc_player a USING (role, playerID, yearID) WHERE role = '{role}' AND s.pt_exp IS NOT NULL""").fetchone()
        print(f"  {'✓' if ours2 < rival2 else '✗'} {role} 출전 {n:,}명: 흔한 방법 {rival2:.1f} · 우리 {ours2:.1f} {'타석' if role == '타자' else '이닝'}")
        ok &= ours < rival and ours2 < rival2
    print(f"  기준(흔한 방법보다 오차가 작을 것): {'모두 통과' if ok else '통과하지 못한 과제가 있음'}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="예측 모형 보관소")
    what = ap.add_mutually_exclusive_group(required=True)
    what.add_argument("--save", metavar="이름", help="지금 forecast.py 를 이 이름으로 보관 (예: v1)")
    what.add_argument("--check", nargs="?", const="v1", metavar="이름", help="보관본이 원래 예측을 그대로 내는지 확인")
    what.add_argument("--score", nargs="?", const="v1", metavar="이름", help="봉인한 선수 예측을 채점")
    a = ap.parse_args()
    return save(a.save) if a.save else check(a.check) if a.check else score(a.score)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
