"""사용자 지표 틀.

지표 하나 = pipeline/metrics/<id>.json (정의) + <id>.sql (팀별 행 성분).

SQL 계약
  - `{id}_stint` 테이블을 만든다. 키 컬럼 playerID, yearID, stint, lgID + 성분 컬럼.
  - 성분은 팀별 행(stint) 단위의 **더할 수 있는 값**(합계·분자·분모)으로 둔다.
    비율을 행 단위로 만들어 두면 2TM·통산 집계에서 평균을 내게 되어 틀린다.
  - 코어 단계(sql/01~04)가 만든 테이블을 쓸 수 있다:
    batting · pitching · teams · park · league_seasons · league_group · league_batting ·
    league_pitching · league_weights · league_fip · pitcher_batting_stints
  - 정의의 params는 SQL 안의 {이름} 자리에 치환된다.

JSON 정의의 outputs[].expr 는 성분의 SUM 으로 쓴 집계식이다. 틀이 같은 식으로
개별 행 / 같은 리그 이적 합계(stint 0) / 리그 통합(TOT) / 통산 4범위를 한 번에 만든다.
(코어 지표의 03·04 SQL과 같은 범위 규칙 — 앱의 derived.ts가 이 규칙으로 키를 찾는다)

checks[].sql 은 위반 행을 돌려주는 쿼리다. 1행이라도 나오면 검증 실패로 출력이 막힌다.

season_level: true 는 '한 리그 시즌 전체'에서만 의미가 있는 지표(예: 같은 해 동료 대비 z점수)용이다.
같은 리그에서 2팀 이상 뛴 시즌의 팀별 행은 비우고 합계 행(stint 0)에만 값을 둔다.
팀별 행에 시즌 값을 그대로 보이면 그 팀에서 따로 낸 기록처럼 읽히기 때문이다.
"""

from __future__ import annotations

import json
import re
import time
from dataclasses import dataclass, field
from pathlib import Path

import duckdb

METRICS_DIR = Path(__file__).resolve().parent / "metrics"

GROUPS = {"batting", "pitching"}
# 앱 기록표의 컬럼 묶음 탭 (src/components/ColumnGroupTabs.tsx · globals.css와 같은 목록)
COLUMN_GROUPS = {"advanced", "statcast", "era", "custom"}
# pct: 0~1 비율을 소수 넷째 자리까지 저장, 앱이 31.2% 처럼 표시
FORMATS = {
    "int": "ROUND({x})::INTEGER",
    "avg": "ROUND({x}, 3)",
    "rate2": "ROUND({x}, 2)",
    "pct": "ROUND({x}, 4)",
    "dec1": "ROUND({x}, 1)",   # 타구 속도·스프린트 속도·WAR 등 소수 첫째 자리
}
KEY_PATTERN = re.compile(r"^[a-z][A-Za-z0-9]*$")  # 소문자 시작 — 코어 컬럼(HR, OPSplus 등)과 겹치지 않게

# 앱의 기록표·리더보드 키와 겹치면 안 되는 이름 (src/lib/types.ts, leaders.ts)
RESERVED_KEYS = {
    "year", "age", "teamID", "lgID", "stint", "playerID",
    "doubles", "triples", "oppBA", "oppOBP", "wOBA", "wRCplus",
}


@dataclass
class Output:
    key: str
    label: str
    expr: str
    format: str
    rate: bool = False
    lowerIsBetter: bool = False
    description: str = ""
    # 통산 범위에서만 다른 식을 쓸 때 (예: '규정 시즌 5개 이상일 때만'). 없으면 expr
    career_expr: str | None = None
    # 공개판에서 쓸 설명 (로컬 전용 자료 이야기를 뺀 글). 없으면 description
    description_public: str = ""


@dataclass
class Check:
    description: str
    sql: str


