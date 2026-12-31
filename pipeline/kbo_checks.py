"""KBO 파이프라인 검증 (run.py --league kbo).

세 가지를 본다. 하나라도 실패하면 data/derived/kbo 를 갱신하지 않는다.
 1. 완전성: MyKBO가 리그 전체를 싣는 시즌(2014–)이 kbo.py 판정에서 모두 full, 보강 시즌(2000–13)이 모두 core 이상인지.
    아니면 수집이 덜 됐거나 해석이 틀린 것이다 — 리그 평균·순위가 조용히 틀어진다.
    리그 승수 합(투수 승 합)이 공식 역대 구단성적의 '합계' 승과 같은지도 본다 — 보강 수집본이 리그 전체인지의 독립 확인
 2. 무결성: 파생 지표 키 중복, 리그 평균 범위, 정의상 같아야 하는 값(리그 FIP = 리그 ERA, 리그 wOBA = 리그 OBP)
 3. 기준값 대조 (reference): KBO 공식 기록실(koreabaseball.com '역대 기록', 2026-12-14 열람)의 값을 옮겨 적은 것.
    선수 시즌 기록(이름·연도·소속으로 찾음)과 팀 시즌 승·패·무(MyKBO 구단 시즌 쪽에서 읽은 값)를 맞춘다.
    대조가 실패하면 코드를 고치기 전에 기대값부터 의심할 것(옮겨 적기 실수·기록 정정)

기준값은 사실 몇 개만 옮겨 적는다(공식 기록실 약관상 대량 복제 금지). 출처: 역대 기록 > 역대 타자·역대 투수·역대 구단성적.
"""

from __future__ import annotations

from pathlib import Path

import duckdb

# MyKBO가 시즌 선택에 두는 첫 해 — 이 해부터는 리그 전체 선수·모든 칸이 있어야 한다
FULL_LEAGUE_FROM = 2014
# 보강 시즌 (kbo.py SUPPLEMENT_YEARS) — 리그 전체 선수(core 이상)여야 한다
CORE_LEAGUE_FROM = 2000

# ---------------------------------------------------------------- 공식 기록실 기준값
# (연도, 이름, 팀 코드, 컬럼, 값). 팀 코드는 pipeline/kbo.py TEAMS (그 시즌 소속)
PLAYER_SEASON_REF: list[tuple[int, str, str, str, float]] = [
    # 역대 타자 — 타율 1위 (타수·안타)
    (2026, "구자욱", "SS", "AB", 420), (2026, "구자욱", "SS", "H", 156),
    (2014, "서건창", "NEX", "H", 201), (2014, "서건창", "NEX", "AB", 543),
    (2010, "이대호", "LOT", "H", 174), (2010, "이대호", "LOT", "AB", 478),
    # 역대 타자 — 홈런 1위 (2003년은 일부 시즌이지만 이승엽은 2017년까지 뛰어 데이터에 있다)
    (2003, "이승엽", "SS", "HR", 56),
    (2015, "박병호", "NEX", "HR", 53),
    (2025, "디아즈", "SS", "HR", 50),
    (2026, "김도영", "KIA", "HR", 45),
    # 역대 투수 — 평균자책점 1위 (이닝은 아웃 수, 자책)
    (2026, "곽빈", "DOO", "IPouts", 161 * 3), (2026, "곽빈", "DOO", "ER", 40),
    (2010, "류현진", "HH", "IPouts", 192 * 3 + 2), (2010, "류현진", "HH", "ER", 39),
    # 역대 투수 — 세이브·다승 1위
    (2011, "오승환", "SS", "SV", 47),
    (2026, "김재윤", "SS", "SV", 35),
    (2026, "고영표", "KT", "W", 15),
    # 보강 시즌(2000–13) — 대부분 수집본에만 있는 선수 (역대 타자·투수의 연도별 1위)
    (2001, "양준혁", "LG", "H", 156), (2001, "양준혁", "LG", "AB", 439),
    (2004, "브룸바", "HD", "H", 163), (2004, "브룸바", "HD", "AB", 475),
    (2004, "박경완", "SK", "HR", 34),
    (2005, "서튼", "HD", "HR", 35),
    (2007, "심정수", "SS", "HR", 31),
    (2007, "리오스", "DOO", "W", 22), (2007, "리오스", "DOO", "IPouts", 234 * 3 + 2), (2007, "리오스", "DOO", "ER", 54),
    (2000, "구대성", "HH", "IPouts", 133 * 3 + 1), (2000, "구대성", "HH", "ER", 41),
    (2002, "진필중", "DOO", "SV", 31),
]

