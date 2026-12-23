"""NPB 파이프라인 검증 (run.py --league npb). 하나라도 실패하면 data/derived/npb 를 갱신하지 않는다.

 1. 완전성: 1957년부터 최근 시즌 앞까지 모든 시즌이 full(투수 승패가 팀 순위표와 1% 안에서 맞고 타자가 빠지지 않음)인지,
    퍼시픽리그 1975–2004년(투수가 타석에 서지 않음)의 타자 합이 투수가 허용한 합과 맞는지
 2. 무결성: 파생 지표 키 중복, 리그 평균 범위, 정의상 같아야 하는 값(리그 FIP = 리그 ERA)
 3. 타이틀 대조: 연도 문서의 '개인 타이틀' 표(선수 문서와 따로 쓰인 자료)의 선수가 우리 표에서도 그해 리그 1위인지.
    수가 많아 드문 원문 오타·규정 차이가 있으므로 부문별로 맞는 비율의 하한을 둔다. 어긋난 것은 모두 출력한다
 4. 널리 알려진 기록 몇 개 (통산·시즌)
"""

from __future__ import annotations

import gzip
import json
import re
from collections import defaultdict
from pathlib import Path

import duckdb

import npb

# 타이틀 이름 → (표, 칸). 비율 부문은 규정을 채운 선수 가운데서 본다
COUNT_TITLES = {
    "最多本塁打": ("Batting", "HR"), "最多打点": ("Batting", "RBI"), "最多盗塁": ("Batting", "SB"), "最多安打": ("Batting", "H"),
    "最多勝利": ("Pitching", "W"), "最多奪三振": ("Pitching", "SO"), "最多セーブ": ("Pitching", "SV"),
}
RATE_TITLES = {"首位打者": "BA", "最優秀防御率": "ERA"}
# 규정타석(팀 경기 수 × 3.1)이 지금과 같아진 해. 그 전은 규정이 해마다 달라 비율 타이틀을 견주지 않는다.
# 규정이닝은 1964년부터 팀 경기 수와 같다
RATE_FROM = {"BA": 1957, "ERA": 1964}

KNOWN = [  # (이름(일본어), 표, 칸, 연도 또는 None=통산, 값)
    ("王貞治", "Batting", "HR", None, 868), ("王貞治", "Batting", "HR", 1964, 55), ("張本勲", "Batting", "H", None, 3085),
    ("福本豊", "Batting", "SB", None, 1065), ("福本豊", "Batting", "SB", 1972, 106), ("金田正一", "Pitching", "W", None, 400),
    ("金田正一", "Pitching", "SO", None, 4490), ("江夏豊", "Pitching", "SO", 1968, 401), ("岩瀬仁紀", "Pitching", "SV", None, 407),
    ("稲尾和久", "Pitching", "W", 1961, 42), ("ウラディミール・バレンティン", "Batting", "HR", 2013, 60), ("秋山翔吾", "Batting", "H", 2015, 216),
]


def _fail(msg: str) -> bool:
    print(f"  ✗ {msg}")
    return False


def check_completeness(con: duckdb.DuckDBPyConnection) -> bool:
    latest = con.execute("SELECT MAX(yearID) FROM npb_seasons").fetchone()[0]
    bad = con.execute(
        "SELECT yearID, level FROM npb_seasons WHERE yearID >= 1957 AND yearID < ? AND level <> 'full' ORDER BY 1", [latest]).fetchall()
    ok = True
    if bad:
        ok = _fail(f"리그 전체가 있어야 할 시즌이 모자란다: {bad} — 수집(fetch_npb.py)·해석(npb.py) 확인")
    diff = con.execute("""
        WITH b AS (SELECT yearID, SUM(H) h, SUM(HR) hr, SUM(BB) bb, SUM(SO) so FROM batting
                   WHERE lgID = 'PL' AND yearID BETWEEN 1975 AND 2004 GROUP BY 1),
             p AS (SELECT yearID, SUM(H) h, SUM(HR) hr, SUM(BB) bb, SUM(SO) so FROM pitching
                   WHERE lgID = 'PL' AND yearID BETWEEN 1975 AND 2004 GROUP BY 1)
        SELECT SUM(ABS(b.h - p.h) + ABS(b.hr - p.hr) + ABS(b.bb - p.bb) + ABS(b.so - p.so)), SUM(p.h + p.hr + p.bb + p.so)
        FROM b JOIN p USING (yearID)""").fetchone()
    if diff[0] > diff[1] * 0.0005:
        ok = _fail(f"퍼시픽리그 1975–2004 타자 합과 투수 합이 {diff[0]}개 어긋난다")
    if ok:
        level = con.execute("SELECT level FROM npb_seasons WHERE yearID = ?", [latest]).fetchone()[0]
        n = con.execute("SELECT COUNT(*) FILTER (level = 'full'), COUNT(*) FILTER (level = 'core') FROM npb_seasons").fetchone()
        print(f"  ✓ 1957–{latest - 1} 모든 시즌 투수 승패 = 팀 순위표(1% 안), 타자 빠짐 없음 · 다 있는 {n[0]}시즌, 조금 빠진 {n[1]}시즌 · "
              f"퍼시픽 1975–2004 타자 = 투수({diff[0]}/{diff[1]:,} 차이)" + ("" if level == "full" else f" · {latest}년은 아직 덜 모였다({level})"))
    return ok


