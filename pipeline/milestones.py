"""통산 기록 도달 확률 — 현역 타자의 남은 경력을 여러 번 추첨한다. 표준 라이브러리만 쓴다.

한 번의 추첨 = 은퇴할 때까지
  1) 출전: 역대 타자 가운데 나이·최근 두 해 타석·타격 수준이 비슷한 사람을 하나 뽑아, 그 사람의 '다음 3년 타석'을 통째로 쓴다(0 = 결장·은퇴).
     한 해씩 따로 뽑으면 꾸준히 나오는 선수와 그렇지 않은 선수가 섞여 경력이 짧아진다. 두 해 연속 0이면 경력이 끝난다
  2) 실력: projection.py 의 상태공간 모형으로 타석당 홈런·안타 비율과 wRC+를 한 해씩 옮긴다(나이 변화 + 해마다의 변동).
     세 실력의 변동은 함께 움직인다 — 상관은 1985–2014년 시즌별 변화에서 잰 값(.57·.74)
  3) 기록: 그해 타석과 비율로 홈런·안타를 뽑는다
타석은 162경기로 환산해 다룬다(1981·1994·1995·2020 단축 시즌). 앞으로의 시즌은 162경기, 리그 평균 비율은 마지막 시즌 그대로라고 본다.

노장의 출전 — 두 가정을 반씩
  2010년대부터 31세를 넘긴 주전이 비슷한 옛 선수들보다 덜 뛴다. 이 흐름이 이어질지는 자료로 가릴 수 없었다
  (직전 10년의 빗나간 비율로 보정하면 2011–22년은 나아지고 1985–94년은 나빠져, 1975–2022년 전체로는 비긴다).
  그래서 추첨의 절반은 '역대 평균처럼'(보정 없음), 절반은 '최근처럼'(보정)으로 돌리고, 확률은 둘의 평균으로 낸다. 두 가정의 값도 따로 남긴다.
  보정 계수 = 그 시점까지 결과가 나온 최근 10개 시점의 3년 출전 예측에서 실제 ÷ 예상 (31–33세 · 34세 이상, 직전 200타석 이상).
  1보다 작으면 그 비율만큼만 나오고 나머지는 3년을 통째로 쉰다(은퇴)

채점: 과거 시점마다 그때까지의 기록과 그때까지의 비슷한 선수만으로 추첨하고, 실제로 도달했는지와 견준다. 단축 시즌은 실제 경기 수로 센다.
  **CUTOFFS 는 모두 모형을 고치는 동안 본 시점이다 — 깨끗한 확인용이 남아 있지 않다.** 다음 확인은 2026년 이후의 새 기록으로만 할 수 있다.
  고친 순서와 버린 방법은 docs/bayes.md. 실력 모형의 모수와 상관도 1985–2014년 자료로 한 번 정한 값이라 완전히 과거만 쓴 것은 아니다

만드는 표
  mile_next (playerID, yearID, kind, target, prob, prob_old, prob_new)   마지막 시즌 뒤의 도달 확률. kind 'HR'·'H'. old = 역대 평균처럼, new = 최근처럼, prob = 둘의 평균
  mile_dist (playerID, kind, now, p10, p50, p90)                 최종 통산의 분포
  mile_test (cutoff, playerID, kind, target, prob, prob_old, prob_new, reached)   채점용
  mile_age  (cutoff, band, n, factor)                            노장 출전 보정 계수. band '31–33'·'34+'
"""

from __future__ import annotations

import bisect
import hashlib
import json
import math
import os
import random
import shutil
from collections import defaultdict
from multiprocessing import Pool
from pathlib import Path

import duckdb

import projection

