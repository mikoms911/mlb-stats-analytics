"""Lahman 분석 파이프라인 진입점.

    pipeline/.venv/Scripts/python -I pipeline/run.py          # 전체 실행
    pipeline/.venv/Scripts/python -I pipeline/run.py --no-export   # 검증만
    pipeline/.venv/Scripts/python -I pipeline/run.py --public      # 공개판 (Savant 미사용 → data/derived-public)

단계: sql/*.sql 을 번호 순서로 실행 → 사용자 지표(metrics/) → 분석(analyses/)
      → checks.py · 지표 · 분석 검증 → data/derived/*.csv 출력.
검증이 실패하면 출력 파일을 건드리지 않는다(앱이 틀린 값을 읽지 않도록).
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import duckdb

PIPELINE_DIR = Path(__file__).resolve().parent
# -I(격리) 모드는 스크립트 폴더를 import 경로에서 뺀다. 우리 코드 폴더만 명시적으로 넣는다.
sys.path.insert(0, str(PIPELINE_DIR))
import analyses  # noqa: E402
import checks  # noqa: E402
import external  # noqa: E402
import metrics  # noqa: E402
import pbp  # noqa: E402
import retrosplits  # noqa: E402

# -I 모드에서는 PYTHONIOENCODING이 무시되므로 콘솔 한글 깨짐을 여기서 막는다.
sys.stdout.reconfigure(encoding="utf-8")

APP_DIR = PIPELINE_DIR.parent
LAHMAN_DIR = APP_DIR / "data" / "lahman"
DERIVED_DIR = APP_DIR / "data" / "derived"
CUSTOM_DIR = DERIVED_DIR / "custom"
ANALYSIS_DIR = DERIVED_DIR / "analysis"
DB_PATH = PIPELINE_DIR / "build" / "lahman.duckdb"

# 앱의 csv.ts는 따옴표를 해석하지 않고 쉼표로만 자른다.
# 그래서 출력에는 ID·숫자만 넣고, 이름처럼 쉼표가 들어갈 수 있는 문자열은 넣지 않는다.
# NULL은 빈 칸으로 쓴다 — 앱이 빈 칸을 미기록(null)으로 읽는 규칙과 같다.
EXPORTS = {
    "league_context.csv": "SELECT * FROM league_context",
    "batting_plus.csv": """
        SELECT playerID, yearID, lgID, stint, OPSplus, wOBA, wRCplus,
               park_adjusted::INTEGER AS parkAdjusted
        FROM batting_plus WHERE scope <> 'career'
        ORDER BY playerID, yearID, lgID, stint""",
    "batting_plus_career.csv": """
        SELECT playerID, OPSplus, wOBA, wRCplus, park_adjusted::INTEGER AS parkAdjusted
        FROM batting_plus WHERE scope = 'career' ORDER BY playerID""",
    "pitching_plus.csv": """
        SELECT playerID, yearID, lgID, stint, ERAplus, FIP, park_adjusted::INTEGER AS parkAdjusted
        FROM pitching_plus WHERE scope <> 'career'
        ORDER BY playerID, yearID, lgID, stint""",
    "pitching_plus_career.csv": """
        SELECT playerID, ERAplus, FIP, park_adjusted::INTEGER AS parkAdjusted
        FROM pitching_plus WHERE scope = 'career' ORDER BY playerID""",
}


def run_sql_stages(con: duckdb.DuckDBPyConnection) -> None:
    # read_csv 경로는 SQL 파라미터로 넘길 수 없어 {lahman} 자리표시자를 치환한다.
    lahman = LAHMAN_DIR.as_posix()
    for sql_file in sorted((PIPELINE_DIR / "sql").glob("*.sql")):
        started = time.perf_counter()
        con.execute(sql_file.read_text(encoding="utf-8").replace("{lahman}", lahman))
        print(f"  ✓ {sql_file.name}  ({time.perf_counter() - started:.2f}s)")


def copy_csv(con: duckdb.DuckDBPyConnection, query: str, target: Path) -> None:
    # 임시 파일에 쓰고 바꿔치기 — 실행 중 앱이 반쯤 쓰인 파일을 읽지 않도록
    tmp = target.with_suffix(".tmp")
    con.execute(f"COPY ({query}) TO '{tmp.as_posix()}' (FORMAT csv, HEADER, NULLSTR '')")
    tmp.replace(target)
    rows = con.execute(f"SELECT COUNT(*) FROM ({query})").fetchone()[0]
    print(f"  → {target.relative_to(APP_DIR).as_posix()}  ({rows:,}행)")


def export(con: duckdb.DuckDBPyConnection, defs: list[metrics.MetricDef],
           analysis_defs: list[analyses.AnalysisDef], edition: dict) -> None:
    DERIVED_DIR.mkdir(parents=True, exist_ok=True)
    for name, query in EXPORTS.items():
        copy_csv(con, query, DERIVED_DIR / name)

    # 사용자 지표: 지표별 CSV + 앱이 읽는 목록(metrics.json)
    CUSTOM_DIR.mkdir(parents=True, exist_ok=True)
    written: set[str] = set()
    for d in defs:
        for name, query in metrics.export_queries(d).items():
            copy_csv(con, query, CUSTOM_DIR / name)
            written.add(name)
    manifest = CUSTOM_DIR / "metrics.json"
    tmp = manifest.with_suffix(".tmp")
    tmp.write_text(json.dumps(metrics.manifest(defs), ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(manifest)
    print(f"  → {manifest.relative_to(APP_DIR).as_posix()}  (지표 {len(defs)}개)")

    # 정의를 지운 지표의 옛 출력은 치운다 (앱이 목록에 없는 파일을 읽지는 않지만 혼란 방지)
    for stale in CUSTOM_DIR.glob("*.csv"):
        if stale.name not in written:
            stale.unlink()
            print(f"  ✕ {stale.relative_to(APP_DIR).as_posix()} (정의 없음 — 삭제)")

    # 분석: 뷰별 CSV + 목록(analysis/analyses.json)
    analyses.export(con, analysis_defs, ANALYSIS_DIR, copy_csv)

    # 스플릿 (retrosplits). 없으면 옛 출력을 지운다 — 앱이 지난 실행의 스플릿을 읽지 않게
    for name, query in retrosplits.export_queries().items():
        if edition["splits"]:
            copy_csv(con, query, DERIVED_DIR / name)
        elif (DERIVED_DIR / name).exists():
            (DERIVED_DIR / name).unlink()

    # 판 정보: 앱이 출처 표시·공개판 표시에 쓴다
    info = DERIVED_DIR / "edition.json"
    info.write_text(json.dumps(edition, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"  → {info.relative_to(APP_DIR).as_posix()}  ({edition['edition']})")


def main() -> int:
    parser = argparse.ArgumentParser(description="Lahman 분석 파이프라인")
    parser.add_argument("--no-export", action="store_true", help="검증까지만 하고 파일을 쓰지 않음")
    parser.add_argument("--public", action="store_true",
                        help="공개판: 외부 데이터(Savant·Chadwick)를 읽지 않고 data/derived-public 에 쓴다")
    parser.add_argument("--rebuild-pbp", action="store_true",
                        help="Retrosheet 계산 캐시(pipeline/build/pbp_cache)를 무시하고 다시 계산")
    args = parser.parse_args()

    # 공개판은 출력 폴더를 따로 둔다 — 로컬 열람판(Savant 포함) 결과를 덮어쓰지 않도록
    global DERIVED_DIR, CUSTOM_DIR, ANALYSIS_DIR
    if args.public:
        DERIVED_DIR = APP_DIR / "data" / "derived-public"
        CUSTOM_DIR = DERIVED_DIR / "custom"
        ANALYSIS_DIR = DERIVED_DIR / "analysis"

    if not LAHMAN_DIR.is_dir():
        print(f"원본 데이터가 없습니다: {LAHMAN_DIR}")
        return 1

    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(DB_PATH))

    # 외부 데이터(data/raw)는 있으면 적재, 없으면 빈 테이블 — 네트워크 없이도 돈다.
    # SQL 단계보다 먼저: 수비 출처(FRV를 몇 년부터 쓰나)가 06단계 Total Zone 통산 배율 범위를 정한다
    print("[1/3] 외부 데이터 · SQL 단계")
    available = external.load(con, savant=not args.public)
    if args.public:
        print("  ✓ 외부 데이터: 공개판 — 읽지 않음 (Savant·Chadwick 미사용)")
    else:
        print(f"  ✓ 외부 데이터: {', '.join(sorted(available)) or '없음 (fetch_external.py 미실행)'}")

    # 수비 출처: Savant FRV가 있으면 2016년부터 FRV, 없으면(공개판 포함) 전 기간 Total Zone 근사
    frv_from = 2016 if "savant_fld" in available else 9999
    con.execute(f"CREATE OR REPLACE TABLE fld_source AS SELECT {frv_from} AS frv_from")
    print(f"  ✓ 수비 출처: {'2016~ Savant FRV, 그 전 Total Zone' if frv_from == 2016 else '전 기간 Total Zone (Lahman)'}")
    run_sql_stages(con)

    # Chadwick retrosplits (Retrosheet 기반, ODbL) — 공개판에도 쓴다. 파일이 없으면 건너뜀
    has_splits = retrosplits.load(con)
    print(f"  {'✓ retrosplits: 1969~ 스플릿 적재' if has_splits else '· retrosplits 없음 (fetch_retrosplits.py 미실행)'}")

    # Retrosheet 타석 단위 기록 → RE24·WPA·레버리지 (공개판에도 쓴다). 사용자 지표(WAR 레버리지)보다 먼저
    started = time.perf_counter()
    has_pbp = pbp.load(con, rebuild=args.rebuild_pbp)
    if has_pbp:
        available = available | {"pbp"}
    print(f"  {'✓ Retrosheet plays: RE24·WPA·LI' if has_pbp else '· Retrosheet plays 없음 (fetch_retrosheet.py 미실행)'}"
          + (f"  ({pbp.last_source} {time.perf_counter() - started:.1f}s)" if has_pbp else ""))

    defs = []
    for d in metrics.load_defs():
        missing = [t for t in d.requires if t not in available]
        if missing:
            print(f"  · metrics/{d.id} 건너뜀 — 외부 데이터 없음: {', '.join(missing)}")
            continue
        started = time.perf_counter()
        metrics.build(con, d)
        defs.append(d)
        print(f"  ✓ metrics/{d.id}  ({time.perf_counter() - started:.2f}s)")

    analysis_defs = []
    for a in analyses.load_defs():
        missing = [t for t in a.requires if t not in available]
        if missing:
            print(f"  · analyses/{a.id} 건너뜀 — 외부 데이터 없음: {', '.join(missing)}")
            continue
        started = time.perf_counter()
        analyses.build(con, a)
        analysis_defs.append(a)
        print(f"  ✓ analyses/{a.id}  ({time.perf_counter() - started:.2f}s)")

    print("[2/3] 검증")
    t0 = time.perf_counter()
    results = [checks.run_all(con)]
    t1 = time.perf_counter()
    results.append(external.check(con, available - {"pbp"}))   # pbp는 외부(Savant·Chadwick) 검사 대상이 아니다
    if has_splits:
        results.append(retrosplits.check(con))
    if has_pbp:
        results.append(pbp.check(con))
    t2 = time.perf_counter()
    results += [metrics.check(con, d) for d in defs]
    t3 = time.perf_counter()
    results += [analyses.check(con, a) for a in analysis_defs]
    t4 = time.perf_counter()
    print(f"  (검증 시간: 코어 {t1 - t0:.1f}s · 외부 매핑 {t2 - t1:.1f}s · 지표 {t3 - t2:.1f}s · 분석 {t4 - t3:.1f}s)")
    if not all(results):
        print(f"\n검증 실패 — {DERIVED_DIR.relative_to(APP_DIR).as_posix()} 는 갱신하지 않았습니다.")
        return 1

    if args.no_export:
        print("[3/3] 출력 생략 (--no-export)")
    else:
        print("[3/3] 출력")
        edition = {
            "edition": "public" if args.public else "full",
            "savant": bool(available & {"savant_bat", "savant_pit", "savant_fld"}),
            "fielding": "frv_2016" if frv_from == 2016 else "total_zone",
            "splits": has_splits,
            "retrosheet": has_splits or has_pbp,   # 출처 표시(고지문)를 켠다
        }
        export(con, defs, analysis_defs, edition)

    con.close()
    print(f"\n완료. 탐색용 DB: {DB_PATH.relative_to(APP_DIR).as_posix()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