# 역대 구단성적 — (연도, 팀 코드, 승, 패, 무). 팀 성적은 kbo.py가 MyKBO 구단 시즌 쪽에서 읽는다(선수 합은 트레이드 때문에 틀린다)
TEAM_SEASON_REF: list[tuple[int, str, int, int, int]] = [
    (2026, "KT", 90, 49, 5), (2026, "SS", 83, 58, 3), (2026, "KW", 50, 90, 4),
    (2024, "KIA", 87, 55, 2), (2021, "LG", 72, 58, 14),
    (2015, "SS", 88, 56, 0), (2015, "KT", 52, 91, 1),
    (2014, "NEX", 78, 48, 2),
]

# 리그 경기 수(팀당) — 역대 구단성적의 '경기' 칸
TEAM_GAMES_REF: dict[int, int] = {2000: 133, 2005: 126, 2013: 128, 2014: 128, 2015: 144, 2026: 144}
# 리그 승수 합 — 역대 구단성적의 '합계' 행 승 (무승부를 뺀 경기 수)
LEAGUE_WINS_REF: dict[int, int] = {2000: 519, 2005: 494, 2008: 504, 2013: 565, 2015: 715, 2026: 703}


def _fail(msg: str) -> bool:
    print(f"  ✗ {msg}")
    return False