BUILD_DIR = Path(__file__).resolve().parent / "build"
CACHE_DIR = BUILD_DIR / "milestone_cache"
TABLES = {
    "mile_next": "playerID VARCHAR, yearID INTEGER, kind VARCHAR, target INTEGER, prob DOUBLE, prob_old DOUBLE, prob_new DOUBLE",
    "mile_dist": "playerID VARCHAR, yearID INTEGER, kind VARCHAR, now INTEGER, p10 DOUBLE, p50 DOUBLE, p90 DOUBLE",
    "mile_test": "cutoff INTEGER, playerID VARCHAR, kind VARCHAR, target INTEGER, prob DOUBLE, prob_old DOUBLE, prob_new DOUBLE, reached INTEGER",
    "mile_age": "cutoff INTEGER, band VARCHAR, n INTEGER, factor DOUBLE",
}
TARGETS = {"HR": [200, 300, 400, 500, 600, 700], "H": [1500, 2000, 2500, 3000, 3500]}
CUTOFFS = [1980, 1985, 1990, 1995, 2000, 2005, 2010, 2013, 2016]
SIMS_NEXT = 4000
SIMS_TEST = 1000
SEED = 20261222
LAST_AGE = 47
MIN_DONORS = 20
BLOCK = 3               # 출전을 몇 년씩 통째로 가져오나
MISS_YEARS = 10         # 노장 출전 보정에 쓰는 최근 시점 수
MISS_PA = 200           # 보정은 직전 시즌 이만큼 나온 타자에게만 재고 적용한다
CORR_HR, CORR_H = 0.57, 0.74      # 시즌별 실력 변화의 상관: 홈런율·안타율 ↔ wRC+ (1985–2014, 300타석 이상)
HALF_PI = math.pi / 2


def pa_bin(pa: float) -> int:
    return bisect.bisect_right((1, 100, 250, 400, 500, 600, 660), pa)


def pa_bin2(pa: float) -> int:
    return bisect.bisect_right((1, 200, 400, 550), pa)


def old_band(age: int) -> str | None:
    return None if age < 31 else "31–33" if age <= 33 else "34+"


def quality_bin(w: float) -> int:
    return bisect.bisect_right((-15, 0, 15, 30, 45), w)


