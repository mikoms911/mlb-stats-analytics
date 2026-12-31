"""판타지 야구 예측 — 로티세리 5x5 부문의 다음 시즌 기록과 선수 가치.

부문   타자 득점 R · 홈런 HR · 타점 RBI · 도루 SB · 타율 AVG / 투수 승 W · 세이브 SV · 삼진 K · 평균자책점 ERA · WHIP
예측   기회(타석·이닝)는 forecast.py 의 출전 모형(fc_player.pt_exp)을 그대로 쓰고, 여기서는 기회당 기록을 맞힌다
        1. 지표마다 '직전 4년을 감쇠해 더하고 리그 평균을 섞는' 추정을 만든다 (forecast.py 와 같은 방법 — 감쇠·섞는 양·나이 곡선을 해마다 다시 고른다)
        2. 그 추정들과 예상 출전을 능형 회귀로 묶어 부문마다 기회당 기록을 낸다
        승·세이브는 기회당 기록이 아니라 시즌 합계를 바로 맞힌다 (보직과 팀이 정하는 몫이 크다)
채점   해마다 그 전 기록만으로 예측한다. 견줄 방법: 마르셀(공개 예측법) · 작년 그대로
모든 합계는 162경기로 환산한다(1981·1994·1995·2020년처럼 짧은 시즌).

가치   부문별 z 점수의 합 − 같은 자리의 대체 선수 (12팀, 23명). 견주어 본 다른 방법은 docs/fantasy.md
시험   지난 시즌마다 12팀 드래프트를 되풀이해 실제 기록으로 로티세리 점수를 매긴다. 타석 기록이 있으면 주별 기록(fantasy_weeks.py)으로 헤드투헤드도 겨룬다

만드는 표
  fan_board  다음 시즌 선수 명단과 가치        fan_score  부문별 정확도 (FINAL)        fan_draft  모의 드래프트 성적 (FINAL)
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import duckdb
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fantasy_weeks  # noqa: E402
import forecast  # noqa: E402

PIPELINE_DIR = Path(__file__).resolve().parent
LAHMAN_DIR = PIPELINE_DIR.parent / "data" / "lahman"
Y0 = 1950
FIRST = 1985            # 채점을 시작하는 해 (1·2년 전 세이브·도루까지 지금과 비슷한 시대)
DEV = (1985, 2014)      # 모형을 고르는 기간
FINAL = (2015, 2025)    # 남겨 둔 기간
WINDOW = 25             # 학습 기간(년)

HIT = ["r", "hr", "rbi", "sb", "avg"]
PIT = ["w", "sv", "k", "era", "whip"]
# 지표 → (분자, 분모). 분모는 pa 타석 · ab 타수 · bip 인플레이 타구 · ip 이닝
PARTS = {
    "타자": {"r": ("r", "pa"), "hr": ("hr", "pa"), "rbi": ("rbi", "pa"), "sb": ("sb", "pa"), "avg": ("h", "ab"),
            "bb": ("bb", "pa"), "so": ("so", "pa"), "xb": ("xb", "ab"), "babip": ("hip", "bip")},
    "투수": {"k": ("so", "ip"), "era": ("er", "ip"), "whip": ("wh", "ip"), "hr": ("hr", "ip"), "bb": ("bb", "ip"), "w": ("w", "ip"), "sv": ("sv", "g")},
}
MARCEL = {"타자": ((5, 4, 3), 1200.0), "투수": ((3, 2, 1), 134.0)}       # 가중치 · 섞는 리그 평균의 양(타석 · 이닝)

BAT_SQL = """
SELECT b.playerID, b.yearID, SUM(b.AB) AS ab, SUM(b.AB + b.BB + COALESCE(b.HBP, 0) + COALESCE(b.SF, 0) + COALESCE(b.SH, 0)) AS pa,
       SUM(b.H) AS h, SUM(b.HR) AS hr, SUM(b.R) AS r, SUM(b.RBI) AS rbi, SUM(COALESCE(b.SB, 0)) AS sb, SUM(b.BB) AS bb, SUM(COALESCE(b.SO, 0)) AS so,
       SUM(b."2B" + b."3B") AS xb, SUM(b.H - b.HR) AS hip, SUM(b.AB - COALESCE(b.SO, 0) - b.HR + COALESCE(b.SF, 0)) AS bip, SUM(b.G) AS g
FROM read_csv('{lahman}/Batting.csv', header = true, nullstr = '') b
JOIN league_group l USING (yearID, lgID) SEMI JOIN war_hitter_stints USING (playerID, yearID, stint)
WHERE l.env = 'MLB' AND b.yearID >= {y0} AND b.yearID <= {last} GROUP BY ALL
"""
PIT_SQL = """
SELECT p.playerID, p.yearID, SUM(p.IPouts) / 3.0 AS ip, SUM(p.W) AS w, SUM(p.SV) AS sv, SUM(p.SO) AS so, SUM(p.ER) AS er, SUM(p.H + p.BB) AS wh,
       SUM(p.HR) AS hr, SUM(p.BB) AS bb, SUM(p.G) AS g, SUM(p.GS) AS gs, SUM(COALESCE(p.GF, 0)) AS gf,
       SUM(p.IPouts * t.W / (t.W + t.L)) / NULLIF(SUM(p.IPouts), 0) AS team
