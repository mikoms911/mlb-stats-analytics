"""Chadwick retrosplits 수집 (네트워크 단계). 계산 단계(run.py)와 분리되어 있다.

    pipeline/.venv/Scripts/python -I pipeline/fetch_retrosplits.py            # 없는 파일만 받기
    pipeline/.venv/Scripts/python -I pipeline/fetch_retrosplits.py --refresh  # 최신 시즌은 다시 받기

받는 것: https://github.com/chadwickbureau/retrosplits 의 splits/ (1969–, 타석 단위 기록으로 만든 시즌 스플릿)
  batting-platoon · pitching-platoon     상대 투수·타자 손(좌/우)별
  batting-byrunners · pitching-byrunners 주자 상황별(empty·menon·scoring·loaded)
  → data/raw/retrosplits/<종류>/<연도>.csv  (git 제외)

라이선스: Open Database License(ODbL 1.0) + 원 자료 Retrosheet 고지문
  "The information used here was obtained free of charge from and is copyrighted by Retrosheet.
   Interested parties may contact Retrosheet at www.retrosheet.org."
  → 공개판에도 쓸 수 있다. 화면에 위 고지문을 눈에 띄게 달아야 한다(SiteFooter·스플릿 표)

원칙: 이미 받은 파일은 다시 받지 않는다 · 헤더 검사 후 임시 파일 → 바꿔치기 · 요청 사이 짧게 쉰다
"""

from __future__ import annotations

import argparse
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)

APP_DIR = Path(__file__).resolve().parent.parent
OUT_DIR = APP_DIR / "data" / "raw" / "retrosplits"
BASE = "https://raw.githubusercontent.com/chadwickbureau/retrosplits/master/splits"
USER_AGENT = "Mozilla/5.0 (baseball-stats-pipeline; personal research)"
PAUSE_SECONDS = 0.3
FIRST_YEAR = 1969   # Retrosheet 타석 단위 기록이 빠짐없이 있는 첫 해 (retrosplits README)
LATEST_YEAR = 2025  # Lahman 데이터의 마지막 시즌과 맞춘다

# 종류 → 응답 헤더에 반드시 있어야 할 컬럼 (형식이 바뀌면 저장하지 않는다)
KINDS = {
    "batting-platoon": "RESP_PIT_HAND_CD",
    "pitching-platoon": "RESP_BAT_HAND_CD",
    "batting-byrunners": "SITUATION",
    "pitching-byrunners": "SITUATION",
}


def fetch(url: str, tries: int = 4) -> bytes:
    """연결이 끊기면(ConnectionResetError 등) 2·4·8초 쉬고 다시 시도한다"""
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=60) as res:
                return res.read()
        except urllib.error.HTTPError:
            raise                      # 404 등은 다시 해도 같다
        except OSError:
            if attempt == tries - 1:
                raise
            time.sleep(2 ** (attempt + 1))
    raise AssertionError("unreachable")


def main() -> int:
    parser = argparse.ArgumentParser(description="Chadwick retrosplits 스플릿 CSV 받기")
    parser.add_argument("--refresh", action="store_true", help="최신 시즌 파일은 있어도 다시 받는다")
    args = parser.parse_args()

    got = skipped = 0
    failed: list[str] = []
    for kind, key in KINDS.items():
        for year in range(FIRST_YEAR, LATEST_YEAR + 1):
            target = OUT_DIR / kind / f"{year}.csv"
            if target.is_file() and not (args.refresh and year == LATEST_YEAR):
                skipped += 1
                continue
            try:
                body = fetch(f"{BASE}/{kind}-{year}.csv")
                header = body[:500].decode("utf-8", errors="replace").splitlines()[0]
                if key not in header:
                    raise ValueError(f"헤더에 {key} 없음: {header[:80]!r}")
                target.parent.mkdir(parents=True, exist_ok=True)
                tmp = target.with_suffix(".tmp")
                tmp.write_bytes(body)
                tmp.replace(target)
                got += 1
            except (OSError, ValueError) as e:   # URLError·TimeoutError·연결 끊김은 OSError
                failed.append(f"{kind}-{year}: {e}")
            time.sleep(PAUSE_SECONDS)
        print(f"  · {kind}: 완료")

    print(f"  ✓ 받음 {got} · 이미 있음 {skipped}" + (f" · 실패 {len(failed)}" if failed else ""))
    for f in failed:
        print(f"  ✗ {f}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
