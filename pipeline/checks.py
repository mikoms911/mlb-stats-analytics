"""파이프라인 검증.

두 종류를 본다.
 1. 무결성: 키 중복, 범위를 벗어난 리그 평균, 계산 가능한데 비어 있는 값
 2. 기준값 대조: 공개 사이트 표기값과 비교 (재현 정확도)
    - OPS+·ERA+ : baseball-reference
    - wOBA·wRC+·FIP, 리그 가중치 : FanGraphs

기준값은 사이트 표기값을 옮겨 적은 것이다. 데이터셋 차이(구장 계수·기록 수정)와
방법 차이(wOBA 가중치를 RE24가 아니라 BaseRuns로 유도)로 어긋날 수 있어서
개별 허용치와 평균 오차 기준을 함께 둔다.
기대값이 의심되면 코드를 고치기 전에 원문과 원본 CSV부터 확인할 것.
"""

from __future__ import annotations

import statistics
from dataclasses import dataclass

import duckdb

Ref = dict[tuple[str, int | None], float]  # (playerID, yearID) → 값.  yearID None = 통산

# ---------------------------------------------------------------- baseball-reference
OPS_PLUS_REF: Ref = {
    ("ruthba01", 1920): 255, ("ruthba01", 1921): 238, ("ruthba01", 1923): 239,
    ("ruthba01", 1927): 225, ("bondsba01", 2001): 259, ("bondsba01", 2002): 268,
    ("bondsba01", 2004): 263, ("willite01", 1941): 235, ("willite01", 1957): 233,
    ("mantlmi01", 1956): 210, ("mantlmi01", 1957): 221, ("judgeaa01", 2022): 210,
    ("ohtansh01", 2023): 184, ("hornsro01", 1924): 222, ("gehrilo01", 1927): 220,
    ("mayswi01", 1965): 185, ("aaronha01", 1971): 194, ("troutmi01", 2018): 199,
    ("mcgwima01", 1998): 216, ("thomafr04", 1994): 212, ("cobbty01", 1911): 196,
    ("wagneho01", 1908): 205,
    # 투수 타격을 가르는 규칙에 민감한 시즌 (야수 등판이 잦은 2020년대, 이도류가 많던 1880년대)
    ("judgeaa01", 2025): 215, ("dunlafr01", 1884): 256, ("oneilti01", 1887): 213,
    # 통산
    ("ruthba01", None): 206, ("willite01", None): 191, ("bondsba01", None): 182,
    ("gehrilo01", None): 179, ("mantlmi01", None): 172, ("hornsro01", None): 175,
    ("cobbty01", None): 168, ("mayswi01", None): 156, ("aaronha01", None): 155,
}

ERA_PLUS_REF: Ref = {
    ("martipe02", 2000): 291, ("martipe02", 1999): 243, ("gibsobo01", 1968): 258,
    ("maddugr01", 1994): 271, ("maddugr01", 1995): 260,
    # 통산
    ("riverma01", None): 205, ("martipe02", None): 154, ("johnswa01", None): 147,
    ("youngcy01", None): 138, ("maddugr01", None): 132, ("clemero02", None): 143,
}

# ---------------------------------------------------------------- FanGraphs
WOBA_REF: Ref = {
    ("judgeaa01", 2022): 0.458, ("bondsba01", 2004): 0.537, ("bondsba01", 2002): 0.544,
    # 오타니 2023은 뺐다: 처음 적은 .412는 FanGraphs가 공개한 2023 가중치를 그대로 대입한 값(.434)과도
    # 맞지 않아, 기준값을 잘못 옮겨 적은 것으로 판단했다.
}

WRC_PLUS_REF: Ref = {
    ("judgeaa01", 2022): 207, ("bondsba01", 2002): 244, ("bondsba01", 2004): 233,
    ("ohtansh01", 2023): 180, ("judgeaa01", 2024): 220, ("judgeaa01", 2025): 204, ("ohtansh01", 2025): 172,
}

