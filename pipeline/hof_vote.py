"""명예의 전당 기자단 투표 예측 — 지난 투표만 보고 다음 투표의 득표율과 입성 확률을 낸다.

후보를 둘로 나눠 따로 맞힌다. 둘 다 정규 사전분포(= 능형 벌점)를 둔 로지스틱 회귀이고, 최근 투표일수록 크게 본다.
  신입   첫 투표. 득표율 ← 통산 성적(JAWS · 안타 · 홈런 · 승 · 세이브 · 상 · 올스타 · 포지션)
  재수   지난해 5% 이상 받고 남은 후보. 득표율 ← 지난해 득표율, 몇 번째 투표인지, 마지막 기회인지, 올해 신입이 얼마나 센지
득표율의 흩어짐은 베타 분포로 둔다: 분산 = p(1 − p) ÷ (φ + 1). φ 는 앞선 투표들이 실제로 빗나간 크기에서 정한다.
계수의 불확실성(라플라스 근사)과 베타 분포를 함께 추첨해 80% 범위 · 입성(75%) 확률 · 탈락(5% 미만) 확률을 낸다.

만드는 표: hv_cand (후보 × 투표), 분석 hof_vote 가 읽는다. WAR 표를 쓰므로 사용자 지표 뒤에 부른다.
"""

from __future__ import annotations

from pathlib import Path

import duckdb
import numpy as np

PIPELINE_DIR = Path(__file__).resolve().parent
LAHMAN_DIR = PIPELINE_DIR.parent / "data" / "lahman"
FIRST = 1980            # 학습에 쓰는 첫 투표. 5% 규정과 후보 심사가 지금 꼴로 자리 잡은 뒤
DEV = (1992, 2014)      # 모형을 고르는 기간
FINAL = (2015, 2025)    # 남겨 둔 기간
HALF_LIFE = {"new": 60.0, "back": 10.0}      # 투표의 무게가 절반이 되는 햇수
L2 = {"new": 1.0, "back": 0.1}               # 벌점 (표준화한 계수의 사전 정밀도)
DRAWS = 20000
# Lahman 에 아직 없는 투표: 새 후보 명단(votes 빈 칸)과 결과. 출처는 reference/README.md
BALLOTS = PIPELINE_DIR / "reference" / "hof_ballots.csv"

FEATURE_SQL = """
WITH season AS (
    SELECT playerID, yearID, SUM(war) AS war, SUM(adj) AS adj FROM (
        SELECT playerID, yearID, war, war_fld_career_adj AS adj FROM war_batting_stint
        UNION ALL SELECT playerID, yearID, COALESCE(war, war_r), 0 FROM war_pitching_stint) GROUP BY ALL
), war AS (
    SELECT playerID, SUM(war) + SUM(adj) AS career, SUM(war) FILTER (WHERE rn <= 7) AS war7
    FROM (SELECT *, ROW_NUMBER() OVER (PARTITION BY playerID ORDER BY war DESC) AS rn FROM season) GROUP BY ALL
), bat AS (SELECT playerID, SUM(G) AS g, SUM(H) AS h, SUM(HR) AS hr FROM batting GROUP BY ALL),
pit AS (SELECT playerID, SUM(G) AS pg, SUM(GS) AS gs, SUM(W) AS wins, SUM(SV) AS sv
    FROM read_csv('{lahman}/Pitching.csv', header = true, nullstr = '') GROUP BY ALL),
aw AS (
    SELECT playerID, COUNT(*) FILTER (WHERE awardID = 'Most Valuable Player') AS mvp, COUNT(*) FILTER (WHERE awardID = 'Cy Young Award') AS cy
    FROM read_csv('{lahman}/AwardsPlayers.csv', header = true, all_varchar = true) GROUP BY ALL
), stars AS (SELECT playerID, COUNT(DISTINCT yearID) AS asg FROM read_csv('{lahman}/AllstarFull.csv', header = true, all_varchar = true) GROUP BY ALL),
catch AS (SELECT playerID, SUM(G_c) / NULLIF(SUM(G_all), 0) AS c_share FROM appearances GROUP BY ALL)
SELECT p.playerID, COALESCE(w.career, 0) AS war, COALESCE(w.war7, 0) AS war7, COALESCE(h, 0) AS h, COALESCE(hr, 0) AS hr, COALESCE(g, 0) AS g,
       COALESCE(pg, 0) AS pg, COALESCE(gs, 0) AS gs, COALESCE(wins, 0) AS wins, COALESCE(sv, 0) AS sv,
       COALESCE(mvp, 0) AS mvp, COALESCE(cy, 0) AS cy, COALESCE(asg, 0) AS asg, COALESCE(c_share, 0) AS c_share
FROM people p LEFT JOIN war w USING (playerID) LEFT JOIN bat USING (playerID) LEFT JOIN pit USING (playerID)
LEFT JOIN aw USING (playerID) LEFT JOIN stars USING (playerID) LEFT JOIN catch USING (playerID)
WHERE p.playerID IN (SELECT playerID FROM hv_ballot)
"""


