"""Lahman CSV 수집 (네트워크 단계). data/lahman 에 없는 파일만 SABR 배포처에서 받는다.

    pipeline/.venv/Scripts/python -I pipeline/fetch_lahman.py           # 없는 파일만 받기
    pipeline/.venv/Scripts/python -I pipeline/fetch_lahman.py --check   # 받지 않고 빠진 파일만 알려 준다

배포처: SABR Lahman Baseball Database (https://sabr.org/lahman-database/) — CSV는 SABR의 Box 공유 폴더에 있다.
라이선스: CC BY-SA 3.0 (readme2025.txt "0.1 Copyright Notice"). 재배포·가공 가능, 출처 표시·동일조건.

원칙
  - 이미 있는 파일은 건드리지 않는다(덮어쓰기 없음). 새 릴리스로 바꿀 때는 CLAUDE.md '데이터셋 교체 절차'를 따른다
  - 받은 파일은 헤더에 있어야 할 컬럼으로 검사한 뒤 임시 파일 → 바꿔치기로 저장한다
  - Box 페이지 구조나 공유 링크가 바뀌면 자동 수집은 실패한다 → 직접 받을 곳과 파일 이름을 알려 주고 끝낸다
    (새 릴리스는 공유 링크가 달라진다: LAHMAN_SHARE 를 그해 'comma-delimited' 폴더 링크로 바꿀 것)
"""

from __future__ import annotations

import argparse
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

# 줄 단위로 내보낸다 — 자식 프로세스(npm·파이프라인) 출력과 순서가 섞이거나 파일로 돌릴 때 사라지지 않도록
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)

APP_DIR = Path(__file__).resolve().parent.parent
LAHMAN_DIR = APP_DIR / "data" / "lahman"
SABR_PAGE = "https://sabr.org/lahman-database/"
# 2025판 CSV 폴더(sabr.org/lahman-database 의 'comma-delimited version' 링크)
LAHMAN_SHARE = "y1prhc795jk8zvmelfd3jq7tl389y6cd"
BOX = "https://sabr.box.com"
USER_AGENT = "Mozilla/5.0 (baseball-stats-pipeline; personal research)"
PAUSE_SECONDS = 1.0

# 파일 → 헤더에 반드시 있어야 할 컬럼 (BOM이 붙은 파일이 있어 '포함 여부'로 본다)
APP_FILES = {           # 앱(src/lib/lahman.ts)이 직접 읽는다
    "People.csv": "playerID",
    "Batting.csv": "playerID",
    "Pitching.csv": "IPouts",
    "Fielding.csv": "InnOuts",
    "Teams.csv": "franchID",
    "TeamsFranchises.csv": "franchName",
    "AwardsPlayers.csv": "awardID",      # 선수 페이지 수상 표시
    "AllstarFull.csv": "gameNum",        # 선수 페이지 올스타 표시 (배포 파일 이름이 readme 표기 AllStarFull과 대소문자가 다르다)
    "Managers.csv": "plyrMgr",           # 감독 시즌 성적 (선수 페이지 감독 표, 구단 시즌 감독 줄)
    "AwardsManagers.csv": "awardID",     # 감독 수상 (올해의 감독 등)
    "SeriesPost.csv": "teamIDwinner",    # 포스트시즌 시리즈 결과 (/postseason, 구단 페이지)
    "FieldingPost.csv": "InnOuts",       # 선수 페이지 포스트시즌 수비 표
    "Parks.csv": "parkkey",              # 구장 목록 (Retrosheet 구장 ID)
    "HomeGames.csv": "attendance",       # 팀-시즌-구장별 홈경기 수·관중 (구단 페이지)
    "HallOfFame.csv": "inducted",        # 선수 페이지 명예의 전당 표시 (분석도 읽는다)
    "BattingPost.csv": "round",          # 선수 페이지 포스트시즌 타격 표 (분석도 읽는다)
    "PitchingPost.csv": "round",         # 선수 페이지 포스트시즌 투구 표 (분석도 읽는다)
}
PIPELINE_FILES = {      # 파이프라인만 읽는다 (WAR 포지션·Total Zone, 분석)
    "Appearances.csv": "G_dh",
    "FieldingOFsplit.csv": "InnOuts",
    "AwardsSharePlayers.csv": "pointsWon",
}
REQUIRED = {**APP_FILES, **PIPELINE_FILES}


