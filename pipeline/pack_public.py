"""공개판에 실을 자료만 골라 한 폴더에 담는다 (dist-public/).

    pipeline/.venv/Scripts/python -I pipeline/pack_public.py          # 검사 → dist-public/ 만들기
    pipeline/.venv/Scripts/python -I pipeline/pack_public.py --check  # 검사만 (아무것도 쓰지 않는다)

왜 필요한가
  data/ 에는 공개하면 안 되는 자료(Savant·MyKBO·로컬판 파생값)가 같이 있다. 폴더째 올리면 섞여 나간다.
  그래서 '빼는 목록'이 아니라 **'싣는 목록'**으로 담는다. 목록에 없는 파일은 새로 생겨도 담기지 않고,
  공개판 출력 폴더에 모르는 파일이 있으면 멈춘다.

담는 것 (앱이 읽는 파일만)
  data/lahman/          fetch_lahman.py 의 APP_FILES
  data/derived-public/  run.py --public 출력
  data/npb/ · data/derived-public/npb/   npb.py · run.py --league npb --public 출력
  DATA-LICENSES.md      출처·라이선스·바꾼 점 (CC BY-SA·ODbL·Retrosheet 고지)
  MANIFEST.json         파일마다 크기·sha256·라이선스

어디에 올릴지는 정하지 않는다. 앱은 data/ 를 실행 폴더에서 읽으므로 이 폴더를 앱 옆에 풀면 된다(docs/public-edition.md).
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import shutil
import sys
from datetime import date
from pathlib import Path

PIPELINE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(PIPELINE_DIR))
import fetch_lahman  # noqa: E402 — 앱이 읽는 Lahman 파일 목록

sys.stdout.reconfigure(encoding="utf-8")

APP_DIR = PIPELINE_DIR.parent
DATA_DIR = APP_DIR / "data"
PUBLIC_DIR = DATA_DIR / "derived-public"
OUT_DIR = APP_DIR / "dist-public"

LAHMAN = "CC BY-SA 3.0 (Lahman Baseball Database, SABR)"
RETRO = "Retrosheet 고지문 · ODbL 1.0 (Chadwick retrosplits)"
WIKI = "CC BY-SA 4.0 (일본어 위키백과)"
MIXED = "CC BY-SA 4.0 (Lahman · Retrosheet · Wikipedia를 합친 분석)"
CC0 = "CC0 (Wikidata) · 선수 ID는 Lahman"

# data/derived-public 바로 아래에 있어야 하는 파일 → 라이선스. run.py 의 EXPORTS 와 같다
TOP_FILES = {
    "batting_plus.csv": LAHMAN, "batting_plus_career.csv": LAHMAN,
    "pitching_plus.csv": LAHMAN, "pitching_plus_career.csv": LAHMAN,
    "league_context.csv": LAHMAN,
    "splits_batting.csv": RETRO, "splits_pitching.csv": RETRO,
    "kbo_links.csv": CC0,      # MLB 선수 → KBO 공식 기록실 주소에 쓰는 ID 뿐이다. KBO 기록은 없다
    "fantasy_board.csv": LAHMAN,
    "edition.json": LAHMAN,
}
NPB_FILES = ["Batting.csv", "Pitching.csv", "People.csv", "Teams.csv", "TeamsFranchises.csv", "Seasons.csv"]
NPB_DERIVED = ["batting_plus.csv", "batting_plus_career.csv", "pitching_plus.csv", "pitching_plus_career.csv",
               "league_context.csv", "edition.json", "custom/metrics.json"]

# 로컬 전용 자료의 이름표. 정의(requires)에 이것이 있으면 공개판에 있으면 안 된다
LOCAL_ONLY = re.compile(r"^(savant_|kbo$)")
# 화면에 나갈 글(metrics.json · analyses.json)에 있으면 안 되는 말
BAD_TEXT = re.compile(r"로컬|공개판|MyKBO|pipeline/|docs/|\.sql|[A-Za-z]:[/\\]|/Users/|/home/")


def requires_local(raw: dict) -> bool:
    return any(LOCAL_ONLY.match(r) for r in raw.get("requires", []))


def local_only_names() -> tuple[set[str], set[str]]:
    """정의 파일에서 로컬 전용 지표·분석의 id 와 칸 이름을 모은다."""
    ids: set[str] = set()
    columns: set[str] = set()
    for folder in ("metrics", "analyses"):
        for path in (PIPELINE_DIR / folder).glob("*.json"):
            raw = json.loads(path.read_text(encoding="utf-8"))
            if requires_local(raw):
                ids.add(raw["id"])
                columns |= {o["key"] for o in raw.get("outputs", [])}
            else:
                columns |= {c["key"] for c in raw.get("columns", []) if requires_local(c)}
    return ids, columns


def texts(node: object) -> list[str]:
    if isinstance(node, str):
        return [node]
    if isinstance(node, dict):
        return [t for v in node.values() for t in texts(v)]
    if isinstance(node, list):
        return [t for v in node for t in texts(v)]
    return []


def collect(problems: list[str]) -> list[tuple[Path, str, str]]:
    """(원본, 묶음 안 경로, 라이선스) 목록. 문제가 있으면 problems 에 적는다."""
    files: list[tuple[Path, str, str]] = []

    def add(src: Path, rel: str, licence: str) -> None:
        if src.is_file():
            files.append((src, rel, licence))
        else:
            problems.append(f"없는 파일: {rel}")

    for name in fetch_lahman.APP_FILES:
        add(DATA_DIR / "lahman" / name, f"data/lahman/{name}", LAHMAN)
    for readme in sorted((DATA_DIR / "lahman").glob("readme*.txt")):   # SABR 저작권·라이선스 고지 원문
        add(readme, f"data/lahman/{readme.name}", LAHMAN)

    for name, licence in TOP_FILES.items():
        add(PUBLIC_DIR / name, f"data/derived-public/{name}", licence)

    # 지표·분석은 목록 파일(json)이 가리키는 CSV 만
    for folder, manifest in (("custom", "metrics.json"), ("analysis", "analyses.json")):
        path = PUBLIC_DIR / folder / manifest
        if not path.is_file():
            problems.append(f"없는 파일: data/derived-public/{folder}/{manifest} — run.py --public 을 먼저 돌릴 것")
            continue
        add(path, f"data/derived-public/{folder}/{manifest}", LAHMAN if folder == "custom" else MIXED)
        for item in json.loads(path.read_text(encoding="utf-8")):
            if folder == "custom":
                names = [f"{item['id']}.csv", f"{item['id']}_career.csv"]
                licence = f"{LAHMAN} · Retrosheet 고지문" if item["id"].startswith(("pbp_", "war_pitching")) else LAHMAN
            else:
                names = [v["file"] for v in item["views"]] + [c["file"] for c in item.get("charts", [])]
                licence = MIXED
            for name in names:
                add(PUBLIC_DIR / folder / name, f"data/derived-public/{folder}/{name}", licence)

    for name in NPB_FILES:
        add(DATA_DIR / "npb" / name, f"data/npb/{name}", WIKI)
    for name in NPB_DERIVED:
        add(PUBLIC_DIR / "npb" / name, f"data/derived-public/npb/{name}", WIKI)
    return files


def app_reads() -> set[str]:
    """앱 코드(src/lib/lahman.ts)가 읽는 CSV 이름. 파일이 빠지면 앱은 멈추지 않고 그 칸만 조용히 숨긴다 → 여기서 잡는다."""
    code = (APP_DIR / "src" / "lib" / "lahman.ts").read_text(encoding="utf-8")
    return set(re.findall(r"""(?:csvPath|readOptionalCsv|postStore)\(\s*["']([A-Za-z]+\.csv)["']""", code))


def check(files: list[tuple[Path, str, str]], problems: list[str]) -> None:
    ids, columns = local_only_names()

    # 0. 앱이 읽는 Lahman 파일이 빠짐없이 들어 있다
    names = {Path(rel).name for _, rel, _ in files if rel.startswith("data/lahman/")}
    for name in sorted(app_reads() - names):
        problems.append(f"앱이 읽는데 묶음에 없는 파일: data/lahman/{name} — fetch_lahman.py 의 APP_FILES 에 넣을 것")

    # 1. 판 정보: 공개판이고 Savant·실측 수비를 쓰지 않았다
    for rel in ("edition.json", "npb/edition.json"):
        path = PUBLIC_DIR / rel
        if path.is_file():
            e = json.loads(path.read_text(encoding="utf-8"))
            if e.get("edition") != "public" or e.get("savant") or e.get("fielding") == "frv_2016":
                problems.append(f"{rel}: 공개판 출력이 아니다 {e}")

    # 2. 공개판 폴더에 모르는 파일이 없다 (옛 출력·잘못 들어간 파일)
    known = {src.resolve() for src, _, _ in files}
    for path in sorted(PUBLIC_DIR.rglob("*")):
        if path.is_file() and path.resolve() not in known:
            problems.append(f"목록에 없는 파일: {path.relative_to(APP_DIR).as_posix()}")

    # 3. 로컬 전용 지표·분석과 그 칸이 없다
    for src, rel, _ in files:
        if any(Path(rel).name in (f"{i}.csv", f"{i}_career.csv") or Path(rel).name.startswith(f"{i}__") for i in ids):
            problems.append(f"로컬 전용 자료의 결과: {rel}")
        if src.suffix == ".csv" and rel.startswith("data/derived-public/"):
            with src.open(encoding="utf-8-sig", newline="") as f:
                header = set(next(csv.reader(f), []))
            if header & columns:
                problems.append(f"로컬 전용 칸이 있다: {rel} {sorted(header & columns)}")

    # 4. 화면에 나갈 글에 로컬 전용 이야기나 내 PC 경로가 없다
    for rel in ("custom/metrics.json", "analysis/analyses.json"):
        path = PUBLIC_DIR / rel
        if path.is_file():
            for t in texts(json.loads(path.read_text(encoding="utf-8"))):
                if BAD_TEXT.search(t):
                    problems.append(f"{rel}: 공개판에 맞지 않는 글 — …{t[max(0, BAD_TEXT.search(t).start() - 30):][:90]}…")

    # 5. 계산 결과가 원본보다 새것이다 (원본만 갱신하고 공개판을 다시 돌리지 않은 경우를 잡는다)
    for source, result, how in (
        ([DATA_DIR / "lahman" / n for n in fetch_lahman.APP_FILES], PUBLIC_DIR / "edition.json", "run.py --public"),
        ([DATA_DIR / "npb" / n for n in NPB_FILES], PUBLIC_DIR / "npb" / "edition.json", "run.py --league npb --public"),
    ):
        source = [p for p in source if p.is_file()]
        if source and result.is_file() and max(p.stat().st_mtime for p in source) > result.stat().st_mtime:
            problems.append(f"{result.relative_to(APP_DIR).as_posix()} 가 원본보다 오래됐다 — {how} 을 다시 돌릴 것")


LICENSES = """# 자료 출처와 라이선스

이 묶음의 표를 쓰거나 다시 나눌 때는 아래 조건을 따른다. 파일마다 어느 조건인지는 `MANIFEST.json`에 있다.

## MLB 기록 — `data/lahman`, `data/derived-public` (아래에 따로 적은 것은 제외)

Lahman Baseball Database 1871–2025, © SABR. <https://sabr.org/lahman-database/>
[CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/)

**바꾼 점**: `data/lahman`은 원본 그대로다. `data/derived-public`의 OPS+·wOBA·wRC+·ERA+·FIP·WAR 등은 이 프로젝트가 계산한 값이고 같은 조건(CC BY-SA 3.0)으로 나눈다.

## 타석 기록·스플릿 — `splits_*.csv`, `custom/pbp_*.csv`, `custom/war_pitching*.csv`의 구원 레버리지, 분석 일부

> The information used here was obtained free of charge from and is copyrighted by Retrosheet. Interested parties may contact Retrosheet at www.retrosheet.org.

스플릿은 Chadwick Baseball Bureau retrosplits에서 만들었다. <https://github.com/chadwickbureau/retrosplits>, [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/)

**바꾼 점**: 경기·타석 단위 기록을 선수별 통산 합계와 지표로 줄였다.

## 분석 표 — `data/derived-public/analysis`

위 자료와 영어 위키백과의 목록 두 개를 합쳐 계산했다. [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)

- [List of Major League Baseball career WAR leaders](https://en.wikipedia.org/wiki/List_of_Major_League_Baseball_career_WAR_leaders) — WAR 대조
- [Submarine (baseball)](https://en.wikipedia.org/wiki/Submarine_(baseball)) — 언더핸드 투수 명단

## NPB 기록 — `data/npb`, `data/derived-public/npb`

일본어 위키백과의 선수 문서와 연도별 문서. <https://ja.wikipedia.org/>, [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/deed.ja)

**바꾼 점**: 연도별 성적표를 CSV로 옮기고 이름을 한글로 적었으며 OPS+·ERA+ 등을 계산했다.
선수마다 옮겨 온 문서의 판 번호가 `data/npb/People.csv`의 `wikiRev`에 있다(`https://ja.wikipedia.org/w/index.php?oldid=<번호>`).

## 리그 사이 선수 연결 — `kbo_links.csv`, `data/npb/People.csv`의 ID 칸

[Wikidata](https://www.wikidata.org/), CC0
"""


def pack(files: list[tuple[Path, str, str]]) -> None:
    tmp = OUT_DIR.with_name(OUT_DIR.name + ".tmp")
    if tmp.exists():
        shutil.rmtree(tmp)
    entries = []
    for src, rel, licence in files:
        target = tmp / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, target)      # data/lahman 은 연결 폴더일 수 있다 → 실제 파일로 복사한다
        entries.append({"file": rel, "bytes": target.stat().st_size,
                        "sha256": hashlib.sha256(target.read_bytes()).hexdigest(), "license": licence})
    (tmp / "DATA-LICENSES.md").write_text(LICENSES, encoding="utf-8", newline="\n")
    (tmp / "MANIFEST.json").write_text(json.dumps(
        {"packed": date.today().isoformat(), "files": entries}, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")

    # 이 스크립트가 만든 폴더일 때만 지우고 바꾼다
    if OUT_DIR.exists():
        if not (OUT_DIR / "MANIFEST.json").is_file():
            raise SystemExit(f"{OUT_DIR} 에 MANIFEST.json 이 없다 — 이 스크립트가 만든 폴더가 아니라서 지우지 않는다")
        shutil.rmtree(OUT_DIR)
    tmp.rename(OUT_DIR)


def main() -> int:
    parser = argparse.ArgumentParser(description="공개판 자료 묶음 만들기")
    parser.add_argument("--check", action="store_true", help="검사만 하고 쓰지 않는다")
    args = parser.parse_args()

    problems: list[str] = []
    files = collect(problems)
    check(files, problems)
    if problems:
        print(f"✗ 공개판 자료 검사 실패 {len(problems)}건 — 묶음을 만들지 않았다")
        for p in problems[:40]:
            print("  -", p)
        return 1

    by_folder: dict[str, list[int]] = {}
    for src, rel, _ in files:
        by_folder.setdefault("/".join(rel.split("/")[:2]), []).append(src.stat().st_size)
    print(f"✓ 공개판 자료 검사 통과 — {len(files)}개 파일, {sum(map(sum, by_folder.values())) / 2**20:.1f}MB")
    for folder, sizes in by_folder.items():
        print(f"  {folder:<22} {len(sizes):>4}개  {sum(sizes) / 2**20:6.1f}MB")
    if args.check:
        return 0
    pack(files)
    print(f"→ {OUT_DIR.relative_to(APP_DIR).as_posix()}/  (DATA-LICENSES.md · MANIFEST.json 포함)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
