"""외부 데이터 수집 (네트워크 단계). 계산 단계(run.py)와 분리되어 있다.

    pipeline/.venv/Scripts/python -I pipeline/fetch_external.py            # 없는 파일만 받기
    pipeline/.venv/Scripts/python -I pipeline/fetch_external.py --refresh  # 최신 시즌은 다시 받기
    pipeline/.venv/Scripts/python -I pipeline/fetch_external.py --years 2023-2025

받는 것
  - Chadwick register: 선수 ID 매핑 (key_bbref ↔ key_mlbam) — data/raw/chadwick/
  - Baseball Savant 리더보드 CSV (시즌 집계) — data/raw/savant/<보드>/<연도>.csv

원칙
  - 요청 사이 2초 쉰다. 이미 받은 파일은 다시 받지 않는다(--refresh 는 최신 시즌만 갱신)
  - 응답은 상태 코드와 '있어야 할 헤더 컬럼'으로 검사한 뒤 임시 파일 → 바꿔치기로 저장한다
  - 받은 파일은 데이터로만 다룬다. 계산 단계는 DuckDB read_csv 로만 읽는다
  - Savant 데이터는 MLB 소유다. data/raw 는 git에 올리지 않는다(.gitignore)
  - 사용자 정보가 담긴 헤더를 보내지 않는다(일반 User-Agent)
"""

from __future__ import annotations

import argparse
import sys
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

APP_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = APP_DIR / "data" / "raw"
USER_AGENT = "Mozilla/5.0 (baseball-stats-pipeline; personal research)"
PAUSE_SECONDS = 2.0
FIRST_STATCAST_YEAR = 2015
LATEST_YEAR = 2025  # Lahman 데이터의 마지막 시즌과 맞춘다

SAVANT = "https://baseballsavant.mlb.com/leaderboard"
CHADWICK = "https://raw.githubusercontent.com/chadwickbureau/register/master/data"


@dataclass
class Board:
    name: str
    url: str           # {year} 자리표시자
    key_column: str    # 응답 헤더에 반드시 있어야 할 컬럼 (형식이 바뀌면 저장하지 않는다)
    first_year: int = FIRST_STATCAST_YEAR


# min=1: 규정 미달 선수까지 전부 (WAR 수비 성분은 모든 수비수가 필요하다)
BOARDS = [
    Board("xstats_bat", SAVANT + "/expected_statistics?type=batter&year={year}&position=&team=&min=1&csv=true", "est_woba"),
    Board("xstats_pit", SAVANT + "/expected_statistics?type=pitcher&year={year}&position=&team=&min=1&csv=true", "est_woba"),
    Board("ev_bat", SAVANT + "/statcast?type=batter&year={year}&position=&team=&min=1&csv=true", "brl_percent"),
    Board("ev_pit", SAVANT + "/statcast?type=pitcher&year={year}&position=&team=&min=1&csv=true", "brl_percent"),
    Board("sprint", SAVANT + "/sprint_speed?year={year}&position=&team=&min=1&csv=true", "sprint_speed"),
    Board("oaa", SAVANT + "/outs_above_average?type=Fielder&startYear={year}&endYear={year}&split=no&team=&range=year&min=1&pos=&roles=&viz=hide&csv=true",
          "outs_above_average", first_year=2016),
    Board("frv", SAVANT + "/fielding-run-value?gameType=Regular&seasonStart={year}&seasonEnd={year}&type=fielder&position=&minInnings=1&minResults=1&csv=true",
          "total_runs", first_year=2016),
    # 팔 각도: 어깨 → 공 놓는 점 선의 각도(0° = 완전 사이드암, 90° = 정 오버핸드, 음수 = 언더핸드). 2020년~
    Board("arm_angle", SAVANT + "/pitcher-arm-angles?season={year}&min=1&csv=true", "ball_angle", first_year=2020),
    # 구종별 평균 구속(포심·싱커 등) — 팔 각도 분석에서 '구속 시대' 가설을 본다
    Board("pitch_speed", SAVANT + "/pitch-arsenals?year={year}&min=1&type=avg_speed&hand=&csv=true", "ff_avg_speed", first_year=2020),
]


def fetch(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=60) as res:
        return res.read()


def save(target: Path, body: bytes, key_column: str) -> str:
    head = body[:2000].decode("utf-8", errors="replace")
    first_line = head.splitlines()[0] if head else ""
    if key_column not in first_line:
        raise ValueError(f"헤더에 '{key_column}' 없음 — 응답 형식이 바뀌었을 수 있음: {head[:120]!r}")
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_suffix(".tmp")
    tmp.write_bytes(body)
    tmp.replace(target)
    rows = body.count(b"\n")
    return f"{rows:,}줄"


def main() -> int:
    parser = argparse.ArgumentParser(description="외부 데이터 수집 (Savant 리더보드 · Chadwick ID)")
    parser.add_argument("--refresh", action="store_true", help="최신 시즌 파일은 다시 받는다")
    parser.add_argument("--years", default=f"{FIRST_STATCAST_YEAR}-{LATEST_YEAR}", help="예: 2023-2025")
    args = parser.parse_args()
    start, _, end = args.years.partition("-")
    years = range(int(start), int(end or start) + 1)

    jobs: list[tuple[str, Path, str]] = []
    for shard in "0123456789abcdef":
        jobs.append((f"{CHADWICK}/people-{shard}.csv", RAW_DIR / "chadwick" / f"people-{shard}.csv", "key_mlbam"))
    for board in BOARDS:
        for year in years:
            if year >= board.first_year:
                jobs.append((board.url.format(year=year), RAW_DIR / "savant" / board.name / f"{year}.csv", board.key_column))

    fetched = skipped = failed = 0
    for url, target, key_column in jobs:
        is_latest = target.stem == str(LATEST_YEAR)
        if target.exists() and not (args.refresh and is_latest):
            skipped += 1
            continue
        label = target.relative_to(RAW_DIR).as_posix()
        try:
            info = save(target, fetch(url), key_column)
            print(f"  ✓ {label}  ({info})")
            fetched += 1
        except (urllib.error.URLError, ValueError, TimeoutError) as e:
            print(f"  ✗ {label}: {e}")
            failed += 1
        time.sleep(PAUSE_SECONDS)

    print(f"\n받음 {fetched} · 건너뜀(이미 있음) {skipped} · 실패 {failed}  →  {RAW_DIR.relative_to(APP_DIR).as_posix()}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
