"""NPB 선수 기록 수집 — 일본어 위키백과 + Wikidata (네트워크 단계).

    pipeline/.venv/Scripts/python -I pipeline/fetch_npb.py --links     # Wikidata 연결표 (질의 1회)
    pipeline/.venv/Scripts/python -I pipeline/fetch_npb.py --embedded  # 성적 표가 있는 문서 목록 (요청 약 30회)
    pipeline/.venv/Scripts/python -I pipeline/fetch_npb.py             # 아직 안 받은 선수 문서만 (처음이면 약 175묶음, 20분)
    pipeline/.venv/Scripts/python -I pipeline/fetch_npb.py --limit 2   # 시험으로 2묶음(100개)만
    pipeline/.venv/Scripts/python -I pipeline/fetch_npb.py --refresh   # 판 번호를 대조해 바뀐 문서만 다시
    pipeline/.venv/Scripts/python -I pipeline/fetch_npb.py --seasons   # 연도 문서와 순위표 틀 (요청 10회 안팎)

이용 조건 (docs/npb.md):
  일본어 위키백과 본문은 CC BY-SA 4.0 — 출처를 밝히고 같은 조건으로 재배포할 수 있다. Wikidata는 CC0.
  화면을 긁지 않고 MediaWiki API로 원문을 50개씩 받는다. 한 번에 한 요청, 묶음 사이 5초, maxlag로 서버가 바쁘면 물러난다.
  문서마다 판 번호(revid)를 함께 남긴다 — 출처 표시와 재현에 쓴다.

받는 것 (모두 git 제외)
  data/raw/wikidata/npb_links.json        질의 응답 원본
  data/raw/jawiki/shards/<번호>.jsonl.gz   한 줄에 문서 하나 {title, requested, pageid, revid, timestamp, text}
                                          같은 문서가 여러 묶음에 있으면 번호가 큰 묶음이 최신이다
  data/raw/jawiki/missing.txt             문서가 없는 이름
  data/raw/jawiki/embedded.txt            성적 표 틀을 쓰는 문서 이름
  data/raw/jawiki/seasons.jsonl.gz        '<연도>年の日本プロ野球' 문서와 거기서 부르는 순위표 틀 (팀 승패·개인 타이틀 대조용)
해석은 계산 단계(npb.py)가 한다 — 여기서는 받기만 한다.
"""

from __future__ import annotations

import argparse
import gzip
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)

APP_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = APP_DIR / "data" / "raw" / "jawiki"
SHARD_DIR = RAW_DIR / "shards"
MISSING_FILE = RAW_DIR / "missing.txt"
EMBEDDED_FILE = RAW_DIR / "embedded.txt"
WIKIDATA_FILE = APP_DIR / "data" / "raw" / "wikidata" / "npb_links.json"

API = "https://ja.wikipedia.org/w/api.php"
WIKIDATA_URL = "https://query.wikidata.org/sparql"
# 사용자 정보가 담긴 헤더는 보내지 않는다(일반 이름)
USER_AGENT = "Mozilla/5.0 (baseball-stats-pipeline; personal research)"
BATCH = 50       # API가 한 번에 받는 문서 수 상한
DELAY = 5.0

# NPB 선수 ID(P4260)가 있는 인물 + 일본어 문서 이름 + 다른 리그 ID + 생년월일·투타·키·몸무게는 문서에서 읽는다
WIKIDATA_QUERY = """
SELECT ?item ?npb ?title ?bbref ?bbrefMinor ?kboHitter ?kboPitcher ?birth ?death ?ja ?en ?ko WHERE {
  ?item wdt:P4260 ?npb .
  OPTIONAL { ?article schema:about ?item ; schema:isPartOf <https://ja.wikipedia.org/> ; schema:name ?title }
  OPTIONAL { ?item wdt:P1825 ?bbref }
  OPTIONAL { ?item wdt:P1826 ?bbrefMinor }
  OPTIONAL { ?item wdt:P4370 ?kboHitter }
  OPTIONAL { ?item wdt:P4371 ?kboPitcher }
  OPTIONAL { ?item wdt:P569 ?birth }
  OPTIONAL { ?item wdt:P570 ?death }
  OPTIONAL { ?item rdfs:label ?ja FILTER(LANG(?ja) = "ja") }
  OPTIONAL { ?item rdfs:label ?en FILTER(LANG(?en) = "en") }
  OPTIONAL { ?item rdfs:label ?ko FILTER(LANG(?ko) = "ko") }
}"""


