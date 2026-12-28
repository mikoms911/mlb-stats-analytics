"""분석 틀.

분석 하나 = pipeline/analyses/<id>.json (정의) + <id>.sql (결과 표).
여러 분석이 공통 재료를 쓰면 "sql": ["공통.sql", "<id>.sql"] 처럼 목록으로 적는다(순서대로 실행).
사용자 지표(metrics.py)가 '선수 기록표의 컬럼'을 만든다면, 분석은 '하나의 질문에 대한 결과 표'를 만든다
(예: 피타고라스 기대 승수보다 많이 이긴 팀, 명예의 전당 밖 최고 선수). 앱의 /analysis/<id> 페이지가 그린다.

SQL 계약
  - `analysis_<id>` 테이블을 만든다. 행 단위(grain)에 맞는 키 컬럼 + 정의의 columns[].key 컬럼.
  - 코어 단계(sql/01~06)·사용자 지표 테이블(<지표id>_stint, <지표id>_plus)을 쓸 수 있다.
  - 정의의 params는 SQL·views·stats·checks 안의 {이름} 자리에 치환된다.
    {reference_dir}는 항상 pipeline/reference 경로로 치환된다(공개 사이트 기준값 파일).

행 단위(grain) — 키 컬럼과 앱이 키를 그리는 방식이 정해진다
  player_season   playerID, yearID          선수 링크 + 연도
  player_career   playerID                  선수 링크
  team_season     yearID, teamID, lgID      연도 + 팀 이름(그해 이름, 현존 구단이면 링크) + 리그
  league_season   yearID, lgID              연도 + 리그
  category        category                  구분(짧은 글자 — 쉼표 금지). 유형별 비교표처럼 묶음 단위로 볼 때
  틀이 자동으로 검사한다: 키 컬럼 존재·NULL 없음·키 중복 없음·선수/팀 ID가 원본에 있음.

출력 (data/derived/analysis/)
  analyses.json        앱이 읽는 목록: 정의 + 요약 수치(stats) 값 + 뷰 목록 + 그래프 목록
  <id>__<view>.csv     뷰마다 키 컬럼 + columns. ID·숫자·짧은 코드만(앱 csv.ts는 따옴표를 해석하지 않는다)
  <id>__chart_<c>.csv  그래프마다 x + (group_by) + series. 행 수 제한 없음(시계열 전체)

그래프 (charts[], 선택) — 시계열 선 그래프. 앱이 표 위에 그린다
  x          가로축 컬럼(숫자, 보통 yearID)
  series     세로축 컬럼 목록. 축이 하나뿐이므로 모두 같은 format이어야 한다(이중 축 금지)
  group_by   이 컬럼 값마다 선 하나(예: lgID → MLB·니그로리그). 이때 series는 1개
  group_labels  group 값 → 표시 이름
  where      행 거르기 · events  [{x, label}] 세로 점선 표시(규칙 변경 등)
  y_min      세로축 시작값(기본 0). 승률처럼 기준값 근처에서 움직이는 값에만 쓴다 — 크기 비교가 목적이면 0에서 시작
  baseline   {y, label} 가로 기준선(예: 승률 .500, 비율 1.0)
  선은 최대 MAX_CHART_LINES개 — 색이 그 이상이면 구분되지 않는다(색맹 검사 기준)

검사 (checks[].sql 은 위반 행을 돌려주는 쿼리. 1행이라도 나오면 출력 중단)
  reference: true  = 정답이 알려진 값과 대조하는 검사(공개 기록·사이트 값, 알려진 사실).
                     분석마다 최소 1개 필수 — 결과가 그럴듯해 보이는 것만으로는 맞는지 알 수 없기 때문이다
  reference: false = 무결성·품질 하한 검사
"""

from __future__ import annotations

import json
import re
import time
from dataclasses import dataclass, field
from pathlib import Path

import duckdb

ANALYSES_DIR = Path(__file__).resolve().parent / "analyses"
# 공개 사이트 기준값 파일 (pipeline/reference/*.csv). SQL에서 '{reference_dir}/파일.csv'로 읽는다
REFERENCE_DIR = Path(__file__).resolve().parent / "reference"

