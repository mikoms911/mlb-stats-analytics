"""예측 백테스트 — 경기 승패 · 팀 승률 · 선수 다음 시즌(성적·출전). 두 판 공통(Lahman + Retrosheet 만 쓴다). run.py 가 부른다.

    pipeline/.venv/Scripts/python -I pipeline/forecast.py --leak-test     # 미래 정보가 새는지 시험. 재료 계산을 고치면 돌릴 것

모든 채점은 같은 규칙이다(walk-forward): 어떤 해·어떤 날을 예측할 때 그 전 기록만 쓰고, 계수도 그 전 해들로만 다시 맞춘다.
  1965–2014년  모형을 고르는 데 쓴 기간 (재료·감쇠 기간·학습 기간을 여기서 비교했다)
  2015–2025년  남겨 둔 기간. 모형을 다 정한 뒤 한 번만 열었다(2026-12-26). 이 결과를 보고 다시 고치면 시험이 아니게 된다
               출전 모형은 12-28에 바꿨다(v2). 깨끗한 시험은 봉인해 둔 2026년 예측이다
상세·고른 과정·버린 재료는 docs/forecast.md. 고치기 전에 읽을 것.

경기 모형
  선수 평가  날마다 '전날까지'의 타석 결과를 삼진·볼넷·홈런·인플레이 넷으로 나눠, 오래된 기록은 반감기로 줄이고
             적은 표본은 리그 평균 쪽으로 당긴 타석당 득점 가치 (RATING). 구장 영향을 뺀다
  경기 재료  타선(선발 출장 타자) · 투수(선발 × 예상 몫 + 구원진) · 수비(인플레이 타구) · 팀 전적(Elo) ·
             표본이 적은 타자 비율 · 선발의 구원 등판 비율 · 상대 선발이 평소보다 불리한 손의 타자를 만나는 정도
  결합       로지스틱 회귀. 해마다 직전 30년으로 다시 맞춘다
  실제 선발 명단을 쓰므로 '선발 명단 발표 뒤' 예측이다.

만드는 표
  fc_game (gid, yearID, home_team, away_team, home_win, p_home, p_elo, p_ours)
  fc_signal (signal, kind, ord, period, gain, lo, hi, total, years_better, years)
  fc_team (yearID, teamID, …)   fc_player (role, playerID, yearID, …, pt_play 뛸 확률, pt_exp 기대 출전)   fc_board (task, period, …)
  fc_statcast (role, playerID, yearID, base, adj, …)   Savant 자료가 있는 로컬 열람판만 (statcast_table)
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path

import duckdb
import numpy as np

PIPELINE_DIR = Path(__file__).resolve().parent
APP_DIR = PIPELINE_DIR.parent
PLAYS_DIR = APP_DIR / "data" / "raw" / "retrosheet" / "plays"
CACHE_DIR = PIPELINE_DIR / "build" / "forecast_cache"

DEV = (1965, 2014)
FINAL = (2015, 2025)
# 그 뒤의 새 해("new")는 자료를 바꾸면 자동으로 따로 채점된다 — 모형을 정한 뒤에 치른 시즌이라 가장 깨끗한 시험이다
FIRST_YEAR = 1947          # 선수 평가를 쌓기 시작하는 해 (1950년부터 전 경기가 있다)
WINDOW = 30                # 경기 모형의 학습 기간(년)

# 타석 결과의 득점 가중치(wOBA 꼴)와 타석당 득점으로 바꾸는 배율. 해마다 조금 다르지만 상대 비교라 고정한다
WEIGHT = {"bb": 0.69, "b1": 0.88, "b2": 1.25, "b3": 1.59, "hr": 2.05}
WOBA_SCALE = 1.2
# (반감기 일, 리그 평균을 섞는 타석 수, 처음 보는 선수의 리그 대비 값) — DEV 기간의 다음 경기 예측 오차로 골랐다
RATING = {
    "bat": {"k": (300, 40, 0.0286), "bb": (300, 60, -0.0064), "hr": (500, 100, -0.0057), "ip": (800, 400, -0.0067)},
    "pit": {"k": (220, 60, -0.0080), "bb": (300, 90, 0.0109), "hr": (800, 700, 0.0007), "ip": (500, 1200, 0.0023)},
}
RAW_RATING = {role: {c: (hl, 5, 0.0) for c, (hl, _, _) in p.items()} for role, p in RATING.items()}   # 표본 보정을 뺀 판(비교용)
ELO_K, ELO_HOME, ELO_CARRY = 3.0, 24.0, 0.6
SLOT_PA = np.array([0, 1.11, 1.08, 1.06, 1.03, 1.01, 0.98, 0.96, 0.93, 0.90])     # 타순별 타석 비중
RUNS_PER_PA = 0.115
TEAM_GAMES = 10            # 팀 예측: 개막 뒤 이만큼 치르고 남은 시즌을 맞힌다


def periods(last: int) -> list[tuple[str, tuple[int, int]]]:
    return [("dev", DEV), ("final", FINAL)] + ([("new", (FINAL[1] + 1, last))] if last > FINAL[1] else [])


# ---------------------------------------------------------------- 공통 계산

def decayed_before(x: np.ndarray, code: np.ndarray, day: np.ndarray, half_life: float) -> np.ndarray:
    """행마다 같은 code 의 '전날까지' 지수 감쇠 합. 행은 (code, day) 순이어야 한다.

    누적합 하나로 하면 앞 선수의 큰 값이 뒤 선수의 정밀도를 깨뜨린다(반감기가 짧으면 넘치기도 한다)
    → 모든 선수의 k번째 행을 한꺼번에 갱신한다. 같은 날 행은 서로의 값을 보지 않는다(더블헤더)."""
    x = np.asarray(x, float)
    n = len(x)
    start = np.ones(n, bool)
    start[1:] = code[1:] != code[:-1]
    si = np.flatnonzero(start)
    ln = np.diff(np.r_[si, n])
    o = np.argsort(-ln, kind="stable")
    si, ln = si[o], ln[o]
    lam = np.log(2) / half_life
    out = np.empty(n)
    total, pending, last = np.zeros(len(si)), np.zeros(len(si)), day[si].astype(float)
    alive = np.searchsorted(-ln, -np.arange(1, ln[0] + 1), side="right")
    for k in range(ln[0]):
        m = alive[k]
        idx = si[:m] + k
        gap = day[idx] - last[:m]
        new = gap > 0
        t, p = total[:m], pending[:m]
        t[new] = (t[new] + p[new]) * np.exp(-lam * gap[new])
        p[new] = 0
        last[:m] = day[idx]
        out[idx] = t
        p += x[idx]
    return out


def league_before(day: np.ndarray, x: np.ndarray, n: np.ndarray, half_life: float = 60) -> np.ndarray:
    """그 전날까지의 리그 평균 (감쇠)"""
    u, inv = np.unique(day, return_inverse=True)
    sx, sn = np.bincount(inv, x), np.bincount(inv, n)
    zero = np.zeros(len(u))
    a, b = decayed_before(sx, zero, u, half_life), decayed_before(sn, zero, u, half_life)
    m = np.where(b > 0, a / np.maximum(b, 1e-9), 0.0)
    m[0] = sx[0] / max(sn[0], 1)
    return m[inv]


def logistic(X: np.ndarray, t: np.ndarray, start: np.ndarray | None = None, l2: float = 1e-4) -> np.ndarray:
    """로지스틱 회귀 (뉴턴법). 첫 열은 상수항(벌점 없음)"""
    b = np.zeros(X.shape[1]) if start is None else start.copy()
    reg = np.eye(X.shape[1]) * l2 * len(t)
    reg[0, 0] = 0
    for _ in range(25):
        p = 1 / (1 + np.exp(-X @ b))
        s = np.linalg.solve((X * (p * (1 - p))[:, None]).T @ X + reg, X.T @ (t - p) - reg @ b)
        b += s
        if np.abs(s).max() < 1e-7:
            break
    return b


def ridge(X: np.ndarray, y: np.ndarray, w: np.ndarray, Xnew: np.ndarray, l2: float) -> np.ndarray:
    """가중 능형 회귀로 맞추고 Xnew 를 예측한다. 첫 열은 상수항"""
    mu, sd = X.mean(0), X.std(0)
    mu[0], sd[0] = 0, 1
    sd[sd == 0] = 1
    Z = (X - mu) / sd
    reg = np.eye(Z.shape[1]) * w.sum() * l2
    reg[0, 0] = 0
    c = np.linalg.solve((Z * w[:, None]).T @ Z + reg, (Z * w[:, None]).T @ y)
    return ((Xnew - mu) / sd) @ c


# ---------------------------------------------------------------- 경기 자료와 선수 평가

def load_games(con: duckdb.DuckDBPyConnection) -> tuple[dict, dict, dict]:
    """타석 기록 → 경기 · (경기, 타자) · (경기, 투수) 표. 정규 시즌만"""
    con.execute(f"""
        CREATE OR REPLACE TEMP TABLE fc_plays AS
        SELECT gid, date::INTEGER AS date, SUBSTR(gid, 4, 4)::INTEGER AS y, file_row_number AS seq, top_bot::INTEGER AS tb,
               batteam, pitteam, batter, pitcher, bathand, pithand,
               -- 고의4구·희생번트는 감독의 선택이라 타석에서 뺀다
               COALESCE(pa::INTEGER, 0) - COALESCE(sh::INTEGER, 0) - COALESCE(iw::INTEGER, 0) AS pa, COALESCE(pa::INTEGER, 0) AS pa_all,
               COALESCE(single::INTEGER, 0) AS b1, COALESCE(double::INTEGER, 0) AS b2, COALESCE(triple::INTEGER, 0) AS b3,
               COALESCE(hr::INTEGER, 0) AS hr, COALESCE(k::INTEGER, 0) AS k,
               COALESCE(walk::INTEGER, 0) - COALESCE(iw::INTEGER, 0) + COALESCE(hbp::INTEGER, 0) AS bb, COALESCE(runs::INTEGER, 0) AS r
        FROM read_parquet('{(PLAYS_DIR / '*.parquet').as_posix()}', file_row_number = true, union_by_name = true)
        WHERE gametype = 'regular' AND SUBSTR(gid, 4, 4)::INTEGER >= {FIRST_YEAR};
        -- 홈 = 말 공격 팀. 연고지를 옮긴 구단은 프랜차이즈 하나로 잇는다
        CREATE OR REPLACE TEMP TABLE fc_g AS
        WITH g AS (
            SELECT gid, ANY_VALUE(date) AS date, ANY_VALUE(y) AS y, SUBSTR(gid, 1, 3) AS site, RIGHT(gid, 1)::INTEGER AS num,
                   MAX(CASE WHEN tb = 1 THEN batteam END) AS h, MAX(CASE WHEN tb = 0 THEN batteam END) AS v,
                   SUM(CASE WHEN tb = 1 THEN r ELSE 0 END)::INTEGER AS rh, SUM(CASE WHEN tb = 0 THEN r ELSE 0 END)::INTEGER AS rv
            FROM fc_plays GROUP BY gid
        )
        SELECT g.*, th.teamID AS home, ta.teamID AS away, fh.franchID AS fh, fa.franchID AS fv,
               (ROW_NUMBER() OVER (ORDER BY g.date, g.num, g.gid) - 1)::INTEGER AS gi
        FROM g
        JOIN pbp_teammap th ON th.yearID = g.y AND th.retro_team = g.h JOIN teams fh ON fh.yearID = g.y AND fh.teamID = th.teamID
        JOIN pbp_teammap ta ON ta.yearID = g.y AND ta.retro_team = g.v JOIN teams fa ON fa.yearID = g.y AND fa.teamID = ta.teamID;
    """)
    games = con.execute("""SELECT gi, gid, y, site, home, away, fh, fv, rh, rv,
        DATE_DIFF('day', DATE '1900-01-01', STRPTIME(date::VARCHAR, '%Y%m%d')::DATE)::DOUBLE AS day FROM fc_g ORDER BY gi""").fetchnumpy()
    part = """SELECT g.gi, g.y, (p.{team} = g.h)::INTEGER AS side, p.{pid} AS pid, ANY_VALUE(p.{hand}) AS hand,
        DATE_DIFF('day', DATE '1900-01-01', STRPTIME(ANY_VALUE(g.date)::VARCHAR, '%Y%m%d')::DATE)::DOUBLE AS day, MIN(p.seq) AS seq,
        SUM(p.pa)::DOUBLE AS pa, SUM(p.k)::DOUBLE AS k, SUM(p.bb)::DOUBLE AS bb, SUM(p.hr)::DOUBLE AS hr,
        SUM(p.b1)::DOUBLE AS b1, SUM(p.b2)::DOUBLE AS b2, SUM(p.b3)::DOUBLE AS b3
        FROM fc_plays p JOIN fc_g g USING (gid) {where} GROUP BY ALL"""
    con.execute("CREATE OR REPLACE TEMP TABLE fc_pit AS SELECT *, ROW_NUMBER() OVER (PARTITION BY gi, side ORDER BY seq) AS slot FROM ("
                + part.format(team="pitteam", pid="pitcher", hand="pithand", where="") + ")")
    con.execute("CREATE OR REPLACE TEMP TABLE fc_bat AS SELECT *, ROW_NUMBER() OVER (PARTITION BY gi, side ORDER BY seq) AS slot FROM ("
                + part.format(team="batteam", pid="batter", hand="bathand", where="WHERE p.pa_all = 1") + ")")
    code = "SELECT *, DENSE_RANK() OVER (ORDER BY pid) - 1 AS code FROM {t} ORDER BY pid, gi"
    pit = con.execute(code.format(t="fc_pit")).fetchnumpy()
    # 투수의 타석은 뺀다(2022년 전면 지명타자 뒤로는 투타 겸업 선수뿐이라 남긴다)
    bat = con.execute(code.format(t="(SELECT b.* FROM fc_bat b LEFT JOIN fc_pit p ON p.gi = b.gi AND p.side = b.side AND p.pid = b.pid "
                                    "WHERE p.pid IS NULL OR b.y >= 2022)")).fetchnumpy()
    clean = lambda d: {k: np.asarray(v.filled("") if v.dtype == object else v) if isinstance(v, np.ma.MaskedArray) else v for k, v in d.items()}  # noqa: E731
    return clean(games), clean(bat), clean(pit)


def components(d: dict) -> dict[str, tuple[np.ndarray, np.ndarray]]:
    """네 가지 결과: 삼진·볼넷(사구 포함)·홈런은 타석당, ip 는 인플레이 타구당 안타의 득점 가치"""
    in_play = np.maximum(d["pa"] - d["k"] - d["bb"] - d["hr"], 0)
    value = WEIGHT["b1"] * d["b1"] + WEIGHT["b2"] * d["b2"] + WEIGHT["b3"] * d["b3"]
    return {"k": (d["k"], d["pa"]), "bb": (d["bb"], d["pa"]), "hr": (d["hr"], d["pa"]), "ip": (value, in_play)}


def rate_players(d: dict, par: dict, park: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """행마다 '전날까지'로 본 (타석당 득점 가치 · 리그 대비, 감쇠한 타석 수, 인플레이 타구의 리그 대비 값)"""
    code, day = d["code"], d["day"]
    league, dev = {}, {}
    for c, (x, n) in components(d).items():
        hl, prior_n, prior = par[c]
        league[c] = league_before(day, x, n)
        s = decayed_before(x - n * league[c], code, day, hl)
        dev[c] = (s + prior_n * prior) / (decayed_before(n, code, day, hl) + prior_n)

    def value(r: dict) -> np.ndarray:
        return WEIGHT["bb"] * r["bb"] + WEIGHT["hr"] * r["hr"] + r["ip"] * (1 - r["k"] - r["bb"] - r["hr"])

    rating = (value({c: league[c] + dev[c] for c in league}) - value(league)) / WOBA_SCALE
    seen = decayed_before(d["pa"], code, day, 500)
    exposure = decayed_before(d["pa"] * park[d["gi"]], code, day, 500) / (seen + 150)
    return rating - exposure * RUNS_PER_PA, seen, dev["ip"]


def park_factor(g: dict) -> np.ndarray:
    """그 구장의 득점이 평균보다 얼마나 많은가 (앞선 경기만): 그 구장 경기 − 그 홈팀의 원정 경기, 적은 표본은 0쪽으로"""
    n = len(g["y"])
    runs = (g["rh"] + g["rv"]).astype(float)
    rel = runs / league_before(g["day"], runs, np.ones(n)) - 1

    def by(code: np.ndarray, day: np.ndarray, x: np.ndarray) -> np.ndarray:
        o = np.lexsort((np.arange(len(code)), day, code))
        out = np.empty(len(code))
        out[o] = decayed_before(x[o], code[o], day[o], 700)
        return out

    site = np.unique(g["site"], return_inverse=True)[1]
    home_sum, home_n = by(site, g["day"], rel), by(site, g["day"], np.ones(n))
    teams = np.unique(np.r_[g["fv"], g["fh"]], return_inverse=True)[1]          # 앞 n개 = 원정팀으로 치른 경기, 뒤 n개 = 홈팀(조회용, 값 0)
    day2 = np.r_[g["day"], g["day"]]
    away = by(teams, day2, np.r_[rel, np.zeros(n)])[n:] / (by(teams, day2, np.r_[np.ones(n), np.zeros(n)])[n:] + 30)
    return (home_sum - away * home_n) / (home_n + 60)


def elo_ratings(g: dict, team: np.ndarray) -> np.ndarray:
    """경기 직전 Elo (원정, 홈). 점수 차가 클수록 많이 움직이고, 해가 바뀌면 평균 쪽으로 당긴다"""
    rating: dict[int, float] = {}
    out = np.zeros((len(team), 2))
    year = None
    for i, ((v, h), y, rh, rv) in enumerate(zip(team.tolist(), g["y"].tolist(), g["rh"].tolist(), g["rv"].tolist())):
        if y != year:
            year = y
            for k in rating:
                rating[k] *= ELO_CARRY
        a, b = rating.get(h, 0.0), rating.get(v, 0.0)
        out[i] = b, a
        if rh == rv:
            continue
        s = ELO_K * np.log(abs(rh - rv) + 1) * ((rh > rv) - 1 / (1 + 10 ** (-(a - b + ELO_HOME) / 400)))
        rating[h], rating[v] = a + s, b - s
    return out


def build_features(g: dict, bat: dict, pit: dict) -> dict[str, np.ndarray]:
    """경기 × (원정, 홈) 재료. 모두 그 전날까지의 기록 + 그날의 선발 명단만 쓴다"""
    n = len(g["y"])
    f: dict[str, np.ndarray] = {}
    park = f["park"] = park_factor(g)
    team = np.unique(np.r_[g["fv"], g["fh"]], return_inverse=True)[1].reshape(2, n).T
    f["team"] = team

    b_at, p_at = bat["gi"] * 2 + bat["side"], pit["gi"] * 2 + pit["side"]
    starter = bat["slot"] <= 9
    slot_w = SLOT_PA[np.minimum(bat["slot"], 9)]
    is_sp = pit["slot"] == 1

    def lineup(x: np.ndarray) -> np.ndarray:
        w = np.where(starter, slot_w, 0)
        return (np.bincount(b_at, x * w, 2 * n) / np.maximum(np.bincount(b_at, w, 2 * n), 1e-9)).reshape(n, 2)

    def of_sp(x: np.ndarray) -> np.ndarray:
        return np.bincount(p_at[is_sp], x[is_sp], 2 * n).reshape(n, 2)

    def staff(x: np.ndarray, mask: np.ndarray | slice = slice(None)) -> np.ndarray:
        return np.bincount(p_at[mask], x[mask], 2 * n).reshape(n, 2)

    # 팀 단위 감쇠: (팀, 날짜) 순서로 늘어놓고 되돌린다
    t_code, t_day = team.reshape(-1), np.repeat(g["day"], 2)
    order = np.lexsort((np.arange(2 * n), t_day, t_code))

    def past(x: np.ndarray, hl: float) -> np.ndarray:
        out = np.empty(2 * n)
        out[order] = decayed_before(x.reshape(-1)[order], t_code[order], t_day[order], hl)
        return out.reshape(n, 2)

    one = np.ones((n, 2))
    for name, par in (("", RATING), ("_raw", RAW_RATING)):
        r_bat, seen_bat, _ = rate_players(bat, par["bat"], park)
        r_pit, _, ip_dev = rate_players(pit, par["pit"], park)
        f["line" + name] = lineup(r_bat)
        f["sp" + name] = of_sp(r_pit)
        rel_bf = staff(pit["pa"], ~is_sp)
        f["pen" + name] = (past(staff(pit["pa"] * r_pit, ~is_sp), 25) + 20 * 0.002) / (past(rel_bf, 25) + 20)
        if name:
            continue
        f["new"] = lineup((seen_bat < 150).astype(float))                     # 표본이 적은 타자의 비율
        value, in_play = components(pit)["ip"]
        extra = value - in_play * (league_before(pit["day"], value, in_play) + ip_dev)   # 투수 몫을 뺀 인플레이 결과 = 수비
        f["def"] = past(staff(extra), 200) / (past(staff(in_play), 200) + 1500)

    # 선발의 몫: 그 투수의 최근 선발 등판에서 팀 상대 타자 가운데 맡은 비율 (적으면 팀 평균 쪽으로)
    all_bf, sp_bf = staff(pit["pa"]), staff(pit["pa"], is_sp)
    team_share = (past(sp_bf, 40) + 70) / (past(all_bf, 40) + 100)
    sp = is_sp.astype(float)
    code, day = pit["code"], pit["day"]
    part = decayed_before(pit["pa"] / np.maximum(all_bf.reshape(-1)[p_at], 1) * sp, code, day, 150)
    f["share"] = of_sp((part + 4 * team_share.reshape(-1)[p_at] * 0.97) / (decayed_before(sp, code, day, 150) + 4))
    f["share_team"] = team_share
    f["sp_relief"] = of_sp(decayed_before(pit["pa"] * (1 - sp), code, day, 300) / (decayed_before(pit["pa"], code, day, 300) + 30))

    # 좌우: 상대 선발과 반대손인 타자 비율(타순 가중). 선발의 성적에는 평소 만난 비율이 이미 들어 있으므로 그만큼 뺀다
    hand = np.full(2 * n, "", dtype=object)
    hand[p_at[is_sp]] = pit["hand"][is_sp]
    opp = hand.reshape(n, 2)[:, ::-1].reshape(-1)[b_at]
    adv = (bat["hand"] == "B") | ((bat["hand"] == "L") & (opp == "R")) | ((bat["hand"] == "R") & (opp == "L"))
    f["platoon"] = lineup(adv.astype(float))
    met = np.where(is_sp, f["platoon"][:, ::-1].reshape(-1)[p_at], 0)
    usual = (decayed_before(met, code, day, 500) + 3 * 0.58) / (decayed_before(sp, code, day, 500) + 3)
    f["platoon_edge"] = f["platoon"] - of_sp(usual)[:, ::-1]

    # 비교용 재료 (모형에는 넣지 않는다 — signals 참고)
    runs = np.stack([g["rv"], g["rh"]], 1).astype(float)
    win = (runs > runs[:, ::-1]) + 0.5 * (runs == runs[:, ::-1])
    games = past(one, 120) + 30
    f["pyth_luck"] = (past(win - 0.5, 120) - past(runs - runs[:, ::-1], 120) * 0.1) / games      # 득실차보다 많이 이긴 정도 (10점 = 1승)
    f["form"] = past(win - 0.5, 5)
    f["pen_used"] = past(staff(pit["pa"], ~is_sp), 1.5)
    prev = np.full(2 * n, np.nan)
    o_day, o_code = t_day[order], t_code[order]
    same = np.r_[False, o_code[1:] == o_code[:-1]]
    prev[order] = np.where(same, np.r_[np.nan, o_day[:-1]], np.nan)
    f["rest"] = np.clip(np.nan_to_num(t_day - prev, nan=3), 0, 3).reshape(n, 2)
    p_prev = np.where(np.r_[False, code[1:] == code[:-1]], np.r_[np.nan, day[:-1]], np.nan)
    f["sp_rest"] = of_sp(np.clip(np.nan_to_num(day - p_prev, nan=9), 2, 9))

    f["elo"] = elo_ratings(g, team)
    # 그 팀의 시즌 몇 번째 경기인가
    key = t_code[order] * 10000 + np.repeat(g["y"], 2)[order]
    first = np.maximum.accumulate(np.where(np.r_[True, key[1:] != key[:-1]], np.arange(2 * n), 0))
    gno = np.empty(2 * n)
    gno[order] = np.arange(2 * n) - first + 1
    f["gno"] = gno.reshape(n, 2)
    f["win"] = win
    return f


# ---------------------------------------------------------------- 경기 모형

def diff(x: np.ndarray) -> np.ndarray:
    return x[:, 1] - x[:, 0]


def game_columns(f: dict, *, share: str = "share", raw: str = "") -> dict[str, np.ndarray]:
    """모형에 들어가는 재료 (홈 − 원정, 홈에 유리하면 +)"""
    staff = f["sp" + raw] * f[share] + f["pen" + raw] * (1 - f[share])
    return {
        "line": diff(f["line" + raw]), "staff": -diff(staff), "def": -diff(f["def"]), "elo": diff(f["elo"]) / 100,
        "new": diff(f["new"]), "sp_relief": diff(f["sp_relief"]), "platoon": diff(f["platoon_edge"]),
    }


def walk(cols: list[np.ndarray], g: dict, home: bool = True, window: int = WINDOW, first: int = DEV[0]) -> np.ndarray:
    """해마다 직전 window 년으로 맞춰 그해 모든 경기의 홈 승리 확률을 낸다"""
    y, tie = g["y"], g["rh"] == g["rv"]
    win = (g["rh"] > g["rv"]).astype(float)
    X = np.column_stack([np.ones(len(y)) * home] + cols)
    p, b = np.full(len(y), np.nan), None
    for year in range(first, int(y.max()) + 1):
        tr = ~tie & (y < year) & (y >= max(1950, year - window))
        sd = X[tr].std(0)
        sd[0] = 1
        X_tr = X[tr] / sd
        if home:
            b = logistic(X_tr, win[tr], b)
        else:                                      # 홈 이점을 뺀 비교: 상수항 없이
            b = np.r_[0.0, logistic_no_constant(X_tr[:, 1:], win[tr])]
        te = y == year
        p[te] = 1 / (1 + np.exp(-(X[te] / sd) @ b))
    return p


def logistic_no_constant(X: np.ndarray, t: np.ndarray) -> np.ndarray:
    b = np.zeros(X.shape[1])
    for _ in range(25):
        p = 1 / (1 + np.exp(-X @ b))
        s = np.linalg.solve((X * (p * (1 - p))[:, None]).T @ X + np.eye(len(b)) * 1e-4 * len(t), X.T @ (t - p))
        b += s
        if np.abs(s).max() < 1e-7:
            break
    return b


def log_loss(p: np.ndarray, win: np.ndarray) -> np.ndarray:
    return -(win * np.log(p) + (1 - win) * np.log(1 - p))


# 재료의 값어치: 하나씩 빼거나(drop) · 다른 판으로 바꾸거나(swap) · 더해 보고(add) 로그 손실이 얼마나 달라지나 잰다.
# total 은 동전 던지기(50 대 50)보다 줄인 로그 손실 전체 — 재료의 몫을 여기에 견준다.
# add 는 DEV 기간에 시험해 보고 모형에 넣지 않은 것들이다 (docs/forecast.md 의 '버린 재료')
SIGNALS = [
    ("home", "drop"), ("staff", "drop"), ("line", "drop"), ("elo", "drop"), ("def", "drop"), ("new", "drop"), ("platoon", "drop"),
    ("sp_relief", "drop"), ("shrink", "swap"), ("share", "swap"),
    ("platoon_raw", "add"), ("pyth_luck", "add"), ("form", "add"), ("pen_used", "add"), ("rest", "add"), ("sp_rest", "add"), ("park", "add"),
]


def game_tables(con: duckdb.DuckDBPyConnection) -> None:
    g, bat, pit = load_games(con)
    f = build_features(g, bat, pit)
    y, tie = g["y"], g["rh"] == g["rv"]
    win = (g["rh"] > g["rv"]).astype(float)
    cols = game_columns(f)
    full = walk(list(cols.values()), g)
    home, elo = walk([], g), walk([cols["elo"]], g)
    keep = (y >= DEV[0]) & ~tie
    _table(con, "fc_game", {
        "gid": g["gid"][keep], "yearID": y[keep], "home_team": g["home"][keep], "away_team": g["away"][keep], "home_win": win[keep].astype(int),
        "game_no": np.minimum(f["gno"][:, 0], f["gno"][:, 1])[keep].astype(int), "p_home": home[keep], "p_elo": elo[keep], "p_ours": full[keep]})

    rows = []
    base = log_loss(full, win)
    extra = {"platoon_raw": diff(f["platoon"]), "pyth_luck": diff(f["pyth_luck"]), "form": diff(f["form"]), "pen_used": diff(f["pen_used"]),
             "rest": diff(f["rest"]), "sp_rest": diff(f["sp_rest"]), "park": f["park"]}
    for k, (name, kind) in enumerate(SIGNALS):
        if name == "home":
            p = walk(list(cols.values()), g, home=False)
        elif kind == "drop":
            p = walk([v for c, v in cols.items() if c != name], g)
        elif name == "shrink":
            p = walk(list(game_columns(f, raw="_raw").values()), g)
        elif name == "share":
            p = walk(list(game_columns(f, share="share_team").values()), g)
        else:
            p = walk([*cols.values(), extra[name]], g)
        gain = (log_loss(p, win) - base) * (-1 if kind == "add" else 1)          # + = 이 재료가 있으면 더 잘 맞힌다
        for period, (a, b) in periods(int(y.max())):
            m = keep & (y >= a) & (y <= b)
            by_year = np.bincount(y[m], gain[m])[a:] / np.bincount(y[m])[a:]
            lo, hi = _bootstrap(np.bincount(y[m], gain[m])[a:], np.bincount(y[m])[a:].astype(float))
            rows.append((name, kind, k + 1, period, gain[m].mean(), lo, hi, (np.log(2) - base)[m].mean(), int((by_year > 0).sum()), b - a + 1))
    _rows(con, "fc_signal", "signal VARCHAR, kind VARCHAR, ord INTEGER, period VARCHAR, gain DOUBLE, lo DOUBLE, hi DOUBLE, total DOUBLE, years_better INTEGER, years INTEGER", rows)
    team_table(con, g, f)


def _bootstrap(num: np.ndarray, den: np.ndarray, draws: int = 4000) -> tuple[float | None, float | None]:
    """해 단위로 다시 뽑아 만든 평균의 95% 구간 (같은 해의 경기·선수는 서로 얽혀 있어 해를 통째로 뽑는다). 세 해가 안 되면 내지 않는다"""
    if len(num) < 3:
        return None, None
    pick = np.random.default_rng(20261226).integers(0, len(num), (draws, len(num)))
    v = num[pick].sum(1) / den[pick].sum(1)
    return float(np.quantile(v, 0.025)), float(np.quantile(v, 0.975))


# ---------------------------------------------------------------- 팀 승률

def team_table(con: duckdb.DuckDBPyConnection, g: dict, f: dict) -> None:
    """개막 뒤 TEAM_GAMES 경기까지의 선발 명단·선수 평가로 남은 시즌의 승률을 맞힌다.

    명단을 알아야 하므로 개막 직후에 예측한다(이적·신인·부상이 반영된다). 그 경기들의 승패는 채점에서 뺀다."""
    n = len(g["y"])
    years = np.repeat(g["y"], 2)
    team_id = np.stack([g["away"], g["home"]], 1).reshape(-1)
    u, inv = np.unique(np.char.add(years.astype(str), team_id.astype(str)), return_inverse=True)
    first = np.unique(inv, return_index=True)[1]
    gno, win = f["gno"].reshape(-1), f["win"].reshape(-1)
    early, late = gno <= TEAM_GAMES, gno > TEAM_GAMES
    mean = lambda x, m: np.bincount(inv[m], x.reshape(-1)[m], len(u)) / np.maximum(np.bincount(inv[m], minlength=len(u)), 1)  # noqa: E731
    staff = -(f["sp"] * f["share"] + f["pen"] * (1 - f["share"]))
    y = years[first]
    X = [mean(f["line"], early), mean(staff, early), -mean(f["def"], early), mean(f["new"], early), mean(f["elo"], gno == TEAM_GAMES + 1)]
    rest_n, w_early, rest = np.bincount(inv[late], minlength=len(u)), np.bincount(inv[early], win[early], len(u)), mean(win, late)
    whole, last_year = mean(win, gno > 0), int(y.max())
    franchise = f["team"].reshape(-1)[first]
    at = {(a, b): i for i, (a, b) in enumerate(zip(franchise.tolist(), y.tolist()))}
    last = np.array([whole[at[(a, b - 1)]] if (a, b - 1) in at else np.nan for a, b in zip(franchise.tolist(), y.tolist())])

    def forecast(cols: list[np.ndarray]) -> np.ndarray:
        """그해 팀들 평균과의 차이로 맞춘다. 직전 25년으로 학습"""
        k = np.maximum(np.bincount(y), 1)
        Z = np.column_stack([np.ones(len(y))] + [c - (np.bincount(y, c) / k)[y] for c in cols])
        out = np.full(len(y), np.nan)
        for year in range(DEV[0] - 5, last_year + 1):
            tr = (y < year) & (y >= max(1950, year - 25)) & (rest_n >= 60)
            out[y == year] = ridge(Z[tr], rest[tr], rest_n[tr].astype(float), Z[y == year], 0.01) if cols else 0.5
        return out

    ours, prev = forecast(X), forecast([np.nan_to_num(last, nan=0.47)])
    # 80% 범위: 앞선 해들의 실제 빗나간 크기 (직전 25년)
    half = np.full(len(y), np.nan)
    for year in range(DEV[0], last_year + 1):
        tr = (y < year) & (y >= max(DEV[0] - 5, year - 25)) & (rest_n >= 60)
        half[y == year] = 1.2816 * np.sqrt((rest_n[tr] * (rest[tr] - ours[tr]) ** 2).sum() / rest_n[tr].sum())
    m = (y >= DEV[0]) & (rest_n > 0)
    _table(con, "fc_team", {"yearID": y[m], "teamID": team_id[first][m], "w_early": w_early[m], "n_early": np.bincount(inv[early], minlength=len(u))[m],
                            "n_rest": rest_n[m], "act": rest[m], "ours": ours[m], "prev": prev[m], "last_wpct": last[m], "half80": half[m]})


# ---------------------------------------------------------------- 선수 다음 시즌

# 마르셀(Tom Tango 2004)의 가중치·리그 평균 섞는 양·나이 방향. 1,200타석은 타자·투수 모두 상대 타석 기준이라 투수는 이닝(타석의 .235)으로 바꾼다
PLAYER = {
    "타자": {"stats": ["wrc", "k", "bb", "hr", "babip", "obp"], "level": 100.0, "marcel": (5, 4, 3), "marcel_n": 1200.0, "better": 1, "cap": 600.0, "typical": 550.0},
    "투수": {"stats": ["era", "k", "bb", "hr", "babip"], "level": 1.0, "marcel": (3, 2, 1), "marcel_n": 282.0, "better": -1, "cap": 180.0, "typical": 120.0},
}
SHRINK_GRID = [(r, k) for r in (0.4, 0.5, 0.6, 0.7, 0.8, 0.9) for k in (50, 100, 200, 350, 600, 1000, 1800, 3000)]
Y0 = 1950


TIME_L2 = {"play": 1e-3, "amount": 1e-2}
TIME_EXTRA = ["경기당 출전", "출장 경기 비율", "경기당 출전²", "출장 경기 비율²"]


def player_table(con: duckdb.DuckDBPyConnection) -> None:
    """다음 시즌 성적(타자 wRC+ · 투수 조정 평균자책점)과 출전(타석 · 이닝, 162경기 환산)

    성적: 지표마다 '직전 4년을 감쇠해 더하고 리그 평균을 섞는' 추정을 과거 자료로 맞추고(감쇠·섞는 양·나이 곡선을 해마다 다시 고른다),
          그 여섯(다섯) 추정을 능형 회귀로 묶는다. 마르셀과 같은 꼴에서 출발해 숫자를 자료로 정하고 삼진·볼넷·홈런·BABIP을 함께 보는 셈이다
    출전: 전 해에 한 번이라도 뛴 모든 선수. 다음 해에 못 나온 선수는 0으로 채점한다(살아남은 선수만 채점하면 낙관적이 된다).
          뛸 확률(pt_play) × 뛴다면 얼마나 = 기대 출전(pt_exp)"""
    last = con.execute("SELECT MAX(yearID) FROM proj_obs").fetchone()[0]          # 예측은 last + 1 년까지 낸다
    birth = dict(con.execute("SELECT playerID, birthYear FROM people WHERE birthYear IS NOT NULL").fetchall())
    games = np.full(last + 2 - Y0, 162.0)
    for year, n in con.execute(f"SELECT yearID, MAX(G) FROM teams WHERE yearID >= {Y0} GROUP BY ALL").fetchall():
        games[year - Y0] = min(n, 162)
    out: dict[str, list] = {k: [] for k in ("role", "playerID", "yearID", "exp", "marcel", "prev", "act", "n_act", "half80", "half80_typical",
                                            "pt_prev", "pt_marcel", "pt_exp", "pt_act", "pt_play")}
    for role, spec in PLAYER.items():
        ids, Y, N = _panel(con, role, spec["stats"], last)
        n_p, n_t = Y.shape[:2]
        born = np.array([birth.get(i, 0) for i in ids], float)
        year = np.arange(Y0, Y0 + n_t)[None, :] * np.ones((n_p, 1))
        age = year - born[:, None]
        lag = [_lag(N, j) for j in range(1, 5)]
        lag_y = [_lag(Y, j) for j in range(1, 5)]
        rate_ok = (born[:, None] > 0) & (year >= 1954) & ((lag[0] + lag[1] + lag[2])[:, :, 0] > 0)
        q = _rate_forecast(spec, Y, N, lag, lag_y, year, age, rate_ok, last)
        pt = _playing_time(spec, Y, N, games_played(con, role, ids, last), games, year, age, born, last)
        use = (year >= 1970) & (np.isfinite(q["exp"]) | np.isfinite(pt["exp"])) & ((N[:, :, 0] > 0) | np.isfinite(pt["exp"]))
        i, t = np.where(use)
        future = year[i, t] > last
        blank = lambda a: np.where(future, np.nan, a)  # noqa: E731
        out["role"].append(np.full(len(i), role))
        out["playerID"].append(np.array(ids)[i])
        out["yearID"].append(year[i, t].astype(int))
        for k in ("exp", "marcel", "prev", "half80", "half80_typical"):
            out[k].append(q[k][i, t])
        out["act"].append(np.where(N[i, t, 0] > 0, spec["level"] + Y[i, t, 0], np.nan))
        out["n_act"].append(blank(N[i, t, 0]))
        for k, a in (("pt_prev", pt["prev"]), ("pt_marcel", pt["marcel"]), ("pt_exp", pt["exp"]), ("pt_play", pt["play"])):
            out[k].append(a[i, t])
        out["pt_act"].append(blank(np.where(np.isfinite(pt["exp"][i, t]), pt["act"][i, t], np.nan)))
    _table(con, "fc_player", {k: np.concatenate(v) for k, v in out.items()})


def _panel(con: duckdb.DuckDBPyConnection, role: str, stats: list[str], last: int) -> tuple[list[str], np.ndarray, np.ndarray]:
    """선수 × 연도 × 지표: 리그 평균과의 차이 Y(없으면 0)와 기회 수 N"""
    d = con.execute(f"SELECT playerID, yearID, stat, y, n FROM proj_obs WHERE role = '{role}' AND stat IN ({', '.join(repr(s) for s in stats)})").fetchnumpy()
    ids, p = np.unique(np.asarray(d["playerID"]).astype(str), return_inverse=True)
    s = np.array([stats.index(x) for x in d["stat"]])
    Y, N = np.zeros((len(ids), last + 2 - Y0, len(stats))), np.zeros((len(ids), last + 2 - Y0, len(stats)))
    Y[p, d["yearID"] - Y0, s] = d["y"]
    N[p, d["yearID"] - Y0, s] = d["n"]
    return ids.tolist(), Y, N


def _lag(a: np.ndarray, j: int) -> np.ndarray:
    return np.concatenate([np.zeros_like(a[:, :j]), a[:, :-j]], 1)


def _rate_forecast(spec: dict, Y, N, lag, lag_y, year, age, ok, last: int) -> dict[str, np.ndarray]:
    ix = np.where(ok)
    T, a = year[ix].astype(int), (age[ix] - 28) / 10
    nn, yy = np.stack([x[ix] for x in lag], 1), np.stack([x[ix] for x in lag_y], 1)       # 행 × 시차 × 지표
    ages = np.column_stack([np.ones(len(T)), a, a * a])
    est = np.full((len(T), len(spec["stats"])), np.nan)
    for s in range(len(spec["stats"])):
        ys, ws = Y[:, :, s][ix], N[:, :, s][ix]
        fits = []
        for rho, k in SHRINK_GRID:
            w = rho ** np.arange(4)[None, :] * nn[:, :, s]
            X = np.column_stack([ages, (w * yy[:, :, s]).sum(1) / (w.sum(1) + k)])
            # 해마다의 정규방정식을 쌓아 두면 '그해 전까지'의 해를 바로 얻는다
            Xw = X * ws[:, None]
            at = T - Y0
            A = np.stack([[np.bincount(at, Xw[:, p] * X[:, q], N.shape[1]) for q in range(4)] for p in range(4)]).transpose(2, 0, 1).cumsum(0)
            B = np.stack([np.bincount(at, Xw[:, p] * ys, N.shape[1]) for p in range(4)], 1).cumsum(0)
            fits.append((X, A, B, np.bincount(at, ws * ys * ys, N.shape[1]).cumsum()))
        for target in range(1964, last + 2):
            i = target - 1 - Y0
            best = None
            for X, A, B, C in fits:
                c = np.linalg.solve(A[i] + np.eye(4) * 1e-6, B[i])
                err = C[i] - c @ B[i]
                if best is None or err < best[0]:
                    best = (err, X, c)
            at = T == target
            est[at, s] = best[1][at] @ best[2]

    y, w = Y[:, :, 0][ix], N[:, :, 0][ix]
    seen, last_n = nn[:, :, 0].sum(1), nn[:, 0, 0]
    X = np.column_stack([np.ones(len(T)), est, np.log(seen + 50), est[:, 0] * np.log(seen + 50), a, a * a, np.log(last_n + 30)])
    exp, half, half_typical = np.full(len(T), np.nan), np.full(len(T), np.nan), np.full(len(T), np.nan)
    for target in range(1970, last + 2):
        tr, te = (T < target) & (T >= max(1964, target - 30)) & (w > 0), T == target
        exp[te] = ridge(X[tr], y[tr], w[tr], X[te], 2e-3)
    # 80% 범위: 앞선 해들의 빗나간 크기를 (실력을 모르는 몫 + 표본이 적어 생기는 몫)으로 나눠 맞춘다 — 분산 = v0 + v1 ÷ 기회 수 + v2 ÷ (본 기록 + 200)
    for target in range(1975, last + 2):
        tr, te = (T < target) & (T >= max(1970, target - 30)) & (w >= 20), T == target
        V = np.column_stack([np.ones(tr.sum()), 1 / w[tr], 1 / (seen[tr] + 200)])
        u = 1 / (1 / w[tr] + 1 / 400) ** 2                                             # 큰 분산의 행이 지배하지 않게
        c = np.linalg.solve((V * u[:, None]).T @ V, (V * u[:, None]).T @ (y[tr] - exp[tr]) ** 2)
        size = lambda n: 1.2816 * np.sqrt(np.maximum(c[0] + c[1] / np.maximum(n, 1) + c[2] / (seen[te] + 200), 1e-6))  # noqa: E731, B023
        half[te], half_typical[te] = size(w[te]), size(np.full(te.sum(), spec["typical"]))
    m = np.array(spec["marcel"], float)[None, :] * nn[:, :3, 0]
    young = 29 - age[ix]
    marcel = (spec["level"] + (m * yy[:, :3, 0]).sum(1) / (m.sum(1) + spec["marcel_n"])) * (1 + spec["better"] * young * np.where(young > 0, 0.006, 0.003))
    result = {}
    for k, v in (("exp", spec["level"] + exp), ("marcel", marcel), ("half80", half), ("half80_typical", half_typical),
                 ("prev", np.where(last_n > 0, spec["level"] + yy[:, 0, 0], np.nan))):
        full = np.full(year.shape, np.nan)
        full[ix] = v
        result[k] = full
    return result


def games_played(con: duckdb.DuckDBPyConnection, role: str, ids: list[str], last: int) -> np.ndarray:
    """선수 × 연도: 나온 경기 수 (타자는 타격 기록, 투수는 투구 기록)"""
    G, at = np.zeros((len(ids), last + 2 - Y0)), {p: i for i, p in enumerate(ids)}
    for p, y, g in con.execute(f"SELECT playerID, yearID, SUM(G) FROM {'batting' if role == '타자' else 'pitching'} WHERE yearID BETWEEN {Y0} AND {last} GROUP BY ALL").fetchall():
        if p in at:
            G[at[p], y - Y0] = g or 0
    return G


def usage(spec: dict, n: np.ndarray, G: np.ndarray, games: np.ndarray) -> np.ndarray:
    """지난해의 쓰임새(선수 × 연도 × 4). 경기당 출전이 많은데 나온 경기가 적으면 부상으로 빠진 주전, 거꾸로면 대타·원포인트다.
    n = 환산하지 않은 출전 — 환산한 값을 경기 수로 나누면 단축 시즌의 경기당 출전이 부풀어 오른다"""
    g, share = _lag(G, 1), _lag(G / games[None, : G.shape[1]], 1)
    per = np.where(g > 0, _lag(n, 1) / np.maximum(g, 1), 0) / (4 if spec["cap"] == 600 else 5)
    return np.stack([per, share, per ** 2, share ** 2], 2)


def two_step_fit(X: np.ndarray, y: np.ndarray) -> dict:
    """1. 다음 해에 뛸 확률(로지스틱) 2. 뛴다면 얼마나(능형 회귀). 첫 열은 상수항"""
    out, on = {}, y > 0
    for part, tr in (("play", np.ones(len(y), bool)), ("amount", on)):
        mu, sd = X[tr].mean(0), X[tr].std(0)
        mu[0], sd[0] = 0, 1
        sd[sd == 0] = 1
        Z = (X[tr] - mu) / sd
        if part == "play":
            c = logistic(Z, on.astype(float), l2=TIME_L2[part])
        else:
            reg = np.eye(Z.shape[1]) * len(Z) * TIME_L2[part]
            reg[0, 0] = 0
            c = np.linalg.solve(Z.T @ Z + reg, Z.T @ y[tr])
        out[part] = {"mean": mu.tolist(), "sd": sd.tolist(), "coef": c.tolist()}
    return out


def two_step_use(fit: dict, X: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """(뛸 확률, 기대 출전)"""
    play, amount = (((X - np.array(f["mean"])) / np.array(f["sd"])) @ np.array(f["coef"]) for f in (fit["play"], fit["amount"]))
    play = 1 / (1 + np.exp(-play))
    return play, play * np.maximum(amount, 0)


def _playing_time(spec: dict, Y, N, G, games, year, age, born, last: int) -> dict[str, np.ndarray]:
    n = N[:, :, 0] * (162 / games[: N.shape[1]])[None, :]
    past = [_lag(n, j) for j in (1, 2, 3)]
    ok = (past[0] > 0) & (born[:, None] > 0) & (year >= 1954)
    ix = np.where(ok)
    T, y, a = year[ix].astype(int), n[ix], (age[ix] - 28) / 5
    num = sum(0.7 ** (j - 1) * _lag(N[:, :, 0] * Y[:, :, 0], j) for j in (1, 2, 3))
    den = sum(0.7 ** (j - 1) * _lag(N[:, :, 0], j) for j in (1, 2, 3)) + 350
    skill = (num / den)[ix] * spec["better"] * 100 / spec["level"] / 10
    L = [p[ix] / spec["cap"] for p in past]
    top, old = np.maximum.reduce(L), np.maximum(age[ix] - 31, 0) / 5
    rookie = (L[1] + L[2] == 0).astype(float)
    career = np.minimum(_lag(n.cumsum(1), 1)[ix] / spec["cap"], 8)
    X = np.column_stack([np.ones(len(T)), *L, L[0] ** 2, L[1] ** 2, np.sqrt(L[0]), skill, skill * L[0], skill * top, top, a, a * a, a * L[0],
                         old, old * L[0], old * skill, rookie, rookie * L[0], rookie * a, career, usage(spec, N[:, :, 0], G, games)[ix]])
    exp, play = np.full(len(T), np.nan), np.full(len(T), np.nan)
    for target in range(1970, last + 2):
        tr, te = (T < target) & (T >= target - 25), T == target
        play[te], exp[te] = two_step_use(two_step_fit(X[tr], y[tr]), X[te])
    p1, p2 = past[0][ix], past[1][ix]
    base = 200.0 if spec["cap"] == 600 else np.where(p1 > 120, 60.0, 25.0)          # 마르셀: 타자 +200타석, 선발 +60이닝·구원 +25이닝
    result = {}
    for k, v in (("exp", exp), ("play", play), ("marcel", 0.5 * p1 + 0.1 * p2 + base), ("prev", p1), ("act", y)):
        full = np.full(year.shape, np.nan)
        full[ix] = v
        result[k] = full
    return result


# ---------------------------------------------------------------- Statcast 보태기 (로컬 열람판만)

# 직전 해의 Statcast 값 → 기본 예측이 빗나간 크기. 재료와 축소 상수(200타석·80이닝·100타구)는 채점 전에 정했고 조정하지 않았다.
# Statcast 는 2015년부터라 2016년부터 학습하고 STATCAST_TEST 년부터 채점한다
STATCAST_TEST = 2019
STATCAST_SQL = {
    "타자": """
        WITH sv AS (
            SELECT playerID, yearID, SUM(xw_n) / SUM(xw_d) AS xw, SUM(xw_d) AS d, SUM(br_n) / NULLIF(SUM(bbe_d), 0) AS br, SUM(bbe_d) AS bbe,
                   SUM(sp_n) / NULLIF(SUM(sp_d), 0) AS sp
            FROM savant_batting_stint GROUP BY ALL
        ), z AS (SELECT sv.*, b.wOBA FROM sv JOIN batting_plus_season b USING (playerID, yearID) WHERE xw IS NOT NULL),
        m AS (SELECT yearID, SUM((xw - wOBA) * d) / SUM(d) AS gap, SUM(br * bbe) / SUM(bbe) AS br,
                     SUM(sp * d) / SUM(CASE WHEN sp IS NOT NULL THEN d END) AS sp FROM z GROUP BY 1)
        SELECT f.playerID, f.yearID, f.act, f.exp, f.n_act, z.xw - z.wOBA - m.gap AS gap, z.br AS barrel,
               (z.xw - z.wOBA - m.gap) * z.d / (z.d + 200) * 1000 AS x1, COALESCE((z.br - m.br) * z.bbe / (z.bbe + 100) * 100, 0) AS x2,
               COALESCE(z.sp - m.sp, 0) AS x3
        FROM fc_player f JOIN z ON z.playerID = f.playerID AND z.yearID = f.yearID - 1 JOIN m ON m.yearID = z.yearID
        WHERE f.role = '타자' AND f.exp IS NOT NULL""",
    "투수": """
        WITH sv AS (
            SELECT playerID, yearID, SUM(xw_n) / NULLIF(SUM(xw_d), 0) AS xw, SUM(xw_d) AS d, SUM(xera_n) / NULLIF(SUM(xera_d), 0) AS xe,
                   SUM(br_n) / NULLIF(SUM(bbe_d), 0) AS br, SUM(bbe_d) AS bbe
            FROM savant_pitching_stint GROUP BY ALL
        ), e AS (SELECT playerID, yearID, 27.0 * SUM(ER) / SUM(IPouts) AS era, SUM(IPouts) / 3.0 AS ip FROM pitching GROUP BY ALL HAVING SUM(IPouts) > 0),
        z AS (SELECT sv.*, e.era, e.ip FROM sv JOIN e USING (playerID, yearID) WHERE xe IS NOT NULL),
        m AS (SELECT yearID, SUM((xe - era) * ip) / SUM(ip) AS gap, SUM(br * bbe) / SUM(bbe) AS br, SUM(xw * d) / SUM(d) AS xw FROM z GROUP BY 1)
        SELECT f.playerID, f.yearID, f.act, f.exp, f.n_act, z.xe - z.era - m.gap AS gap, z.br AS barrel,
               (z.xe - z.era - m.gap) * z.ip / (z.ip + 80) AS x1, COALESCE((z.br - m.br) * z.bbe / (z.bbe + 100) * 100, 0) AS x2,
               (z.xw - m.xw) * z.d / (z.d + 200) * 1000 AS x3
        FROM fc_player f JOIN z ON z.playerID = f.playerID AND z.yearID = f.yearID - 1 JOIN m ON m.yearID = z.yearID
        WHERE f.role = '투수' AND f.exp IS NOT NULL""",
}


def statcast_table(con: duckdb.DuckDBPyConnection) -> None:
    """fc_statcast: 기본 예측과 Statcast 를 보탠 예측. savant 지표를 만든 뒤에 부른다"""
    out: dict[str, list] = {k: [] for k in ("role", "playerID", "yearID", "base", "adj", "act", "n_act", "gap", "barrel")}
    for role, sql in STATCAST_SQL.items():
        d = {k: np.ma.filled(v, np.nan) if v.dtype.kind == "f" else np.asarray(v) for k, v in con.execute(sql).fetchnumpy().items()}
        y, X = d["yearID"], np.column_stack([np.ones(len(d["yearID"])), d["x1"], d["x2"], d["x3"]])
        miss, w = d["act"] - d["exp"], np.nan_to_num(d["n_act"])
        fix = np.full(len(y), np.nan)
        for year in range(STATCAST_TEST, int(y.max()) + 1):
            tr = (y < year) & np.isfinite(miss) & (w > 0)
            fix[y == year] = ridge(X[tr], miss[tr], w[tr], X[y == year], 2e-3)
        m = y >= STATCAST_TEST
        for k, v in (("role", np.full(m.sum(), role)), ("playerID", d["playerID"][m].astype(str)), ("yearID", y[m]), ("base", d["exp"][m]), ("adj", (d["exp"] + fix)[m]),
                     ("act", d["act"][m]), ("n_act", d["n_act"][m]), ("gap", d["gap"][m]), ("barrel", d["barrel"][m])):
            out[k].append(v)
    _table(con, "fc_statcast", {k: np.concatenate(v) for k, v in out.items()})


# ---------------------------------------------------------------- 성적표

def board_table(con: duckdb.DuckDBPyConnection) -> None:
    """과제마다 단순 기준 · 흔한 방법 · 우리의 오차를 두 기간으로 나눠 적는다. 오차는 제곱평균제곱근(경기는 로그 손실 × 1000)"""
    tasks = []
    last = con.execute("SELECT MAX(yearID) FROM fc_game").fetchone()[0]
    g = con.execute("SELECT yearID, home_win, p_home, p_elo, p_ours FROM fc_game").fetchnumpy()
    tasks.append((1, "game", "elo", g["yearID"], np.ones(len(g["yearID"])), *(log_loss(g[k], g["home_win"]) * 1000 for k in ("p_home", "p_elo", "p_ours")), False, None))
    t = con.execute("SELECT * FROM fc_team WHERE n_rest >= 40").fetchnumpy()
    inside = np.abs(t["act"] - t["ours"]) <= t["half80"]
    tasks.append((2, "team", "last_wpct", t["yearID"], t["n_rest"], *(((t["act"] - e) * 162) ** 2 for e in (0.5, t["prev"], t["ours"])), True, inside))
    for role, k, scale in (("타자", 3, 1), ("투수", 5, 100)):
        level = PLAYER[role]["level"]
        p = con.execute(f"SELECT * FROM fc_player WHERE role = '{role}' AND yearID <= {last}").fetchnumpy()
        p = {c: np.ma.filled(v, np.nan) if v.dtype.kind == "f" else np.asarray(v) for c, v in p.items()}
        m = np.isfinite(p["prev"]) & np.isfinite(p["act"]) & (p["n_act"] > 0)
        big = p["n_act"][m] >= (300 if role == "타자" else 70)
        inside = np.where(big, np.abs(p["act"] - p["exp"])[m] <= p["half80"][m], np.nan)
        inside = np.where(np.isfinite(p["half80"][m]), inside, np.nan)
        tasks.append((k, "bat" if role == "타자" else "pit", "marcel", p["yearID"][m], p["n_act"][m],
                      *(((p["act"][m] - e) * scale) ** 2 for e in (level, p["marcel"][m], p["exp"][m])), True, inside))
        m = np.isfinite(p["pt_exp"])
        y, act = p["yearID"][m], p["pt_act"][m]
        # 단순 기준: 모두 그때까지의 평균만큼 나온다. 흔한 방법: '작년 그대로'와 마르셀 가운데 DEV 기간에 더 나은 쪽
        year_sum, year_n = np.bincount(y, act), np.bincount(y)
        mean = np.array([year_sum[1970:v].sum() / year_n[1970:v].sum() if v > 1970 else act.mean() for v in range(len(year_n))])[y]
        dev = (y >= DEV[0]) & (y <= DEV[1])
        name = min(("pt_prev", "pt_marcel"), key=lambda c: ((act - p[c][m])[dev] ** 2).mean())
        tasks.append((k + 1, "pa" if role == "타자" else "ip", name, y, np.ones(len(y)), *((act - e) ** 2 for e in (mean, p[name][m], p["pt_exp"][m])), True, None))
    rows = []
    for ord_, task, rival, y, w, e0, e1, e2, squared, inside in tasks:
        for period, (a, b) in periods(last):
            m = (y >= a) & (y <= b)
            yy, ww = y[m], w[m].astype(float)
            by = [np.bincount(yy, ww * e[m]) for e in (e0, e1, e2)]
            wy = np.bincount(yy, ww)
            on = np.flatnonzero(wy)
            err = [v.sum() / wy.sum() for v in by]
            pick = np.random.default_rng(20261226).integers(0, len(on), (4000, len(on)))
            gain = 1 - by[2][on][pick].sum(1) / by[1][on][pick].sum(1)
            lo, hi = (float(np.quantile(gain, q)) for q in (0.025, 0.975)) if len(on) >= 3 else (None, None)
            size = np.sqrt if squared else (lambda v: v)
            cover = float(np.nanmean(inside[m])) if inside is not None else None
            rows.append((task, ord_, period, rival, int(m.sum()), *(float(size(v)) for v in err), 1 - err[1] / err[0], 1 - err[2] / err[0], 1 - err[2] / err[1],
                         lo, hi, int((by[2][on] < by[1][on]).sum()), len(on), cover))
    _rows(con, "fc_board", "task VARCHAR, ord INTEGER, period VARCHAR, rival VARCHAR, n INTEGER, err_naive DOUBLE, err_rival DOUBLE, err_ours DOUBLE, "
          "skill_rival DOUBLE, skill_ours DOUBLE, gain DOUBLE, gain_lo DOUBLE, gain_hi DOUBLE, years_won INTEGER, years INTEGER, cover80 DOUBLE", rows)


# ---------------------------------------------------------------- 저장과 캐시

def _table(con: duckdb.DuckDBPyConnection, name: str, cols: dict[str, np.ndarray]) -> None:
    """numpy 열 → 표. NaN 은 NULL 로"""
    data = {k: (v.astype(object) if v.dtype.kind == "U" else v) for k, v in cols.items()}
    con.register("_fc_in", data)
    pick = ", ".join(f"CASE WHEN isnan({k}) THEN NULL ELSE {k} END AS {k}" if v.dtype.kind == "f" else k for k, v in cols.items())
    con.execute(f"CREATE OR REPLACE TABLE {name} AS SELECT {pick} FROM _fc_in")
    con.unregister("_fc_in")


def _rows(con: duckdb.DuckDBPyConnection, name: str, cols: str, rows: list[tuple]) -> None:
    con.execute(f"CREATE OR REPLACE TABLE {name} ({cols})")
    con.executemany(f"INSERT INTO {name} VALUES ({', '.join('?' * len(rows[0]))})", rows)


def _cached(con: duckdb.DuckDBPyConnection, part: str, key: str, tables: list[str], compute) -> str:
    """입력·코드가 그대로면 build/forecast_cache 에서 읽는다"""
    home = CACHE_DIR / f"{part}-{key}"
    if (home / "done").exists():
        for t in tables:
            con.execute(f"CREATE OR REPLACE TABLE {t} AS SELECT * FROM read_parquet('{(home / f'{t}.parquet').as_posix()}')")
        return "캐시"
    compute(con)
    tmp = home.with_name(home.name + ".tmp")
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)
    for t in tables:
        con.execute(f"COPY {t} TO '{(tmp / f'{t}.parquet').as_posix()}' (FORMAT parquet)")
    (tmp / "done").write_text("ok", encoding="utf-8")
    for old in CACHE_DIR.glob(f"{part}-*"):
        if old != tmp:
            shutil.rmtree(old, ignore_errors=True)
    tmp.rename(home)
    return "계산"


def build(con: duckdb.DuckDBPyConnection, with_games: bool = True) -> str:
    """fc_* 표를 만든다. projection.build(proj_obs)와 pbp.load(pbp_teammap) 뒤에 부른다.
    타석 기록이 없으면(with_games=False) 선수 예측만 만든다 — 경기·팀·성적표 분석은 requires: pbp 로 건너뛴다"""
    code = Path(__file__).read_text(encoding="utf-8")
    digest = lambda *parts: hashlib.sha256(json.dumps([code, *parts]).encode("utf-8")).hexdigest()[:16]  # noqa: E731
    if with_games:
        plays = [[p.name, p.stat().st_size, p.stat().st_mtime_ns] for p in sorted(PLAYS_DIR.glob("*.parquet"))]
        teams = str(con.execute("SELECT SUM(HASH(yearID, retro_team, teamID)::HUGEINT) FROM pbp_teammap").fetchone()[0])
        a = _cached(con, "game", digest(plays, teams), ["fc_game", "fc_signal", "fc_team"], game_tables)
    obs = str(con.execute("SELECT SUM(HASH(role, stat, playerID, yearID, ROUND(y, 6), n)::HUGEINT) FROM proj_obs").fetchone()[0])
    g = str(con.execute("SELECT SUM(HASH(playerID, yearID, G)::HUGEINT) FROM (SELECT playerID, yearID, SUM(G) AS G FROM batting GROUP BY ALL UNION ALL SELECT playerID, yearID, -SUM(G) FROM pitching GROUP BY ALL)").fetchone()[0])
    b = _cached(con, "player", digest(obs, g), ["fc_player"], player_table)
    con.execute(f"""CREATE OR REPLACE TABLE fc_player_cover AS          -- 80% 범위에 실제 값이 든 비율 (주전만, 남겨 둔 기간)
        SELECT role, AVG((ABS(act - exp) <= half80)::INTEGER) AS cover80 FROM fc_player
        WHERE yearID BETWEEN {FINAL[0]} AND {FINAL[1]} AND half80 IS NOT NULL AND n_act >= CASE role WHEN '타자' THEN 300 ELSE 70 END GROUP BY ALL""")
    if not with_games:
        return f"선수 {b}"
    board_table(con)
    return a if a == b else f"경기 {a} · 선수 {b}"


# ---------------------------------------------------------------- 미래 정보가 새는지 시험

def leak_test(con: duckdb.DuckDBPyConnection) -> bool:
    """어느 날(해) 뒤의 기록을 모두 지우고 그날(그해)의 결과를 엉뚱한 값으로 바꿔도 그날의 예측 재료가 그대로여야 한다.
    재료 계산을 고치면 반드시 다시 돌릴 것 — 새는 모형은 백테스트에서 '좋아 보인다'"""
    ok, rng = True, np.random.default_rng(1)
    g, bat, pit = load_games(con)
    full = game_columns(build_features(g, bat, pit))
    for date in ("1987-06-14", "2008-07-20", "2023-05-07", "2025-09-01"):
        day = (np.datetime64(date) - np.datetime64("1900-01-01")).astype(int)
        n, today = int((g["day"] <= day).sum()), np.flatnonzero(g["day"] == day)
        g2 = {k: v[:n].copy() for k, v in g.items()}
        parts = [{k: v[d["gi"] < n].copy() for k, v in d.items()} for d in (bat, pit)]
        for k in ("rh", "rv"):
            g2[k][today] = rng.integers(0, 30, len(today))
        for d in parts:
            m = np.isin(d["gi"], today)
            for k in ("k", "bb", "hr", "b1", "b2", "b3"):
                d[k][m] = rng.integers(0, 5, m.sum())
            d["pa"][m] = rng.integers(5, 40, m.sum())
        cut = game_columns(build_features(g2, *parts))
        worst = max(float(np.abs(full[k][today] - cut[k][today]).max()) for k in full)
        ok &= worst < 1e-9
        print(f"  {'✓' if worst < 1e-9 else '✗'} {date} 경기 {len(today)}개: 재료의 가장 큰 차이 {worst:.1e}")
    player_table(con)
    con.execute("CREATE OR REPLACE TEMP TABLE fc_full AS SELECT * FROM fc_player; CREATE OR REPLACE TEMP TABLE obs_full AS SELECT * FROM proj_obs; "
                "CREATE OR REPLACE TEMP TABLE teams_full AS SELECT * FROM teams; CREATE OR REPLACE TEMP TABLE batting_full AS SELECT * FROM batting; "
                "CREATE OR REPLACE TEMP TABLE pitching_full AS SELECT * FROM pitching")
    for year in (1999, 2018, FINAL[1]):
        con.execute(f"CREATE OR REPLACE TABLE teams AS SELECT * FROM teams_full WHERE yearID <= {year}")
        for t in ("batting", "pitching"):          # 그해의 경기 수도 엉뚱하게
            con.execute(f"CREATE OR REPLACE TABLE {t} AS SELECT * REPLACE (CASE WHEN yearID = {year} THEN 1 ELSE G END AS G) FROM {t}_full WHERE yearID <= {year}")
        con.execute(f"CREATE OR REPLACE TABLE proj_obs AS SELECT * REPLACE (CASE WHEN yearID = {year} THEN y * -3 + RANDOM() ELSE y END AS y) FROM obs_full WHERE yearID <= {year}")
        player_table(con)
        n, worst = con.execute(f"""SELECT COUNT(*), GREATEST(MAX(ABS(a.exp - b.exp)), MAX(ABS(a.pt_exp - b.pt_exp)), MAX(ABS(a.pt_play - b.pt_play)), MAX(ABS(a.half80_typical - b.half80_typical)))
            FROM fc_full a JOIN fc_player b USING (role, playerID, yearID) WHERE yearID = {year}""").fetchone()
        ok &= worst < 1e-9
        print(f"  {'✓' if worst < 1e-9 else '✗'} {year}년 선수 {n:,}명: 예측의 가장 큰 차이 {worst:.1e}")
    return ok


def main() -> int:
    ap = argparse.ArgumentParser(description="예측 백테스트 (평소에는 run.py 가 부른다)")
    ap.add_argument("--leak-test", action="store_true", required=True, help="미래 정보가 새는지 시험 (약 1분). pipeline/build/lahman.duckdb 가 있어야 한다")
    ap.parse_args()
    con = duckdb.connect()                     # 메모리에서 — 원본 DB 는 건드리지 않는다
    con.execute(f"ATTACH '{(PIPELINE_DIR / 'build' / 'lahman.duckdb').as_posix()}' AS src (READ_ONLY)")
    for t in ("pbp_teammap", "teams", "people", "proj_obs", "batting", "pitching"):
        con.execute(f"CREATE TABLE {t} AS SELECT * FROM src.{t}")
    return 0 if leak_test(con) else 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