def request(url: str, data: bytes | None = None, accept: str = "application/json", tries: int = 5) -> bytes:
    """본문을 돌려준다. 바쁘다는 응답(429·5xx)이면 Retry-After만큼, 없으면 점점 길게 쉬고 다시"""
    headers = {"User-Agent": USER_AGENT, "Accept": accept, "Accept-Encoding": "gzip"}
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=headers), timeout=180) as res:
                body = res.read()
                return gzip.decompress(body) if res.headers.get("Content-Encoding") == "gzip" else body
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503, 504) or attempt == tries - 1:
                raise
            retry = e.headers.get("Retry-After") or ""
            wait = int(retry) if retry.isdigit() else 30 * (attempt + 1)
            print(f"  HTTP {e.code} — {wait}초 쉬고 다시")
        except OSError as e:
            if attempt == tries - 1:
                raise
            wait = 10 * (attempt + 1)
            print(f"  연결 오류({e}) — {wait}초 쉬고 다시")
        time.sleep(wait)
    raise AssertionError("unreachable")


def fetch_links() -> int:
    url = WIKIDATA_URL + "?" + urllib.parse.urlencode({"query": WIKIDATA_QUERY, "format": "json"})
    body = request(url, accept="application/sparql-results+json")
    bindings = json.loads(body)["results"]["bindings"]
    WIKIDATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    WIKIDATA_FILE.write_bytes(body)
    people = {b["item"]["value"] for b in bindings}
    titled = {b["title"]["value"] for b in bindings if "title" in b}
    print(f"Wikidata 응답 {len(bindings)}행: 인물 {len(people)}명, 일본어 문서 {len(titled)}개 "
          f"→ {WIKIDATA_FILE.relative_to(APP_DIR).as_posix()}")
    return 0


def wanted_titles() -> list[str]:
    bindings = json.loads(WIKIDATA_FILE.read_text(encoding="utf-8"))["results"]["bindings"]
    known = {b["title"]["value"] for b in bindings if "title" in b}
    # NPB ID가 없는 문서 가운데 한자·히라가나 이름만 더 받는다: 가타카나 이름 약 5,100개는 메이저리그 선수 문서이고,
    # NPB에서 뛴 외국인은 이미 ID가 있다. 빠진 것은 1950년대까지의 일본인 선수다(NPB 행이 있는지는 npb.py가 가린다)
    extra = set(EMBEDDED_FILE.read_text(encoding="utf-8").splitlines()) - known if EMBEDDED_FILE.exists() else set()
    extra = {t for t in extra if re.search(r"[一-鿿ぁ-ゖ々]", re.sub(r"[（(].*", "", t))}
    return sorted(known) + sorted(extra)


def fetch_embedded() -> int:
    """성적 표 틀을 쓰는 문서 이름 전부. Wikidata에 NPB ID가 없는 선수를 찾는 데 쓴다"""
    names: set[str] = set()
    for template in ("Template:年度別打撃成績", "Template:投手成績"):
        cont: dict[str, str] = {}
        while True:
            body = json.loads(request(API, urllib.parse.urlencode({
                "action": "query", "format": "json", "formatversion": "2", "maxlag": "5", "list": "embeddedin",
                "eititle": template, "einamespace": "0", "eilimit": "500", **cont}).encode()))
            if body.get("error", {}).get("code") == "maxlag":
                time.sleep(15)
                continue
            names |= {p["title"] for p in body["query"]["embeddedin"]}
            if "continue" not in body:
                break
            cont = {k: str(v) for k, v in body["continue"].items()}
            time.sleep(DELAY)
        print(f"  {template}: 누적 {len(names)}개")
    EMBEDDED_FILE.write_text("\n".join(sorted(names)) + "\n", encoding="utf-8")
    return 0


