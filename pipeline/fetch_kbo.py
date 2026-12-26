"""KBO 선수 기록 수집 — MyKBO Stats (네트워크 단계, 로컬 열람판 전용).

    pipeline/.venv/Scripts/python -I pipeline/fetch_kbo.py                 # 아직 안 받은 선수 페이지만
    pipeline/.venv/Scripts/python -I pipeline/fetch_kbo.py --limit 5       # 시험으로 5쪽만
    pipeline/.venv/Scripts/python -I pipeline/fetch_kbo.py --refresh-year 2026   # 그 시즌에 뛴 선수 페이지만 다시
    pipeline/.venv/Scripts/python -I pipeline/fetch_kbo.py --players 1952  # 이 선수(MyKBO ID) 페이지만 다시 (쉼표로 여럿)
    pipeline/.venv/Scripts/python -I pipeline/fetch_kbo.py --sitemap       # 사이트맵을 다시 받아 새 선수 찾기
    pipeline/.venv/Scripts/python -I pipeline/fetch_kbo.py --teams         # 구단 시즌 성적 쪽(현 10개 구단 × 2014–)
    pipeline/.venv/Scripts/python -I pipeline/fetch_kbo.py --splits        # 구장별·구단 홈/원정별 합계 쪽(2014–, 26쪽)

이용 조건 (docs/kbo-data.md, 2026-12-14 확인):
  MyKBO Stats 약관은 자동 도구(AI 에이전트 포함) 접근을 '본인의 개인적·비상업 용도'에 한해 허용한다.
  다른 사람을 위한 웹사이트·앱·서비스 구동, 재배포용 수집은 금지 → 받은 원본과 그 파생값은
  **커밋하지 않고(data/raw 는 git 제외) 로컬 열람판에서만** 쓴다. 공개판(BASEBALL_EDITION=public)은 읽지 않는다.
  robots.txt Crawl-delay 5초를 지킨다. 받은 페이지는 캐시해 다시 받지 않는다.

받는 것: 선수 페이지(/players/<id>) HTML 원본 → data/raw/mykbo/players/<id>.html.gz
  선수 ID는 사이트맵 기준 1..3105 (901 없음). 없는 ID(404)는 missing.txt 에 적어 다시 묻지 않는다.
  사이트맵 밖 ID(3106~)는 404가 아니라 홈 화면(200)으로 돌아온다(2026-12-14 확인) → 사이트맵이 선수 목록의 기준이다
해석은 계산 단계(kbo.py)가 한다 — 여기서는 받기만 한다.

구단 시즌 성적(--teams): /teams/<현 구단 ID>/<연도> → data/raw/mykbo/teams/<id>-<연도>.html.gz
  선수 페이지는 트레이드 시즌을 마지막 팀 한 행으로 싣기 때문에 선수 합으로 낸 팀 승패가 틀린다(2021 LG 66–56, 공식 72–58–14).
  구단 쪽의 'Record 72W 58L 14D'를 팀 승·패·무로 쓴다. 옛 구단 ID(넥센 8 등)는 기록 없는 '역대 구단' 쪽이라
  현 구단 ID의 연도 선택(2014–)으로 받는다. 연도 목록은 현 시즌 쪽의 선택 상자에서 읽는다.
  넥센(2014–18)·SK(2014–20) 시즌은 현 구단 쪽에도 성적이 없다 → 시즌 상대 전적표 /stats/matrix/<연도>도 받는다
  → data/raw/mykbo/matrix/<연도>.html.gz (kbo.py가 구단 쪽 성적과 모두 맞는 시즌에서만 빈 팀을 채운다)

구장별·구단별 나눔 합계(--splits): /stats/park_splits/<연도> · /stats/team_splits/<연도>
  → data/raw/mykbo/splits/park-<연도>.html.gz · team-<연도>.html.gz (2026-12-25 추가)
  팀 득점·실점(선수 합과 달리 이적의 영향이 없다)과 홈/원정, 구장별 득점·안타·홈런이 있다. 해석은 kbo_splits.py

    pipeline/.venv/Scripts/python -I pipeline/fetch_kbo.py --links        # Wikidata 연결표만 (질의 1회)

Wikidata(CC0): KBO 선수 ID(P4370 타자·P4371 투수) ↔ bbref ID(P1825 메이저·P1826 마이너·해외)
  → data/raw/wikidata/kbo_links.json (응답 원본)
  → pipeline/reference/kbo_wikidata_links.csv (bbref 메이저리그 ID가 있는 행만 — CC0라 저장소에 둔다)
  MLB↔KBO 선수 연결에 쓴다(kbo.py, run.py). 공개판도 이 표로 MLB 선수 페이지에 KBO 공식 기록실 링크를 단다.
"""