def check_integrity(con: duckdb.DuckDBPyConnection) -> bool:
    ok = True
    for table in ("batting_plus", "pitching_plus"):
        dup = con.execute(f"SELECT COUNT(*) FROM (SELECT playerID, yearID, lgID, stint, scope FROM {table} GROUP BY ALL HAVING COUNT(*) > 1)"
                          ).fetchone()[0]
        if dup:
            ok = _fail(f"{table} 키 중복 {dup}건")
    out = con.execute(
        "SELECT yearID, lgID, lgOBP, lgSLG, lgERA, cFIP, wHR, w3B FROM league_context WHERE NOT (lgERA BETWEEN 1.5 AND 6.0 "
        "AND lgOBP BETWEEN 0.25 AND 0.38 AND lgSLG BETWEEN 0.23 AND 0.47 AND cFIP BETWEEN 0.5 AND 5.0 AND wHR > w3B)").fetchall()
    if out:
        ok = _fail(f"리그 평균이 범위 밖: {out[:5]}")
    # FIP 상수는 그해 두 리그를 묶어 낸다 → 묶음의 FIP = 묶음의 ERA
    bad = con.execute("""
        SELECT yearID, SUM(13 * HR + 3 * (BB + COALESCE(HBP, 0)) - 2 * SO) / (SUM(IPouts) / 3.0) + MAX(cfip) AS fip, 27.0 * SUM(ER) / SUM(IPouts) AS era
        FROM pitching JOIN league_fip USING (yearID, lgID) GROUP BY 1 HAVING ABS(fip - era) > 0.005""").fetchall()
    if bad:
        ok = _fail(f"시즌 FIP ≠ 시즌 ERA: {bad[:3]}")
    # 리그 평균 타자의 OPS+는 100: 투수 타격을 뺀 타석 가중 평균
    off = con.execute("""
        SELECT b.yearID, b.lgID, SUM(p.OPSplus * b.AB) / SUM(b.AB) AS m
        FROM batting b JOIN batting_plus p USING (playerID, yearID, lgID, stint)
        ANTI JOIN pitcher_batting_stints x USING (playerID, yearID, stint)
        WHERE p.scope = 'stint' GROUP BY ALL HAVING m NOT BETWEEN 98 AND 102""").fetchall()
    if off:
        ok = _fail(f"리그 평균 OPS+가 100에서 벗어남: {off[:5]}")
    n = con.execute("SELECT COUNT(*) FROM league_context").fetchone()[0]
    if ok:
        print(f"  ✓ 무결성: 키 중복 없음 · 리그 평균 {n}개(연도·리그) 범위 안 · 시즌 FIP = ERA · 리그 평균 OPS+ = 100")
    return ok


def title_rows(path: Path) -> list[tuple[int, str, str, str, str]]:
    """연도 문서의 개인 타이틀 표 → (연도, 리그, 타이틀, 선수 문서 이름, 성적 글). 공동 수상은 여러 줄이 될 수 있어 첫 선수만 본다"""
    out = []
    with gzip.open(path, "rt", encoding="utf-8") as f:
        docs = [json.loads(line) for line in f]
    for d in docs:
        m = re.fullmatch(r"(\d{4})年の日本プロ野球", d["requested"])
        if not m or int(m.group(1)) < 1950:
            continue
        year, seen = int(m.group(1)), set()
        text = npb.REF.sub("", npb.COMMENT.sub("", d["text"]))
        links = dict(re.findall(r"\[\[([^\]|]+)\|([^\]]+)\]\]", text))
        by_label = {npb.plain(v): k for k, v in links.items()}   # 두 번째부터는 링크 없이 줄인 이름만 적는다
        # 2군 타이틀 표는 이스턴·웨스턴 두 리그 머리글을 쓴다 → 그 표는 뺀다
        for table in re.split(r"\n\{\|", text):
            if "イースタン" in table[:400] or "ウエスタン" in table[:400]:
                continue
            for part in re.split(r"\n\|-", table):
                cells = [npb.parse_cell(c)[0] for c in npb.split_outside(part.strip().lstrip("|!").replace("\n|", "||"), "||")]
                title = re.sub(r"\(.*", "", npb.plain(cells[0])).strip()
                if title not in COUNT_TITLES and title not in RATE_TITLES or title in seen or len(cells) < 7:
                    continue
                seen.add(title)
                for lg, k in (("CL", 1), ("PL", 4)):
                    link = npb.LINK.search(cells[k])
                    label = npb.plain(re.split(r"<br", cells[k])[0])
                    out.append((year, lg, title, link.group(1) if link else by_label.get(label, label), npb.plain(cells[k + 2])))
    return out