def shards() -> list[Path]:
    return sorted(SHARD_DIR.glob("*.jsonl.gz"))


def cached_revisions() -> dict[str, int]:
    """요청한 문서 이름 → 받아 둔 판 번호 (나중 묶음이 이긴다)"""
    out: dict[str, int] = {}
    for path in shards():
        with gzip.open(path, "rt", encoding="utf-8") as f:
            for line in f:
                d = json.loads(line)
                out[d["requested"]] = d["revid"]
    return out


def api_query(params: dict[str, str]) -> dict:
    """이어받기(continue)까지 합쳐 pages를 돌려준다. 서버가 밀려 있으면(maxlag) 기다린다"""
    base = {"action": "query", "format": "json", "formatversion": "2", "maxlag": "5", **params}
    merged: dict = {"pages": {}, "normalized": [], "redirects": []}
    cont: dict[str, str] = {}
    while True:
        body = json.loads(request(API, urllib.parse.urlencode({**base, **cont}).encode()))
        if body.get("error", {}).get("code") == "maxlag":
            print("  서버가 밀려 있음(maxlag) — 15초 쉬고 다시")
            time.sleep(15)
            continue
        if "error" in body:
            raise RuntimeError(f"API 오류: {body['error']}")
        q = body.get("query", {})
        merged["normalized"] += q.get("normalized", [])
        merged["redirects"] += q.get("redirects", [])
        for page in q.get("pages", []):
            old = merged["pages"].get(page["title"])
            # 응답이 커서 나뉘면 앞 응답에는 본문이 없는 문서가 섞인다 → 본문이 있는 쪽을 남긴다
            if old is None or "revisions" in page:
                merged["pages"][page["title"]] = page
        if "continue" not in body:
            return merged
        cont = {k: str(v) for k, v in body["continue"].items()}
        time.sleep(1)


def by_requested(result: dict, titles: list[str]) -> dict[str, dict]:
    """요청한 이름 → 문서. 이름 정규화와 넘겨주기(redirect)를 따라간다"""
    step = {r["from"]: r["to"] for r in result["normalized"]}
    redirect = {r["from"]: r["to"] for r in result["redirects"]}
    out = {}
    for t in titles:
        name = step.get(t, t)
        name = redirect.get(name, name)
        if name in result["pages"]:
            out[t] = result["pages"][name]
    return out


def fetch_pages(titles: list[str], limit: int | None) -> int:
    SHARD_DIR.mkdir(parents=True, exist_ok=True)
    batches = [titles[i:i + BATCH] for i in range(0, len(titles), BATCH)]
    if limit is not None:
        batches = batches[:limit]
    number = int(shards()[-1].name.split(".")[0]) if shards() else 0
    missing = set(MISSING_FILE.read_text(encoding="utf-8").splitlines()) if MISSING_FILE.exists() else set()
    got = 0
    for i, batch in enumerate(batches):
        if i:
            time.sleep(DELAY)
        result = api_query({"prop": "revisions", "rvprop": "ids|timestamp|content", "rvslots": "main",
                            "redirects": "1", "titles": "|".join(batch)})
        pages = by_requested(result, batch)
        rows = []
        for t in batch:
            page = pages.get(t)
            if page is None or page.get("missing") or "revisions" not in page:
                missing.add(t)
                continue
            rev = page["revisions"][0]
            rows.append({"title": page["title"], "requested": t, "pageid": page["pageid"], "revid": rev["revid"],
                         "timestamp": rev["timestamp"], "text": rev["slots"]["main"]["content"]})
        number += 1
        # 쓰다가 끊겨도 반쪽 묶음이 남지 않게 임시 이름으로 쓰고 바꾼다
        tmp = SHARD_DIR / f"{number:04d}.tmp"
        with gzip.open(tmp, "wt", encoding="utf-8") as f:
            for row in rows:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
        tmp.replace(SHARD_DIR / f"{number:04d}.jsonl.gz")
        got += len(rows)
        if i % 10 == 0 or i == len(batches) - 1:
            print(f"  {i + 1}/{len(batches)}묶음 · 문서 {got}개")
    MISSING_FILE.write_text("\n".join(sorted(missing)) + ("\n" if missing else ""), encoding="utf-8")
    print(f"받음 {got}개, 문서 없음 {len(missing)}개(누적)")
    return 0