FIP_REF: Ref = {
    ("martipe02", 1999): 1.39, ("martipe02", 2000): 2.17, ("gibsobo01", 1968): 1.77,
    ("kershcl01", 2014): 1.81, ("degroja01", 2018): 1.99,
}

# FanGraphs Guts 2023 (MLB 전체). 우리는 리그별로 내므로 AL·NL 양쪽을 이 값과 비교한다.
WEIGHTS_REF_2023 = {
    "wOBAscale": 1.204, "w1B": 0.883, "w2B": 1.244, "w3B": 1.569, "wHR": 2.004,
    # 우리 wBB는 고의사구 포함이라 FanGraphs wBB(.696, 고의사구 제외)보다 조금 높게 나온다
    "wBB": 0.696,
}
WEIGHTS_TOLERANCE = 0.04


@dataclass
class Metric:
    table: str
    column: str
    refs: Ref
    max_abs: float       # 개별 허용치
    max_mae: float       # 평균 절대오차 허용치
    fmt: str             # 표시 형식
    verbose: bool = False  # 건별 대조표 출력


METRICS = [
    Metric("batting_plus", "OPSplus", OPS_PLUS_REF, 7, 2.5, "{:.0f}"),
    Metric("pitching_plus", "ERAplus", ERA_PLUS_REF, 7, 2.5, "{:.0f}"),
    # 아래는 방법이 FanGraphs와 달라(BaseRuns 가중치·Lahman 구장 계수) 허용치를 넓게 둔다
    Metric("batting_plus", "wOBA", WOBA_REF, 0.015, 0.008, "{:.3f}", verbose=True),
    Metric("batting_plus", "wRCplus", WRC_PLUS_REF, 10, 5, "{:.0f}", verbose=True),
    Metric("pitching_plus", "FIP", FIP_REF, 0.20, 0.10, "{:.2f}", verbose=True),
]


def _fail(msg: str) -> bool:
    print(f"  ✗ {msg}")
    return False


