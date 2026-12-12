"""Retrosheet 타석 단위 기록(plays) 수집 (네트워크 단계). 계산 단계(run.py)와 분리되어 있다.

    pipeline/.venv/Scripts/python -I pipeline/fetch_retrosheet.py              # 없는 시즌만 받기
    pipeline/.venv/Scripts/python -I pipeline/fetch_retrosheet.py --years 2020-2025
    pipeline/.venv/Scripts/python -I pipeline/fetch_retrosheet.py --refresh    # 최신 시즌은 다시

받는 것: https://www.retrosheet.org/downloads/plays.html 의 시즌별 plays.csv (Retrosheet가 이벤트 파일을 풀어 둔 것,
한 행 = 한 플레이, 177컬럼, 시즌당 CSV 약 100MB / zip 약 7MB).
→ 필요한 컬럼만 골라 data/raw/retrosheet/plays/<연도>.parquet 로 저장하고 zip·CSV는 지운다(시즌당 수 MB).

라이선스: 상업 이용까지 허용. 조건은 아래 고지문을 눈에 띄게 다는 것 하나 (공개판에도 쓴다)
  "The information used here was obtained free of charge from and is copyrighted by Retrosheet.
   Interested parties may contact Retrosheet at 20 Sunset Rd., Newark, DE 19711."
1969년 전 시즌은 경기 일부만 있다(나머지는 박스스코어) — 계산 단계가 경기 비율을 보고 쓸지 정한다.
"""

from __future__ import annotations

import argparse
import shutil
import sys
import tempfile
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

import duckdb

sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)

APP_DIR = Path(__file__).resolve().parent.parent
OUT_DIR = APP_DIR / "data" / "raw" / "retrosheet" / "plays"
URL = "https://www.retrosheet.org/downloads/plays/{year}plays.zip"
USER_AGENT = "Mozilla/5.0 (baseball-stats-pipeline; personal research)"
PAUSE_SECONDS = 1.0
LATEST_YEAR = 2025  # Lahman 데이터의 마지막 시즌과 맞춘다
# plays.html 목록(2026-12-11): 1900, 1903, 1905–2025
YEARS = [1900, 1903, *range(1905, LATEST_YEAR + 1)]

# 남길 컬럼 — 득점 기대값(RE24)·승리 확률(WPA)·레버리지(LI)·타석 결과
KEEP = [
    "gid", "date", "gametype", "inning", "top_bot", "batteam", "pitteam", "score_v", "score_h",
    "batter", "pitcher", "bathand", "pithand", "event",
    "pa", "ab", "single", "double", "triple", "hr", "walk", "iw", "hbp", "k", "sf", "sh",
    "outs_pre", "outs_post", "br1_pre", "br2_pre", "br3_pre", "br1_post", "br2_post", "br3_post",
    "runs", "rbi", "er",
]


def fetch(url: str, tries: int = 4) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=180) as res:
                return res.read()
        except urllib.error.HTTPError:
            raise
        except OSError:
            if attempt == tries - 1:
                raise
            time.sleep(2 ** (attempt + 1))
    raise AssertionError("unreachable")


def convert(zip_bytes: bytes, target: Path) -> int:
    """zip 안의 plays CSV → 필요한 컬럼만 parquet. 행 수를 돌려준다"""
    with tempfile.TemporaryDirectory() as tmp:
        zpath = Path(tmp) / "plays.zip"
        zpath.write_bytes(zip_bytes)
        with zipfile.ZipFile(zpath) as z:
            names = [n for n in z.namelist() if n.lower().endswith(".csv")]
            if len(names) != 1:
                raise ValueError(f"zip 안 CSV가 하나가 아님: {names}")
            csv_path = Path(tmp) / "plays.csv"
            with z.open(names[0]) as src, csv_path.open("wb") as dst:
                shutil.copyfileobj(src, dst)
        con = duckdb.connect()
        cols = con.execute(f"SELECT * FROM read_csv('{csv_path.as_posix()}', header = true, all_varchar = true) LIMIT 0").description
        have = {c[0] for c in cols}
        missing = [c for c in KEEP if c not in have]
        if missing:
            raise ValueError(f"컬럼 없음 {missing} — Retrosheet plays 형식이 바뀌었을 수 있음")
        tmp_out = target.with_suffix(".tmp")
        con.execute(f"""
            COPY (SELECT {', '.join(KEEP)}
                  FROM read_csv('{csv_path.as_posix()}', header = true, all_varchar = true))
            TO '{tmp_out.as_posix()}' (FORMAT parquet, COMPRESSION zstd)""")
        rows = con.execute(f"SELECT COUNT(*) FROM read_parquet('{tmp_out.as_posix()}')").fetchone()[0]
        con.close()
        tmp_out.replace(target)
        return rows


def parse_years(text: str | None) -> list[int]:
    if not text:
        return YEARS
    lo, _, hi = text.partition("-")
    wanted = set(range(int(lo), int(hi or lo) + 1))
    return [y for y in YEARS if y in wanted]


def main() -> int:
    parser = argparse.ArgumentParser(description="Retrosheet plays(타석 단위 기록) 받기 → parquet")
    parser.add_argument("--years", help="예: 2020-2025 (기본: 전부)")
    parser.add_argument("--refresh", action="store_true", help="최신 시즌은 있어도 다시 받는다")
    args = parser.parse_args()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    got = skipped = 0
    failed: list[str] = []
    for year in parse_years(args.years):
        target = OUT_DIR / f"{year}.parquet"
        if target.is_file() and not (args.refresh and year == LATEST_YEAR):
            skipped += 1
            continue
        try:
            started = time.perf_counter()
            rows = convert(fetch(URL.format(year=year)), target)
            got += 1
            print(f"  ✓ {year}: {rows:,}행 → {target.stat().st_size / 1e6:.1f}MB ({time.perf_counter() - started:.0f}s)")
        except (OSError, ValueError, zipfile.BadZipFile, duckdb.Error) as e:
            failed.append(f"{year}: {e}")
            print(f"  ✗ {year}: {e}")
        time.sleep(PAUSE_SECONDS)

    print(f"  ✓ 받음 {got} · 이미 있음 {skipped}" + (f" · 실패 {len(failed)}" if failed else ""))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