def check_completeness(con: duckdb.DuckDBPyConnection, kbo_dir: Path) -> bool:
    latest = con.execute("SELECT MAX(yearID) FROM kbo_seasons").fetchone()[0]
    rows = con.execute(
        f"SELECT yearID, complete, teams, teamGames FROM kbo_seasons WHERE yearID >= {FULL_LEAGUE_FROM} ORDER BY yearID"
    ).fetchall()
    bad = [r[0] for r in rows if not r[1]]
    if bad:
        return _fail(f"리그 전체가 있어야 할 시즌이 불완전: {bad} — 수집(fetch_kbo.py)·해석(kbo.py) 확인")
    core_bad = [r[0] for r in con.execute(
        f"SELECT yearID FROM kbo_seasons WHERE yearID BETWEEN {CORE_LEAGUE_FROM} AND {FULL_LEAGUE_FROM - 1} AND NOT core"
    ).fetchall()]
    if core_bad:
        return _fail(f"보강 시즌이 리그 전체가 아니다: {core_bad} — 보강 수집본(data/raw/hf_juhonov)·병합(kbo.py) 확인")
    ok = True
    pit = f"read_csv('{kbo_dir.as_posix()}/Pitching.csv', header = true, nullstr = '')"
    for year, wins in LEAGUE_WINS_REF.items():
        got = con.execute(f"SELECT SUM(W) FROM {pit} WHERE yearID = ?", [year]).fetchone()[0]
        if got != wins:
            ok = _fail(f"{year} 리그 승수 합 {got} ≠ 공식 {wins}")
    for year, games in TEAM_GAMES_REF.items():
        got = con.execute(f"SELECT teamGames FROM kbo_seasons WHERE yearID = {year}").fetchone()
        if not got or got[0] != games:
            ok = _fail(f"{year} 팀당 경기 수 {got[0] if got else None} ≠ 공식 {games}")
    # 1이닝 미만을 아웃 수 그대로 이닝으로 적은 행(MyKBO 원본 오류)이 남아 있으면 안 된다 — kbo.py fix_short_innings
    short_ip = con.execute(
        f"SELECT playerID, yearID FROM {pit} WHERE IPouts IN (3, 6) AND BFP - H - BB - HBP = IPouts / 3"
    ).fetchall()
    if short_ip:
        ok = _fail(f"1이닝 미만이 3배로 실린 투구 행 {len(short_ip)}개: {short_ip[:5]} — kbo.py fix_short_innings 확인")
    # 팀 성적(구단 쪽): 완전한 시즌은 모든 팀이 승 + 패 + 무 = 팀 경기 수, 리그 승 합 = 패 합
    teams = f"read_csv('{kbo_dir.as_posix()}/Teams.csv', header = true, nullstr = '')"
    bad_teams = [r[0] for r in con.execute(
        f"SELECT t.yearID FROM {teams} t JOIN kbo_seasons s USING (yearID) WHERE s.complete GROUP BY t.yearID "
        "HAVING bool_or(t.W IS NULL) OR SUM(t.W) <> SUM(t.L) OR bool_or(t.W + t.L + t.T <> s.teamGames) ORDER BY 1"
    ).fetchall()]
    if bad_teams:
        ok = _fail(f"팀 성적이 맞지 않는 완전한 시즌: {bad_teams} — 구단 쪽 수집(fetch_kbo.py --teams)·해석(kbo.py) 확인")
    # 수집본이 없는 해: 투수 쪽은 1이닝 미만 표기만 고친 값 — 공식 합계와의 차이를 알린다(실패 아님, docs/kbo.md '남은 한계')
    for year, gap in con.execute(
        f"SELECT yearID, pitGap FROM read_csv('{kbo_dir.as_posix()}/Seasons.csv', header = true, nullstr = '', "
        "all_varchar = true) WHERE pitGap IS NOT NULL ORDER BY 1"
    ).fetchall():
        print(f"  · {year} 투수 쪽 합 − 공식 리그 합계: {gap} (타자 쪽은 공식과 같음)")
    first = con.execute("SELECT MIN(yearID) FROM kbo_seasons WHERE complete").fetchone()[0]
    n = con.execute("SELECT COUNT(*) FROM kbo_seasons WHERE complete").fetchone()[0]
    if ok:
        n_core = con.execute("SELECT COUNT(*) FROM kbo_seasons WHERE core AND NOT complete").fetchone()[0]
        print(f"  ✓ 완전한 시즌 {n}개 ({first}–{latest}) · 보강 시즌 {n_core}개 · 팀당 경기 수 {len(TEAM_GAMES_REF)}건 · "
              f"리그 승수 합 {len(LEAGUE_WINS_REF)}건 공식과 일치 · 완전한 시즌 팀 성적 승 = 패")
    return ok