FIRST_SEASON, LAST_SEASON = 1936, 2026


def fetch_seasons() -> int:
    """연도 문서와, 그 안에서 부르는 순위표·성적표 틀을 받아 파일 하나로 둔다"""
    rows: dict[str, dict] = {}

    def collect(titles: list[str]) -> None:
        for i in range(0, len(titles), BATCH):
            if rows:
                time.sleep(DELAY)
            batch = titles[i:i + BATCH]
            pages = by_requested(api_query({"prop": "revisions", "rvprop": "ids|timestamp|content", "rvslots": "main",
                                            "redirects": "1", "titles": "|".join(batch)}), batch)
            for t, page in pages.items():
                if "revisions" in page:
                    rev = page["revisions"][0]
                    rows[t] = {"title": page["title"], "requested": t, "pageid": page["pageid"], "revid": rev["revid"],
                               "timestamp": rev["timestamp"], "text": rev["slots"]["main"]["content"]}
            print(f"  요청 {len(batch)}개 → 누적 {len(rows)}개")

    collect([f"{y}年の日本プロ野球" for y in range(FIRST_SEASON, LAST_SEASON + 1)])
    names = {n.strip() for r in rows.values() for n in re.findall(r"\{\{\s*([^{}|\n]*(?:順位表|成績表|勝敗表|順位)[^{}|\n]*)", r["text"])}
    collect(sorted(f"Template:{n}" for n in names))
    path = RAW_DIR / "seasons.jsonl.gz"
    with gzip.open(path, "wt", encoding="utf-8") as f:
        for t in sorted(rows):
            f.write(json.dumps(rows[t], ensure_ascii=False) + "\n")
    print(f"→ {path.relative_to(APP_DIR).as_posix()}")
    return 0


def changed_titles(cached: dict[str, int]) -> list[str]:
    """받아 둔 문서 가운데 판 번호가 달라진 것"""
    titles = sorted(cached)
    out = []
    for i in range(0, len(titles), BATCH):
        if i:
            time.sleep(DELAY)
        batch = titles[i:i + BATCH]
        pages = by_requested(api_query({"prop": "revisions", "rvprop": "ids", "redirects": "1",
                                        "titles": "|".join(batch)}), batch)
        out += [t for t in batch if t in pages and "revisions" in pages[t]
                and pages[t]["revisions"][0]["revid"] != cached[t]]
    print(f"바뀐 문서 {len(out)}개 / {len(titles)}개")
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description="NPB 선수 문서 수집 (일본어 위키백과 API)")
    ap.add_argument("--links", action="store_true", help="Wikidata 연결표만 받는다")
    ap.add_argument("--limit", type=int, help="이만큼의 묶음(50개씩)만")
    ap.add_argument("--refresh", action="store_true", help="받아 둔 문서 중 바뀐 것도 다시 받는다")
    ap.add_argument("--embedded", action="store_true", help="성적 표 틀을 쓰는 문서 목록만 받는다")
    ap.add_argument("--seasons", action="store_true", help="연도 문서와 순위표만 받는다")
    ap.add_argument("--titles", help="이 문서만 다시 받는다 (| 로 여럿)")
    args = ap.parse_args()

    if args.links or not WIKIDATA_FILE.exists():
        fetch_links()
        if args.links:
            return 0
    if args.embedded:
        return fetch_embedded()
    if args.seasons:
        return fetch_seasons()
    if args.titles:
        return fetch_pages(args.titles.split("|"), None)
    cached = cached_revisions()
    skip = set(cached) | (set(MISSING_FILE.read_text(encoding="utf-8").splitlines()) if MISSING_FILE.exists() else set())
    todo = [t for t in wanted_titles() if t not in skip]
    if args.refresh:
        todo += changed_titles(cached)
    print(f"받을 문서 {len(todo)}개 (받아 둔 것 {len(cached)}개)")
    return fetch_pages(todo, args.limit) if todo else 0


if __name__ == "__main__":
    sys.exit(main())