# 행 단위별 키 컬럼 (앱 src/lib/analysis.ts 의 GRAIN_KEYS 와 같아야 한다)
GRAINS: dict[str, list[str]] = {
    "player_season": ["playerID", "yearID"],
    "player_career": ["playerID"],
    "team_season": ["yearID", "teamID", "lgID"],
    "league_season": ["yearID", "lgID"],
    "category": ["category"],
}

# 앱이 아는 표시 형식 (src/lib/analysis.ts 의 formatAnalysisValue)
#   int · dec1 · rate2 · avg · pct : 숫자 (사용자 지표와 같은 뜻)
#   year    : 연도 (천 단위 쉼표 없이)
#   signed1 : 부호를 붙인 소수 첫째 자리 (+5.2)
#   pctp    : 비율끼리의 차이, 부호를 붙인 %포인트 (0.025 → +2.5%p)
#   player  : 값이 playerID → 선수 이름 링크
#   flag    : 1이면 ✓, 0·빈 칸이면 공백
#   text    : 짧은 코드(포지션·리그 등). 쉼표·따옴표 금지
FORMATS = {"int", "year", "dec1", "rate2", "avg", "pct", "pctp", "signed1", "player", "flag", "text"}
NUMERIC_FORMATS = FORMATS - {"player", "text"}
# 분석 컬럼은 기록표 컬럼과 이름 공간이 따로라 대문자 시작(W·L 등)도 허용한다
KEY_PATTERN = re.compile(r"^[A-Za-z][A-Za-z0-9_]*$")
VIEW_ID_PATTERN = re.compile(r"^[a-z][a-z0-9_]*$")
MAX_VIEW_ROWS = 200
MAX_CHART_LINES = 3      # 앱 팔레트(검증된 3색)와 같아야 한다 — src/components/AnalysisLineChart.tsx
CHART_GROUP_FORMATS = {"text"}   # group_by 로 쓸 수 있는 컬럼 형식(키 컬럼은 항상 가능)


@dataclass
class Column:
    key: str
    label: str
    format: str
    description: str = ""
    requires: list[str] = field(default_factory=list)   # 이 자료가 없으면 이 칸만 뺀다 (분석은 남는다)


@dataclass
class View:
    id: str
    label: str
    order_by: str
    limit: int = 50
    where: str = ""
    description: str = ""


@dataclass
class Stat:
    key: str
    label: str
    sql: str            # 값 하나(1행 1열)를 돌려주는 쿼리
    format: str
    description: str = ""


@dataclass
class Chart:
    id: str
    title: str
    x: str
    series: list[str]
    description: str = ""
    where: str = ""
    group_by: str = ""
    group_labels: dict[str, str] = field(default_factory=dict)
    events: list[dict] = field(default_factory=list)   # [{"x": 1969, "label": "마운드 낮춤"}]
    y_min: float | None = None
    baseline: dict | None = None                        # {"y": 0.5, "label": "홈·원정 같음"}


@dataclass
class Check:
    description: str
    sql: str
    reference: bool = False


@dataclass
class AnalysisDef:
    id: str
    title: str
    summary: str
    description: str
    grain: str
    sql: list[str]
    columns: list[Column]
    views: list[View]
    stats: list[Stat] = field(default_factory=list)
    checks: list[Check] = field(default_factory=list)
    charts: list[Chart] = field(default_factory=list)
    params: dict[str, object] = field(default_factory=dict)
    requires: list[str] = field(default_factory=list)
    order: int = 100            # 앱 목록 순서 (작을수록 앞)
    topic: str = "기타"         # 주제 묶음(분석 목록·사이트맵의 절). 절 순서는 그 주제 분석들의 가장 작은 order
    headline: str = ""          # 목록 카드·홈에 크게 보일 요약 수치 key. 비우면 첫 비율·소수 값
    description_public: str = ""   # 공개판에서 쓸 설명(로컬 전용 자료 이야기를 뺀 글). 비우면 description

    @property
    def table(self) -> str:
        return f"analysis_{self.id}"

    @property
    def keys(self) -> list[str]:
        return GRAINS[self.grain]


