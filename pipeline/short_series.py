"""단기전의 운 — 더 강한 팀이 우승하나 (분석 postseason_luck 의 재료).

run.py 가 부른다. 정규 시즌 경기 승패만으로 팀 전력의 사후 분포를 구하고, 그해 실제 대진표에 넣어
'가장 강한 팀이 우승할 확률'과 '우승 팀이 실제로 가장 강한 팀이었을 확률'을 낸다. 포스트시즌 결과는 전력 추정에 쓰지 않는다.

모형 (해마다 따로)
  P(홈 팀 승) = 로지스틱(홈 이점 + 전력_홈 − 전력_원정 + 리그 차)     브래들리-테리
  전력 ~ N(0, τ²), τ 는 앞뒤 5년의 정규 시즌으로 정한다(주변 가능도). 리그 차(AL − NL) ~ N(0, λ²)
  1996년까지는 두 리그가 정규 시즌에 만나지 않아 리그 차를 알 수 없다 → λ 만큼 불확실한 채로 둔다
  λ 는 인터리그가 있는 1997년 이후로 정한 상수다

알려진 단순화 — 화면 설명에도 적는다
  포스트시즌 경기의 홈 이점은 넣지 않는다(7차전에서 1~2%p). 부상·시즌 중 보강·에이스를 몰아 쓰는 운용은 모른다.
  1903–1907년은 경기 기록이 없어 팀 승패와 고른 일정(리그 안 모든 상대와 같은 수)으로 대신한다 — 승패만 쓰는 모형에서는 같은 정보다
"""

from __future__ import annotations

import math
import re
from pathlib import Path

import duckdb
import numpy as np

FIRST_YEAR = 1903
DRAWS = 4000
TAUS = np.array([0.10, 0.15, 0.20, 0.25, 0.30, 0.35, 0.40, 0.50, 0.60])
TAU_WINDOW = 5          # 앞뒤 몇 해의 정규 시즌으로 τ 를 정하나
HOME_SD = 0.3           # 홈 이점의 사전 표준편차 (자료가 많아 결과에 영향이 없다)
LEAGUE_GAP = 0.10       # 리그 차의 사전 표준편차 — 1997–2025년 인터리그로 보면 0.09 (league_gap_sd())


def stage(round_: str) -> int:
    """한 해 안에서 치르는 순서 (src/lib/postseason.ts roundStage 와 같다)"""
    if re.search(r"WC\d?$", round_):
        return 1
    if re.search(r"DS\d$|DIV$", round_):
        return 2
    return 4 if round_ == "WS" else 3


def expit(x: np.ndarray) -> np.ndarray:
    return 1 / (1 + np.exp(-x))


def fit(X: np.ndarray, wins: np.ndarray, games: np.ndarray, prior: np.ndarray) -> tuple[np.ndarray, np.ndarray, float]:
    """(최빈값, 공분산, 로그 주변 가능도) — 로지스틱 + 정규 사전의 라플라스 근사. 행마다 games 경기 가운데 wins 승"""
    b = np.zeros(X.shape[1])
    for _ in range(12):
        p = expit(X @ b)
        H = (X * (games * p * (1 - p))[:, None]).T @ X + np.diag(prior)
        step = np.linalg.solve(H, X.T @ (wins - games * p) - prior * b)
        b = b + step
        if np.abs(step).max() < 1e-8:
            break
    p = expit(X @ b)
    H = (X * (games * p * (1 - p))[:, None]).T @ X + np.diag(prior)
    loglik = float(np.sum(wins * np.log(p) + (games - wins) * np.log(1 - p)))
    evidence = loglik - 0.5 * float(np.sum(prior * b * b)) + 0.5 * float(np.sum(np.log(prior))) - 0.5 * np.linalg.slogdet(H)[1]
    return b, np.linalg.inv(H), evidence


