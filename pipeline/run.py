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
import fantasy  # noqa: E402
import forecast  # noqa: E402
import hof_vote  # noqa: E402
import metrics  # noqa: E402
import milestones  # noqa: E402
import pbp  # noqa: E402
import projection  # noqa: E402
import retrosplits  # noqa: E402
import short_series  # noqa: E402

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
    tmp.write_text(json.dumps(metrics.manifest(defs, public=edition["edition"] == "public"), ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(manifest)
    print(f"  → {manifest.relative_to(APP_DIR).as_posix()}  (지표 {len(defs)}개)")

    # 정의를 지운 지표의 옛 출력은 치운다 (앱이 목록에 없는 파일을 읽지는 않지만 혼란 방지)
    for stale in CUSTOM_DIR.glob("*.csv"):
        if stale.name not in written:
            stale.unlink()
            print(f"  ✕ {stale.relative_to(APP_DIR).as_posix()} (정의 없음 — 삭제)")

    # 분석: 뷰별 CSV + 목록(analysis/analyses.json)
    analyses.export(con, analysis_defs, ANALYSIS_DIR, copy_csv, public=edition["edition"] == "public")

    copy_csv(con, fantasy.EXPORT, DERIVED_DIR / "fantasy_board.csv")      # 모의 드래프트 화면

    # 스플릿 (retrosplits). 없으면 옛 출력을 지운다 — 앱이 지난 실행의 스플릿을 읽지 않게
    for name, query in retrosplits.export_queries().items():
        if edition["splits"]:
            copy_csv(con, query, DERIVED_DIR / name)
        elif (DERIVED_DIR / name).exists():
            (DERIVED_DIR / name).unlink()

    # MLB 선수 → KBO 공식 선수 ID (Wikidata CC0 연결표, 두 판 모두). 앱이 KBO 공식 기록실 링크를 단다(공개판)
    links = PIPELINE_DIR / "reference" / "kbo_wikidata_links.csv"
    if links.exists():
        copy_csv(con, f"""
            SELECT p.playerID, r.kboID, r.kboRole
            FROM read_csv('{links.as_posix()}', header = true, all_varchar = true) r
            JOIN read_csv('{(LAHMAN_DIR / "People.csv").as_posix()}', header = true, all_varchar = true) p
              ON p.bbrefID = r.bbrefID
            QUALIFY ROW_NUMBER() OVER (PARTITION BY p.playerID ORDER BY r.kboRole) = 1
            ORDER BY p.playerID""", DERIVED_DIR / "kbo_links.csv")

    # 판 정보: 앱이 출처 표시·공개판 표시에 쓴다
    info = DERIVED_DIR / "edition.json"
    info.write_text(json.dumps(edition, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"  → {info.relative_to(APP_DIR).as_posix()}  ({edition['edition']})")


def load_kbo_for_analyses(con: duckdb.DuckDBPyConnection) -> bool:
    """KBO·MLB 비교 분석용: KBO 정규화 결과(data/kbo)와 검증을 통과한 KBO 파생값(data/derived/kbo)을
    kbo_* 테이블로 올린다. 로컬 열람판 전용 — 공개판은 부르지 않는다(MyKBO 약관: 재배포 금지).

    파생값은 `run.py --league kbo` 가 검증을 통과했을 때만 쓰이므로, 그 출력이 있어야 켠다.
    KBO 선수 ID는 숫자라 VARCHAR로 맞춘다. MLB 선수와는 kbo_people.lahmanID로 잇는다.
    """
    kbo_dir = APP_DIR / "data" / "kbo"
    kbo_derived = APP_DIR / "data" / "derived" / "kbo"
    files = {
        "kbo_batting": kbo_dir / "Batting.csv",
        "kbo_pitching": kbo_dir / "Pitching.csv",
        "kbo_people": kbo_dir / "People.csv",
        "kbo_seasons": kbo_dir / "Seasons.csv",
        "kbo_batting_plus": kbo_derived / "batting_plus.csv",
        "kbo_pitching_plus": kbo_derived / "pitching_plus.csv",
    }
    if not all(p.exists() for p in files.values()):
        return False
    for table, path in files.items():
        con.execute(f"CREATE OR REPLACE TABLE {table} AS SELECT * FROM read_csv('{path.as_posix()}', header = true, "
                    "auto_detect = true, types = {'playerID': 'VARCHAR'})"
                    if table != "kbo_seasons" else
                    f"CREATE OR REPLACE TABLE {table} AS SELECT * FROM read_csv('{path.as_posix()}', header = true)")
    con.execute("CREATE OR REPLACE TABLE kbo_people AS SELECT * REPLACE (CAST(lahmanID AS VARCHAR) AS lahmanID) "
                "FROM kbo_people")
    return True


def run_league(args: argparse.Namespace) -> int:
    """KBO·NPB: data/<리그>(pipeline/kbo.py·npb.py 출력) → data/derived/<리그>.

    코어 SQL 02–04(리그 평균·wOBA 가중치·FIP 상수·OPS+·wRC+·ERA+·FIP)를 MLB와 같은 파일로 돌린다.
    적재만 sql_<리그>/01_staging.sql — 선수가 모인 시즌만 리그 평균을 만든다. 05–06(WAR·Total Zone)·사용자 지표·분석은 돌리지 않는다
    (수비·출전 포지션 기록이 없고, 분석은 MLB 기준값 대조로 짜여 있다).
    KBO는 로컬 열람판 전용이다(MyKBO 약관). NPB는 재배포할 수 있는 자료(CC BY-SA)라 공개판 폴더에도 낼 수 있다.
    """
    league = args.league
    name = league.upper()
    if league == "kbo":
        import kbo_checks as league_checks  # noqa: PLC0415 — 그 리그 실행에서만 필요
        # 보강 시즌(core)은 타격 리그 평균이 없다 → 타격 통산은 모든 시즌이 full, 투구는 core 이상인 선수만
        extra_sql, need = [PIPELINE_DIR / "sql_kbo" / "02b_batting_full_only.sql"], {"batting": "complete", "pitching": "core"}
    else:
        import npb_checks as league_checks  # noqa: PLC0415
        extra_sql, need = [], {"batting": "core", "pitching": "core"}

    data_dir = APP_DIR / "data" / league
    out_dir = APP_DIR / "data" / ("derived-public" if args.public else "derived") / league
    if args.public and league == "kbo":
        print("공개판에는 KBO 기록을 싣지 않는다(MyKBO 약관: 재배포 금지) — docs/kbo-data.md")
        return 1
    if not (data_dir / "Batting.csv").exists():
        print(f"{name} 정규화 결과가 없습니다: {data_dir} — pipeline/{league}.py 를 먼저 실행하세요")
        return 1

    db_path = PIPELINE_DIR / "build" / f"{league}.duckdb"
    db_path.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(db_path))
    print(f"[1/3] SQL 단계 ({name})")
    stages = [
        PIPELINE_DIR / f"sql_{league}" / "01_staging.sql",
        PIPELINE_DIR / "sql" / "02_league.sql",
        *extra_sql,
        PIPELINE_DIR / "sql" / "03_batting_plus.sql",
        PIPELINE_DIR / "sql" / "04_pitching_plus.sql",
    ]
    for sql_file in stages:
        started = time.perf_counter()
        con.execute(sql_file.read_text(encoding="utf-8").replace("{lahman}", data_dir.as_posix()))
        print(f"  ✓ {sql_file.parent.name}/{sql_file.name}  ({time.perf_counter() - started:.2f}s)")

    print(f"[2/3] 검증 ({name})")
    if not league_checks.run_all(con, data_dir, allow_partial=args.allow_partial):
        print(f"\n검증 실패 — {out_dir.relative_to(APP_DIR).as_posix()} 는 갱신하지 않았습니다.")
        return 1

    if args.no_export:
        print("[3/3] 출력 생략 (--no-export)")
    else:
        print(f"[3/3] 출력 ({name})")
        out_dir.mkdir(parents=True, exist_ok=True)
        for file, query in EXPORTS.items():
            # 통산 파생값은 리그 평균이 있는 시즌만으로 이뤄진 선수만 낸다 — 평균이 없는 시즌은 계산에서 빠지므로
            # 그대로 두면 '통산'이 경력 일부만의 값이 된다(이대호 통산 OPS+가 2014년 이후 값이 되는 식)
            if file.endswith("_career.csv"):
                src = "batting" if file.startswith("batting") else "pitching"
                query = query.replace(
                    "WHERE scope = 'career'",
                    f"WHERE scope = 'career' AND playerID NOT IN (SELECT playerID FROM {src} "
                    f"WHERE yearID NOT IN (SELECT yearID FROM {league}_seasons WHERE {need[src]}))",
                )
            copy_csv(con, query, out_dir / file)
        custom = out_dir / "custom"
        custom.mkdir(exist_ok=True)
        (custom / "metrics.json").write_text("[]", encoding="utf-8")   # 사용자 지표 없음
        edition = {"edition": "public" if args.public else "full", "league": name, "savant": False, "fielding": "none",
                   "splits": False, "retrosheet": False}
        (out_dir / "edition.json").write_text(json.dumps(edition, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"  → {(out_dir / 'edition.json').relative_to(APP_DIR).as_posix()}")
    con.close()
    print(f"\n완료. 탐색용 DB: {db_path.relative_to(APP_DIR).as_posix()}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Lahman 분석 파이프라인")
    parser.add_argument("--no-export", action="store_true", help="검증까지만 하고 파일을 쓰지 않음")
    parser.add_argument("--public", action="store_true",
                        help="공개판: 외부 데이터(Savant·Chadwick)를 읽지 않고 data/derived-public 에 쓴다")
    parser.add_argument("--rebuild-pbp", action="store_true",
                        help="Retrosheet 계산 캐시(pipeline/build/pbp_cache)를 무시하고 다시 계산")
    parser.add_argument("--league", choices=["mlb", "kbo", "npb"], default="mlb",
                        help="kbo·npb: data/<리그> → data/derived/<리그> (pipeline/kbo.py·npb.py 를 먼저 실행. KBO는 로컬 열람판 전용)")
    parser.add_argument("--allow-partial", action="store_true",
                        help="KBO·NPB 수집 중 시험용: 완전성·기준값 실패를 무시하고 출력한다")
    args = parser.parse_args()
    if args.league != "mlb":
        return run_league(args)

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
    if has_splits:
        available = available | {"splits"}
    print(f"  {'✓ retrosplits: 1969~ 스플릿 적재' if has_splits else '· retrosplits 없음 (fetch_retrosplits.py 미실행)'}")

    # Retrosheet 타석 단위 기록 → RE24·WPA·레버리지 (공개판에도 쓴다). 사용자 지표(WAR 레버리지)보다 먼저
    started = time.perf_counter()
    has_pbp = pbp.load(con, rebuild=args.rebuild_pbp)
    if has_pbp:
        available = available | {"pbp"}
    print(f"  {'✓ Retrosheet plays: RE24·WPA·LI' if has_pbp else '· Retrosheet plays 없음 (fetch_retrosheet.py 미실행)'}"
          + (f"  ({pbp.last_source} {time.perf_counter() - started:.1f}s)" if has_pbp else ""))

    # 다음 시즌 예측·통산 기록 도달 확률 (Lahman 만 쓴다 — 두 판 공통). 분석 projection_*·next_season_*·milestone_* 가 읽는다
    started = time.perf_counter()
    projection.build(con)
    source = milestones.build(con)
    print(f"  ✓ 예측 모형: 다음 시즌 · 통산 기록 도달 확률  ({source} {time.perf_counter() - started:.1f}s)")

    # 예측 백테스트: 경기 승패·팀 승률·선수 다음 시즌 (docs/forecast.md). 경기·팀은 Retrosheet 가 있어야 한다
    started = time.perf_counter()
    source = forecast.build(con, with_games=has_pbp)
    print(f"  ✓ 예측 백테스트: 경기 · 팀 · 선수  ({source} {time.perf_counter() - started:.1f}s)")

    # 판타지 야구: 로티세리 부문 예측·가치·모의 드래프트 (docs/fantasy.md). 주별 헤드투헤드는 Retrosheet 가 있어야 한다
    started = time.perf_counter()
    source = fantasy.build(con, weeks=has_pbp)
    print(f"  ✓ 판타지 예측 · 모의 드래프트  ({source} {time.perf_counter() - started:.1f}s)")

    # 단기전의 운: 정규 시즌 전력 → 그해 대진표의 우승 확률 (분석 postseason_luck)
    if has_pbp:
        started = time.perf_counter()
        short_series.build(con, LAHMAN_DIR)
        print(f"  ✓ 포스트시즌 우승 확률  ({time.perf_counter() - started:.1f}s)")

    # KBO 기록(로컬 열람판 + run.py --league kbo 출력이 있을 때만) → KBO·MLB 비교 분석(requires: kbo)
    if not args.public and load_kbo_for_analyses(con):
        available = available | {"kbo"}
        print("  ✓ KBO 기록: 비교 분석용 적재 (data/kbo · data/derived/kbo)")
    elif not args.public:
        print("  · KBO 기록 없음 — KBO·MLB 비교 분석 건너뜀 (pipeline/kbo.py → run.py --league kbo 먼저)")

    defs = []
    for d in metrics.load_defs():
        missing = [t for t in d.requires if t not in available]
        if missing:
            print(f"  · metrics/{d.id} 건너뜀 — 필요한 자료 없음: {', '.join(missing)}")
            continue
        started = time.perf_counter()
        metrics.build(con, d)
        defs.append(d)
        print(f"  ✓ metrics/{d.id}  ({time.perf_counter() - started:.2f}s)")

    # 명예의 전당 투표 예측 (WAR 표를 쓰므로 사용자 지표 뒤). 분석 hof_vote 가 읽는다
    started = time.perf_counter()
    hof_vote.build(con)
    print(f"  ✓ 명예의 전당 투표 예측  ({time.perf_counter() - started:.1f}s)")

    if {"savant_bat", "savant_pit"} <= available:       # 사용자 지표(savant)가 만든 표를 쓴다
        forecast.statcast_table(con)

    analysis_defs = []
    for a in analyses.load_defs():
        missing = [t for t in a.requires if t not in available]
        if missing:
            print(f"  · analyses/{a.id} 건너뜀 — 필요한 자료 없음: {', '.join(missing)}")
            continue
        dropped = analyses.drop_unavailable_columns(a, available)
        started = time.perf_counter()
        analyses.build(con, a)
        analysis_defs.append(a)
        print(f"  ✓ analyses/{a.id}  ({time.perf_counter() - started:.2f}s)"
              + (f"  — 자료가 없어 뺀 칸: {', '.join(dropped)}" if dropped else ""))

    print("[2/3] 검증")
    t0 = time.perf_counter()
    results = [checks.run_all(con)]
    t1 = time.perf_counter()
    results.append(external.check(con, available - {"pbp", "kbo", "splits"}))   # pbp·kbo·splits는 외부(Savant·Chadwick) 검사 대상이 아니다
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
