"""일본·한국 리그의 다음 시즌 출전(타석·이닝) 예측 — 그 리그 기록으로 해마다 다시 맞춘다.

    pipeline/.venv/Scripts/python -I pipeline/forecast_leagues.py            # 고른 기간 채점 (남겨 둔 기간은 열지 않는다)
    pipeline/.venv/Scripts/python -I pipeline/forecast_leagues.py --final    # 남겨 둔 기간까지 채점 → reference/forecast_leagues.csv (일본만)
    pipeline/.venv/Scripts/python -I pipeline/forecast_leagues.py --leak-test  # 뒤의 기록을 지우고 바꿔도 예측이 같은지

왜: 보관한 v1(MLB로 배운 계수)은 두 리그의 출전을 실제보다 많게 보고, 그 리그에서 맞춘 단순한 직선에 진다(docs/forecast.md '다른 자료로 시험').

모형 (두 리그·타자·투수 모두 같은 틀, 계수만 따로)
  1. 다음 해에 1군에서 뛸 확률 (로지스틱)  ×  2. 뛴다면 얼마나 (능형 회귀). 해마다 직전 WINDOW 년의 그 리그 기록으로 다시 맞춘다
  재료: v1 의 출전 재료 21개(지난 3년 출전·실력·나이·신인·통산) + 외국인 3개 + 쓰임새 4개(경기당 출전, 출장 경기 비율)

KBO 자료는 로컬 열람판에만 있다(재배포 금지) → 화면에만 출력하고 결과 파일에는 넣지 않는다. 채점 규칙·통과 기준은 docs/forecast.md '출전은 리그마다 다시 맞춘다'.
"""

from __future__ import annotations

import argparse
import csv
import re
import sys
from pathlib import Path
from types import ModuleType

import duckdb
import numpy as np

PIPELINE_DIR = Path(__file__).resolve().parent
DATA_DIR = PIPELINE_DIR.parent / "data"
sys.path.insert(0, str(PIPELINE_DIR))
import forecast_model as fm  # noqa: E402
import forecast_tests as ft  # noqa: E402

RESULT = PIPELINE_DIR / "reference" / "forecast_leagues.csv"
WINDOW, L2 = 10, {"play": 1e-3, "amount": 1e-2}
LEAGUES = {
    # first: 기록의 첫 해, last: 마지막 완전한 해, dev: 고른 기간의 첫 해, hold: 남겨 둔 기간의 첫 해
    "npb": {"name": "일본", "first": 1936, "last": 2025, "dev": 1965, "hold": 2010},
    "kbo": {"name": "한국", "first": 2000, "last": 2026, "dev": 2008, "hold": 2020},
}
TASK = {"타자": ("pa", "작년 그대로", "prev"), "투수": ("ip", "마르셀", "marcel")}
EXTRA = ["외국인", "외국인×1년 전", "외국인×실력", "경기당 출전", "출장 경기 비율", "경기당 출전²", "출장 경기 비율²"]

# 외국인 표시는 원본에 없어 이름으로 가린다. KBO: 영문 이름의 첫 낱말이 한국 성인가
KOREAN_SURNAMES = set("""Kim Lee Park Choi Jung Kang Shin Oh Yoon Jang Han Cho Jeong Lim Song Yang Hong Jo An Son Yoo Seo Moon Bae Hwang Jeon Kwon Baek Ryu Im Ko Ahn Heo Yun Na Noh Woo Ha Cha Nam Chae
Won Jin Koo Chun Ji Jun Shim Sung Yeo Min Sim Byun Choo Chung Eom Gwon Joo Kwak Yu Chang Cheon Ju Ma Seok You Back Go Ham Huh Hur Hyun Koh Mo Mun So Uhm Yi Bang Bong Byeon Choe Do Eo Gu Gwak Her Je Kil No
Roh Seol Seong Sin Yeon Yook Baik Bak Bark Chei Chi Chong Chu Du Eum Gong Hironaka Hor Hwangmok Hyeon Jhun Jong Keum Ki Kong Kook Kye Kyung Maeng Mok Mon Myung Namkoong Ok Ra Rhee Ro Ru Sagong Seung Sohn
Suh Suk Sul Um Uom Weon Ye Yeom Yong Youm Yum""".split())
KOREAN_SYLLABLES = set("김이박최정조신강윤임장오한안유전송홍고양문서권백손배황류노허나심우하차채엄남원구성주마진천변민여라곽지추석현함방제설소모염길공육연봉도어계금목경옥용예명맹인기국")
HF_FOREIGN, HF_KOREAN_MLB = {"고든", "배스", "우드", "우즈", "마뇽", "마틴", "연지", "매기"}, {"parkch01", "choji01", "leesa01", "kooda01"}     # 영문 이름이 없는 옛 선수