FROM read_csv('{lahman}/Pitching.csv', header = true, nullstr = '') p JOIN league_group l USING (yearID, lgID) JOIN teams t USING (yearID, teamID)
WHERE l.env = 'MLB' AND p.yearID >= {y0} AND p.yearID <= {last} GROUP BY ALL
"""


def panel(con: duckdb.DuckDBPyConnection, role: str, last: int) -> tuple[list[str], dict[str, np.ndarray]]:
    """선수 × 연도 배열 (기록이 없으면 0). 마지막 열은 예측할 해"""
    sql = (BAT_SQL if role == "타자" else PIT_SQL).format(lahman=LAHMAN_DIR.as_posix(), y0=Y0, last=last)
    d = con.execute(sql).fetchnumpy()
    ids, p = np.unique(np.asarray(d["playerID"]).astype(str), return_inverse=True)
    out = {}
    for k, v in d.items():
        if k not in ("playerID", "yearID"):
            a = np.zeros((len(ids), last + 2 - Y0))
            a[p, d["yearID"] - Y0] = np.nan_to_num(np.ma.filled(v.astype(float), np.nan))
            out[k] = a
    return ids.tolist(), out


def estimates(Y: np.ndarray, N: np.ndarray, typical: float, ix: tuple, T: np.ndarray, a: np.ndarray, last: int) -> np.ndarray:
    """한 지표의 '다음 해 기회당 기록 − 리그 평균' 추정. 감쇠·섞는 양을 그해 전까지의 자료로 해마다 다시 고른다.
    typical = 한 시즌 주전의 분모(타석 600 · 이닝 180 따위) — 섞는 양의 눈금"""
    lag_n = np.stack([forecast._lag(N, j)[ix] for j in (1, 2, 3, 4)], 1)
    lag_y = np.stack([forecast._lag(Y, j)[ix] for j in (1, 2, 3, 4)], 1)
    ages, y, w = np.column_stack([np.ones(len(T)), a, a * a]), Y[ix], N[ix]
    n_t, at, est = N.shape[1], T - Y0, np.full(len(T), np.nan)
    fits = []
    for rho, k in forecast.SHRINK_GRID:
        d = rho ** np.arange(4)[None, :] * lag_n
        X = np.column_stack([ages, (d * lag_y).sum(1) / (d.sum(1) + k * typical / 600)])
        Xw = X * w[:, None]
        A = np.stack([[np.bincount(at, Xw[:, p] * X[:, q], n_t) for q in range(4)] for p in range(4)]).transpose(2, 0, 1).cumsum(0)
        B = np.stack([np.bincount(at, Xw[:, p] * y, n_t) for p in range(4)], 1).cumsum(0)
        fits.append((X, A, B, np.bincount(at, w * y * y, n_t).cumsum()))
    scale = max(np.average(y ** 2, weights=w), 1e-12)
    for target in range(1960, last + 2):
        i, best = target - 1 - Y0, None
        for X, A, B, C in fits:
            c = np.linalg.solve(A[i] + np.eye(4) * 1e-6, B[i])
            err = (C[i] - c @ B[i]) / scale
            if best is None or err < best[0]:
                best = (err, X, c)
        te = T == target
        est[te] = best[1][te] @ best[2]
    return est


def _setup(con: duckdb.DuckDBPyConnection, role: str, last: int, first: int) -> dict:
    """한 역할의 자료와 지표 추정. 행 = (선수, 해) — 앞선 3년에 기록이 있는 모든 선수 × 해"""
    lag = forecast._lag
    ids, P = panel(con, role, last)
    n_t = last + 2 - Y0
    birth = dict(con.execute("SELECT playerID, birthYear FROM people WHERE birthYear IS NOT NULL").fetchall())
    games = np.full(n_t, 162.0)
    for y, n in con.execute(f"SELECT yearID, MAX(G) FROM teams WHERE yearID BETWEEN {Y0} AND {last} GROUP BY 1").fetchall():
        games[y - Y0] = min(n, 162)
    at = {p: i for i, p in enumerate(ids)}
    pt = np.full((3, len(ids), n_t), np.nan)
    for p, y, *v in con.execute("SELECT playerID, yearID, pt_exp, pt_marcel, pt_prev, pt_play FROM fc_player WHERE role = ? AND yearID <= ?", [role, last + 1]).fetchall():
        if p in at:
            pt[:, at[p], y - Y0] = [np.nan if x is None else x for x in v[:3]]
    born = np.array([birth.get(i, 0) for i in ids], float)[:, None]
    year = np.arange(Y0, Y0 + n_t)[None, :] * np.ones((len(ids), 1))
    main = P["pa" if role == "타자" else "ip"]
    seen = lag(main, 1) + lag(main, 2) + lag(main, 3)
    ix = np.where((born > 0) & (year >= 1955) & (seen > 0))
    T = year[ix].astype(int)
    d = {"ids": np.array(ids)[ix[0]], "T": T, "age": (year - born)[ix], "seen": seen[ix], "last_n": lag(main, 1)[ix], "scale": 162 / games[T - Y0],
         "ex": pt[0][ix], "pt_marcel": pt[1][ix], "pt_prev": pt[2][ix], "n": main[ix], "first": first, "last": last, "P": P, "ix": ix, "per162": 162 / games[None, :]}
    a = (d["age"] - 28) / 10
    d["a"] = a
    typical = {"pa": 600, "ab": 540, "bip": 400, "ip": 180, "g": 60}
    d["rate"], d["lg"], d["est"] = {}, {}, {}
    for s, (num, den) in PARTS[role].items():
        lg = P[num].sum(0) / np.maximum(P[den].sum(0), 1)
        Y = np.where(P[den] > 0, P[num] / np.maximum(P[den], 1 / 3) - lg[None, :], 0)
        d["rate"][s], d["lg"][s] = (Y, P[den]), lg[T - Y0 - 1]          # 리그 평균은 지난해 값만 안다
        d["est"][s] = estimates(Y, P[den], typical[den], ix, T, a, last)
    return d


def _walk(d: dict, X: np.ndarray, y: np.ndarray, w: np.ndarray, l2: float) -> np.ndarray:
    out, good = np.full(len(y), np.nan), np.isfinite(X).all(1) & np.isfinite(d["ex"])
    for t in range(d["first"], d["last"] + 2):
        tr, te = (d["T"] < t) & (d["T"] >= t - WINDOW) & (w > 0) & good, (d["T"] == t) & good
        out[te] = forecast.ridge(X[tr], y[tr], w[tr], X[te], l2)
    return out


def _marcel_rate(d: dict, num: str, den: str, role: str, better: int) -> np.ndarray:
    lag, (m, reg) = forecast._lag, MARCEL[role]
    ix, P = d["ix"], d["P"]
    n = np.stack([w * lag(P[den], j)[ix] for j, w in enumerate(m, 1)], 1)
    k = np.stack([w * lag(P[num], j)[ix] for j, w in enumerate(m, 1)], 1)
    lg = (P[num].sum(0) / np.maximum(P[den].sum(0), 1))[d["T"] - Y0 - 1]
    young = 29 - d["age"]
    return (k.sum(1) + reg * lg) / (n.sum(1) + reg) * (1 + better * young * np.where(young > 0, 0.006, 0.003))


def project(con: duckdb.DuckDBPyConnection, last: int, first: int = FIRST) -> dict[str, dict]:
    """역할 → {ids, T, 방법별 시즌 합계}. 방법: ours · marcel · prev · act. 비율 부문은 분자·분모(h/ab, er/ip, wh/ip)로 둔다"""
    lag, result = forecast._lag, {}
    for role in ("타자", "투수"):
        d = _setup(con, role, last, first)
        ix, P, ex, sc = d["ix"], d["P"], d["ex"], d["scale"]
        one, E = np.ones(len(ex)), np.column_stack(list(d["est"].values()))
        ls, l1 = np.log(d["seen"] + (50 if role == "타자" else 15)), np.log(d["last_n"] + (30 if role == "타자" else 10))
        x = ex / (600 if role == "타자" else 180)
        before = lambda k, j: lag(P[k] * d["per162"], j)[ix]  # noqa: E731, B023
        rate = {}
        extra = []
        if role == "투수":
            g1 = np.maximum(before("g", 1), 1)
            gs, per, gf = before("gs", 1) / g1, before("ip", 1) / g1 / 7, before("gf", 1) / g1
            extra = [gs, per]
        for c in (HIT if role == "타자" else ["k", "era", "whip"]):
            Y, N = d["rate"][c]
            e = d["est"][c]
            cols = [one, E, ls, e * ls, d["a"], d["a"] ** 2, l1, *extra, *([gs * e] if extra else []), x, x * e]
            rate[c] = np.maximum(d["lg"][c] + _walk(d, np.column_stack(cols), Y[ix], N[ix], 2e-3), 0)
        ours, marcel, prev, act = {}, {}, {}, {}
        den = "pa" if role == "타자" else "ip"
        opp = {"ours": ex, "marcel": d["pt_marcel"], "prev": d["pt_prev"], "act": P[den][ix] * sc}
        for name, box in (("ours", ours), ("marcel", marcel), ("prev", prev), ("act", act)):
            box[den] = opp[name]
        if role == "타자":
            ab = _marcel_rate(d, "ab", "pa", role, 0)                                  # 타석 가운데 타수의 몫 (볼넷이 많으면 낮다)
            for c in ("r", "hr", "rbi", "sb"):
                ours[c], marcel[c] = rate[c] * ex, _marcel_rate(d, c, "pa", role, 1) * opp["marcel"]
            for box, r in ((ours, rate["avg"]), (marcel, _marcel_rate(d, "h", "ab", role, 1))):
                box["ab"] = ab * box["pa"]
                box["h"] = r * box["ab"]
            names = ("r", "hr", "rbi", "sb", "h", "ab")
        else:
            for c, num, better in (("k", "so", 1), ("era", "er", -1), ("whip", "wh", -1)):
                ours[num], marcel[num] = rate[c] * ex, _marcel_rate(d, num, "ip", role, better) * opp["marcel"]
            e, k, wr, team = d["est"]["era"], d["est"]["k"], d["est"]["w"], np.nan_to_num(before("team", 1) / d["per162"][0][d["T"] - Y0 - 1]) - 0.5
            team = np.where(d["last_n"] > 0, team, 0)
            ours["w"] = np.maximum(_walk(d, np.column_stack([one, x, x * e, x * k, x * wr, x * team]), P["w"][ix] * sc, one, 2e-3), 0)
            s1, s2, s3, a, sr = before("sv", 1) / 40, before("sv", 2) / 40, before("sv", 3) / 40, d["a"], d["est"]["sv"]
            ours["sv"] = np.maximum(_walk(d, np.column_stack([one, s1, s2, s3, s1 * s1, s1 * s2, gf, gs, x, s1 * x, gf * x, s1 * e, s1 * k, gf * k, gf * e, a, s1 * a, sr, sr * gf]),
                                          P["sv"][ix] * sc, one, 2e-2), 0)
            for c in ("w", "sv"):
                marcel[c] = _marcel_rate(d, c, "ip", role, 1) * opp["marcel"]
            names = ("so", "er", "wh", "w", "sv")
        for c in names:
            prev[c], act[c] = before(c, 1), P[c][ix] * sc
        use = np.isfinite(ex) & (d["T"] >= first)
        future = d["T"] > last
        for c in act:
            act[c] = np.where(future, np.nan, act[c])
        result[role] = {"playerID": d["ids"][use], "yearID": d["T"][use], "age": d["age"][use],
                        **{m: {c: v[use] for c, v in box.items()} for m, box in (("ours", ours), ("marcel", marcel), ("prev", prev), ("act", act))}}
    return result


# ---------------------------------------------------------------- 로티세리: 가치와 모의 드래프트

TEAMS = 12
# 23명: 전통적인 로티세리 로스터 (포수 2 · 내야 7 · 외야 5 · 아무 타자 1 · 투수 9)
SLOTS = {"C": 2, "1B": 1, "2B": 1, "3B": 1, "SS": 1, "CI": 1, "MI": 1, "OF": 5, "UT": 1, "P": 9}
FITS = {"C": ["C"], "1B": ["1B", "CI"], "2B": ["2B", "MI"], "3B": ["3B", "CI"], "SS": ["SS", "MI"], "OF": ["OF"], "DH": [], "P": ["P"]}
SLOT = list(SLOTS)
N_HIT, N_PIT = TEAMS * sum(v for k, v in SLOTS.items() if k != "P"), TEAMS * SLOTS["P"]
CATS = ["r", "hr", "rbi", "sb", "avg", "w", "sv", "k", "era", "whip"]
# 헤드투헤드용 무게: 한 주의 운이 큰 부문(타율·평균자책점·WHIP)일수록 덜 본다. G 점수(Rosenof 2023, arXiv 2307.02188)의 분모
# √(선수 간 분산 + κ × 한 선수의 주별 분산)을 2005–2014년 주별 기록에서 재고, 그 무게의 제곱근을 쓴다(z 점수와의 절반 지점)
WEEK_WEIGHT = np.array([0.66, 0.57, 0.61, 0.78, 0.28, 0.56, 1.00, 0.91, 0.24, 0.29]) ** 0.5


def positions(con: duckdb.DuckDBPyConnection) -> dict[tuple[str, int], list[str]]:
    """(선수, 해) → 그해 20경기 이상 나온 포지션(없으면 가장 많이 나온 곳). 드래프트에는 지난해 값을 쓴다"""
    out = {}
    for p, y, *g in con.execute("""SELECT playerID, yearID, SUM(G_c), SUM(G_1b), SUM(G_2b), SUM(G_3b), SUM(G_ss), SUM(G_of), SUM(G_dh)
                                   FROM appearances WHERE yearID >= 1980 GROUP BY 1, 2""").fetchall():
        g = [x or 0 for x in g]
        names = ["C", "1B", "2B", "3B", "SS", "OF", "DH"]
        out[(p, y)] = [n for n, v in zip(names, g) if v >= 20] or [names[int(np.argmax(g))]]
    return out


def table(proj: dict, method: str, year: int, pos: dict) -> dict:
    """한 해의 드래프트 명단: 타자와 투수를 한 표로. stats 는 부문 계산에 쓰는 열두 합계"""
    rows = {}
    keys = ("r", "hr", "rbi", "sb", "h", "ab", "w", "sv", "so", "er", "wh", "ip")
    for role in ("타자", "투수"):
        d = proj[role]
        for i in np.where(d["yearID"] == year)[0]:
            p = d["playerID"][i]
            v = [float(np.nan_to_num(d[method][k][i])) if k in d[method] else 0.0 for k in keys]
            fit = {"P"} if role == "투수" else {s for q in pos.get((p, year - 1), ["DH"]) for s in FITS[q]} | {"UT"}
            if p in rows:                                                                 # 오타니: 타자로 쓴다 (가치가 큰 쪽을 고르는 규칙은 두지 않는다)
                continue
            rows[p] = (fit, v)
    ids = list(rows)
    return {"playerID": ids, "fit": np.array([[s in rows[p][0] for s in SLOT] for p in ids]), "stats": np.array([rows[p][1] for p in ids])}


def category_points(S: np.ndarray, hit: np.ndarray, base: tuple | None = None) -> tuple[np.ndarray, tuple]:
    """선수 × 부문 기여. 비율 부문은 '평균 선수의 비율과의 차이 × 기회'로 바꿔 더할 수 있게 한다"""
    if base is None:
        s = S.sum(0)
        base = (s[4] / max(s[5], 1), s[9] / max(s[11], 1), s[10] / max(s[11], 1))
    avg, era, whip = base
    return np.column_stack([S[:, 0], S[:, 1], S[:, 2], S[:, 3], S[:, 4] - avg * S[:, 5], S[:, 6], S[:, 7], S[:, 8], era * S[:, 11] - S[:, 9], whip * S[:, 11] - S[:, 10]]), base


def values(t: dict, weight: np.ndarray | None = None, rounds: int = 8) -> np.ndarray:
    """선수 가치 = 부문마다 '뽑힐 선수들의 평균보다 표준편차 몇 개만큼 나은가'(z 점수)를 더하고, 같은 자리의 대체 선수 값을 뺀 것.
    weight 는 부문별 무게(없으면 모두 1). 눈금은 방법마다 같게 맞춘다 — 모의 드래프트의 잡음이 어느 방법에나 같은 크기가 되게"""
    hit = ~t["fit"][:, SLOT.index("P")]
    drafted = _fill(np.where(hit, t["stats"][:, 5], t["stats"][:, 11] * 3 + t["stats"][:, 7] * 8), t["fit"])[0]
    plain = None
    for w in ((None,) if weight is None else (None, weight)):
        for _ in range(rounds):
            _, base = category_points(t["stats"][drafted], hit[drafted])
            C, _ = category_points(t["stats"], hit, base)
            z = np.zeros(C.shape)
            for part, cols in ((hit, range(5)), (~hit, range(5, 10))):
                for c in cols:
                    m = drafted & part
                    z[part, c] = (C[part, c] - C[m, c].mean()) / C[m, c].std() * (1 if w is None else w[c])
            total = z.sum(1)
            drafted, repl = _fill(total, t["fit"])
            total = total - repl
        if plain is None:
            plain, t["z"] = total[drafted].std(), z
    return total * plain / total[drafted].std()


def _fill(score: np.ndarray, fit: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """리그 전체의 자리를 점수 순으로 채운다 → (뽑힌 선수, 선수마다 그가 갈 수 있는 자리의 대체 수준)"""
    room = np.array([SLOTS[s] * TEAMS for s in SLOT])
    drafted = np.zeros(len(score), bool)
    left_out = np.full(len(SLOT), -np.inf)
    lowest = np.full(len(SLOT), np.inf)
    for i in np.argsort(-score):
        ok = np.where(fit[i] & (room > 0))[0]
        if len(ok):
            j = ok[0]
            room[j] -= 1
            drafted[i] = True
            lowest[j] = min(lowest[j], score[i])
        else:
            left_out[fit[i]] = np.maximum(left_out[fit[i]], score[i])
    level = np.where(np.isfinite(left_out), left_out, lowest)
    return drafted, np.where(fit, level[None, :], np.inf).min(1)


def draft(boards: list[np.ndarray], fit: np.ndarray) -> np.ndarray:
    """뱀 순서 드래프트. boards[팀] = 그 팀이 매긴 선수 가치. → 선수마다 뽑은 팀(-1 은 안 뽑힘)"""
    n_team = len(boards)
    room = np.tile([SLOTS[s] for s in SLOT], (n_team, 1))
    owner = np.full(len(fit), -1)
    order = [np.argsort(-b) for b in boards]
    for r in range(sum(SLOTS.values())):
        for k in range(n_team):
            k = k if r % 2 == 0 else n_team - 1 - k
            open_ = room[k] > 0
            i = next(i for i in order[k] if owner[i] < 0 and (fit[i] & open_).any())
            owner[i] = k
            room[k, np.where(fit[i] & open_)[0][0]] -= 1
    return owner


def standings(owner: np.ndarray, S: np.ndarray, n_team: int = TEAMS) -> np.ndarray:
    """팀 × 부문 로티세리 점수 (1등 12점 … 꼴찌 1점, 동점은 평균)"""
    t = np.stack([S[owner == k].sum(0) for k in range(n_team)])
    v = np.column_stack([t[:, 0], t[:, 1], t[:, 2], t[:, 3], t[:, 4] / np.maximum(t[:, 5], 1), t[:, 6], t[:, 7], t[:, 8], -t[:, 9] / np.maximum(t[:, 11], 1), -t[:, 10] / np.maximum(t[:, 11], 1)])
    return ((v[:, None, :] > v[None, :, :]).sum(1) + 0.5 * ((v[:, None, :] == v[None, :, :]).sum(1) - 1)) + 1


def head_to_head(owner: np.ndarray, W: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """W = 주 × 선수 × 합계. 매주 모든 팀이 나머지 11팀과 겨룬다고 보고 (주간 승률, 부문 승률)을 낸다. 비기면 절반"""
    s = np.stack([W[:, owner == k].sum(1) for k in range(TEAMS)], 1)
    rate = lambda a, b: np.where(s[..., b] > 0, s[..., a] / np.maximum(s[..., b], 1 / 3), 99)  # noqa: E731
    v = np.stack([s[..., 0], s[..., 1], s[..., 2], s[..., 3], s[..., 4] / np.maximum(s[..., 5], 1), s[..., 6], s[..., 7], s[..., 8], -rate(9, 11), -rate(10, 11)], -1)
    d = v[:, :, None] - v[:, None, :]
    won = ((d > 0) + 0.5 * (d == 0)).sum(-1)
    off = ~np.eye(TEAMS, dtype=bool)
    n = len(W) * (TEAMS - 1)
    return (((won > 5) + 0.5 * (won == 5)) * off).sum((0, 2)) / n, (won * off).sum((0, 2)) / n / 10


def score_table(con: duckdb.DuckDBPyConnection, proj: dict) -> None:
    """부문별 오차. 대상 = 해마다 두 방법의 예상 출전 합 상위 타자 200명 · 투수 110명 + 지난해 세이브 상위 30명"""
    rows, years = [], np.arange(FINAL[0], FINAL[1] + 1)
    rng = np.random.default_rng(0)
    for role, den, n_top, cats in (("타자", "pa", 200, [("타석", "pa"), ("득점", "r"), ("홈런", "hr"), ("타점", "rbi"), ("도루", "sb"), ("타율", "h", "ab", 1, 100)]),
                                   ("투수", "ip", 110, [("이닝", "ip"), ("승", "w"), ("세이브", "sv"), ("삼진", "so"), ("평균자책점", "er", "ip", 9, 20), ("WHIP", "wh", "ip", 1, 20)])):
        d = proj[role]
        pool = np.zeros(len(d["yearID"]), bool)
        for y in years:
            i = np.where(d["yearID"] == y)[0]
            pool[i[np.argsort(-(d["ours"][den] + d["marcel"][den])[i])][:n_top]] = True
            if role == "투수":
                pool[i[np.argsort(-d["prev"]["sv"][i])][:30]] = True
        at = d["yearID"][pool]
        for name, c, *ratio in cats:
            get = lambda m: d[m][c][pool] if not ratio else ratio[1] * d[m][c][pool] / np.maximum(d[m][ratio[0]][pool], 1 / 3)  # noqa: E731, B023
            n = d["act"][ratio[0]][pool] if ratio else None
            w = np.where(n >= ratio[2], n, 0) if ratio else np.ones(pool.sum())
            sq = {m: np.array([(w * (get(m) - get("act")) ** 2)[at == y].sum() for y in years]) for m in ("prev", "marcel", "ours")}
            err = {m: float(np.sqrt(v.sum() / w.sum())) for m, v in sq.items()}
            b = rng.integers(0, len(years), (4000, len(years)))
            cut = 1 - sq["ours"][b].sum(1) / sq["marcel"][b].sum(1)
            show = lambda x: f"{x:.4f}"[1:] if name == "타율" else (f"{x:.3f}" if name == "WHIP" else f"{x:.2f}" if name == "평균자책점" else f"{x:.1f}")  # noqa: E731, B023
            rows.append((len(rows) + 1, name, role, int((w > 0).sum()), show(err["ours"]), show(err["marcel"]), err["marcel"] / err["prev"], err["ours"] / err["prev"],
                         float(1 - sq["ours"].sum() / sq["marcel"].sum()), float(np.quantile(cut, 0.025)), float(np.quantile(cut, 0.975)), int((sq["ours"] < sq["marcel"]).sum()), len(years)))
    forecast._rows(con, "fan_score", "ord INTEGER, category VARCHAR, role VARCHAR, n INTEGER, err VARCHAR, err_marcel VARCHAR, rel_marcel DOUBLE, rel_ours DOUBLE, "
                                     "cut DOUBLE, cut_lo DOUBLE, cut_hi DOUBLE, won INTEGER, years INTEGER", rows)


def draft_table(con: duckdb.DuckDBPyConnection, proj: dict, pos: dict, weeks: bool, reps: int = 4) -> None:
    """모의 드래프트: 한 자리만 다른 방법으로 뽑고 나머지 11자리는 상대 방법으로. 모든 자리에 사람마다 다른 잡음(표준편차 1)을 넣는다"""
    years = [y for y in range(FINAL[0], FINAL[1] + 1) if y != 2020]                         # 60경기 시즌은 뺀다
    if weeks:
        fantasy_weeks.build(con, range(years[0], years[-1] + 1))
    ways = {"marcel": [("마르셀 예측", "marcel", None), ("작년 기록 그대로", "prev", None), ("이 사이트 예측", "ours", None),
                       ("이 사이트 예측 + 헤드투헤드 무게", "ours", WEEK_WEIGHT), ("결과를 미리 안다면", "act", None)],
            "ours": [("같은 예측 · 로티세리 가치", "ours", None), ("같은 예측 · 헤드투헤드 무게", "ours", WEEK_WEIGHT)]}
    got: dict[tuple, list] = {}
    for y in years:
        t = {m: table(proj, m, y, pos) for m in ("marcel", "prev", "ours", "act")}
        fit, act = t["ours"]["fit"], t["act"]["stats"]
        W = None
        if weeks:
            at, hit = {p: i for i, p in enumerate(t["ours"]["playerID"])}, ~fit[:, SLOT.index("P")]
            r = con.execute(f"SELECT role, playerID, week, r, hr, rbi, sb, h, ab, w, sv, so, er, wh, ip FROM fan_week WHERE yearID = {y}").fetchall()
            W = np.zeros((max(x[2] for x in r), len(fit), 12))
            for role, p, k, *v in r:
                if p in at and (role == "타자") == hit[at[p]]:
                    W[k - 1, at[p]] += v
            W = W[1:-1]                                                                      # 첫 주와 마지막 주는 며칠뿐이다
        for rival, list_ in ways.items():
            board = values(t[rival])
            mine = [(name, values(t[m], w)) for name, m, w in list_]
            rng = np.random.default_rng(y)
            for _ in range(reps):
                for seat in range(TEAMS):
                    noise = rng.normal(0, 1, (TEAMS, len(fit)))
                    for name, v in mine:
                        owner = draft([(v if k == seat else board) + noise[k] for k in range(TEAMS)], fit)
                        total = standings(owner, act).sum(1)
                        h = head_to_head(owner, W) if weeks else (np.full(TEAMS, np.nan),) * 2
                        got.setdefault((rival, name), []).append((y, total[seat], float((total > total[seat]).sum() == 0), h[0][seat], h[1][seat], float((h[0] > h[0][seat]).sum() == 0) if weeks else np.nan))
    rows = []
    for (rival, name), g in got.items():
        g = np.array(g)
        first = np.array(got[(rival, ways[rival][0][0])])
        year = lambda a, c: np.array([a[a[:, 0] == y][:, c].mean() for y in years])  # noqa: E731
        num = lambda x: None if np.isnan(x) else float(x)  # noqa: E731
        better = (year(g, 1) > year(first, 1)).sum()
        better_h = (year(g, 3) > year(first, 3)).sum() if weeks else None
        rows.append((len(rows) + 1, name, "마르셀" if rival == "marcel" else "이 사이트", *(num(g[:, c].mean()) for c in (1, 2, 3, 4, 5)), int(better), None if better_h is None else int(better_h), len(years)))
    forecast._rows(con, "fan_draft", "ord INTEGER, category VARCHAR, rival VARCHAR, points DOUBLE, title DOUBLE, week_win DOUBLE, cat_win DOUBLE, first DOUBLE, won INTEGER, won_h2h INTEGER, years INTEGER", rows)


def board_table(con: duckdb.DuckDBPyConnection, proj: dict, pos: dict, year: int) -> None:
    t = table(proj, "ours", year, pos)
    v, h = values(t), values(t, WEEK_WEIGHT)
    z = t["z"]
    last = values(table(proj, "prev", year, pos))
    rank = lambda a: np.argsort(np.argsort(-a)) + 1  # noqa: E731
    top = np.sort(v)[::-1][: N_HIT + N_PIT]
    dollar = 1 + np.maximum(v, 0) * (TEAMS * 260 - (N_HIT + N_PIT)) / np.maximum(top, 0).sum()
    s = t["stats"]
    div = lambda a, b, k=1.0: np.where(b > 0, k * a / np.maximum(b, 1e-9), np.nan)  # noqa: E731
    hit = ~t["fit"][:, SLOT.index("P")]
    ids = t["playerID"]
    extra = {(p, r): (a, n) for r in ("타자", "투수") for p, a, n, y in zip(proj[r]["playerID"], proj[r]["age"], proj[r]["ours"]["pa" if r == "타자" else "ip"], proj[r]["yearID"]) if y == year}
    role = np.where(hit, "타자", "투수")
    gs = dict(con.execute(f"SELECT playerID, SUM(GS)::DOUBLE / SUM(G) FROM pitching WHERE yearID = {year - 1} GROUP BY 1").fetchall())
    spot = np.array(["/".join(pos.get((p, year - 1), ["DH"])) if b else ("SP" if gs.get(p, 0) >= 0.5 else "RP") for p, b in zip(ids, hit)])
    forecast._table(con, "fan_board", {
        "playerID": np.array(ids), "yearID": np.full(len(ids), year), "role": role, "pos": spot, "age": np.array([extra[(p, r)][0] for p, r in zip(ids, role)]),
        "value": v, "rank": rank(v), "h2h_rank": rank(h), "last_rank": rank(last), "dollar": np.where(v > 0, dollar, np.nan), "n": np.array([extra[(p, r)][1] for p, r in zip(ids, role)]),
        "r": s[:, 0], "hr": s[:, 1], "rbi": s[:, 2], "sb": s[:, 3], "avg": div(s[:, 4], s[:, 5]), "w": s[:, 6], "sv": s[:, 7], "k": s[:, 8], "era": div(s[:, 9], s[:, 11], 9.0), "whip": div(s[:, 10], s[:, 11]),
        **{f"z_{c}": z[:, i] for i, c in enumerate(CATS)}})


def build(con: duckdb.DuckDBPyConnection, weeks: bool) -> str:
    """forecast.build(fc_player) 뒤에 부른다. weeks = Retrosheet 타석 기록이 있나(없으면 헤드투헤드 칸만 빈다)"""
    last = con.execute("SELECT MAX(yearID) FROM fc_player").fetchone()[0] - 1

    def compute(c: duckdb.DuckDBPyConnection) -> None:
        proj, pos = project(c, last), positions(c)
        score_table(c, proj)
        draft_table(c, proj, pos, weeks)
        board_table(c, proj, pos, last + 1)

    code = [Path(f).read_text(encoding="utf-8") for f in (__file__, fantasy_weeks.__file__, forecast.__file__)]
    fc = str(con.execute("SELECT SUM(HASH(role, playerID, yearID, ROUND(pt_exp, 6))::HUGEINT) FROM fc_player").fetchone()[0])
    files = [[p.name, p.stat().st_size, p.stat().st_mtime_ns] for p in [LAHMAN_DIR / n for n in ("Batting.csv", "Pitching.csv", "Appearances.csv")] + (sorted(fantasy_weeks.PLAYS_DIR.glob("20[12]*.parquet")) if weeks else [])]
    key = hashlib.sha256(json.dumps([code, fc, files, weeks]).encode("utf-8")).hexdigest()[:16]
    return forecast._cached(con, "fantasy", key, ["fan_score", "fan_draft", "fan_board"], compute)


def seal(con: duckdb.DuckDBPyConnection, path: Path) -> int:
    """다음 시즌 예측(우리·마르셀)을 파일로 고정한다 — 그 시즌 기록이 나온 뒤 score_table 과 같은 방법으로 채점한다"""
    last = con.execute("SELECT MAX(yearID) FROM fc_player").fetchone()[0] - 1
    if path.exists():
        raise SystemExit(f"이미 있다: {path.name} — 봉인한 예측은 덮어쓰지 않는다")
    proj = project(con, last)
    keys = ("pa", "r", "hr", "rbi", "sb", "h", "ab", "ip", "w", "sv", "so", "er", "wh")
    n = 0
    with path.open("w", encoding="utf-8", newline="\n") as f:
        f.write("role,playerID,yearID," + ",".join(f"{k}_{m}" for m in ("ours", "marcel") for k in keys) + "\n")
        for role, d in proj.items():
            for i in np.where(d["yearID"] == last + 1)[0]:
                f.write(f"{role},{d['playerID'][i]},{last + 1}," + ",".join(f"{d[m][k][i]:.4f}" if k in d[m] else "" for m in ("ours", "marcel") for k in keys) + "\n")
                n += 1
    return n


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1:] != ["--seal"]:
        raise SystemExit("쓰임: fantasy.py --seal  (다음 시즌 예측을 models/fantasy_<해>.csv 로 고정)")
    db = duckdb.connect(str(PIPELINE_DIR / "build" / "lahman.duckdb"), read_only=True)
    target = PIPELINE_DIR / "models" / f"fantasy_{db.execute('SELECT MAX(yearID) FROM fc_player').fetchone()[0]}.csv"
    print(f"→ {target.name}  ({seal(db, target)}명)")