def even_schedule(clubs: list[tuple]) -> list[tuple]:
    """경기 기록이 없는 해: 리그 안 모든 상대와 같은 수를 치렀다고 보고 맞대결 승수를 채운다.
    맞대결 = 반반 + (두 팀의 승패 차의 차) ÷ (2 × 팀 수) → 상대마다 더하면 그 팀의 실제 승수가 된다.
    승패만 쓰는 모형의 답은 팀별 승수와 일정에만 달려 있어, 일정이 고르면 경기 기록이 있는 것과 같다"""
    rows = []
    for i, (t, lg, w, l) in enumerate(clubs):
        same = [c for c in clubs if c[1] == lg]
        for o, olg, ow, ol in clubs[i + 1:]:
            if olg == lg:
                games = (w + l + ow + ol) / 2 / (len(same) - 1)
                rows.append((t, o, games / 2 + ((w - l) - (ow - ol)) / 2 / len(same), games))
    return rows


def load_season(con: duckdb.DuckDBPyConnection, year: int) -> tuple[list[str], dict[str, str], np.ndarray, np.ndarray, np.ndarray]:
    """(팀, 팀→리그, 설계 행렬, 홈 승, 경기 수). 열 = 팀들 + 홈 이점 + 리그 차"""
    clubs = con.execute("SELECT teamID, lgID, W, L FROM teams WHERE yearID = ? AND lgID IN ('AL', 'NL') ORDER BY teamID", [year]).fetchall()
    league = {t: lg for t, lg, _, _ in clubs}
    teams = list(league)
    at = {t: i for i, t in enumerate(teams)}
    n = len(teams)
    rows = con.execute(
        """SELECT home_team, away_team, SUM((final_h > final_v)::INT), COUNT(*) FROM pbp_game_results
           WHERE yearID = ? AND final_h <> final_v GROUP BY 1, 2 ORDER BY 1, 2""", [year]).fetchall()
    rows = [r for r in rows if r[0] in at and r[1] in at]
    known_home = bool(rows)
    if not rows:
        rows = even_schedule(clubs)
    X = np.zeros((len(rows), n + 2))
    for i, (h, a, _, _) in enumerate(rows):
        X[i, at[h]], X[i, at[a]] = 1, -1
        X[i, n] = known_home              # 홈·원정을 모르면 0
        X[i, n + 1] = (league[h] == "AL") - (league[a] == "AL")
    return teams, league, X, np.array([float(r[2]) for r in rows]), np.array([float(r[3]) for r in rows])


def prior_of(n: int, tau: float, gap: float = LEAGUE_GAP) -> np.ndarray:
    return np.array([1 / tau ** 2] * n + [1 / HOME_SD ** 2, 1 / gap ** 2])


def league_gap_sd(con: duckdb.DuckDBPyConnection) -> tuple[float, float]:
    """인터리그가 있는 해들로 본 리그 차의 표준편차 (잡음을 뺀 값, 평균) — LEAGUE_GAP 의 근거"""
    est, var = [], []
    for year in range(1997, con.execute("SELECT MAX(yearID) FROM pbp_game_results").fetchone()[0] + 1):
        if year == 2020:
            continue        # 같은 지역 팀끼리만 만났다
        teams, _, X, w, g = load_season(con, year)
        b, V, _ = fit(X, w, g, prior_of(len(teams), 0.3, gap=10))
        est.append(b[-1])
        var.append(V[-1, -1])
    est, var = np.array(est), np.array(var)
    return float(math.sqrt(max(np.mean(est ** 2) - np.mean(var), 0))), float(est.mean())


def series_win(p: np.ndarray, need: int) -> np.ndarray:
    """한 경기 이길 확률 p 인 팀이 need 승을 먼저 할 확률"""
    return sum(math.comb(need - 1 + j, j) * p ** need * (1 - p) ** j for j in range(need))


