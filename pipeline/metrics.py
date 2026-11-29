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
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

import duckdb

METRICS_DIR = Path(__file__).resolve().parent / "metrics"

GROUPS = {"batting", "pitching"}
FORMATS = {"int": "ROUND({x})::INTEGER", "avg": "ROUND({x}, 3)", "rate2": "ROUND({x}, 2)"}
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
    exprs = ",\n        ".join(f"({o.expr}) AS {o.key}" for o in d.outputs)
    rounded = ",\n    ".join(FORMATS[o.format].format(x=o.key) + f" AS {o.key}" for o in d.outputs)
    return f"""
CREATE OR REPLACE TABLE {d.plus_table} AS
WITH agg AS (
    SELECT
        playerID, yearID, lgID, stint,
        GROUPING(yearID, lgID, stint) AS grp,
        COUNT(*)                      AS n_rows,
        COUNT(DISTINCT lgID)          AS n_leagues,
        {exprs}
    FROM {d.stint_table}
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
    {rounded}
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
        rows = con.execute(_apply_params(c.sql, d.params)).fetchall()
        if rows:
            print(f"  ✗ [{d.id}] {c.description}: 위반 {len(rows)}건 (예: {rows[0]})")
            ok = False
    if ok:
        print(f"  ✓ [{d.id}] {d.title} — 키 중복 없음, 검사 {len(d.checks)}건 통과")
    return ok


def manifest(defs: list[MetricDef]) -> list[dict]:
    """앱이 읽는 지표 목록 (data/derived/custom/metrics.json)."""
    return [
        {
            "id": d.id, "group": d.group, "title": d.title, "description": d.description,
            "outputs": [
                {"key": o.key, "label": o.label, "format": o.format, "rate": o.rate,
                 "lowerIsBetter": o.lowerIsBetter, "description": o.description}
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