def people(league: str) -> dict[str, tuple[float, bool]]:
    """선수 → (태어난 해 또는 0, 외국인인가)"""
    f = f"read_csv('{(DATA_DIR / league / 'People.csv').as_posix()}', header = true, all_varchar = true)"
    out = {}
    if league == "npb":
        # 등록명이 가타카나·영문이면 외국인. 읽기가 히라가나로 적힌 등록명(イチロー·サブロー)은 일본 선수다
        for p, name, kana, born in duckdb.sql(f"SELECT playerID, nameJa, nameKana, birthYear FROM {f}").fetchall():
            latin = re.fullmatch(r"[ァ-ヶー・A-Za-zＡ-Ｚａ-ｚ.．＝=\- ]+", name or "") is not None
            out[p] = (float(born or 0), latin and (kana is None or "・" in name or "." in name or not re.search("[ぁ-ん]", kana)))
        return out
    for p, name, eng, lahman, born in duckdb.sql(f"SELECT playerID, nameKor, nameEng, lahmanID, birthYear FROM {f}").fetchall():
        if eng and re.search("[가-힣]", eng):
            foreign = name[0] not in KOREAN_SYLLABLES
        elif eng:
            foreign = eng.split()[0] not in KOREAN_SURNAMES
        else:
            foreign = (lahman is not None and lahman not in HF_KOREAN_MLB) or len(name) >= 4 or name[0] not in KOREAN_SYLLABLES or name in HF_FOREIGN
        out[p] = (float(born or 0), foreign)
    return out


def _npb(m: ModuleType, role: str, spec: dict) -> tuple[dict, list[tuple]]:
    con = ft.observations(fm.DB_FILE.with_name("npb.duckdb"), "NPB", spec["first"], spec["last"])
    d = fm.panel(m, con, role, spec["first"], spec["last"])
    return d, con.execute(f"SELECT playerID, yearID, SUM(G) FROM {'batting' if role == '타자' else 'pitching'} WHERE yearID <= {spec['last']} GROUP BY ALL").fetchall()