def limit(year: int, first: int) -> int:
    """투표에 오를 수 있는 횟수: 2014년까지 15번, 2015년부터 10번(그때 이미 10번을 넘긴 셋은 15번 그대로)"""
    return 15 if year < 2015 or first <= 2004 else 10


def ramp(x: np.ndarray, lo: float, hi: float) -> np.ndarray:
    """고비 기록에 얼마나 가까운가: lo 이하 0, hi 이상 1. 위를 막아 두어야 본즈의 762홈런 같은 값에 계수가 끌려가지 않는다"""
    return np.clip((x - lo) / (hi - lo), 0, 1)


def fit(X: np.ndarray, y: np.ndarray, w: np.ndarray, l2: float) -> dict:
    """득표율에 대한 로지스틱 회귀(정규 사전분포)와 그 불확실성. phi = 베타 분포의 집중도"""
    mu, sd = np.average(X, axis=0, weights=w), X.std(0)
    mu[0], sd[0] = 0, 1
    sd[sd == 0] = 1
    Z = (X - mu) / sd
    reg = np.eye(Z.shape[1]) * l2
    reg[0, 0] = 1e-6
    c = np.zeros(Z.shape[1])
    start = np.average(y, weights=w)
    c[0] = np.log(start / (1 - start))

    def loss(b: np.ndarray) -> float:                                            # 음의 로그 사후확률
        e = Z @ b
        return float((w * (np.logaddexp(0, e) - y * e)).sum() + b @ reg @ b / 2)

    now = loss(c)
    for _ in range(200):
        p = 1 / (1 + np.exp(-Z @ c))
        v = w * p * (1 - p)
        step = np.linalg.solve((Z * v[:, None]).T @ Z + reg, Z.T @ (w * (y - p)) - reg @ c)
        size = 1.0
        while (then := loss(c + size * step)) > now and size > 1e-6:             # 뉴턴 걸음이 지나치면 절반씩 줄인다
            size /= 2
        c, gain, now = c + size * step, now - then, then
        if gain < 1e-10:
            break
    p = 1 / (1 + np.exp(-Z @ c))
    v = w * p * (1 - p)
    H = (Z * v[:, None]).T @ Z
    cov = np.linalg.inv(H + reg)
    df = np.trace(cov @ H)                                                       # 실제로 쓴 자유도
    disp = (w * (y - p) ** 2).sum() / v.sum() * w.sum() / max(w.sum() - df, 1)   # = 1 / (phi + 1)
    return {"mu": mu, "sd": sd, "coef": c, "cov": cov * disp, "phi": 1 / disp - 1}


def expect(m: dict, X: np.ndarray) -> np.ndarray:
    return 1 / (1 + np.exp(-((X - m["mu"]) / m["sd"]) @ m["coef"]))