from __future__ import annotations

import argparse
import gzip
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)

APP_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = APP_DIR / "data" / "raw" / "mykbo"
PLAYER_DIR = RAW_DIR / "players"
TEAM_DIR = RAW_DIR / "teams"
MATRIX_DIR = RAW_DIR / "matrix"
SPLIT_DIR = RAW_DIR / "splits"
# 현 구단 MyKBO ID (두산·롯데·삼성·한화·KIA·LG·NC·KT·키움·SSG)
CURRENT_TEAM_IDS = (1, 2, 3, 4, 5, 6, 9, 22, 23, 24)
MISSING_FILE = RAW_DIR / "missing.txt"
SITEMAP_FILE = RAW_DIR / "sitemap1.xml.gz"

BASE = "https://mykbostats.com"
SITEMAP_URL = f"{BASE}/sitemaps/sitemap1.xml.gz"
# 사용자 정보가 담긴 헤더는 보내지 않는다(일반 User-Agent)
USER_AGENT = "Mozilla/5.0 (baseball-stats-pipeline; personal research)"
CRAWL_DELAY = 5.0  # robots.txt Crawl-delay


def fetch(url: str, tries: int = 4) -> bytes | None:
    """본문을 돌려준다. 404면 None. 일시 오류는 물러났다가 다시"""
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=60) as res:
                return res.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            if e.code in (429, 500, 502, 503, 504) and attempt < tries - 1:
                wait = 60 * (attempt + 1)
                print(f"  HTTP {e.code} — {wait}초 쉬고 다시")
                time.sleep(wait)
                continue
            raise
        except OSError:
            if attempt == tries - 1:
                raise
            time.sleep(10 * (attempt + 1))
    raise AssertionError("unreachable")


WIKIDATA_FILE = APP_DIR / "data" / "raw" / "wikidata" / "kbo_links.json"
REFERENCE_FILE = APP_DIR / "pipeline" / "reference" / "kbo_wikidata_links.csv"
WIKIDATA_URL = "https://query.wikidata.org/sparql"
# KBO ID가 있는 모든 인물 + 있으면 bbref ID·생년월일·이름(한국어·영어)
WIKIDATA_QUERY = """
SELECT ?item ?kboHitter ?kboPitcher ?bbref ?bbrefMinor ?birth ?ko ?en WHERE {
  { ?item wdt:P4370 ?kboHitter } UNION { ?item wdt:P4371 ?kboPitcher }
  OPTIONAL { ?item wdt:P1825 ?bbref }
  OPTIONAL { ?item wdt:P1826 ?bbrefMinor }
  OPTIONAL { ?item wdt:P569 ?birth }
  OPTIONAL { ?item rdfs:label ?ko FILTER(LANG(?ko) = "ko") }
  OPTIONAL { ?item rdfs:label ?en FILTER(LANG(?en) = "en") }
}"""