def _kbo(role: str, spec: dict, born_by: dict) -> tuple[dict, list[tuple]]:
    """2000년부터. 2000–13년 타격은 볼넷이 비어 wRC+ 가 없다 → 타율·장타율의 리그 대비 값으로 대신한다 (2014년 뒤 wRC+ 와의 상관 0.95)"""
    con = duckdb.connect(fm.DB_FILE.with_name("kbo.duckdb").as_posix(), read_only=True)
    if role == "타자":
        bat = f"read_csv('{(DATA_DIR / 'kbo' / 'Batting.csv').as_posix()}', header = true, all_varchar = true)"
        raw = con.execute(f"""
            WITH b AS (SELECT playerID, yearID::INT AS yearID, stint::INT AS stint, PA::INT AS pa, AB::INT AS ab, H::INT AS h, H::INT + "2B"::INT + 2 * "3B"::INT + 3 * HR::INT AS tb, G::INT AS g
                       FROM {bat} WHERE yearID::INT >= {spec['first']}),
            u AS (SELECT playerID, yearID, SUM(pa) AS pa, SUM(ab) AS ab, SUM(h) AS h, SUM(tb) AS tb, SUM(g) AS g FROM b ANTI JOIN pitcher_batting_stints USING (playerID, yearID, stint) GROUP BY ALL),
            l AS (SELECT yearID, SUM(h) / SUM(ab) AS avg, SUM(tb) / SUM(ab) AS slg FROM u GROUP BY ALL)
            SELECT playerID, yearID, pa, COALESCE(w.wRCplus - 100, CASE WHEN ab > 0 THEN 100 * (0.7 * h / ab / l.avg + 0.9 * tb / ab / l.slg - 1.6) ELSE 0 END), g
            FROM u JOIN l USING (yearID) LEFT JOIN batting_plus_season w USING (playerID, yearID) WHERE pa > 0""").fetchall()
    else:
        raw = con.execute(f"""
            SELECT playerID, yearID, p.ip, CASE WHEN p.er = 0 THEN -1 WHEN e.ERAplus > 0 THEN 100.0 / e.ERAplus - 1 ELSE 0 END, p.g
            FROM (SELECT playerID, yearID, SUM(IPouts) / 3.0 AS ip, SUM(ER) AS er, SUM(G) AS g FROM pitching WHERE yearID >= {spec['first']} GROUP BY ALL) p
            LEFT JOIN pitching_plus_season e USING (playerID, yearID) WHERE ip > 0""").fetchall()
    y0, size = spec["first"], spec["last"] + 2 - spec["first"]
    ids = np.array(sorted({r[0] for r in raw}))
    at = {p: i for i, p in enumerate(ids)}
    Y, N, games = np.zeros((len(ids), size, 1)), np.zeros((len(ids), size, 1)), np.full(size, 144.0)
    for p, y, n, v, _ in raw:
        Y[at[p], y - y0, 0], N[at[p], y - y0, 0] = v, n
    for y, n in con.execute(f"SELECT yearID, MAX(G) FROM teams WHERE yearID >= {y0} GROUP BY ALL").fetchall():
        games[y - y0] = n
    # 태어난 해는 2013년 뒤에도 뛴 선수만 있다. 없는 선수를 빼면 '오래 살아남은 선수'만 배우게 되므로 첫 시즌으로 어림한다 (채점하는 해에는 빠진 선수가 없다)
    first = y0 + (N[:, :, 0] > 0).argmax(1)
    born, foreign = np.array([born_by[p][0] for p in ids]), np.array([born_by[p][1] for p in ids])
    born = np.where(born > 0, born, np.where(foreign, first - 30, np.where(first == y0, y0 - 27, first - 22)))
    year = np.arange(y0, y0 + size)[None, :] * np.ones((len(ids), 1))
    return {"role": role, "ids": ids, "Y": Y, "N": N, "born": born, "year": year, "age": year - born[:, None], "games": games, "y0": y0}, [(r[0], r[1], r[4]) for r in raw]


def load(m: ModuleType, league: str, role: str) -> dict:
    """선수 × 연도 표 + 출장 경기 수 G · 외국인"""
    spec, who = LEAGUES[league], people(league)
    d, games = _npb(m, role, spec) if league == "npb" else _kbo(role, spec, who)
    at = {p: i for i, p in enumerate(d["ids"])}
    d["G"] = np.zeros(d["year"].shape)
    for p, y, g in games:
        if p in at and d["y0"] <= y:
            d["G"][at[p], y - d["y0"]] = g or 0
    d["foreign"] = np.array([who[p][1] for p in d["ids"]], float)
    return d


def rows(m: ModuleType, d: dict) -> dict:
    """예측할 행(전 해에 뛴 모든 선수)과 재료. 앞의 21개는 v1 과 같다"""
    t = fm.time_rows(m, d, d["y0"] + 1)
    i, j = t["ix"]
    foreign, L1, skill = d["foreign"][i], t["X"][:, 1], t["X"][:, 7]
    g, n = m._lag(d["G"], 1)[i, j], m._lag(d["N"][:, :, 0], 1)[i, j]
    share = m._lag(d["G"] / d["games"][None, :], 1)[i, j]
    per = np.where(g > 0, n / np.maximum(g, 1), 0) / (4 if d["role"] == "타자" else 5)
    return {**t, "X21": t["X"], "X": np.column_stack([t["X"], foreign, foreign * L1, foreign * skill, per, share, per ** 2, share ** 2]), "foreign": foreign}