def draws(m: dict, X: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """후보 × 추첨: 계수를 사후분포에서 뽑고, 그 기댓값 둘레의 베타 분포에서 득표율을 뽑는다"""
    c = rng.multivariate_normal(m["coef"], m["cov"], DRAWS, method="cholesky")
    p = np.clip(1 / (1 + np.exp(-((X - m["mu"]) / m["sd"]) @ c.T)), 1e-5, 1 - 1e-5)
    return rng.beta(p * m["phi"], (1 - p) * m["phi"])


def load(con: duckdb.DuckDBPyConnection) -> tuple[dict, int]:
    """후보 × 투표 표와 재료. 마지막 투표 다음 해의 후보도 붙인다(득표율은 빈 값)"""
    extra = f"UNION ALL SELECT playerID, yearID::INTEGER, votes::DOUBLE, ballots::DOUBLE FROM read_csv('{BALLOTS.as_posix()}', header = true, all_varchar = true, nullstr = '') WHERE yearID::INTEGER > (SELECT MAX(yearID) FROM hall_of_fame WHERE votedBy = 'BBWAA')" if BALLOTS.exists() else ""
    con.execute(f"""CREATE OR REPLACE TABLE hv_ballot AS
        SELECT playerID, yearID, votes::DOUBLE AS votes, ballots::DOUBLE AS ballots FROM hall_of_fame
        WHERE votedBy = 'BBWAA' AND yearID >= {FIRST - 4} AND playerID <> 'rosepe01' {extra}""")   # 로즈: 후보 자격 없이 이름을 적어 낸 표
    last = con.execute("SELECT MAX(yearID) FROM hv_ballot WHERE votes IS NOT NULL").fetchone()[0]
    seen: dict[str, list] = {}
    for p, y, s in con.execute(f"SELECT playerID, yearID, votes / ballots FROM hv_ballot WHERE yearID <= {last} ORDER BY yearID").fetchall():
        seen.setdefault(p, []).append((y, s))
    rows = [(p, y, i + 1, h[i - 1][1] if i else np.nan, s, h[0][0]) for p, h in seen.items() for i, (y, s) in enumerate(h)]
    for p, h in seen.items():
        if h[-1][0] == last and 0.05 <= h[-1][1] < 0.75 and len(h) < limit(last + 1, h[0][0]):
            rows.append((p, last + 1, len(h) + 1, h[-1][1], np.nan, h[0][0]))
    rows += [(p, last + 1, 1, np.nan, np.nan, last + 1) for (p,) in con.execute(f"SELECT playerID FROM hv_ballot WHERE yearID = {last + 1} AND votes IS NULL").fetchall()]
    rows.sort(key=lambda r: (r[1], r[0]))
    d = {k: np.array(v) for k, v in zip(("playerID", "year", "n", "prev", "share", "first"), zip(*rows))}
    q = con.execute(FEATURE_SQL.replace("{lahman}", LAHMAN_DIR.as_posix()))
    names = [c[0] for c in q.description][1:]
    f = {r[0]: r[1:] for r in q.fetchall()}
    for j, k in enumerate(names):
        d[k] = np.array([f[p][j] for p in d["playerID"]], float)
    return d, last


def new_columns(d: dict) -> np.ndarray:
    pitcher = d["pg"] >= 0.5 * d["g"]
    relief = pitcher & (d["gs"] < 0.5 * d["pg"])
    jaws = np.clip((d["war"] + d["war7"]) / 2, 0, 75) / 20
    d["jaws20"], d["relief"] = jaws, relief
    return np.column_stack([np.ones(len(jaws)), jaws, pitcher & ~relief, relief, d["c_share"] > 0.5,
                            ramp(d["h"], 1800, 3000), ramp(d["hr"], 250, 500), ramp(d["wins"], 170, 300), ramp(d["sv"], 250, 500),
                            np.minimum(d["mvp"], 3), np.minimum(d["cy"], 3), np.minimum(d["asg"], 12) / 5])


def back_columns(d: dict, strength: dict[int, float]) -> np.ndarray:
    """strength[해] = 그해 신입의 예상 득표율 합. 지난해 신입과 입성자는 실제 득표율을 쓴다"""
    new = d["n"] == 1
    was_new = {y: d["share"][new & (d["year"] == y)].sum() for y in np.unique(d["year"])}
    left = {y: d["share"][(d["share"] >= 0.75) & (d["year"] == y)].sum() for y in np.unique(d["year"])}
    prev = np.clip(d["prev"], 0.004, 0.996)
    final = np.array([limit(y, f) == n for y, f, n in zip(d["year"], d["first"], d["n"])])
    at = lambda t, k: np.array([t.get(y - k, 0) for y in d["year"]])  # noqa: E731
    return np.column_stack([np.ones(len(prev)), np.log(prev / (1 - prev)), at(strength, 0), at(was_new, 1), at(left, 1),
                            d["n"] == 2, final, d["n"] / 5, d["jaws20"], d["relief"]])


def walk(d: dict, last: int) -> dict[str, np.ndarray]:
    """해마다 그 전 투표만으로 맞혀 본다. 1983년부터 신입, DEV 첫 해부터 재수도"""
    new = d["n"] == 1
    back = ~new & (d["prev"] >= 0.05)
    out = {k: np.full(len(new), np.nan) for k in ("exp", "lo", "hi", "p_in", "p_out", "simple")}
    X, strength = new_columns(d), {}
    rng = np.random.default_rng(2026)
    B = None
    for t in range(1983, last + 2):
        for part, on in (("new", new), ("back", back)):
            te = on & (d["year"] == t)
            if part == "back":
                B = back_columns(d, strength)
                if t < DEV[0]:
                    continue
            cols = X if part == "new" else B
            tr = on & (d["year"] < t) & (d["year"] >= (FIRST if part == "new" else 1983))
            m = fit(cols[tr], d["share"][tr], 0.5 ** ((t - 1 - d["year"][tr]) / HALF_LIFE[part]), L2[part])
            if te.any():
                out["exp"][te] = expect(m, cols[te])
                if t >= DEV[0]:
                    s = draws(m, cols[te], rng)
                    out["lo"][te], out["hi"][te] = np.quantile(s, 0.1, axis=1), np.quantile(s, 0.9, axis=1)
                    out["p_in"][te], out["p_out"][te] = (s >= 0.75).mean(1), (s < 0.05).mean(1)
                    # 견줄 단순한 방법 — 신입: JAWS 하나로 맞춘 같은 회귀, 재수: 지난해 + 최근 10년 평균 오름폭
                    if part == "new":
                        out["simple"][te] = expect(fit(X[tr][:, :2], d["share"][tr], np.ones(tr.sum()), 0.1), X[te][:, :2])
                    else:
                        r = back & (d["year"] < t) & (d["year"] >= t - 10)
                        out["simple"][te] = d["prev"][te] + (d["share"][r] - d["prev"][r]).mean()
            if part == "new":
                strength[t] = float(np.nansum(out["exp"][te]))
    out["kind"] = np.where(new, "신입", np.where(back, "재수", ""))
    return out


def build(con: duckdb.DuckDBPyConnection) -> None:
    import forecast  # noqa: PLC0415
    d, last = load(con)
    q = walk(d, last)
    keep = (d["year"] >= DEV[0]) & np.isfinite(q["exp"])
    pick = lambda a: a[keep]  # noqa: E731
    forecast._table(con, "hv_cand", {"playerID": pick(d["playerID"]), "yearID": pick(d["year"]).astype(int), "n": pick(d["n"]).astype(int), "kind": pick(q["kind"]),
                                     "prev": pick(d["prev"]), "share": pick(d["share"]), "jaws": pick((d["war"] + d["war7"]) / 2),
                                     **{k: pick(q[k]) for k in ("exp", "lo", "hi", "p_in", "p_out", "simple")}})