def check_integrity(con: duckdb.DuckDBPyConnection) -> bool:
    ok = True
    for table in ("batting_plus", "pitching_plus"):
        dup = con.execute(
            f"SELECT COUNT(*) FROM (SELECT playerID, yearID, lgID, stint, scope FROM {table} "
            "GROUP BY ALL HAVING COUNT(*) > 1)"
        ).fetchone()[0]
        if dup:
            ok = _fail(f"{table} 키 중복 {dup}건")
    # 리그 평균 범위 (KBO 1982–2026 어느 시즌이든 이 안이어야 한다 — 벗어나면 단위·해석 오류)
    out = con.execute(
        "SELECT yearID, lgOBP, lgSLG, lgERA, cFIP, wHR, w3B FROM league_context "
        "WHERE NOT (lgERA BETWEEN 2.0 AND 7.0 AND cFIP BETWEEN 2.0 AND 6.0) "
        "OR (lgOBP IS NOT NULL AND NOT (lgOBP BETWEEN 0.28 AND 0.40 AND lgSLG BETWEEN 0.30 AND 0.50 AND wHR > w3B)) "
        "OR (lgOBP IS NULL) <> (yearID IN (SELECT yearID FROM kbo_seasons WHERE NOT complete))"
    ).fetchall()
    if out:
        ok = _fail(f"리그 평균이 범위 밖: {out[:3]}")
    # 정의상 같아야 하는 값: 리그 전체 FIP(이닝 가중) = 리그 ERA, 리그 wOBA = 리그 OBP
    bad = con.execute(
        """
        WITH f AS (
            SELECT p.yearID,
                   SUM(13 * p.HR + 3 * (p.BB + COALESCE(p.HBP, 0)) - 2 * p.SO) / (SUM(p.IPouts) / 3.0) + MAX(lf.cfip) AS fip,
                   27.0 * SUM(p.ER) / SUM(p.IPouts) AS era
            FROM pitching p JOIN league_fip lf USING (yearID, lgID)
            GROUP BY ALL)
        SELECT yearID, fip, era FROM f WHERE ABS(fip - era) > 0.005"""
    ).fetchall()
    if bad:
        ok = _fail(f"리그 FIP ≠ 리그 ERA: {bad[:3]}")
    n_seasons = con.execute("SELECT COUNT(*) FROM league_context").fetchone()[0]
    if n_seasons == 0:
        ok = _fail("리그 평균을 낸 시즌이 없다 (완전한 시즌 없음)")
    if ok:
        print(f"  ✓ 무결성: 키 중복 없음 · 리그 평균 {n_seasons}시즌 범위 안 · 리그 FIP = 리그 ERA")
    return ok


def check_parks(con: duckdb.DuckDBPyConnection) -> bool:
    """구장 계수와 팀 득점·실점 (kbo_splits.py → Teams.csv). 구단 나눔 쪽을 받지 않은 환경에서는 통째로 비어 있다"""
    n, known = con.execute("SELECT COUNT(*), COUNT(BPF) FROM teams JOIN kbo_seasons USING (yearID) WHERE complete").fetchone()
    if known == 0:
        print("  · 구장 계수 없음 (fetch_kbo.py --splits 미실행) — 구장 보정 없이 계산")
        return True
    ok = True
    if known != n:
        ok = _fail(f"구장 계수가 일부 팀에만 있다: {known}/{n} — fetch_kbo.py --splits 로 빠진 해를 받을 것")
    bad = con.execute("SELECT yearID, ROUND(AVG(BPF), 2), MIN(BPF), MAX(BPF) FROM teams WHERE BPF IS NOT NULL GROUP BY 1 "
                      "HAVING ABS(AVG(BPF) - 100) > 0.5 OR MIN(BPF) < 88 OR MAX(BPF) > 112").fetchall()
    if bad:
        ok = _fail(f"구장 계수의 평균이 100이 아니거나 범위 밖: {bad}")
    # 널리 알려진 성격: 잠실은 투수에게, 대구 새 구장은 타자에게 유리하다
    known_parks = con.execute("SELECT MAX(BPF) FILTER (WHERE teamID IN ('LG', 'DOO')), MIN(BPF) FILTER (WHERE teamID = 'SS') "
                              "FROM teams WHERE yearID >= 2016 AND BPF IS NOT NULL").fetchone()
    if not (known_parks[0] < 100 < known_parks[1]):
        ok = _fail(f"[기준값] 잠실 < 100 < 대구가 아니다: {known_parks}")
    # 구장 보정은 리그 평균을 움직이지 않아야 한다: 타석 가중 OPS+ 평균이 보정 전처럼 100 가까이
    off = con.execute(
        """SELECT b.yearID, SUM(p.OPSplus * b.pa) / SUM(b.pa) FROM batting_stint_ctx b
           JOIN batting_plus p USING (playerID, yearID, stint, lgID) WHERE p.scope = 'stint' AND p.OPSplus IS NOT NULL
           GROUP BY 1 HAVING ABS(SUM(p.OPSplus * b.pa) / SUM(b.pa) - 100) > 2""").fetchall()
    if off:
        ok = _fail(f"구장 보정 뒤 리그 평균 OPS+가 100에서 벗어났다: {off}")
    runs, miss = con.execute("SELECT COUNT(R), COUNT(*) - COUNT(R) FROM teams JOIN kbo_seasons USING (yearID) WHERE complete").fetchone()
    gap = con.execute("SELECT yearID, SUM(R), SUM(RA) FROM teams GROUP BY 1 "
                      "HAVING COUNT(R) = COUNT(*) AND SUM(R) <> SUM(RA)").fetchall()
    if gap:
        ok = _fail(f"리그 득점 합과 실점 합이 다르다: {gap}")
    if ok:
        print(f"  ✓ 구장 계수 {known}팀-시즌 (해마다 평균 100) · 팀 득점·실점 {runs}팀-시즌 (경기가 빠져 비운 것 {miss})")
    return ok