@dataclass
class MetricDef:
    id: str
    group: str
    title: str
    description: str
    sql: str
    outputs: list[Output]
    params: dict[str, object] = field(default_factory=dict)
    checks: list[Check] = field(default_factory=list)
    season_level: bool = False
    # 외부 데이터 테이블(external.py). 하나라도 실제 데이터가 없으면 이 지표를 건너뛴다
    requires: list[str] = field(default_factory=list)
    # 앱 기록표에서 어느 탭에 놓을지 (advanced · statcast · era · custom)
    column_group: str = "custom"
    # 공개판 용어집에 쓸 설명. 없으면 description
    description_public: str = ""

    @property
    def stint_table(self) -> str:
        return f"{self.id}_stint"

    @property
    def plus_table(self) -> str:
        return f"{self.id}_plus"


def load_defs(directory: Path = METRICS_DIR) -> list[MetricDef]:
    defs: list[MetricDef] = []
    seen_keys: dict[str, str] = {}
    for path in sorted(directory.glob("*.json")):
        raw = json.loads(path.read_text(encoding="utf-8"))
        d = MetricDef(
            id=raw["id"], group=raw["group"], title=raw["title"],
            description=raw.get("description", ""), sql=raw["sql"],
            params=raw.get("params", {}),
            outputs=[Output(**o) for o in raw["outputs"]],
            checks=[Check(**c) for c in raw.get("checks", [])],
            season_level=bool(raw.get("season_level", False)),
            requires=list(raw.get("requires", [])),
            column_group=raw.get("column_group", "custom"),
            description_public=raw.get("description_public", ""),
        )
        problems = []
        if not re.fullmatch(r"[a-z][a-z0-9_]*", d.id):
            problems.append(f"id '{d.id}' 는 소문자·숫자·밑줄만")
        if path.stem != d.id:
            problems.append(f"파일 이름({path.stem})과 id({d.id})가 다름")
        if d.group not in GROUPS:
            problems.append(f"group '{d.group}' 는 {sorted(GROUPS)} 중 하나")
        if not (directory / d.sql).is_file():
            problems.append(f"SQL 파일 없음: {d.sql}")
        if d.column_group not in COLUMN_GROUPS:
            problems.append(f"column_group '{d.column_group}' 는 {sorted(COLUMN_GROUPS)} 중 하나")
        for o in d.outputs:
            if not KEY_PATTERN.match(o.key) or o.key in RESERVED_KEYS:
                problems.append(f"출력 키 '{o.key}' 사용 불가(소문자 시작 영문·숫자, 예약어 제외)")
            if o.key in seen_keys:
                problems.append(f"출력 키 '{o.key}' 가 {seen_keys[o.key]} 와 겹침")
            seen_keys[o.key] = d.id
            if o.format not in FORMATS:
                problems.append(f"출력 '{o.key}' format '{o.format}' 는 {sorted(FORMATS)} 중 하나")
        if problems:
            raise ValueError(f"{path.name}: " + "; ".join(problems))
        defs.append(d)
    return defs


def _aggregate_sql(d: MetricDef) -> str:
    def expr(o: Output) -> str:
        e = _apply_params(o.expr, d.params)
        if o.career_expr:
            # GROUPING = 7 → (playerID)만 남은 통산 범위
            ce = _apply_params(o.career_expr, d.params)
            e = f"CASE WHEN GROUPING(yearID, lgID, stint) = 7 THEN ({ce}) ELSE ({e}) END"
        return f"({e}) AS {o.key}"

    exprs = ",\n        ".join(expr(o) for o in d.outputs)

    def rounded(o: Output) -> str:
        value = FORMATS[o.format].format(x=o.key)
        if d.season_level:
            # 같은 리그 2팀 이상 시즌의 팀별 행은 비운다 (합계 행에만 값)
            value = f"CASE WHEN grp = 0 AND n_in_league > 1 THEN NULL ELSE {value} END"
        return f"{value} AS {o.key}"

    columns = ",\n    ".join(rounded(o) for o in d.outputs)
    return f"""
CREATE OR REPLACE TABLE {d.plus_table} AS
WITH s AS (
    SELECT *, COUNT(*) OVER (PARTITION BY playerID, yearID, lgID) AS _n_in_league
    FROM {d.stint_table}
), agg AS (
    SELECT
        playerID, yearID, lgID, stint,
        GROUPING(yearID, lgID, stint) AS grp,
        COUNT(*)                      AS n_rows,
        COUNT(DISTINCT lgID)          AS n_leagues,
        MAX(_n_in_league)             AS n_in_league,
        {exprs}
    FROM s
    GROUP BY GROUPING SETS (
        (playerID, yearID, lgID, stint),
        (playerID, yearID, lgID),
        (playerID, yearID),
        (playerID)
    )
)
SELECT
    playerID,
    yearID,
    CASE WHEN grp = 3 THEN 'TOT' ELSE lgID END                 AS lgID,
    CASE grp WHEN 0 THEN stint WHEN 1 THEN 0 WHEN 3 THEN 0 END AS stint,
    CASE grp WHEN 0 THEN 'stint' WHEN 1 THEN 'season_total'
             WHEN 3 THEN 'season_all' ELSE 'career' END        AS scope,
    {columns}
FROM agg
WHERE (grp <> 1 OR n_rows > 1)
  AND (grp <> 3 OR n_leagues > 1);
"""