def check_titles(con: duckdb.DuckDBPyConnection, npb_dir: Path) -> bool:
    path = npb.RAW_DIR / "seasons.jsonl.gz"
    if not path.exists():
        print("  · 연도 문서 없음 (fetch_npb.py --seasons) — 타이틀 대조 건너뜀")
        return True
    src = {}
    for n in ("Batting", "Pitching", "Sources", "Teams"):
        types = "" if n == "Teams" else ", types = {'playerID': 'VARCHAR'}"
        con.execute(f"CREATE OR REPLACE TEMP TABLE raw_{n} AS SELECT * FROM "
                    f"read_csv('{(npb_dir / f'{n}.csv').as_posix()}', header = true, nullstr = ''{types})")
        src[n] = f"raw_{n}"
    ids = dict(con.execute(f"SELECT title, playerID FROM {src['Sources']}").fetchall())
    leaders: dict = {}

    def best(year: int, lg: str, title: str) -> tuple[set[str], float]:
        """우리 표의 그해 리그 1위 선수들과 값"""
        if title in COUNT_TITLES:
            table, col = COUNT_TITLES[title]
            q = f'SELECT playerID, SUM("{col}") AS v FROM {src[table]} WHERE yearID = ? AND lgID = ? GROUP BY 1 HAVING v > 0'
            rows = con.execute(q, [year, lg]).fetchall()
        elif title == "首位打者":
            q = f"""SELECT playerID, SUM(H) / SUM(AB)::DOUBLE FROM {src['Batting']} b JOIN {src['Teams']} t USING (yearID, teamID)
                    WHERE b.yearID = ? AND b.lgID = ? GROUP BY 1 HAVING SUM(PA) >= ROUND(MAX(t.G) * 3.1)"""
            rows = con.execute(q, [year, lg]).fetchall()
        else:
            q = f"""SELECT playerID, -27.0 * SUM(ER) / SUM(IPouts) FROM {src['Pitching']} b JOIN {src['Teams']} t USING (yearID, teamID)
                    WHERE b.yearID = ? AND b.lgID = ? GROUP BY 1 HAVING SUM(IPouts) >= MAX(t.G) * 3"""
            rows = con.execute(q, [year, lg]).fetchall()
        top = max((v for _, v in rows), default=0)
        return {p for p, v in rows if v == top}, abs(top)

    levels = dict(con.execute("SELECT yearID, core FROM npb_seasons").fetchall())
    hit, total, miss = defaultdict(int), defaultdict(int), []
    for year, lg, title, player, value in title_rows(path):
        if not levels.get(year) or year < RATE_FROM.get(RATE_TITLES.get(title, ""), 0):
            continue
        kind = "비율" if title in RATE_TITLES else "누적"
        key = (year, lg, title)
        who, top = leaders.setdefault(key, best(*key))
        total[kind] += 1
        if ids.get(player) in who:
            hit[kind] += 1
        else:
            miss.append(f"{year} {lg} {title}: 표 {player} {value} / 우리 {'·'.join(n for n, i in ids.items() if i in who)} {top:.3f}")
    ok = True
    for kind, floor in (("누적", .98), ("비율", .95)):
        if total[kind] == 0 or hit[kind] / total[kind] < floor:
            ok = _fail(f"{kind} 타이틀 일치 {hit[kind]}/{total[kind]} — 하한 {floor:.0%}")
    for m in miss:
        print(f"  · 타이틀이 다름 — {m}")
    if ok:
        print(f"  ✓ 개인 타이틀 = 우리 표의 리그 1위: 누적 {hit['누적']}/{total['누적']} · 비율 {hit['비율']}/{total['비율']}")
    return ok


def check_known(con: duckdb.DuckDBPyConnection, npb_dir: Path) -> bool:
    ok = True
    people = f"read_csv('{(npb_dir / 'People.csv').as_posix()}', header = true, all_varchar = true)"
    for name, table, col, year, want in KNOWN:
        src = f"read_csv('{(npb_dir / f'{table}.csv').as_posix()}', header = true, nullstr = '', types = {{'playerID': 'VARCHAR'}})"
        got = con.execute(f'SELECT SUM("{col}") FROM {src} JOIN {people} p USING (playerID) WHERE p.nameJa = ?'
                          + (f" AND yearID = {year}" if year else ""), [name]).fetchone()[0]
        if got != want:
            ok = _fail(f"[알려진 기록] {name} {year or '통산'} {col} {got} ≠ {want}")
    if ok:
        print(f"  ✓ 알려진 기록 {len(KNOWN)}건 일치")
    return ok


def run_all(con: duckdb.DuckDBPyConnection, npb_dir: Path, allow_partial: bool = False) -> bool:
    results = [check_completeness(con), check_integrity(con), check_titles(con, npb_dir), check_known(con, npb_dir)]
    if allow_partial and not all(results):
        print("  · --allow-partial: 실패를 무시한다 (시험용 — 이 출력으로 결론을 내지 말 것)")
        return True
    return all(results)