def check_reference(con: duckdb.DuckDBPyConnection, kbo_dir: Path) -> bool:
    people = f"read_csv('{kbo_dir.as_posix()}/People.csv', header = true, nullstr = '', all_varchar = true)"
    ok = True
    hits = 0
    # 원본 정규화 출력(data/kbo)을 직접 읽는다 — 스테이징은 파생 계산에 쓰는 컬럼만 들고 있다
    src = {name: f"read_csv('{kbo_dir.as_posix()}/{name}.csv', header = true, nullstr = '')"
           for name in ("Batting", "Pitching")}
    for year, name, team, col, want in PLAYER_SEASON_REF:
        table = src["Pitching"] if col in ("IPouts", "ER", "SV", "W") else src["Batting"]
        rows = con.execute(
            f'SELECT SUM("{col}") FROM {table} t JOIN {people} p USING (playerID) '
            f"WHERE t.yearID = ? AND p.nameKor = ? AND t.teamID = ? GROUP BY t.playerID",
            [year, name, team],
        ).fetchall()
        if len(rows) != 1:
            ok = _fail(f"[기준값] {year} {name}({team}) 선수를 {len(rows)}명 찾음 — 이름·소속 확인")
            continue
        got = rows[0][0]
        if got != want:
            ok = _fail(f"[기준값] {year} {name} {col} {got} ≠ 공식 {want}")
        else:
            hits += 1
    for year, team, w, l, t in TEAM_SEASON_REF:
        row = con.execute(
            f"SELECT W, L, T FROM read_csv('{kbo_dir.as_posix()}/Teams.csv', header = true, nullstr = '') "
            "WHERE yearID = ? AND teamID = ?",
            [year, team],
        ).fetchone()
        if row is None or tuple(row) != (w, l, t):
            ok = _fail(f"[기준값] {year} {team} 승패무 {row} ≠ 공식 {(w, l, t)}")
        else:
            hits += 1
    if ok:
        print(f"  ✓ 기준값 {hits}건 일치 (KBO 공식 기록실 역대 기록: 선수 시즌 {len(PLAYER_SEASON_REF)} · 팀 승패무 {len(TEAM_SEASON_REF)})")
    return ok


def run_all(con: duckdb.DuckDBPyConnection, kbo_dir: Path, allow_partial: bool = False) -> bool:
    results = []
    complete = check_completeness(con, kbo_dir)
    if not complete and allow_partial:
        print("  · --allow-partial: 완전성 실패를 무시한다 (수집 중 시험용 — 이 출력으로 결론을 내지 말 것)")
        complete = True
    results.append(complete)
    results.append(check_integrity(con))
    results.append(check_parks(con))
    ref = check_reference(con, kbo_dir)
    if not ref and allow_partial:
        print("  · --allow-partial: 기준값 실패를 무시한다 (수집 중 시험용)")
        ref = True
    results.append(ref)
    return all(results)