def build(con: duckdb.DuckDBPyConnection, lahman_dir: Path) -> None:
    con.execute(f"""CREATE OR REPLACE TABLE series_post AS
        SELECT yearID::INTEGER AS yearID, round, teamIDwinner AS winner, teamIDloser AS loser, wins::INTEGER AS wins,
               losses::INTEGER AS losses, ties::INTEGER AS ties
        FROM read_csv('{(lahman_dir / "SeriesPost.csv").as_posix()}', header = true, all_varchar = true)
        WHERE lgIDwinner IN ('AL', 'NL') AND lgIDloser IN ('AL', 'NL')""")
    years = [r[0] for r in con.execute(
        "SELECT DISTINCT yearID FROM series_post WHERE round = 'WS' AND yearID >= ? ORDER BY 1", [FIRST_YEAR]).fetchall()]
    seasons = {y: load_season(con, y) for y in range(FIRST_YEAR, max(years) + 1)}
    evidence = {y: np.array([fit(X, w, g, prior_of(len(t), tau))[2] for tau in TAUS]) for y, (t, _, X, w, g) in seasons.items()}

    team_rows, series_rows = [], []
    for year in years:
        near = sum(evidence[y] for y in evidence if abs(y - year) <= TAU_WINDOW)
        tau = float(TAUS[int(np.argmax(near))])
        teams, league, X, w, g = seasons[year]
        n = len(teams)
        b, V, _ = fit(X, w, g, prior_of(n, tau))
        draws = np.random.default_rng(year).multivariate_normal(b, V, size=DRAWS, method="cholesky")
        strength = draws[:, :n] + draws[:, [n + 1]] * np.array([(league[t] == "AL") - 0.5 for t in teams])
        strength -= strength.mean(axis=1, keepdims=True)            # 그해 평균 팀 = 0
        at = {t: i for i, t in enumerate(teams)}
        best = strength.argmax(axis=1)

        # 대진표: 앞 라운드에서 이기고 올라온 팀의 자리에는 그 시리즈를 통째로 끼운다 (실제와 다르게 이긴 경우까지 센다)
        rows = con.execute("SELECT round, winner, loser, wins FROM series_post WHERE yearID = ?", [year]).fetchall()
        rows = sorted((r for r in rows if r[1] in at and r[2] in at), key=lambda r: (stage(r[0]), r[0]))
        came_from: dict[str, dict[str, np.ndarray]] = {}
        for round_, winner, loser, need in rows:
            left = came_from.pop(winner, {winner: np.ones(DRAWS)})
            right = came_from.pop(loser, {loser: np.ones(DRAWS)})
            out = {t: np.zeros(DRAWS) for t in {**left, **right}}
            for a, pa in left.items():
                for z, pz in right.items():
                    beat = series_win(expit(strength[:, at[a]] - strength[:, at[z]]), need)
                    out[a] += pa * pz * beat
                    out[z] += pa * pz * (1 - beat)
            came_from[winner] = out
            diff = strength[:, at[winner]] - strength[:, at[loser]]
            series_rows.append((year, round_, need, winner, loser, float((diff > 0).mean()),
                                float(series_win(expit(diff), need).mean()), float(series_win(expit(np.abs(diff)), need).mean())))
        champion = rows[-1][1]
        title = came_from[champion]
        assert len(came_from) == 1 and abs(sum(v.mean() for v in title.values()) - 1) < 1e-9, f"{year} 대진표가 하나로 모이지 않는다"
        best_title = sum(float((title[t] * (best == at[t])).mean()) for t in title)   # 진짜 가장 강한 팀이 우승할 확률
        order = np.argsort(-strength.mean(axis=0))
        for t, p in title.items():
            s = strength[:, at[t]]
            team_rows.append((year, t, league[t], len(title), float(expit(s).mean()), int(np.where(order == at[t])[0][0]) + 1,
                              float((best == at[t]).mean()), float(p.mean()), int(t == champion), best_title, tau))

    con.execute("""CREATE OR REPLACE TABLE ss_team (yearID INTEGER, teamID VARCHAR, lgID VARCHAR, n_post INTEGER, strength DOUBLE,
        strength_rank INTEGER, p_best DOUBLE, p_title DOUBLE, won INTEGER, best_title DOUBLE, tau DOUBLE)""")
    con.executemany("INSERT INTO ss_team VALUES (?,?,?,?,?,?,?,?,?,?,?)", team_rows)
    con.execute("""CREATE OR REPLACE TABLE ss_series (yearID INTEGER, round VARCHAR, need INTEGER, winner VARCHAR, loser VARCHAR,
        p_winner_stronger DOUBLE, p_winner DOUBLE, p_stronger DOUBLE)""")
    con.executemany("INSERT INTO ss_series VALUES (?,?,?,?,?,?,?,?)", series_rows)