def _apply_params(sql: str, params: dict[str, object]) -> str:
    for name, value in params.items():
        sql = sql.replace("{" + name + "}", str(value))
    return sql


def build(con: duckdb.DuckDBPyConnection, d: MetricDef) -> None:
    con.execute(_apply_params((METRICS_DIR / d.sql).read_text(encoding="utf-8"), d.params))

    cols = {r[0] for r in con.execute(f"DESCRIBE {d.stint_table}").fetchall()}
    missing = {"playerID", "yearID", "stint", "lgID"} - cols
    if missing:
        raise ValueError(f"{d.sql}: {d.stint_table}에 키 컬럼 없음 {sorted(missing)}")
    con.execute(_aggregate_sql(d))


def check(con: duckdb.DuckDBPyConnection, d: MetricDef) -> bool:
    ok = True
    dup = con.execute(f"""
        SELECT COUNT(*) FROM (SELECT playerID, yearID, lgID, stint, COUNT(*) c
                              FROM {d.plus_table} GROUP BY ALL HAVING c > 1)""").fetchone()[0]
    if dup:
        print(f"  ✗ [{d.id}] 키 중복 {dup}건")
        ok = False
    for c in d.checks:
        started = time.perf_counter()
        rows = con.execute(_apply_params(c.sql, d.params)).fetchall()
        elapsed = time.perf_counter() - started
        if elapsed > 2:  # 검사 하나가 느리면 알린다 (조인 실수로 행이 폭증한 경우를 잡기 위함)
            print(f"  · [{d.id}] 느린 검사 {elapsed:.1f}s: {c.description[:50]}")
        if rows:
            print(f"  ✗ [{d.id}] {c.description}: 위반 {len(rows)}건 (예: {rows[0]})")
            ok = False
    if ok:
        print(f"  ✓ [{d.id}] {d.title} — 키 중복 없음, 검사 {len(d.checks)}건 통과")
    return ok


def manifest(defs: list[MetricDef], public: bool = False) -> list[dict]:
    """앱이 읽는 지표 목록 (data/derived/custom/metrics.json). 공개판은 description_public 이 있으면 그 글을 쓴다."""
    def text(x: MetricDef | Output) -> str:
        return (x.description_public if public else "") or x.description

    return [
        {
            "id": d.id, "group": d.group, "title": d.title, "description": text(d),
            "columnGroup": d.column_group,
            "outputs": [
                {"key": o.key, "label": o.label, "format": o.format, "rate": o.rate,
                 "lowerIsBetter": o.lowerIsBetter, "description": text(o)}
                for o in d.outputs
            ],
        }
        for d in defs
    ]


def export_queries(d: MetricDef) -> dict[str, str]:
    keys = ", ".join(o.key for o in d.outputs)
    return {
        f"{d.id}.csv": f"""SELECT playerID, yearID, lgID, stint, {keys} FROM {d.plus_table}
                           WHERE scope <> 'career' ORDER BY playerID, yearID, lgID, stint""",
        f"{d.id}_career.csv": f"""SELECT playerID, {keys} FROM {d.plus_table}
                                  WHERE scope = 'career' ORDER BY playerID""",
    }