def fetch_links() -> int:
    import urllib.parse

    url = WIKIDATA_URL + "?" + urllib.parse.urlencode({"query": WIKIDATA_QUERY, "format": "json"})
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/sparql-results+json"})
    with urllib.request.urlopen(req, timeout=120) as res:
        body = res.read()
    WIKIDATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    WIKIDATA_FILE.write_bytes(body)
    import json

    bindings = json.loads(body)["results"]["bindings"]
    print(f"Wikidata 응답 {len(bindings)}행 → {WIKIDATA_FILE.relative_to(APP_DIR).as_posix()}")

    # 저장소용 연결표: (KBO ID, 역할) ↔ bbref 메이저리그 ID. 한 KBO ID에 bbref ID가 둘 이상이면(데이터 오류) 뺀다
    rows: dict[tuple[str, str], set[str]] = {}
    qid: dict[tuple[str, str], str] = {}
    for b in bindings:
        if "bbref" not in b:
            continue
        bbref = b["bbref"]["value"].split("/")[-1]
        for key, role in (("kboHitter", "hitter"), ("kboPitcher", "pitcher")):
            if key in b:
                k = (b[key]["value"], role)
                rows.setdefault(k, set()).add(bbref)
                qid[k] = b["item"]["value"].rsplit("/", 1)[-1]
    out = REFERENCE_FILE
    with out.open("w", encoding="utf-8", newline="") as f:
        f.write("kboID,kboRole,bbrefID,wikidata\n")
        kept = 0
        for (kbo_id, role), ids in sorted(rows.items()):
            if len(ids) == 1:
                f.write(f"{kbo_id},{role},{next(iter(ids))},{qid[(kbo_id, role)]}\n")
                kept += 1
    dropped = len(rows) - kept
    print(f"연결표 {kept}행 → {out.relative_to(APP_DIR).as_posix()}" + (f" (bbref ID가 여럿인 {dropped}행 제외)" if dropped else ""))
    return 0


def player_ids_from_sitemap() -> list[int]:
    text = gzip.decompress(SITEMAP_FILE.read_bytes()).decode("utf-8")
    ids = {int(m) for m in re.findall(r"<loc>https://mykbostats\.com/players/(\d+)", text)}
    return sorted(ids)


def load_missing() -> set[int]:
    if not MISSING_FILE.exists():
        return set()
    return {int(x) for x in MISSING_FILE.read_text(encoding="utf-8").split() if x.strip()}


def player_path(pid: int) -> Path:
    return PLAYER_DIR / f"{pid}.html.gz"


def players_in_year(year: int) -> list[int]:
    """이미 받은 페이지 중 그 시즌 기록 행이 있는 선수 (시즌 갱신용)"""
    out = []
    pat = re.compile(rf"<td[^>]*>\s*{year}\s*</td>")
    for p in sorted(PLAYER_DIR.glob("*.html.gz")):
        html = gzip.decompress(p.read_bytes()).decode("utf-8", "replace")
        if pat.search(html):
            out.append(int(p.name.split(".")[0]))
    return out


def team_years(page: bytes) -> tuple[int | None, list[int]]:
    """구단 쪽 → (선택된 연도, 선택 상자의 연도 목록)"""
    html = page.decode("utf-8", "replace")
    box = re.search(r'<select id="team_year".*?</select>', html, re.S)
    if not box:
        return None, []
    years = [int(y) for y in re.findall(r'<option value="(\d{4})"', box.group(0))]
    sel = re.search(r'<option value="(\d{4})" selected', box.group(0))
    return (int(sel.group(1)) if sel else None), years