def _scaled(X: np.ndarray, tr: np.ndarray) -> np.ndarray:
    mu, sd = X[tr].mean(0), X[tr].std(0)
    mu[0], sd[0] = 0, 1
    sd[sd == 0] = 1
    return (X - mu) / sd


def _ridge(Z: np.ndarray, y: np.ndarray, l2: float) -> np.ndarray:
    reg = np.eye(Z.shape[1]) * len(y) * l2
    reg[0, 0] = 0
    return np.linalg.solve(Z.T @ Z + reg, Z.T @ y)


def predict(X: np.ndarray, act: np.ndarray, T: np.ndarray, years: range, two_step: bool = True) -> tuple[np.ndarray, np.ndarray]:
    """해마다 직전 WINDOW 년으로 다시 맞춘 예측: (뛸 확률, 기대 출전 = 확률 × 뛴다면 얼마나)"""
    play, exp = np.full(len(T), np.nan), np.full(len(T), np.nan)
    for year in years:
        te, tr = T == year, (T < year) & (T >= year - WINDOW)
        if not te.any() or not tr.any():
            continue
        Z, on = _scaled(X, tr), tr & (act > 0)
        if not two_step:
            exp[te] = np.maximum(Z[te] @ _ridge(Z[tr], act[tr], L2["amount"]), 0)
            continue
        A, z, b = Z[tr], (act[tr] > 0).astype(float), np.zeros(X.shape[1])
        reg = np.eye(len(b)) * len(z) * L2["play"]
        reg[0, 0] = 0
        for _ in range(12):
            q = 1 / (1 + np.exp(-np.clip(A @ b, -30, 30)))
            w = np.maximum(q * (1 - q), 1e-6)
            b += np.linalg.solve((A * w[:, None]).T @ A + reg, A.T @ (z - q) - reg @ b)
        play[te] = 1 / (1 + np.exp(-np.clip(Z[te] @ b, -30, 30)))
        Z = _scaled(X, on)
        exp[te] = play[te] * np.maximum(Z[te] @ _ridge(Z[on], act[on], L2["amount"]), 0)
    return play, exp


def forecasts(m: ModuleType, model: dict, league: str, role: str, d: dict, last: int) -> tuple[dict, dict[str, np.ndarray], np.ndarray]:
    """같은 행에 대한 여러 방법의 예측. last 년 뒤의 행은 잘라 낸다"""
    t = rows(m, d)
    k = t["T"] <= last
    t = {a: v[k] for a, v in t.items() if a != "ix"}
    years, T, act = range(LEAGUES[league]["dev"], last + 1), t["T"], t["act"]
    line, L = np.full(len(T), np.nan), np.column_stack([np.ones(len(T)), t["X21"][:, 1:4]])
    for y in years:
        line[T == y] = L[T == y] @ np.linalg.lstsq(L[T < y], act[T < y], rcond=None)[0]
    play, ours = predict(t["X"], act, T, years)
    return t, {"흔한 방법": t[TASK[role][2]], "v1": fm.time_use(model["player"][role]["time"], t | {"X": t["X21"]}), "그 리그의 직선": line,
               "다시 맞춤만": predict(t["X21"], act, T, years, False)[1], "+ 외국인": predict(t["X"][:, :24], act, T, years, False)[1], "+ 쓰임새": predict(t["X"], act, T, years, False)[1], "우리": ours}, play


