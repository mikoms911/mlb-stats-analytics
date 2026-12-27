"""새 시즌 채점 — Lahman 새 판이 나오기 전에 Retrosheet 타석 기록만으로 경기 승패·팀 승수 예측을 시험한다.

    pipeline/.venv/Scripts/python -I pipeline/score_new_season.py --fetch   # 새 시즌 타석 기록 받기 → data/raw/retrosheet/plays-new
    pipeline/.venv/Scripts/python -I pipeline/score_new_season.py           # 채점 → 화면 출력 + reference/forecast_new_season.csv

모형은 보관본(models/forecast_v1)을 꺼내 쓴다 — forecast.py 를 고친 뒤에도 같은 모형으로 채점된다. 팀 이름·프랜차이즈 연결은 Lahman 이 아직 없으므로 마지막 해의 것을 쓴다.
새 시즌 파일을 plays/ 가 아니라 plays-new/ 에 두는 이유: plays/ 에 넣으면 승리 확률·득점 기대값 표(pbp.py)까지 바뀐다.
Lahman 새 판을 넣을 때 파일을 plays/ 로 옮기고 이 결과는 지운다 — 그때부터는 run.py 가 직접 채점한다(docs/forecast.md).
"""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

import duckdb
import numpy as np

PIPELINE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(PIPELINE_DIR))
import fetch_retrosheet  # noqa: E402
import forecast_model  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
NEW_DIR = fetch_retrosheet.OUT_DIR.parent / "plays-new"
RESULT = PIPELINE_DIR / "reference" / "forecast_new_season.csv"