def _apply_params(sql: str, params: dict[str, object]) -> str:
    for name, value in params.items():
        sql = sql.replace("{" + name + "}", str(value))
    return sql


def load_defs(directory: Path = ANALYSES_DIR) -> list[AnalysisDef]:
    defs: list[AnalysisDef] = []
    for path in sorted(directory.glob("*.json")):
        raw = json.loads(path.read_text(encoding="utf-8"))
        d = AnalysisDef(
            id=raw["id"], title=raw["title"], summary=raw.get("summary", ""),
            description=raw.get("description", ""), grain=raw["grain"],
            sql=[raw["sql"]] if isinstance(raw["sql"], str) else list(raw["sql"]),
            columns=[Column(**c) for c in raw["columns"]],
            views=[View(**v) for v in raw["views"]],
            stats=[Stat(**s) for s in raw.get("stats", [])],
            checks=[Check(**c) for c in raw.get("checks", [])],
            charts=[Chart(**c) for c in raw.get("charts", [])],
            params={**raw.get("params", {}), "reference_dir": REFERENCE_DIR.as_posix()},
            requires=list(raw.get("requires", [])),
            order=int(raw.get("order", 100)),
            topic=str(raw.get("topic", "기타")),
            headline=str(raw.get("headline", "")),
            description_public=raw.get("description_public", ""),
        )
        problems = []
        if not re.fullmatch(r"[a-z][a-z0-9_]*", d.id):
            problems.append(f"id '{d.id}' 는 소문자·숫자·밑줄만")
        if path.stem != d.id:
            problems.append(f"파일 이름({path.stem})과 id({d.id})가 다름")
        if d.grain not in GRAINS:
            problems.append(f"grain '{d.grain}' 는 {sorted(GRAINS)} 중 하나")
        for f in d.sql:
            if not (directory / f).is_file():
                problems.append(f"SQL 파일 없음: {f}")
        seen: set[str] = set(GRAINS.get(d.grain, []))
        for c in d.columns:
            if not KEY_PATTERN.match(c.key):
                problems.append(f"컬럼 키 '{c.key}' 는 영문으로 시작하는 영문·숫자·밑줄")
            if c.key in seen:
                problems.append(f"컬럼 키 '{c.key}' 중복(키 컬럼과 겹치는지 확인)")
            seen.add(c.key)
            if c.format not in FORMATS:
                problems.append(f"컬럼 '{c.key}' format '{c.format}' 는 {sorted(FORMATS)} 중 하나")
        if not d.views:
            problems.append("views 가 하나 이상 있어야 한다")
        view_ids = [v.id for v in d.views]
        if len(set(view_ids)) != len(view_ids):
            problems.append("view id 중복")
        for v in d.views:
            if not VIEW_ID_PATTERN.match(v.id):
                problems.append(f"view id '{v.id}' 는 소문자·숫자·밑줄만")
            if not 1 <= v.limit <= MAX_VIEW_ROWS:
                problems.append(f"view '{v.id}' limit 은 1~{MAX_VIEW_ROWS}")
        for s in d.stats:
            if s.format not in NUMERIC_FORMATS:
                problems.append(f"요약 '{s.key}' format 은 숫자 형식이어야 한다")
        fmt = {c.key: c.format for c in d.columns}
        for k in GRAINS.get(d.grain, []):
            fmt[k] = "year" if k == "yearID" else "text"
        optional = {c.key for c in d.columns if c.requires}   # 빠질 수 있는 칸은 그래프에 쓰지 않는다
        for ch in d.charts:
            if optional & {ch.x, ch.group_by, *ch.series}:
                problems.append(f"chart '{ch.id}' 가 requires 붙은 컬럼을 쓴다 — 자료가 없으면 그래프가 깨진다")
        chart_ids = [c.id for c in d.charts]
        if len(set(chart_ids)) != len(chart_ids):
            problems.append("chart id 중복")
        for ch in d.charts:
            if not VIEW_ID_PATTERN.match(ch.id):
                problems.append(f"chart id '{ch.id}' 는 소문자·숫자·밑줄만")
            if fmt.get(ch.x) not in NUMERIC_FORMATS:
                problems.append(f"chart '{ch.id}' x '{ch.x}' 는 숫자 컬럼이어야 한다")
            if not ch.series:
                problems.append(f"chart '{ch.id}' series 가 비었다")
            for k in ch.series:
                if fmt.get(k) not in NUMERIC_FORMATS - {"flag"}:
                    problems.append(f"chart '{ch.id}' series '{k}' 는 숫자 컬럼(columns)이어야 한다")
            if len({fmt.get(k) for k in ch.series}) > 1:
                problems.append(f"chart '{ch.id}' series 형식이 다르다 — 세로축은 하나뿐(이중 축 금지), 그래프를 나눌 것")
            if ch.group_by:
                if ch.group_by not in GRAINS.get(d.grain, []) and fmt.get(ch.group_by) not in CHART_GROUP_FORMATS:
                    problems.append(f"chart '{ch.id}' group_by '{ch.group_by}' 는 키 컬럼이나 text 컬럼")
                if len(ch.series) != 1:
                    problems.append(f"chart '{ch.id}' group_by 를 쓰면 series 는 1개")
            elif len(ch.series) > MAX_CHART_LINES:
                problems.append(f"chart '{ch.id}' 선은 최대 {MAX_CHART_LINES}개")
            if ch.y_min is not None and not isinstance(ch.y_min, (int, float)):
                problems.append(f"chart '{ch.id}' y_min 은 숫자")
            if ch.baseline is not None and (not isinstance(ch.baseline.get("y"), (int, float)) or not ch.baseline.get("label")):
                problems.append(f"chart '{ch.id}' baseline 은 {{y: 숫자, label: 문자열}}")
            for e in ch.events:
                if not isinstance(e.get("x"), (int, float)) or not e.get("label"):
                    problems.append(f"chart '{ch.id}' events 는 {{x: 숫자, label: 문자열}}")
        if d.headline and d.headline not in {s.key for s in d.stats}:
            problems.append(f"headline '{d.headline}' 는 stats 의 key 중 하나")
        # 3. 기준값 검사 필수 — 정답이 알려진 값과 한 번도 대조하지 않은 분석은 내보내지 않는다
        if not any(c.reference for c in d.checks):
            problems.append("reference: true 검사(알려진 값 대조)가 최소 1개 필요")
        if problems:
            raise ValueError(f"analyses/{path.name}: " + "; ".join(problems))
        defs.append(d)
    return sorted(defs, key=lambda d: (d.order, d.id))


