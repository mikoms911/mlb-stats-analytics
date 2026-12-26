"""KBO 구장별·구단별 나눔 합계 해석 (계산 단계, 로컬 열람판 전용).

    pipeline/.venv/Scripts/python -I pipeline/kbo_splits.py

입력: data/raw/mykbo/splits/{park,team}-<연도>.html.gz (fetch_kbo.py --splits)
출력 (모두 git 제외):
  data/kbo/TeamSplits.csv — 연도 × 구단 × 범위(season·home·away·월)별 경기·승패·득점·실점·안타·피안타·선발/구원 평균자책점
  data/kbo/ParkSplits.csv — 연도 × 구장 × 쪽(all·home·visitor)별 경기·득점·안타·2루타·3루타·홈런 (두 팀 합·홈팀·원정팀)

왜 따로 두나: 선수 기록은 시즌 중 이적한 선수의 한 해를 마지막 팀에 몰아 싣는다 → 선수 합으로는 팀 득점·실점이 틀릴 수 있다.
이 쪽은 경기 기록으로 만든 팀 합계라 이적의 영향이 없고, 홈/원정이 있어 구장 영향을 잴 수 있다.

알려진 빈틈: 팀 쪽의 홈런 칸은 모두 0이다(원본이 비어 있다 — 0으로 읽으면 안 된다). 홈런은 구장 쪽에만 있다.
경기 수가 공식보다 적은 시즌이 있다(2026: 한화–LG·한화–삼성 한 경기씩) → 아래 검사가 알려 준다.
"""

from __future__ import annotations

import csv
import gzip
import re
import sys
from collections import defaultdict
from html import unescape
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
APP_DIR = Path(__file__).resolve().parent.parent
SPLIT_DIR = APP_DIR / "data" / "raw" / "mykbo" / "splits"
OUT_DIR = APP_DIR / "data" / "kbo"

# MyKBO 팀 ID → 프랜차이즈 코드 (kbo.py TEAMS 와 같은 계보)
FRANCHISE = {1: "DOO", 2: "LOT", 3: "SS", 4: "HH", 5: "KIA", 6: "LG", 7: "SSG", 8: "KW", 9: "NC", 22: "KT", 23: "KW", 24: "SSG"}
# 화면 머리글 → 우리 칸 이름
TEAM_COLS = {"G": "G", "W": "W", "L": "L", "D": "T", "R": "R", "-R": "RA", "H": "H", "-H": "HA"}
PARK_COLS = {"G": "G", "R": "R", "H": "H", "2B": "2B", "3B": "3B", "HR": "HR"}


def text(s: str) -> str:
    return re.sub(r"\s+", " ", unescape(re.sub(r"<[^>]+>", " ", s))).strip()


def tables(page: str):
    """(표 제목, 본문 행 목록). 제목은 첫 머리글 칸(Season·Home·March 2026 …)"""
    for t in re.findall(r"<table[^>]*>.*?</table>", page, re.S):
        head = re.search(r"<thead.*?</thead>", t, re.S)
        body = re.search(r"<tbody.*?</tbody>", t, re.S)
        if head and body:
            title = text(re.search(r"<th[^>]*>(.*?)</th>", head.group(0), re.S).group(1))
            heads = [text(x) for x in re.findall(r"<th[^>]*>(.*?)</th>", head.group(0), re.S)]
            yield title, heads, re.findall(r"<tr[^>]*>(.*?)</tr>", body.group(0), re.S)


def pick(row: str, heads: list[str], cols: dict[str, str]) -> dict[str, int | None]:
    """머리글 자리로 고른다. 칸의 title 속성으로 고르면 안 된다 —
    홈 표의 'KT Home Runs Allowed'(홈 경기 실점)와 'Home Runs Allowed'(피홈런)를 가를 수 없다"""
    values = [text(x) for x in re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)]
    if len(values) != len(heads):
        raise SystemExit(f"칸 수가 머리글과 다르다: {len(values)} ≠ {len(heads)}")
    # 경기가 없던 달은 빈 칸이다 (0이 아니다)
    return {key: int(values[heads.index(h)]) if values[heads.index(h)] else None for h, key in cols.items() if h in heads}