def check_integrity(con: duckdb.DuckDBPyConnection) -> bool:
    ok = True

    for table in ("batting", "pitching", "teams"):
        n = con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        if n == 0:
            ok = _fail(f"{table} 테이블이 비어 있음")

    # 'NA' 리그(1871–75)가 결측으로 바뀌지 않았는지
    na = con.execute("SELECT COUNT(*) FROM teams WHERE lgID = 'NA'").fetchone()[0]
    if na == 0:
        ok = _fail("리그 코드 'NA'(1871–75) 가 사라짐 — NULL 처리 설정 확인")

    # 리그 평균·가중치가 상식 범위인지 (니그로리그 소규모 리그 포함해도 이 범위)
    bad = con.execute("""
        SELECT COUNT(*) FROM league_context
        WHERE lgOBP NOT BETWEEN 0.22 AND 0.42 OR lgSLG NOT BETWEEN 0.22 AND 0.52
           OR lgERA NOT BETWEEN 1.0 AND 9.0
           OR wOBAscale NOT BETWEEN 0.8 AND 2.0
           -- 가중치 순서: 볼넷 < 1루타 < 2루타 < 3루타 < 홈런 (가중치가 있는 연도만)
           OR NOT (wBB < w1B AND w1B < w2B AND w2B < w3B AND w3B < wHR)""").fetchone()[0]
    if bad:
        ok = _fail(f"리그 평균·가중치가 범위를 벗어난 연도·리그 {bad}개")

    # 투수가 타석에 서지 않은 리그 시즌(지명타자만 있던 1973–96 AL, 2020·2022년 이후)은 리그 전체 타격이 곧 '투수 제외' 평균이다.
    # 투수 타격을 가르는 규칙이 야수를 잘못 빼면 여기서 벌어진다(예전 규칙은 2022–25년에 OPS가 최대 .006 높았다)
    off = con.execute("""
        SELECT yearID, lgID, ROUND(lb.lgOBP + lb.lgSLG - t.ops, 4) AS diff
        FROM league_batting lb
        JOIN (SELECT yearID, lgID,
                     SUM(H + BB + COALESCE(HBP, 0))::DOUBLE / SUM(AB + BB + COALESCE(HBP, 0) + COALESCE(SF, 0))
                       + SUM(H + b2 + 2 * b3 + 3 * HR)::DOUBLE / SUM(AB) AS ops
              FROM batting GROUP BY ALL) t USING (yearID, lgID)
        WHERE ((lgID = 'AL' AND yearID BETWEEN 1973 AND 1996) OR (lgID IN ('AL', 'NL') AND (yearID = 2020 OR yearID >= 2022)))
          AND ABS(lb.lgOBP + lb.lgSLG - t.ops) > 0.0005""").fetchall()
    if off:
        ok = _fail(f"투수가 타석에 서지 않은 리그 시즌의 타격 평균이 전체와 다름: {off[:5]}")

    for table in ("batting_plus", "pitching_plus"):
        dup = con.execute(f"""
            SELECT COUNT(*) FROM (
              SELECT playerID, yearID, lgID, stint, COUNT(*) c FROM {table}
              GROUP BY ALL HAVING c > 1)""").fetchone()[0]
        if dup:
            ok = _fail(f"{table} 키 중복 {dup}건")

    # 리그 기준이 있는 시즌에서 타수가 있는 개별 행은 OPS+가, 가중치까지 있으면 wOBA·wRC+도
    # 반드시 계산돼야 한다
    missing = con.execute("""
        SELECT COUNT(*) FROM batting b
        SEMI JOIN league_seasons USING (yearID, lgID)
        LEFT JOIN league_weights lw USING (yearID, lgID)
        LEFT JOIN batting_plus bp
          ON bp.scope = 'stint' AND bp.playerID = b.playerID AND bp.yearID = b.yearID
         AND bp.lgID = b.lgID AND bp.stint = b.stint
        WHERE b.AB > 0 AND (bp.OPSplus IS NULL
           OR (lw.lg_woba IS NOT NULL AND (bp.wOBA IS NULL OR bp.wRCplus IS NULL)))""").fetchone()[0]
    if missing:
        ok = _fail(f"타수가 있는데 타격 파생값이 빈 행 {missing}개")

    # 가중치를 버린 묶음은 기록으로 남긴다 (조용히 사라지지 않도록)
    dropped = con.execute("""
        SELECT string_agg(DISTINCT yearID || ' ' || lgID, ', ' ORDER BY yearID || ' ' || lgID)
        FROM league_group ANTI JOIN league_weights USING (yearID, lgID)""").fetchone()[0]
    if dropped:
        print(f"  · wOBA 가중치를 버린 연도·리그(홈런 ≤ 3루타): {dropped}")

    # 묶음 FIP = 묶음 ERA 여야 한다 (cFIP 정의). 이닝 가중 평균으로 확인
    gap = con.execute("""
        SELECT MAX(ABS(env_fip - env_era)) FROM (
          SELECT p.yearID, g.env,
                 SUM(pp.FIP * p.IPouts) / SUM(p.IPouts)        AS env_fip,
                 27.0 * SUM(p.ER) / SUM(p.IPouts)              AS env_era
          FROM pitching p
          JOIN league_group g USING (yearID, lgID)
          JOIN pitching_plus pp ON pp.scope = 'stint' AND pp.playerID = p.playerID
           AND pp.yearID = p.yearID AND pp.lgID = p.lgID AND pp.stint = p.stint
          WHERE pp.FIP IS NOT NULL
          GROUP BY p.yearID, g.env)""").fetchone()[0]
    if gap is None or gap > 0.02:  # 행별 반올림 오차만 허용
        ok = _fail(f"묶음 FIP와 묶음 ERA 차이 최대 {gap}")

    if ok:
        print("  ✓ 무결성 (행 수 · 'NA' 리그 · 리그 평균/가중치 범위 · 키 중복 · 누락 · 묶음 FIP=ERA)")
    return ok