def drop_unavailable_columns(d: AnalysisDef, available: set[str]) -> list[str]:
    """필요한 자료가 없는 칸을 정의에서 뺀다(늘 빈 칸을 화면에 두지 않는다). 뺀 칸의 이름을 돌려준다."""
    dropped = [c.label for c in d.columns if not set(c.requires) <= available]
    d.columns = [c for c in d.columns if set(c.requires) <= available]
    return dropped


def build(con: duckdb.DuckDBPyConnection, d: AnalysisDef) -> None:
    for f in d.sql:
        con.execute(_apply_params((ANALYSES_DIR / f).read_text(encoding="utf-8"), d.params))
    cols = {r[0] for r in con.execute(f"DESCRIBE {d.table}").fetchall()}
    missing = [k for k in d.keys + [c.key for c in d.columns] if k not in cols]
    if missing:
        raise ValueError(f"analyses/{d.id}: {d.table}에 컬럼 없음 {missing}")


def _grain_checks(con: duckdb.DuckDBPyConnection, d: AnalysisDef) -> list[str]:
    """행 단위 계약: 키 NULL·중복 없음, 선수·팀 ID가 원본에 있음."""
    problems = []
    keys = ", ".join(d.keys)
    nulls = " OR ".join(f"{k} IS NULL" for k in d.keys)
    n = con.execute(f"SELECT COUNT(*) FROM {d.table} WHERE {nulls}").fetchone()[0]
    if n:
        problems.append(f"키({keys})가 비어 있는 행 {n}개")
    n = con.execute(f"SELECT COUNT(*) FROM (SELECT {keys} FROM {d.table} GROUP BY ALL HAVING COUNT(*) > 1)").fetchone()[0]
    if n:
        problems.append(f"키({keys}) 중복 {n}건 — grain '{d.grain}' 한 단위에 한 행이어야 한다")
    if "playerID" in d.keys:
        n = con.execute(f"SELECT COUNT(*) FROM {d.table} ANTI JOIN people USING (playerID)").fetchone()[0]
        if n:
            problems.append(f"People에 없는 playerID {n}개")
    if d.grain == "team_season":
        n = con.execute(f"SELECT COUNT(*) FROM {d.table} ANTI JOIN teams USING (yearID, teamID, lgID)").fetchone()[0]
        if n:
            problems.append(f"Teams에 없는 (연도, 팀, 리그) {n}개")
    if d.grain == "category":
        n = con.execute(f"SELECT COUNT(*) FROM {d.table} WHERE regexp_matches(category::VARCHAR, '[,\"\\n]')").fetchone()[0]
        if n:
            problems.append(f"category: 쉼표·따옴표가 든 값 {n}개 (앱 CSV 리더가 못 읽는다)")
    # player 형식 컬럼의 값도 선수여야 한다 (앱이 이름을 찾는다)
    for c in d.columns:
        if c.format == "player":
            n = con.execute(f"""SELECT COUNT(*) FROM {d.table} t WHERE t.{c.key} IS NOT NULL
                                AND NOT EXISTS (SELECT 1 FROM people p WHERE p.playerID = t.{c.key})""").fetchone()[0]
            if n:
                problems.append(f"컬럼 {c.key}: People에 없는 playerID {n}개")
        if c.format == "text":
            n = con.execute(f"""SELECT COUNT(*) FROM {d.table}
                                WHERE regexp_matches({c.key}::VARCHAR, '[,"\\n]')""").fetchone()[0]
            if n:
                problems.append(f"컬럼 {c.key}: 쉼표·따옴표가 든 값 {n}개 (앱 CSV 리더가 못 읽는다)")
    return problems