def main() -> int:
    teams, parks = [], []
    for p in sorted(SPLIT_DIR.glob("team-*.html.gz")):
        year = int(p.name[5:9])
        for title, heads, rows in tables(gzip.decompress(p.read_bytes()).decode("utf-8")):
            scope = {"Season": "season", "Home": "home", "Away": "away", "Last 10G": "last10"}.get(title, title.split(" ")[0].lower()[:3])
            for row in rows:
                tid = int(re.search(r'href="/teams/(\d+)', row).group(1))
                rec = pick(row, heads, TEAM_COLS)
                era = [text(x) for x in re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)][-2:]
                if set(rec) != set(TEAM_COLS.values()) or [h.replace(" ", "") for h in heads[-2:]] != ["ERASP", "ERARP"]:
                    raise SystemExit(f"{p.name} {title}: 칸 구성이 바뀌었다 {sorted(rec)} {heads[-2:]}")
                if None in rec.values():
                    if scope in ("season", "home", "away"):
                        raise SystemExit(f"{p.name} {title} {FRANCHISE[tid]}: 빈 칸이 있다 {rec}")
                    continue
                teams.append({"yearID": year, "teamID": FRANCHISE[tid], "scope": scope, **rec, "ERAsp": era[0], "ERArp": era[1]})
    for p in sorted(SPLIT_DIR.glob("park-*.html.gz")):
        year = int(p.name[5:9])
        for title, heads, rows in tables(gzip.decompress(p.read_bytes()).decode("utf-8")):
            side = {"Season": "all", "Home Team": "home", "Visitor": "visitor"}.get(title)
            if side is None:
                continue
            for row in rows:
                ids = [int(x) for x in re.findall(r'href="/teams/(\d+)', row)]
                name = text(re.search(r'park-split-stadium">(.*?)</span>', row, re.S).group(1))
                rec = pick(row, heads, PARK_COLS)
                if set(rec) != set(PARK_COLS.values()):
                    raise SystemExit(f"{p.name} {title}: 칸 구성이 바뀌었다 {sorted(rec)}")
                parks.append({"yearID": year, "park": name, "teams": "+".join(FRANCHISE[i] for i in ids), "side": side, **rec})

    for name, rows in (("TeamSplits.csv", teams), ("ParkSplits.csv", parks)):
        with open(OUT_DIR / name, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
        print(f"{name}: {len(rows)}행")

    # ── 검사 ─────────────────────────────────────────────
    bad = 0
    official = {(int(r["yearID"]), r["franchID"]): r for r in csv.DictReader(open(OUT_DIR / "Teams.csv", encoding="utf-8"))}
    by = {(r["yearID"], r["teamID"], r["scope"]): r for r in teams}
    short = []
    for (y, t, s), r in by.items():
        if s != "season":
            continue
        h, a = by[(y, t, "home")], by[(y, t, "away")]
        for k in ("G", "W", "L", "T", "R", "RA", "H", "HA"):
            if h[k] + a[k] != r[k]:
                bad += 1
                print(f"  ✗ {y} {t} {k}: 홈 {h[k]} + 원정 {a[k]} ≠ 시즌 {r[k]}")
        o = official[(y, t)]
        diff = {k: int(o[k]) - r[k] for k in ("G", "W", "L", "T")}
        if any(diff.values()):
            short.append(f"{y} {t} " + " ".join(f"{k}{v:+d}" for k, v in diff.items() if v))
    for y in sorted({r["yearID"] for r in teams}):
        s = [r for r in teams if r["yearID"] == y and r["scope"] == "season"]
        if sum(r["R"] for r in s) != sum(r["RA"] for r in s) or sum(r["H"] for r in s) != sum(r["HA"] for r in s):
            bad += 1
            print(f"  ✗ {y}: 리그 득점과 실점(또는 안타와 피안타)의 합이 다르다")
        # 구장 쪽은 함께 쓰는 구장의 합친 줄(두 팀)과 팀별 줄이 같이 있다 → 한 팀 줄만 더한다
        for side in ("home", "visitor"):
            pk = [r for r in parks if r["yearID"] == y and r["side"] == side and "+" not in r["teams"]]
            want = sum(r["R"] for r in teams if r["yearID"] == y and r["scope"] == ("home" if side == "home" else "away"))
            got = sum(r["R"] for r in pk)
            if got != want:
                print(f"  · {y} {side}: 구장 쪽 득점 {got}, 팀 쪽 {want} (차이 {got - want:+d})")
    print(f"  공식 성적보다 경기가 빠진 팀 시즌 {len(short)}: " + (" / ".join(short) or "없음"))
    print("검사 " + ("통과" if not bad else f"실패 {bad}건"))
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