def main() -> int:
    ap = argparse.ArgumentParser(description="새 시즌의 경기·팀 예측 채점")
    ap.add_argument("--fetch", action="store_true", help="새 시즌 타석 기록을 받는다")
    ap.add_argument("--model", default="v1", help="채점할 보관본 (기본 v1)")
    args = ap.parse_args()
    forecast, model = forecast_model.load(args.model)
    con = duckdb.connect()
    con.execute(f"ATTACH '{(PIPELINE_DIR / 'build' / 'lahman.duckdb').as_posix()}' AS src (READ_ONLY)")
    for t in ("pbp_teammap", "teams", "fc_game"):
        con.execute(f"CREATE TABLE {t} AS SELECT * FROM src.{t}")
    last = con.execute("SELECT MAX(yearID) FROM teams").fetchone()[0]
    year = last + 1
    target = NEW_DIR / f"{year}.parquet"
    if args.fetch:
        NEW_DIR.mkdir(parents=True, exist_ok=True)
        rows = fetch_retrosheet.convert(fetch_retrosheet.fetch(fetch_retrosheet.URL.format(year=year)), target)
        print(f"  ✓ {year}: {rows:,}행 → {target}")
        return 0
    if not target.is_file():
        print(f"  ✗ {target} 가 없습니다 — --fetch 로 먼저 받으세요")
        return 1

    if forecast_model.digest(PIPELINE_DIR / "forecast.py") != model["code_sha256"]:
        forecast.game_tables(con)                                          # 지금 forecast.py 가 보관본과 다르면 비교할 지난 예측도 보관본으로 낸다
    con.execute(f"INSERT INTO pbp_teammap SELECT * REPLACE ({year} AS yearID) FROM pbp_teammap WHERE yearID = {last}")
    con.execute(f"INSERT INTO teams SELECT * REPLACE ({year} AS yearID) FROM teams WHERE yearID = {last}")
    con.execute("ALTER TABLE fc_game RENAME TO fc_before")
    forecast.PLAYS_DIR = fetch_retrosheet.OUT_DIR.parent / "plays*"        # plays 와 plays-new 를 함께 읽는다
    forecast.game_tables(con)

    # 새 시즌을 넣어도 지난 해들의 예측은 그대로여야 한다 (미래 정보가 섞이지 않았다는 확인이기도 하다)
    n, worst = con.execute("SELECT COUNT(*), MAX(ABS(a.p_ours - b.p_ours)) FROM fc_before a JOIN fc_game b USING (gid)").fetchone()
    total = con.execute("SELECT COUNT(*) FROM fc_before").fetchone()[0]
    print(f"  {'✓' if n == total and worst < 1e-9 else '✗'} 지난 해 예측 {n:,}개 그대로 (가장 큰 차이 {worst:.1e})")
    if n != total or worst >= 1e-9:
        return 1

    g = con.execute(f"SELECT home_win, p_home, p_elo, p_ours FROM fc_game WHERE yearID = {year}").fetchnumpy()
    loss = {k: forecast.log_loss(g[k], g["home_win"]) * 1000 for k in ("p_home", "p_elo", "p_ours")}
    hit = {k: ((g[k] > 0.5) == (g["home_win"] == 1)).mean() for k in loss}
    gap = loss["p_elo"] - loss["p_ours"]
    games = len(gap)
    print(f"\n[경기] {year}년 {games:,}경기   로그 손실 × 1000 (괄호는 적중률)")
    for k, name in (("p_home", "홈 승률만"), ("p_elo", "Elo"), ("p_ours", "우리")):
        print(f"  {name:8s} {loss[k].mean():.1f}  ({hit[k]:.1%})")
    print(f"  Elo와의 차이 {gap.mean():+.1f}  (경기 단위 표준오차 {gap.std() / np.sqrt(games):.1f})")
    t = con.execute(f"SELECT * FROM fc_team WHERE yearID = {year}").fetchnumpy()
    rms = lambda e: float(np.sqrt((t["n_rest"] * ((t["act"] - e) * 162) ** 2).sum() / t["n_rest"].sum()))  # noqa: E731
    inside = float((np.abs(t["act"] - t["ours"]) <= t["half80"]).mean())
    print(f"\n[팀] {len(t['act'])}팀   162경기 승수 오차: 모두 5할 {rms(0.5):.1f} · 작년 승률 {rms(t['prev']):.1f} · 우리 {rms(t['ours']):.1f}   80% 범위 적중 {inside:.0%}")

    print("\n[눈금] 유리하다고 본 팀의 확률")
    p = np.maximum(g["p_ours"], 1 - g["p_ours"])
    won = np.where(g["p_ours"] >= 0.5, g["home_win"], 1 - g["home_win"])
    k = np.minimum(((p - 0.5) * 20).astype(int), 4)
    for b in range(5):
        m = k == b
        if m.any():
            print(f"  {50 + 5 * b}%{'–' + str(55 + 5 * b) + '%' if b < 4 else ' 이상'}: {m.sum():,}경기  예측 {p[m].mean():.1%} → 실제 {won[m].mean():.1%}")
    print("\n[팀별] 예상 승 → 실제 승")
    for team, exp, act in sorted(zip(t["teamID"], t["w_early"] + t["ours"] * t["n_rest"], t["w_early"] + t["act"] * t["n_rest"]), key=lambda r: r[2] - r[1]):
        print(f"  {team} {exp:5.1f} → {act:3.0f}  ({act - exp:+.1f})")

    with RESULT.open("w", encoding="utf-8", newline="\n") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["yearID", "task", "n", "err_naive", "err_rival", "err_ours", "hit_naive", "hit_rival", "hit_ours", "cover80"])
        w.writerow([year, "game", games, *(round(float(loss[k].mean()), 2) for k in ("p_home", "p_elo", "p_ours")), *(round(float(hit[k]), 4) for k in ("p_home", "p_elo", "p_ours")), ""])
        w.writerow([year, "team", len(t["act"]), round(rms(0.5), 2), round(rms(t["prev"]), 2), round(rms(t["ours"]), 2), "", "", "", round(inside, 4)])
    print(f"\n  → {RESULT.relative_to(PIPELINE_DIR.parent).as_posix()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