def fetch_teams(refresh_latest: bool) -> int:
    """현 구단 10곳의 시즌 쪽을 받는다. 받은 쪽은 다시 받지 않는다(최신 시즌은 --refresh-latest 로)"""
    TEAM_DIR.mkdir(parents=True, exist_ok=True)
    first = True
    got = 0
    for tid in CURRENT_TEAM_IDS:
        cached = sorted(TEAM_DIR.glob(f"{tid}-*.html.gz"))
        if cached and not refresh_latest:
            # 받아 둔 최신 쪽의 연도 목록을 쓴다(새 시즌을 찾으려면 --refresh-latest)
            newest = max(cached, key=lambda x: int(x.name.split(".")[0].split("-")[1]))
            latest, years = team_years(gzip.decompress(newest.read_bytes()))
        else:
            if not first:
                time.sleep(CRAWL_DELAY)
            first = False
            body = fetch(f"{BASE}/teams/{tid}")
            if body is None:
                print(f"  구단 {tid}: 없음(404)")
                continue
            latest, years = team_years(body)
            if latest is None or not years:
                raise SystemExit(f"구단 {tid} 쪽에서 연도 선택 상자를 찾지 못했다 — 화면 구조가 바뀌었는지 볼 것")
            (TEAM_DIR / f"{tid}-{latest}.html.gz").write_bytes(gzip.compress(body))
            got += 1
        for year in years:
            path = TEAM_DIR / f"{tid}-{year}.html.gz"
            if path.exists():
                continue
            if not first:
                time.sleep(CRAWL_DELAY)
            first = False
            page = fetch(f"{BASE}/teams/{tid}/{year}")
            if page is None:
                print(f"  구단 {tid} {year}: 없음(404)")
                continue
            sel, _ = team_years(page)
            if sel != year:
                raise SystemExit(f"구단 {tid} {year} 요청에 {sel} 시즌 쪽이 왔다 — 주소 규칙이 바뀌었는지 볼 것")
            path.write_bytes(gzip.compress(page))
            got += 1
        print(f"  구단 {tid}: {min(years)}–{max(years)} ({len(years)}시즌)")
    print(f"구단 시즌 쪽 {got}개 새로 받음 → {TEAM_DIR.relative_to(APP_DIR).as_posix()}")

    # 시즌 상대 전적표 — 연도 목록은 현 시즌 쪽의 선택 상자에서
    MATRIX_DIR.mkdir(parents=True, exist_ok=True)
    cached = sorted(MATRIX_DIR.glob("*.html.gz"), key=lambda x: int(x.name.split(".")[0]))
    n = 0
    if cached and not refresh_latest:
        body = gzip.decompress(cached[-1].read_bytes())
    else:
        if got:
            time.sleep(CRAWL_DELAY)
        body = fetch(f"{BASE}/stats/matrix")
        if body is None:
            raise SystemExit("상대 전적표 쪽이 없다(404) — 주소가 바뀌었는지 볼 것")
        got += 1
    box = re.search(r'<select id="stats_year".*?</select>', body.decode("utf-8", "replace"), re.S)
    if not box:
        raise SystemExit("상대 전적표 쪽에서 연도 선택 상자를 찾지 못했다")
    years = [int(y) for y in re.findall(r'<option value="(\d{4})"', box.group(0))]
    latest = int(re.search(r'<option value="(\d{4})" selected', box.group(0)).group(1))
    if refresh_latest or not (MATRIX_DIR / f"{latest}.html.gz").exists():
        (MATRIX_DIR / f"{latest}.html.gz").write_bytes(gzip.compress(body))
        n += 1
    for year in years:
        path = MATRIX_DIR / f"{year}.html.gz"
        if path.exists():
            continue
        time.sleep(CRAWL_DELAY)
        page = fetch(f"{BASE}/stats/matrix/{year}")
        if page is None:
            print(f"  상대 전적표 {year}: 없음(404)")
            continue
        sel = re.search(r'<option value="(\d{4})" selected', page.decode("utf-8", "replace"))
        if not sel or int(sel.group(1)) != year:
            raise SystemExit(f"상대 전적표 {year} 요청에 다른 시즌 쪽이 왔다 — 주소 규칙이 바뀌었는지 볼 것")
        path.write_bytes(gzip.compress(page))
        n += 1
    print(f"상대 전적표 {n}개 새로 받음 ({min(years)}–{max(years)}) → {MATRIX_DIR.relative_to(APP_DIR).as_posix()}")
    return 0