def score(m: ModuleType, model: dict, league: str, final: bool) -> list[dict]:
    spec, out = LEAGUES[league], []
    for role in TASK:
        task, usual, _ = TASK[role]
        d = load(m, league, role)
        t, p, play = forecasts(m, model, league, role, d, spec["last"] if final else spec["hold"] - 1)
        T, act = t["T"], t["act"]
        for period, a, b in (("고른 기간", spec["dev"], spec["hold"] - 1), ("남겨 둔 기간", spec["hold"], spec["last"]))[: 2 if final else 1]:
            k = (T >= a) & (T <= b)
            y, c = T[k], np.bincount(T[k])
            s, before = np.bincount(y, act[k]), act[T < a].mean()
            naive = np.array([s[:v].sum() / c[:v].sum() if c[:v].sum() else before for v in range(len(c))])[y]
            err = {n: (act[k] - v[k]) ** 2 for n, v in p.items()}
            print(f"\n[{spec['name']} {role} · {period}]  실제 평균 {act[k].mean():.0f} · 우리 {p['우리'][k].mean():.0f} · v1 {p['v1'][k].mean():.0f}   안 뛴 비율 {(act[k] == 0).mean():.1%} · 예측 {1 - play[k].mean():.1%}")
            for rival in ("흔한 방법", "v1", "그 리그의 직선"):
                out.append(ft.compare(league, task, f"{period} · {rival}", usual if rival == "흔한 방법" else rival, y, np.ones(k.sum()), ((act[k] - naive) ** 2, err[rival], err["우리"]), True))
            print("          오차가 줄어 온 길: " + " → ".join(f"{n} {np.sqrt(err[n].mean()):.1f}" for n in ("v1", "그 리그의 직선", "다시 맞춤만", "+ 외국인", "+ 쓰임새", "우리")))
            for who, f in (("내국인", 0), ("외국인", 1)):
                q = k & (t["foreign"] == f)
                print(f"          {who} {q.sum():,}건: " + " · ".join(f"{n} {np.sqrt(((act - p[n])[q] ** 2).mean()):.1f}" for n in ("v1", "그 리그의 직선", "우리")))
            print("          뛸 확률의 눈금: " + " · ".join(f"{lo:.0%}대 {play[k & w].mean():.0%}→{(act[k & w] > 0).mean():.0%}({(k & w).sum()})" for lo in np.arange(0, 1, 0.2) for w in [(play >= lo) & (play < lo + 0.2 + (lo > 0.7))] if (k & w).any()))
    return out


def leak_test(m: ModuleType, model: dict) -> bool:
    """어느 해 뒤의 기록을 지우고 그해 결과를 엉뚱하게 바꿔도 그해의 예측이 같은가"""
    ok = True
    for league, year in (("npb", 1995), ("kbo", 2016)):
        if league == "kbo" and not fm.DB_FILE.with_name("kbo.duckdb").is_file():
            continue
        for role in TASK:
            a = load(m, league, role)
            b = {k: v.copy() if isinstance(v, np.ndarray) else v for k, v in a.items()}
            j = year - a["y0"]
            for key in ("N", "Y", "G"):
                b[key][:, j + 1:] = 0
            b["N"][:, j] = b["N"][::-1, j]              # 그해의 결과는 다른 선수 것과 뒤섞는다
            b["Y"][:, j], b["G"][:, j] = 999, 1
            got = []
            for d in (a, b):
                t = rows(m, d)
                q = t["T"] <= year
                _, exp = predict(t["X"][q], t["act"][q], t["T"][q], range(year, year + 1))
                got.append(exp[t["T"][q] == year])
            same = got[0].shape == got[1].shape and np.array_equal(got[0], got[1])
            print(f"  {'✓' if same else '✗'} {LEAGUES[league]['name']} {role} {year}년 예측 {len(got[0])}건이 {'같다' if same else '달라졌다'}")
            ok &= same
    return ok


def main() -> int:
    ap = argparse.ArgumentParser(description="일본·한국의 다음 시즌 출전 예측")
    ap.add_argument("--final", action="store_true", help="남겨 둔 기간까지 채점")
    ap.add_argument("--leak-test", action="store_true")
    a = ap.parse_args()
    m, model = fm.load("v1")
    if a.leak_test:
        return 0 if leak_test(m, model) else 1
    out = score(m, model, "npb", a.final)
    if fm.DB_FILE.with_name("kbo.duckdb").is_file():
        score(m, model, "kbo", a.final)          # 화면에만 출력한다
    if a.final:
        with RESULT.open("w", encoding="utf-8", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(ft.COLS)
            w.writerows([[f"{r[c]:.6g}" if isinstance(r[c], float) else "" if r[c] is None else r[c] for c in ft.COLS] for r in out])
        print(f"\n  → {RESULT.relative_to(PIPELINE_DIR.parent).as_posix()}")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