def missing_files() -> list[str]:
    return [name for name in REQUIRED if not (LAHMAN_DIR / name).is_file()]


def _get(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=120) as res:
        return res.read()


def list_share() -> dict[str, str]:
    """Box 공유 폴더의 파일 이름 → 파일 ID. 폴더 목록은 여러 페이지로 나뉜다."""
    files: dict[str, str] = {}
    page, pages = 1, 1
    while page <= pages:
        html = _get(f"{BOX}/s/{LAHMAN_SHARE}?page={page}").decode("utf-8", errors="replace")
        if page == 1:
            m = re.search(r'"pageCount":(\d+)', html)
            pages = int(m.group(1)) if m else 1
        # 항목 JSON 조각: "typedID":"f_<id>" 뒤에 같은 항목의 "name":"<파일 이름>"이 온다
        for chunk in re.findall(r'"typedID":"f_\d+"[^}]{0,400}', html):
            fid = re.search(r'f_(\d+)', chunk)
            name = re.search(r'"name":"([^"]+)"', chunk)
            if fid and name:
                files.setdefault(name.group(1), fid.group(1))
        page += 1
        time.sleep(PAUSE_SECONDS)
    return files


def download(name: str, file_id: str) -> int:
    url = f"{BOX}/index.php?rm=box_download_shared_file&shared_name={LAHMAN_SHARE}&file_id=f_{file_id}"
    body = _get(url)
    header = body[:2000].decode("utf-8", errors="replace").splitlines()[0] if body else ""
    if REQUIRED[name] not in header:
        raise ValueError(f"헤더에 '{REQUIRED[name]}' 없음 — 받은 내용이 CSV가 아닐 수 있음: {header[:100]!r}")
    LAHMAN_DIR.mkdir(parents=True, exist_ok=True)
    target = LAHMAN_DIR / name
    tmp = target.with_suffix(".tmp")
    tmp.write_bytes(body)
    tmp.replace(target)
    return len(body)


def manual_hint(names: list[str]) -> None:
    print(f"\n직접 받는 법: {SABR_PAGE} 에서 'comma-delimited' 버전을 받아")
    print(f"  {LAHMAN_DIR} 에 아래 파일을 넣으세요:")
    for n in names:
        print(f"    - {n}")


def main() -> int:
    parser = argparse.ArgumentParser(description="없는 Lahman CSV를 SABR 배포처에서 받는다")
    parser.add_argument("--check", action="store_true", help="받지 않고 빠진 파일만 알려 준다")
    args = parser.parse_args()

    missing = missing_files()
    if not missing:
        print(f"  ✓ Lahman CSV {len(REQUIRED)}개 모두 있음 ({LAHMAN_DIR.relative_to(APP_DIR).as_posix()})")
        return 0
    print(f"  · 빠진 Lahman CSV {len(missing)}개: {', '.join(missing)}")
    if args.check:
        manual_hint(missing)
        return 1

    try:
        share = list_share()
    except (urllib.error.URLError, TimeoutError) as e:
        print(f"  ✗ SABR 배포처 목록을 읽지 못함: {e}")
        manual_hint(missing)
        return 1

    failed = []
    for name in missing:
        fid = share.get(name)
        if not fid:
            print(f"  ✗ {name}: 배포처 목록에 없음 (공유 링크가 바뀌었을 수 있음)")
            failed.append(name)
            continue
        try:
            size = download(name, fid)
            print(f"  ✓ {name}  ({size / 1e6:.1f}MB)")
        except (urllib.error.URLError, TimeoutError, ValueError) as e:
            print(f"  ✗ {name}: {e}")
            failed.append(name)
        time.sleep(PAUSE_SECONDS)

    if failed:
        manual_hint(failed)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