def check(con: duckdb.DuckDBPyConnection, d: AnalysisDef) -> bool:
    ok = True
    for p in _grain_checks(con, d):
        print(f"  ✗ [analysis:{d.id}] {p}")
        ok = False
    n_ref = 0
    for c in d.checks:
        started = time.perf_counter()
        rows = con.execute(_apply_params(c.sql, d.params)).fetchall()
        elapsed = time.perf_counter() - started
        if elapsed > 2:
            print(f"  · [analysis:{d.id}] 느린 검사 {elapsed:.1f}s: {c.description[:50]}")
        if rows:
            tag = "기준값" if c.reference else "검사"
            print(f"  ✗ [analysis:{d.id}] {tag} — {c.description}: 위반 {len(rows)}건 (예: {rows[0]})")
            ok = False
        n_ref += c.reference
    if ok:
        print(f"  ✓ [analysis:{d.id}] {d.title} — 행 단위 계약 · 검사 {len(d.checks)}건(기준값 {n_ref}건) 통과")
    return ok


def _view_query(d: AnalysisDef, v: View) -> str:
    cols = ", ".join(d.keys + [c.key for c in d.columns])
    where = f"WHERE {_apply_params(v.where, d.params)}" if v.where else ""
    # 키 컬럼을 마지막 정렬 기준으로 덧붙인다 — 동점 행(예: 같은 승수의 두 팀)의 순서가 실행마다 바뀌지 않게
    return (f"SELECT {cols} FROM {d.table} {where} "
            f"ORDER BY {_apply_params(v.order_by, d.params)}, {', '.join(d.keys)} LIMIT {v.limit}")