def check_weights(con: duckdb.DuckDBPyConnection) -> bool:
    ok = True
    rows = con.execute(
        f"SELECT lgID, {', '.join(WEIGHTS_REF_2023)} FROM league_context "
        "WHERE yearID = 2023 ORDER BY lgID").fetchall()
    # 비교할 행이 없으면 통과가 아니라 실패 — 데이터셋 교체로 2023 행이 사라지면 대조 없이 지나가게 된다
    if len(rows) < 2 or any(v is None for _, *values in rows for v in values):
        return _fail(f"2023 AL·NL 리그 가중치를 찾지 못함 (행 {len(rows)}개) — 대조 불가")
    for lg, *values in rows:
        diffs = []
        lg_ok = True
        for (name, ref), v in zip(WEIGHTS_REF_2023.items(), values):
            diffs.append(f"{name} {v:.3f}({v - ref:+.3f})")
            if abs(v - ref) > WEIGHTS_TOLERANCE:
                lg_ok = _fail(f"2023 {lg} {name}: {v:.3f} (FanGraphs {ref:.3f})")
        ok &= lg_ok
        print(f"  {'✓' if lg_ok else '!'} 2023 {lg} 가중치 vs FanGraphs: " + " · ".join(diffs))
    return ok


def _lookup(con, m: Metric, pid: str, year: int | None):
    if year is None:
        return con.execute(
            f"SELECT {m.column} FROM {m.table} WHERE scope='career' AND playerID=?", [pid]
        ).fetchone()
    # 그 해 전체 행: 리그 이동 > 같은 리그 이적 합계 > 단일 팀 순으로 고른다
    return con.execute(f"""
        SELECT {m.column} FROM {m.table}
        WHERE playerID=? AND yearID=? AND scope <> 'career'
        ORDER BY CASE scope WHEN 'season_all' THEN 0 WHEN 'season_total' THEN 1 ELSE 2 END
        LIMIT 1""", [pid, year]).fetchone()


def check_metric(con: duckdb.DuckDBPyConnection, m: Metric) -> bool:
    errors: list[float] = []
    ok = True
    details: list[str] = []
    for (pid, year), expected in m.refs.items():
        row = _lookup(con, m, pid, year)
        label = f"{pid} {year or '통산'}"
        if row is None or row[0] is None:
            ok = _fail(f"{m.column} {label}: 값 없음")
            continue
        value = float(row[0])
        err = value - expected
        errors.append(err)
        details.append(f"{label} {m.fmt.format(value)}({err:+.3g})")
        if abs(err) > m.max_abs + 1e-9:
            ok = _fail(f"{m.column} {label}: {m.fmt.format(value)} (기준 {m.fmt.format(expected)})")

    if not errors:
        # 기준값을 하나도 찾지 못함 — 아래 max()가 빈 목록에서 예외로 죽지 않도록 여기서 끝낸다
        return _fail(f"{m.column} 대조 0건 — 기준 선수 값을 하나도 찾지 못함")
    mae = statistics.mean(map(abs, errors))
    bias = statistics.mean(errors)
    if mae > m.max_mae:
        ok = _fail(f"{m.column} 평균 절대오차 {mae:.3g} > {m.max_mae}")
    print(f"  {'✓' if ok else '!'} {m.column} 대조 {len(errors)}건: "
          f"평균오차 {bias:+.3g} · 절대평균 {mae:.3g} · 최대 {max(errors, key=abs):+.3g}")
    if m.verbose:
        print("      " + " · ".join(details))
    return ok


def run_all(con: duckdb.DuckDBPyConnection) -> bool:
    results = [check_integrity(con), check_weights(con)]
    results += [check_metric(con, m) for m in METRICS]
    return all(results)