def fetch_splits(refresh_latest: bool) -> int:
    """구장별(park)·구단별(team) 나눔 합계 쪽. 연도 목록은 화면의 선택 상자에서 읽는다"""
    SPLIT_DIR.mkdir(parents=True, exist_ok=True)
    got = 0

    def get(url: str) -> bytes:
        nonlocal got
        if got:
            time.sleep(CRAWL_DELAY)
        body = fetch(url)
        if body is None:
            raise SystemExit(f"{url}: 없음(404) — 주소가 바뀌었는지 볼 것")
        got += 1
        return body

    def selected(body: bytes) -> tuple[int | None, list[int]]:
        text = body.decode("utf-8", "replace")
        years = [int(y) for y in re.findall(r'<option[^>]*value="(\d{4})"', text)]
        sel = re.search(r'<option selected[^>]*value="(\d{4})"|<option value="(\d{4})" selected', text)
        return (int(sel.group(1) or sel.group(2)) if sel else None), years

    for kind in ("park", "team"):
        cached = sorted(SPLIT_DIR.glob(f"{kind}-*.html.gz"))
        if cached and not refresh_latest:
            body = gzip.decompress(cached[-1].read_bytes())
        else:
            body = get(f"{BASE}/stats/{kind}_splits")
        latest, years = selected(body)
        if latest is None or not years:
            raise SystemExit(f"{kind}_splits 쪽에서 연도 선택 상자를 찾지 못했다 — 화면 구조가 바뀌었는지 볼 것")
        if refresh_latest or not (SPLIT_DIR / f"{kind}-{latest}.html.gz").exists():
            (SPLIT_DIR / f"{kind}-{latest}.html.gz").write_bytes(gzip.compress(body))
        for year in years:
            path = SPLIT_DIR / f"{kind}-{year}.html.gz"
            if path.exists():
                continue
            page = get(f"{BASE}/stats/{kind}_splits/{year}")
            if selected(page)[0] != year:
                raise SystemExit(f"{kind}_splits {year} 요청에 다른 시즌 쪽이 왔다 — 주소 규칙이 바뀌었는지 볼 것")
            path.write_bytes(gzip.compress(page))
        print(f"  {kind}: {min(years)}–{max(years)}")
    print(f"나눔 합계 쪽 {got}개 새로 받음 → {SPLIT_DIR.relative_to(APP_DIR).as_posix()}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--limit", type=int, default=0, help="이번에 받을 최대 쪽 수 (시험용)")
    ap.add_argument("--sitemap", action="store_true", help="사이트맵을 다시 받는다")
    ap.add_argument("--refresh-year", type=int, default=0, help="그 시즌 기록이 있는 선수 페이지를 다시 받는다")
    ap.add_argument("--players", default="", help="이 선수(MyKBO ID, 쉼표로 여럿) 페이지만 다시 받는다")
    ap.add_argument("--links", action="store_true", help="Wikidata 연결표(KBO ID ↔ bbref ID)만 받는다")
    ap.add_argument("--teams", action="store_true", help="구단 시즌 성적 쪽·시즌 상대 전적표만 받는다(현 10개 구단 × 2014–)")
    ap.add_argument("--splits", action="store_true", help="구장별·구단 홈/원정별 합계 쪽만 받는다(2014–)")
    ap.add_argument("--refresh-latest", action="store_true", help="--teams·--splits 와 함께: 최신 시즌 쪽을 다시 받는다")
    args = ap.parse_args()
    if args.links:
        return fetch_links()
    if args.teams:
        return fetch_teams(args.refresh_latest)
    if args.splits:
        return fetch_splits(args.refresh_latest)

    PLAYER_DIR.mkdir(parents=True, exist_ok=True)
    if args.sitemap or not SITEMAP_FILE.exists():
        body = fetch(SITEMAP_URL)
        if body is None:
            print("사이트맵을 받지 못했다", file=sys.stderr)
            return 1
        SITEMAP_FILE.write_bytes(body)
        time.sleep(CRAWL_DELAY)

    ids = player_ids_from_sitemap()
    missing = load_missing()
    if args.players:
        todo = [int(x) for x in args.players.split(",")]
        print(f"지정한 선수 {len(todo)}명 다시 받기")
    elif args.refresh_year:
        todo = players_in_year(args.refresh_year)
        print(f"{args.refresh_year} 시즌 선수 {len(todo)}명 다시 받기")
    else:
        todo = [i for i in ids if i not in missing and not player_path(i).exists()]
        print(f"사이트맵 선수 {len(ids)}명 · 받은 {len(ids) - len(todo) - len(missing & set(ids))} · 없음 {len(missing)} · 남은 {len(todo)}")
    if args.limit:
        todo = todo[: args.limit]
    if todo:
        print(f"예상 시간 약 {len(todo) * (CRAWL_DELAY + 0.7) / 60:.0f}분 (요청 간격 {CRAWL_DELAY:.0f}초)")

    started = time.time()
    for n, pid in enumerate(todo, 1):
        body = fetch(f"{BASE}/players/{pid}")
        if body is None:
            missing.add(pid)
            MISSING_FILE.write_text("\n".join(str(x) for x in sorted(missing)) + "\n", encoding="utf-8")
            print(f"  {pid}: 없음(404)")
        else:
            tmp = player_path(pid).with_suffix(".tmp")
            tmp.write_bytes(gzip.compress(body))
            tmp.replace(player_path(pid))
        if n % 50 == 0 or n == len(todo):
            el = time.time() - started
            print(f"  {n}/{len(todo)} ({el / 60:.1f}분, 남은 약 {(len(todo) - n) * el / n / 60:.0f}분)")
        if n < len(todo):
            time.sleep(CRAWL_DELAY)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