def _chart_query(d: AnalysisDef, ch: Chart) -> str:
    cols = ", ".join([ch.x] + ([ch.group_by] if ch.group_by else []) + ch.series)
    where = f"WHERE {_apply_params(ch.where, d.params)}" if ch.where else ""
    order = ", ".join(([ch.group_by] if ch.group_by else []) + [ch.x])
    return f"SELECT {cols} FROM {d.table} {where} ORDER BY {order}"


def _chart_groups(con: duckdb.DuckDBPyConnection, d: AnalysisDef, ch: Chart) -> list[str]:
    if not ch.group_by:
        return []
    rows = con.execute(f"SELECT DISTINCT {ch.group_by}::VARCHAR AS g FROM ({_chart_query(d, ch)}) ORDER BY g").fetchall()
    groups = [r[0] for r in rows if r[0] is not None]
    if len(groups) > MAX_CHART_LINES:
        raise ValueError(f"analyses/{d.id}: chart '{ch.id}' 선 {len(groups)}개 > {MAX_CHART_LINES} — where로 줄일 것")
    # group_labels 에 적은 순서를 앞에 둔다(색 = 정의 순서, 데이터가 바뀌어도 색이 바뀌지 않게)
    order = [g for g in ch.group_labels if g in groups]
    return order + [g for g in groups if g not in order]


def compute_stats(con: duckdb.DuckDBPyConnection, d: AnalysisDef) -> dict[str, float | None]:
    out: dict[str, float | None] = {}
    for s in d.stats:
        row = con.execute(_apply_params(s.sql, d.params)).fetchone()
        out[s.key] = None if row is None or row[0] is None else float(row[0])
    return out


def export(con: duckdb.DuckDBPyConnection, defs: list[AnalysisDef], out_dir: Path, copy_csv, public: bool = False) -> None:
    """뷰 CSV와 목록(analyses.json)을 쓴다. copy_csv는 run.py의 원자적 쓰기 함수. 공개판은 description_public 을 쓴다."""
    out_dir.mkdir(parents=True, exist_ok=True)
    written: set[str] = set()
    manifest = []
    for d in defs:
        views = []
        for v in d.views:
            name = f"{d.id}__{v.id}.csv"
            copy_csv(con, _view_query(d, v), out_dir / name)
            written.add(name)
            views.append({"id": v.id, "label": v.label, "description": v.description, "file": name})
        charts = []
        for ch in d.charts:
            name = f"{d.id}__chart_{ch.id}.csv"
            copy_csv(con, _chart_query(d, ch), out_dir / name)
            written.add(name)
            col = {c.key: c for c in d.columns}
            charts.append({
                "id": ch.id, "title": ch.title, "description": ch.description, "file": name, "x": ch.x,
                "series": [{"key": k, "label": col[k].label, "format": col[k].format} for k in ch.series],
                "group_by": ch.group_by or None,
                "groups": [{"value": g, "label": ch.group_labels.get(g, g)} for g in _chart_groups(con, d, ch)],
                "events": ch.events,
                "y_min": ch.y_min,
                "baseline": ch.baseline,
            })
        stats = compute_stats(con, d)
        manifest.append({
            "id": d.id, "order": d.order, "topic": d.topic, "headline": d.headline or None, "title": d.title, "summary": d.summary,
            "description": (d.description_public if public else "") or d.description,
            "grain": d.grain, "keys": d.keys,
            "columns": [{"key": c.key, "label": c.label, "format": c.format, "description": c.description}
                        for c in d.columns],
            "views": views,
            "charts": charts,
            "stats": [{"key": s.key, "label": s.label, "format": s.format, "description": s.description,
                       "value": stats[s.key]} for s in d.stats],
            "checks": [{"description": c.description, "reference": c.reference} for c in d.checks],
        })
    target = out_dir / "analyses.json"
    tmp = target.with_suffix(".tmp")
    tmp.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(target)
    print(f"  → {target.parent.name}/{target.name}  (분석 {len(defs)}개)")
    for stale in out_dir.glob("*.csv"):
        if stale.name not in written:
            stale.unlink()
            print(f"  ✕ analysis/{stale.name} (정의 없음 — 삭제)")