class Donors:
    """(나이, 지난해 타석, 지지난해 타석, 실력) 이 비슷한 역대 타자의 다음 BLOCK년 타석. 표본이 적으면 묶음을 넓히되 실력은 끝까지 본다"""

    def __init__(self, rows: list[tuple]):
        # rows: (age, pa1, pa2, wrc 실력, (다음 해, 그다음 해, …) 타석)
        self.fine, self.mid, self.wide, self.any = (defaultdict(list) for _ in range(4))
        for age, p1, p2, w, nxt in rows:
            b1, b2, q = pa_bin(p1), pa_bin2(p2), quality_bin(w)
            for a in (age - 1, age, age + 1):
                self.fine[(a, b1, b2, q)].append(nxt)
                self.mid[(a, min(b1, 5), q)].append(nxt)
            for a in range(age - 3, age + 4):
                self.wide[(a, b1 // 2, q // 2)].append(nxt)
            self.any[(b1, age >= 38)].append(nxt)
        self.cache: dict[tuple, list] = {}

    def pool(self, age: int, p1: float, p2: float, w: float) -> list[tuple]:
        key = (age, pa_bin(p1), pa_bin2(p2), quality_bin(w))
        got = self.cache.get(key)
        if got is None:
            a, b1, _, q = key
            got = [(0,) * BLOCK]
            for cand in (self.fine.get(key), self.mid.get((a, min(b1, 5), q)), self.wide.get((a, b1 // 2, q // 2)), self.any.get((b1, a >= 38))):
                if cand and len(cand) >= MIN_DONORS:
                    got = cand
                    break
            self.cache[key] = got
        return got


def simulate(rng: random.Random, start: dict, donors: Donors, par: dict, base: dict, sims: int, games: list[float], miss: dict[str, float]) -> tuple[list[int], list[int]]:
    """start: age, pa1, pa2, hr, h, state{hr, hpa, wrc: (평균, 분산)} → 추첨마다의 최종 (통산 홈런, 통산 안타). games: 앞으로 해마다의 경기 수 ÷ 162 (이 길이만큼만 센다). miss: 노장 출전 보정 계수(빈 사전이면 보정 없음)"""
    gauss, choice, sqrt, sin = rng.gauss, rng.choice, math.sqrt, math.sin
    rest = (0,) * BLOCK
    ph, pa_, pw = par["hr"], par["hpa"], par["wrc"]
    qh, qa, qw = sqrt(ph["q"]), sqrt(pa_["q"]), sqrt(pw["q"])
    rh, ra = sqrt(ph["r0"]), sqrt(pa_["r0"])
    (mh, vh), (ma, va), (mw, vw) = start["state"]["hr"], start["state"]["hpa"], start["state"]["wrc"]
    sh, sa, sw = sqrt(vh), sqrt(va), sqrt(vw)
    bh, ba = base["hr"], base["hpa"]
    kh, ka = sqrt(1 - CORR_HR ** 2), sqrt(1 - CORR_H ** 2)
    first = start["age"] + 1
    end = min(LAST_AGE, start["age"] + len(games))
    out_hr, out_h = [], []
    for _ in range(sims):
        age, p1, p2, hr, h = start["age"], start["pa1"], start["pa2"], start["hr"], start["h"]
        z = gauss(0, 1)
        th, ta, tw = mh + sh * (CORR_HR * z + kh * gauss(0, 1)), ma + sa * (CORR_H * z + ka * gauss(0, 1)), mw + sw * z
        while age < end and (p1 > 0 or p2 > 0):
            block = choice(donors.pool(age, p1, p2, tw))
            f = miss.get(old_band(age), 1.0) if miss and p1 >= MISS_PA else 1.0
            if f < 1 and rng.random() >= f:
                block, f = rest, 1.0
            up = max(f, 1.0)
            for nxt in block:
                if age >= end:
                    break
                age += 1
                z = gauss(0, 1)
                th += ph["c0"] + ph["c1"] * (age - 27) + qh * (CORR_HR * z + kh * gauss(0, 1))
                ta += pa_["c0"] + pa_["c1"] * (age - 27) + qa * (CORR_H * z + ka * gauss(0, 1))
                tw += pw["c0"] + pw["c1"] * (age - 27) + qw * z
                if nxt > 0:
                    pa = nxt * up * games[age - first]
                    x = sin(min(max(bh + th + rh * gauss(0, 1), 0.0), HALF_PI)) ** 2
                    hr += max(0, round(pa * x + sqrt(pa * x * (1 - x)) * gauss(0, 1)))
                    x = sin(min(max(ba + ta + ra * gauss(0, 1), 0.0), HALF_PI)) ** 2
                    h += max(0, round(pa * x + sqrt(pa * x * (1 - x)) * gauss(0, 1)))
                p2, p1 = p1, nxt
        out_hr.append(hr)
        out_h.append(h)
    return out_hr, out_h


def _cache_key() -> str:
    h = hashlib.sha256()
    here = Path(__file__).resolve().parent
    for p in (Path(__file__).resolve(), here / "projection.py", projection.PARAMS_FILE, here / "analyses" / "bayes_base.sql",
              here / "sql" / "01_staging.sql", here / "sql" / "02_league.sql", here / "sql" / "03_batting_plus.sql", here / "sql" / "05_war_context.sql"):
        h.update(p.read_bytes())
    for name in ("Batting.csv", "People.csv", "Teams.csv"):
        st = (here.parent / "data" / "lahman" / name).stat()
        h.update(f"{name}:{st.st_size}:{st.st_mtime_ns}".encode())
    return h.hexdigest()[:20]


def build(con: duckdb.DuckDBPyConnection) -> str:
    """projection.build 뒤에 부른다. 결과는 pipeline/build 에 캐시한다(입력·코드가 바뀌면 다시 계산). → '캐시' | '계산'"""
    cache = CACHE_DIR / _cache_key()
    if (cache / "done").exists():
        for t in TABLES:
            con.execute(f"CREATE OR REPLACE TABLE {t} AS SELECT * FROM read_parquet('{(cache / f'{t}.parquet').as_posix()}')")
        return "캐시"
    result = _compute(con)
    tmp = cache.with_name(cache.name + ".tmp")
    shutil.rmtree(CACHE_DIR, ignore_errors=True)
    tmp.mkdir(parents=True)
    for t, cols in TABLES.items():
        projection._bulk(con, t, cols, result[t])
        con.execute(f"COPY {t} TO '{(tmp / f'{t}.parquet').as_posix()}' (FORMAT parquet)")
    (tmp / "done").write_text("ok", encoding="utf-8")
    tmp.rename(cache)
    return "계산"


def _job(args: tuple) -> list[tuple]:
    """선수 묶음 하나를 추첨한다 (작업 프로세스에서 돈다)"""
    cut, sims, games, players, donors, par, base, miss = args
    out, half = [], sims // 2
    over = lambda res, t: 1 - bisect.bisect_left(res, t) / half  # noqa: E731
    for pid, s in players:
        # 씨앗은 선수마다 따로 — 명단이 바뀌어도 다른 선수 값이 그대로다
        old = simulate(random.Random(f"{SEED}:{pid}:{cut}:old"), s, donors, par, base, half, games, {})
        new = simulate(random.Random(f"{SEED}:{pid}:{cut}:new"), s, donors, par, base, half, games, miss)
        for kind, now, a, b in zip(("HR", "H"), (s["hr"], s["h"]), old, new):
            a.sort()
            b.sort()
            both = sorted(a + b)
            out.append((cut, pid, now, kind, tuple(float(both[int(q * len(both))]) for q in (0.1, 0.5, 0.9)),
                        [(t, (over(a, t) + over(b, t)) / 2, over(a, t), over(b, t)) for t in TARGETS[kind] if now < t]))
    return out


def _compute(con: duckdb.DuckDBPyConnection) -> dict[str, list[tuple]]:
    params = json.loads(projection.PARAMS_FILE.read_text(encoding="utf-8"))["params"]
    par = {s: params[f"타자/{s}"] for s in ("hr", "hpa", "wrc")}
    base_of = {(s, y): math.asin(math.sqrt(m)) for s, y, m in con.execute(
        "SELECT stat, yearID, mean FROM proj_lg WHERE role = '타자' AND stat IN ('hr', 'hpa')").fetchall()}
    team_g = dict(con.execute("SELECT yearID, AVG(G) FROM teams JOIN league_group USING (yearID, lgID) WHERE env = 'MLB' GROUP BY 1").fetchall())
    state: dict[str, dict[int, dict]] = defaultdict(dict)
    for pid, y, age, stat, m, v in con.execute(
            "SELECT playerID, yearID, age, stat, mean, var FROM proj_state WHERE role = '타자' AND stat IN ('hr', 'hpa', 'wrc')").fetchall():
        s = state[pid].setdefault(y, {"age": age})
        s[stat] = (m, v)
    # 선수 시즌 타석·홈런·안타 (메이저리그 전체 — 통산은 투수로 나온 타석까지)
    seasons: dict[str, dict[int, tuple]] = defaultdict(dict)
    for pid, y, pa, hr, h in con.execute("""
            SELECT playerID, yearID, SUM(AB + BB + COALESCE(HBP, 0) + COALESCE(SF, 0) + COALESCE(SH, 0)), SUM(HR), SUM(H)
            FROM batting GROUP BY ALL""").fetchall():
        seasons[pid][y] = (pa, hr, h)
    last_year = max(y for s in seasons.values() for y in s)

    def donors_until(cut: int) -> Donors:
        """cut년까지 결과가 나온 (그해 상태 → 다음 BLOCK년 타석). cut을 넘는 해가 끼는 행은 쓰지 않는다"""
        rows = []
        for pid, st in state.items():
            ys = [y for y in st if y <= cut and "wrc" in st[y]]
            if not ys:
                continue
            first, last = min(ys), max(ys)
            sea = seasons[pid]
            pa = lambda y: sea[y][0] * 162 / team_g[y] if y in sea and y <= cut else 0.0  # noqa: E731
            w = 0.0
            for y in range(first, min(last + 1, cut - BLOCK) + 1):
                w = st[y]["wrc"][0] if y in ys else w
                age = st[last]["age"] + y - last
                if pa(y) or pa(y - 1):
                    rows.append((age, pa(y), pa(y - 1), w, tuple(round(pa(y + j)) for j in range(1, BLOCK + 1))))
        return Donors(rows)

    def starts(cut: int) -> list[tuple[str, dict]]:
        out = []
        for pid, st in sorted(state.items()):
            s = st.get(cut)
            if not s or not {"hr", "hpa", "wrc"} <= set(s):
                continue
            sea = seasons[pid]
            hr, h = (sum(v[i] or 0 for y, v in sea.items() if y <= cut) for i in (1, 2))
            pa1 = sea[cut][0] * 162 / team_g[cut]
            pa2 = sea[cut - 1][0] * 162 / team_g[cut - 1] if cut - 1 in sea else 0.0
            out.append((pid, {"age": s["age"], "pa1": pa1, "pa2": pa2, "hr": hr, "h": h, "state": s}))
        return out

    misses: dict[int, dict[str, list]] = {}

    def miss_at(c: int) -> dict[str, list]:
        """c년 시점에서 낸 다음 BLOCK년 출전 예측의 (인원, 예상, 실제) — 31세 이상 나이대별"""
        if c not in misses:
            don, got = donors_until(c), {"31–33": [0, 0.0, 0.0], "34+": [0, 0.0, 0.0]}
            for pid, s in starts(c):
                band = old_band(s["age"])
                if band and s["pa1"] >= MISS_PA:
                    pool, sea, g = don.pool(s["age"], s["pa1"], s["pa2"], s["state"]["wrc"][0]), seasons[pid], got[band]
                    g[0] += 1
                    g[1] += sum(map(sum, pool)) / len(pool)
                    g[2] += sum(sea[y][0] * 162 / team_g[y] for y in range(c + 1, c + BLOCK + 1) if y in sea)
            misses[c] = got
        return misses[c]

    def factors(cut: int) -> dict[str, tuple[int, float]]:
        """cut년까지 결과가 나온 최근 MISS_YEARS개 시점의 실제 ÷ 예상"""
        past = [miss_at(c) for c in range(cut - BLOCK - MISS_YEARS + 1, cut - BLOCK + 1)]
        return {b: (sum(m[b][0] for m in past), sum(m[b][2] for m in past) / sum(m[b][1] for m in past)) for b in ("31–33", "34+")}

    base_at = lambda y: {s: base_of[(s, y)] for s in ("hr", "hpa")}  # noqa: E731
    jobs, ages = [], []
    for cut, sims in [(last_year, SIMS_NEXT)] + [(c, SIMS_TEST) for c in CUTOFFS]:
        don, st, fac = donors_until(cut), starts(cut), factors(cut)
        ages += [(cut, b, n, f) for b, (n, f) in fac.items()]
        miss = {b: f for b, (_, f) in fac.items()}
        # 과거 시점은 실제 결과가 나온 해까지만 세고, 단축 시즌(1981·1994·1995·2020)은 실제 경기 수로 — 앞으로의 시즌은 162경기
        games = [1.0] * LAST_AGE if cut == last_year else [team_g[y] / 162 for y in range(cut + 1, last_year + 1)]
        size = 60 if cut == last_year else 200
        jobs += [(cut, sims, games, st[i:i + size], don, par, base_at(cut), miss) for i in range(0, len(st), size)]
    nxt, dist, test = [], [], []
    with Pool(min(len(jobs), os.cpu_count() or 1, 16)) as pool:
        for cut, pid, now, kind, q, probs in (r for rs in pool.imap(_job, jobs) for r in rs):
            if cut == last_year:
                dist.append((pid, cut, kind, now, *q))
                nxt += [(pid, cut, kind, t, *p) for t, *p in probs if p[0] > 0]
            else:
                end = sum(v[1 if kind == "HR" else 2] or 0 for v in seasons[pid].values())
                test += [(cut, pid, kind, t, *p, int(end >= t)) for t, *p in probs]
    return {"mile_next": nxt, "mile_dist": dist, "mile_test": test, "mile_age": ages}
