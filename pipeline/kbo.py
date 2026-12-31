"""KBO 정규화: MyKBO 선수 페이지(data/raw/mykbo) → Lahman 모양 CSV (data/kbo). 로컬 열람판 전용.

    pipeline/.venv/Scripts/python -I pipeline/kbo.py          # 정규화 + 완전한 시즌 판정 + MLB 연결
    pipeline/.venv/Scripts/python -I pipeline/kbo.py --report # 쓰지 않고 요약만

왜 Lahman 모양인가: 앱의 데이터 계층(src/lib/lahman.ts)과 파이프라인 SQL(02–04)을 리그와 상관없이 그대로 쓰기 위해서다.
컬럼 이름·뜻은 Lahman과 같게 두고, KBO에만 있는 값(홀드·블론세이브·QS·피2루타 등)은 컬럼을 덧붙인다.

출력 (모두 git 제외 — MyKBO 약관상 재배포 금지, docs/kbo-data.md):
  People.csv          playerID(KBO 공식 선수 ID, 없으면 m<MyKBO ID>) · 이름(한글·영문) · 생년월일 · 투타 · 키·몸무게 · MLB 연결
  Batting.csv         Lahman Batting 컬럼 + PA·GIDP(KBO 표기 그대로)
  Pitching.csv        Lahman Pitching 컬럼 + HLD·BSV·QS·NP·H2B·H3B·WP·BK
  Teams.csv           팀 시즌. 승·패·무·순위는 MyKBO 구단 쪽(2014–), 보강 시즌은 공식 팀 경기 수만.
                      득점·실점·구장 계수(BPF·PPF)는 구단 나눔 쪽(2014–, kbo_splits.py)
  TeamsFranchises.csv 인수 계보로 묶은 프랜차이즈
  Seasons.csv         시즌별 수준(full·core·partial)과 근거, 빈 칸이 있는 컬럼(부문별 순위 판정에 쓴다)
  MlbLinks.csv        KBO playerID ↔ Lahman playerID (연결 근거: wikidata / name_birth)

보강 (2000–2013, 사용자 결정 2026-12-14)
  MyKBO에는 2009~10년 이후 뛴 선수만 있어 그 전 시즌은 일부 선수뿐이다. Hugging Face `juhonov/KBOresearch`
  (KBO 공식 기록실 팀별 기록을 긁은 수집본, 라이선스 없음 → 로컬 전용, data/raw/hf_juhonov)로 2000–2013 시즌을 채운다.
  * 선수 ID가 KBO 공식 ID라 MyKBO 선수와 바로 맞는다
  * 겹치는 선수 시즌은 MyKBO 값을 두되, 수집본에 있는 칸은 수집본 값으로 바꾼다(공식 기록실 사본 — 2013년 MyKBO 오류 확인)
  * 수집본에만 있는 선수(그 전에 은퇴)는 새 행. 수집본에 없는 칸(2002년~ 타격 볼넷·삼진·도루, 투구 선발·완투 등)은 빈 칸
  * **어느 선수 시즌이 있는지는 수집본이 정한다**: 수집본은 시즌마다 타자·투수 안타·홈런 합과 승 = 패가 정확히 맞고 리그 승수가
    공식 역대 구단성적과 같다. MyKBO에만 있는 보강 시즌 행(2000–13년 수십 행, 예: 송창식 2008·최형우 2005)은 그 합을 깨므로 뺀다
    (1군 기록이 아닌 행으로 보인다 — 실행 로그에 개수를 남긴다)
  * 수집본은 이적 선수의 한 해를 한 팀에 몰아 싣는다(2008 SK 84–46·KIA 56–66 vs 공식 83–43·57–69) → 보강 시즌의 **팀 승패는 내지 않는다**
  * 시즌 수준: full(양쪽 합이 다 맞음) · core(보강 시즌 — 안타·홈런 양쪽 합, 승=패, 공식 팀 경기 수가 맞음) · partial

대조 (2014–2025) — MyKBO 선수 페이지의 오류를 수집본으로 바로잡는다 (2026-12-14 전체 수집 후 확인)
  * 가짜 행: 2014–16년에 타석이 빈 타격 행(임병욱 2014 등)과 선발이 빈 투구 행이 있다. 수집본에 없고, 빼면 리그 안타 합이 맞는다
    (2014년은 MyKBO 투구 합이 수집본과 같고 타격만 3개 많았다)
  * 섞인 행: 2015–16년 투수 6명(밴헤켄 2015 등)은 기본 기록이 한두 경기치, 세부 기록(GS·QS·투구 수)은 시즌 값이다
    → 수집본 칸은 수집본 값, 타자 수는 비움, 세부 칸은 그대로
  * 빠진 행: MyKBO는 야수의 투구 등판(김강민 2021)과 투수의 타격을 싣지 않는다 → 수집본 행을 넣는다(기록이 모두 0인 타격 행은 뺌)
  * 트레이드: 두 원천 모두 이적 시즌을 마지막 팀 한 행으로 싣는다 → 팀 승패는 MyKBO 구단 쪽(fetch_kbo.py --teams)에서 읽고,
    팀 득실점은 내지 않는다
  * 2026년은 수집본이 없다 → MyKBO만. 야수 투구 등판이 빠져 리그 투구 합이 타격 합보다 작을 수 있다

규칙
  * 빈 칸 = 미기록. MyKBO는 옛 시즌의 PA·SH·SF·IBB·GDP 등을 비워 둔다 → 그대로 빈 칸(앱·파이프라인이 null로 읽음)
  * 앱 csv.ts는 따옴표를 해석하지 않는다 → 문자열의 쉼표는 공백으로 바꾼다
  * 같은 해 여러 팀 행은 stint 1, 2… (MyKBO 표 순서의 역순 = 대개 시간 순)
"""

from __future__ import annotations

import argparse
import csv
import gzip
import html
import json
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

# -I(격리) 모드는 스크립트 폴더를 import 경로에서 뺀다
sys.path.insert(0, str(Path(__file__).resolve().parent))
import kbo_splits  # noqa: E402 — 구장별·구단별 나눔 합계 → 팀 득점·실점과 구장 계수

sys.stdout.reconfigure(encoding="utf-8")

APP_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = APP_DIR / "data" / "raw" / "mykbo" / "players"
# Wikidata 연결표 (CC0, fetch_kbo.py --links 가 만든다 — 저장소에 있다)
WIKIDATA_LINKS = APP_DIR / "pipeline" / "reference" / "kbo_wikidata_links.csv"
LAHMAN_DIR = APP_DIR / "data" / "lahman"
OUT_DIR = APP_DIR / "data" / "kbo"
HF_DIR = APP_DIR / "data" / "raw" / "hf_juhonov"   # 보강 수집본 (없으면 보강 안 함)
# MyKBO에 없는 투구 행을 손으로 채우는 로컬 파일(git 제외, 없으면 건너뜀). 값은 공식 기록실 화면에서 본 것만 적고
# 화면에 없던 칸은 비워 둔다(0이 아니다). 칸: mykboID, yearID, teamID, PIT_OUT의 일부 — docs/kbo.md '2026 투수 기록 대조'
MANUAL_PIT = APP_DIR / "data" / "raw" / "kbo_manual" / "pitching.csv"
LEAGUE = "KBO"

# 보강 시즌(core): 수집본이 주 원천이다. MyKBO에는 2009~10년 이후 뛴 선수만 있다
SUPPLEMENT_YEARS = range(2000, 2014)
# 수집본이 있는 해. 이 기간은 '어느 선수 시즌이 있는지'와 공통 칸 값을 수집본(공식 기록실 사본)이 정한다.
# 2014–2025는 MyKBO의 오류를 바로잡는 대조본이다(가짜 행·두 출처가 섞인 행 — docs/kbo-data.md 'MyKBO 원본 품질')
HF_YEARS = range(2000, 2026)
# MyKBO 구단 시즌 쪽(fetch_kbo.py --teams) — 팀 승·패·무·순위. 파일 이름은 <현 구단 MyKBO ID>-<연도>
TEAM_DIR = APP_DIR / "data" / "raw" / "mykbo" / "teams"
# MyKBO 시즌 상대 전적표(fetch_kbo.py --teams) — 넥센(2014–18)·SK(2014–20)는 구단 쪽에 성적이 없어 여기서 채운다
MATRIX_DIR = APP_DIR / "data" / "raw" / "mykbo" / "matrix"
MATRIX_TEAMS = {
    "Doosan Bears": "DOO", "Lotte Giants": "LOT", "Samsung Lions": "SS", "Hanwha Eagles": "HH", "Kia Tigers": "KIA",
    "LG Twins": "LG", "SK Wyverns": "SK", "Nexen Heroes": "NEX", "NC Dinos": "NC", "KT Wiz": "KT",
    "Kiwoom Heroes": "KW", "SSG Landers": "SSG",
}
# 완전한 시즌 판정: 리더보드·리그 평균에 쓰는 칸. 출전이 아주 적은 행(타석 10 미만·10이닝 미만)의 빈 칸은 순위에 영향이 없어 본다
# (수집본에만 있는 투수의 타격 행·야수의 투구 행은 수집본에 없는 칸이 빈다)
KEY_BAT = ["G", "PA", "AB", "R", "H", "2B", "3B", "HR", "RBI", "SB", "CS", "BB", "SO", "HBP", "SH", "SF"]
KEY_PIT = ["W", "L", "G", "GS", "CG", "SHO", "SV", "HLD", "IPouts", "H", "ER", "R", "HR", "BB", "SO", "HBP"]
MINOR_PA = 10
MINOR_OUTS = 30
# 수집본이 없는 해의 공식 리그 합계 — KBO 공식 기록실 '팀 기록 > 투수' 정규시즌 합계 행 (2026-12-14 열람, 10쪽 한도의 10번째).
# 한 경기의 안타·홈런은 타자 쪽과 투수 쪽에 똑같이 잡히므로 타자 쪽 합이 이 값과 같으면 모든 타자가 있다.
# 투수 쪽은 1이닝 미만 표기 오류만 고친다(fix_short_innings). 남은 차이는 Seasons.csv pitGap 에 남긴다.
# 자책점(ER)은 같지 않은 것이 정상이다: 팀 자책점은 투수 개인 자책점의 합보다 작을 수 있다(공식 기록실·MLB도 같다)
OFFICIAL_LEAGUE_TOTALS: dict[int, dict[str, int]] = {
    2026: {"H": 13277, "HR": 1366, "BB": 5319, "SO": 11054, "IPouts": 12760 * 3 + 2, "R": 7301, "ER": 6606,
           "W": 703, "L": 703, "SV": 317, "HLD": 746},
}
# KBO 공식 기록실 '역대 구단성적'의 팀당 경기 수 (2026-12-14 열람 — 2000·2010년대 쪽).
# 보강 시즌은 수집본에 선발 등판(GS)이 없어 경기 수를 선수 기록에서 낼 수 없다
TEAM_GAMES_OFFICIAL = {
    2000: 133, 2001: 133, 2002: 133, 2003: 133, 2004: 133, 2005: 126, 2006: 126, 2007: 126,
    2008: 126, 2009: 133, 2010: 133, 2011: 133, 2012: 133, 2013: 128,
}
# 수집본 팀 이름 → 우리 팀 코드 (TEAMS 표의 코드)
HF_TEAMS = {
    "해태": "HT", "KIA": "KIA", "두산": "DOO", "SK": "SK", "SSG": "SSG", "우리": "WOO", "히어로즈": "HER",
    "넥센": "NEX", "키움": "KW", "현대": "HD", "한화": "HH", "LG": "LG", "롯데": "LOT", "삼성": "SS", "NC": "NC", "KT": "KT",
}
# 수집본 컬럼 → 우리 컬럼. 연도마다 공식 기록실 화면이 달라 컬럼 구성이 다르다
# (타격 2000–01: 볼넷·사구·삼진·도루 있고 득점·희생타 없음 / 2002~: 득점·희생타 있고 볼넷·삼진·도루 없음)
HF_BAT = {"G": "G", "PA": "PA", "AB": "AB", "R": "R", "H": "H", "2B": "2B", "3B": "3B", "HR": "HR", "RBI": "RBI",
          "SAC": "SH", "SF": "SF", "SB": "SB", "CS": "CS", "BB": "BB", "HBP": "HBP", "SO": "SO", "GDP": "GIDP"}
HF_PIT = {"G": "G", "W": "W", "L": "L", "SV": "SV", "HLD": "HLD", "H": "H", "HR": "HR", "BB": "BB", "HBP": "HBP",
          "SO": "SO", "R": "R", "ER": "ER", "CG": "CG", "SHO": "SHO", "TBF": "BFP"}

# MyKBO 팀 ID → (우리 팀 코드, 프랜차이즈, 한글 이름). 팀 ID는 선수 기록표 팀 칸의 /teams/<id> 링크.
# 프랜차이즈는 인수 계보로 묶는다. SK(2000)·히어로즈(2008)는 KBO 공식 연혁대로 창단 구단이다.
TEAMS: dict[int, tuple[str, str, str]] = {
    1: ("DOO", "DOO", "두산 베어스"),
    2: ("LOT", "LOT", "롯데 자이언츠"),
    3: ("SS", "SS", "삼성 라이온즈"),
    4: ("HH", "HH", "한화 이글스"),
    5: ("KIA", "KIA", "KIA 타이거즈"),
    6: ("LG", "LG", "LG 트윈스"),
    7: ("SK", "SSG", "SK 와이번스"),
    8: ("NEX", "KW", "넥센 히어로즈"),
    9: ("NC", "NC", "NC 다이노스"),
    10: ("OB", "DOO", "OB 베어스"),
    11: ("MBC", "LG", "MBC 청룡"),
    12: ("HT", "KIA", "해태 타이거즈"),
    13: ("SM", "HD", "삼미 슈퍼스타즈"),
    14: ("CB", "HD", "청보 핀토스"),
    15: ("BG", "HH", "빙그레 이글스"),
    16: ("TP", "HD", "태평양 돌핀스"),
    17: ("SBW", "SBW", "쌍방울 레이더스"),
    18: ("HD", "HD", "현대 유니콘스"),
    19: ("WOO", "KW", "우리 히어로즈"),
    20: ("HER", "KW", "히어로즈"),
    21: ("SEO", "KW", "서울 히어로즈"),
    22: ("KT", "KT", "KT 위즈"),
    23: ("KW", "KW", "키움 히어로즈"),
    24: ("SSG", "SSG", "SSG 랜더스"),
}
# 프랜차이즈 → (현재 이름, 현존 여부)
FRANCHISES: dict[str, tuple[str, bool]] = {
    "DOO": ("두산 베어스", True),
    "LG": ("LG 트윈스", True),
    "KIA": ("KIA 타이거즈", True),
    "SS": ("삼성 라이온즈", True),
    "LOT": ("롯데 자이언츠", True),
    "HH": ("한화 이글스", True),
    "SSG": ("SSG 랜더스", True),
    "KW": ("키움 히어로즈", True),
    "NC": ("NC 다이노스", True),
    "KT": ("KT 위즈", True),
    "HD": ("현대 유니콘스", False),
    "SBW": ("쌍방울 레이더스", False),
}

# MyKBO 기록표 머리글 title(영어 부분) → 우리 컬럼. 머리글 글자는 겹친다(투구의 'H' = 홀드·피안타)
BAT_COLS = {
    "Games": "G", "Plate Appearances": "PA", "At Bats": "AB", "Runs": "R", "Hits": "H",
    "Doubles": "2B", "Triples": "3B", "Home Runs": "HR", "Runs Batted In": "RBI",
    "Stolen Bases": "SB", "Caught Stealing": "CS", "Bases on Balls": "BB", "Strikeouts": "SO",
    "Double Plays Grounded Into": "GIDP", "Hit by Pitches": "HBP", "Sacrifice Hits": "SH",
    "Sacrifice Flies": "SF", "Intentional Bases on Balls": "IBB",
}
PIT_COLS = {
    "Wins": "W", "Losses": "L", "Saves": "SV", "Holds": "HLD", "Blown Saves": "BSV", "Games": "G",
    "Games Started": "GS", "Complete Games": "CG", "Complete Game Shutouts": "SHO", "Quality Starts": "QS",
    "Total Batters Faced": "BFP", "Pitches Thrown": "NP", "Innings Pitched": "IP", "Runs": "R",
    "Earned Runs": "ER", "Hits": "H", "Doubles": "H2B", "Triples": "H3B", "Home Runs": "HR",
    "Strikeouts": "SO", "Bases on Balls": "BB", "Intentional Bases on Balls": "IBB", "Hit Batsmen": "HBP",
    "Wild Pitches": "WP", "Balks": "BK",
}
BAT_OUT = ["playerID", "yearID", "stint", "teamID", "lgID", "G", "PA", "AB", "R", "H", "2B", "3B", "HR", "RBI",
           "SB", "CS", "BB", "SO", "IBB", "HBP", "SH", "SF", "GIDP"]
PIT_OUT = ["playerID", "yearID", "stint", "teamID", "lgID", "W", "L", "G", "GS", "CG", "SHO", "SV", "HLD", "BSV",
           "QS", "IPouts", "H", "ER", "HR", "BB", "SO", "IBB", "WP", "HBP", "BK", "BFP", "R", "SH", "SF", "NP",
           "H2B", "H3B"]

FRACTIONS = {"⅓": 1, "⅔": 2, "&frac13;": 1, "&frac23;": 2}


# ---------------------------------------------------------------- 페이지 해석

@dataclass
class Page:
    mykbo_id: int
    name_en: str
    name_ko: str
    kbo_id: str | None
    position: str | None
    bats: str | None
    throws: str | None
    height_cm: int | None
    weight_kg: int | None
    birth: tuple[int, int, int] | None
    batting: list[dict] = field(default_factory=list)
    pitching: list[dict] = field(default_factory=list)


def clean_text(s: str) -> str:
    s = re.sub(r"<[^>]+>", "", s)
    s = html.unescape(s).replace("\xa0", " ")
    return re.sub(r"\s+", " ", s).strip()


def parse_ip(text: str) -> int | None:
    """'8 ⅔' → 26아웃, '23' → 69아웃, '' → None"""
    t = html.unescape(text).replace("\xa0", " ").strip()
    if t == "":
        return None
    frac = 0
    for sym, val in (("⅓", 1), ("⅔", 2)):
        if sym in t:
            frac = val
            t = t.replace(sym, "")
    t = t.strip()
    whole = int(t) if t else 0
    return whole * 3 + frac


def fix_short_innings(row: dict) -> bool:
    """MyKBO가 1이닝 미만을 아웃 수 그대로 이닝으로 적은 행(2/3이닝 → '2')을 바로잡는다. 고쳤으면 True.
    잡은 아웃은 대략 '상대 타자 − 피안타 − 볼넷 − 사구'다. 이닝이 1·2(정수)인데 이 값이 3·6이 아니라 1·2면 아웃 수를 잘못 적은 것이다.
    2026년 8행에 있고, 수집본과 대조되는 2000–25년에는 해당 행도, 잘못 잡히는 정상 행(195개)도 없다 (docs/kbo.md '2026 투수 기록 대조')"""
    outs, faced = row.get("IPouts"), [row.get(k) for k in ("BFP", "H", "BB", "HBP")]
    if outs not in (3, 6) or None in faced:
        return False
    if faced[0] - sum(faced[1:]) != outs // 3:
        return False
    row["IPouts"] = outs // 3
    return True


def to_int(text: str) -> int | None:
    t = clean_text(text)
    if t == "" or t == "-":
        return None
    return int(t.replace(",", ""))


def parse_table(page_html: str, name: str, cols: dict[str, str]) -> list[dict]:
    head = re.search(rf'<thead name="{name}">(.*?)</thead>', page_html, re.S)
    body = re.search(rf'<tbody name="{name}">(.*?)</tbody>', page_html, re.S)
    if not head or not body:
        return []
    head_html = re.sub(r"<!--.*?-->", "", head.group(1), flags=re.S)
    keys: list[str | None] = []
    for attrs, label in re.findall(r"<th([^>]*)>(.*?)</th>", head_html, re.S):
        title = re.search(r'title="([^"]*)"', attrs)
        eng = title.group(1).split(" - ")[0].strip() if title else clean_text(label)
        if eng == "Year":
            keys.append("year")
        elif eng == "Team":
            keys.append("team")
        else:
            keys.append(cols.get(eng))
    rows = []
    body_html = re.sub(r"<!--.*?-->", "", body.group(1), flags=re.S)
    for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", body_html, re.S):
        cells = re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S)
        if len(cells) != len(keys):
            raise ValueError(f"{name} 칸 수 {len(cells)} ≠ 머리글 {len(keys)}")
        rec: dict = {}
        for k, c in zip(keys, cells):
            if k is None:
                continue
            if k == "year":
                rec["year"] = clean_text(c)
            elif k == "team":
                m = re.search(r'href="/teams/(\d+)', c)
                rec["team"] = int(m.group(1)) if m else None
            elif k == "IP":
                rec["IPouts"] = parse_ip(re.sub(r"<[^>]+>", "", c))
            else:
                rec[k] = to_int(c)
        if not rec.get("year", "").isdigit():
            continue  # Career 등 합계 행
        rec["year"] = int(rec["year"])
        if rec.get("team") is None:
            raise ValueError(f"{name} {rec['year']} 팀 링크 없음")
        rows.append(rec)
    return rows


def parse_birth(text: str) -> tuple[int, int, int] | None:
    try:
        d = datetime.strptime(text.strip(), "%B %d, %Y")
    except ValueError:
        return None
    return d.year, d.month, d.day


def parse_page(mykbo_id: int, page_html: str) -> Page:
    name_en = re.search(r'itemprop="name"[^>]*>(.*?)</span>', page_html, re.S)
    name_ko = re.search(r'itemprop="alternateName"[^>]*>(.*?)</div>', page_html, re.S)
    kbo = re.search(r"koreabaseball\.com/Record/Player/\w+/\w+\.aspx\?playerId=(\d+)", page_html)
    aff = re.search(r'itemprop="affiliation">(.*?)</div>', page_html, re.S)
    spans = [clean_text(s) for s in re.findall(r"<span>(.*?)</span>", aff.group(1), re.S)] if aff else []
    position = next((s for s in spans[1:] if not s.startswith("#")), None)

    def dd(label: str) -> str | None:
        m = re.search(rf"<dt[^>]*>\s*{re.escape(label)}\s*</dt>\s*<dd[^>]*>(.*?)</dd>", page_html, re.S)
        return m.group(1) if m else None

    tb = clean_text(dd("Throws / Bats") or "")
    throws = bats = None
    if "/" in tb:
        t, b = [x.strip() for x in tb.split("/", 1)]
        throws = {"Right": "R", "Left": "L"}.get(t)
        bats = {"Right": "R", "Left": "L", "Both": "B", "Switch": "B"}.get(b)
    hw = dd("Height / Weight") or ""
    h = re.search(r'itemprop="height">(\d+)cm', hw)
    w = re.search(r'itemprop="weight">(\d+)kg', hw)
    born = re.search(r'itemprop="birthDate">(.*?)</span>', page_html, re.S)

    return Page(
        mykbo_id=mykbo_id,
        name_en=clean_text(name_en.group(1)) if name_en else "",
        name_ko=clean_text(name_ko.group(1)) if name_ko else "",
        kbo_id=kbo.group(1) if kbo else None,
        position=position,
        bats=bats,
        throws=throws,
        height_cm=int(h.group(1)) if h else None,
        weight_kg=int(w.group(1)) if w else None,
        birth=parse_birth(clean_text(born.group(1))) if born else None,
        batting=parse_table(page_html, "batting", BAT_COLS),
        pitching=parse_table(page_html, "pitching", PIT_COLS),
    )


def load_pages() -> list[Page]:
    pages = []
    blank = []
    for p in sorted(RAW_DIR.glob("*.html.gz"), key=lambda x: int(x.name.split(".")[0])):
        mykbo_id = int(p.name.split(".")[0])
        try:
            page = parse_page(mykbo_id, gzip.decompress(p.read_bytes()).decode("utf-8"))
        except Exception as e:  # noqa: BLE001 — 어느 쪽에서 깨졌는지 알리고 멈춘다
            raise SystemExit(f"MyKBO 선수 {mykbo_id} 해석 실패: {e}") from e
        # 없는 ID는 404가 아니라 홈 화면(200)으로 돌아온다 — 이름도 기록도 없는 쪽은 건너뛴다
        if not page.name_en and not page.name_ko and not page.batting and not page.pitching:
            blank.append(mykbo_id)
            continue
        pages.append(page)
    if blank:
        print(f"  선수 정보가 없는 쪽(없는 ID) {len(blank)}개 건너뜀: {blank[:10]}")
    return pages


# ---------------------------------------------------------------- 정규화

def norm_name(s: str) -> str:
    s = unicodedata.normalize("NFD", s)
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn")
    return re.sub(r"[^a-z]", "", s.lower())


def name_tokens(s: str) -> set[str]:
    s = unicodedata.normalize("NFD", s)
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn").lower()
    parts = [p for p in re.split(r"[^a-z]+", s) if p]
    out = set(parts)
    # 'Dae-ho' ↔ 'Daeho', 'Hyun Jin' ↔ 'Hyunjin'
    for i in range(len(parts) - 1):
        out.add(parts[i] + parts[i + 1])
    return out


def assign_ids(pages: list[Page]) -> dict[int, str]:
    """MyKBO ID → playerID. KBO 공식 ID가 있으면 그것(같은 KBO ID가 두 페이지에 있으면 멈춘다)"""
    seen: dict[str, int] = {}
    out = {}
    for p in pages:
        if p.kbo_id:
            if p.kbo_id in seen:
                raise SystemExit(f"KBO 선수 ID {p.kbo_id}가 MyKBO {seen[p.kbo_id]}·{p.mykbo_id} 두 페이지에 있다")
            seen[p.kbo_id] = p.mykbo_id
            out[p.mykbo_id] = p.kbo_id
        else:
            out[p.mykbo_id] = f"m{p.mykbo_id}"
    return out


def with_stints(rows: list[dict]) -> list[dict]:
    """같은 해 여러 팀 → stint 1, 2… MyKBO 표는 최근 연도가 위라 같은 해 안에서도 역순으로 본다"""
    by_year: dict[int, list[dict]] = defaultdict(list)
    for r in rows:
        by_year[r["year"]].append(r)
    out = []
    for year in sorted(by_year):
        for i, r in enumerate(reversed(by_year[year]), 1):
            out.append({**r, "stint": i})
    return out


# ---------------------------------------------------------------- 보강 (2000–2013)

def hf_ip_outs(text: str) -> int:
    """'66 2/3' → 200, '2/3' → 2, '23' → 69"""
    t = text.strip()
    whole, _, frac = t.partition(" ")
    if "/" in whole:
        return int(whole.split("/")[0])
    return int(whole) * 3 + (int(frac.split("/")[0]) if frac else 0)


def load_hf() -> tuple[list[dict], list[dict], dict[str, str]] | None:
    """수집본 → (타격 행, 투구 행, playerID → 한글 이름). 수집본이 있는 해(HF_YEARS) 전부"""
    files = {k: HF_DIR / f"kbo_{k}_stats_2000_2025.json" for k in ("hitter", "pitcher")}
    if not all(f.exists() for f in files.values()):
        return None
    names: dict[str, str] = {}

    def rows(kind: str, cols: dict[str, str]) -> list[dict]:
        raw = json.loads(files[kind].read_text(encoding="utf-8"))
        raw = raw if isinstance(raw, list) else next(v for v in raw.values() if isinstance(v, list))
        out = []
        for r in raw:
            year = int(r["year"])
            if year not in HF_YEARS:
                continue
            if r["teamName"] not in HF_TEAMS:
                raise SystemExit(f"수집본의 모르는 팀 이름: {r['teamName']} — HF_TEAMS 표에 추가할 것")
            rec = {"playerID": r["playerId"], "yearID": year, "teamID": HF_TEAMS[r["teamName"]], "lgID": LEAGUE}
            for src, dst in cols.items():
                if src in r:
                    rec[dst] = int(r[src])
            if kind == "pitcher":
                rec["IPouts"] = hf_ip_outs(r["IP"])
            names.setdefault(r["playerId"], safe(r["선수명"]))
            out.append(rec)
        keys = Counter((x["playerID"], x["yearID"]) for x in out)
        dup = [k for k, n in keys.items() if n > 1]
        if dup:
            raise SystemExit(f"수집본 {kind}에 한 선수 한 해 여러 행: {dup[:5]}")
        return out

    return rows("hitter", HF_BAT), rows("pitcher", HF_PIT), names


# MyKBO의 섞인 행(2015–16 일부 투수): '기본 기록' 묶음(경기·승패·이닝·피안타·볼넷·삼진·사구·실점·타자 수)이 한두 경기치이고
# '세부 기록' 묶음(GS·CG·SHO·QS·투구 수·피2·3루타·IBB·WP·BK·BSV)은 시즌 값이다(밴헤켄 2015: G 1 · GS 32 · 투구 수 3,278).
# 기본 묶음은 수집본 값으로 바꾸고, 수집본에 없는 기본 묶음 칸(타자 수)은 비운다
PIT_BASIC_MYKBO_ONLY = ["BFP"]


def exact_zeros(row: dict) -> None:
    """수집본에만 있는 타격 행: 산술로 확정되는 0만 채운다(나머지 빈 칸은 그대로 미기록).
    타석 = 타수 + 볼넷 + 사구 + 희생번트 + 희생플라이 (+ 방해) → 타석 = 타수 + 희생타면 볼넷·사구·고의4구는 0.
    삼진·병살타는 타수에 들어간다 → 타수 0이면 둘 다 0"""
    pa, ab, sh, sf = (row.get(k) for k in ("PA", "AB", "SH", "SF"))
    if None not in (pa, ab, sh, sf) and pa == ab + sh + sf:
        for k in ("BB", "HBP", "IBB"):
            if row.get(k) is None:
                row[k] = 0
    if ab == 0:
        for k in ("SO", "GIDP"):
            if row.get(k) is None:
                row[k] = 0


def merge_hf(mine: list[dict], hf: list[dict], cols: list[str], what: str) -> list[dict]:
    """수집본이 있는 해(HF_YEARS)의 MyKBO 행 + 수집본 행 → 합친 행.
    * 어느 선수 시즌이 있는지는 수집본이 정한다 — MyKBO에만 있는 행은 뺀다
      (보강 시즌: 1군 기록이 아닌 행 / 2014–16: 타석이 빈 가짜 행 — 이 행들이 리그 안타 합을 깬다)
    * 겹치면 수집본에 있는 칸은 수집본 값, 나머지 칸은 MyKBO 값. 투구 행이 어긋나면 MyKBO의 타자 수(BFP)도 비운다
    * 수집본에만 있는 행은 새 행(야수의 투구 등판, 투수의 타격 — MyKBO 선수 페이지에 없다).
      타격은 기록이 모두 0인 행(경기 수만 있는 투수의 타격 행)은 넣지 않는다"""
    batting = "PA" in cols
    hf_by = {(r["playerID"], r["yearID"]): r for r in hf}
    mine_by: dict[tuple[str, int], list[dict]] = defaultdict(list)
    for r in mine:
        mine_by[(r["playerID"], r["yearID"])].append(r)
    out = [r for r in mine if r["yearID"] not in HF_YEARS]
    stats = {"보강": Counter(), "대조": Counter()}
    conflicts = {"보강": Counter(), "대조": Counter()}
    examples: dict[str, list] = {"뺌": [], "고침": []}
    for key in sorted(set(hf_by) | {k for k in mine_by if k[1] in HF_YEARS}):
        period = "보강" if key[1] in SUPPLEMENT_YEARS else "대조"
        st, cf = stats[period], conflicts[period]
        h = hf_by.get(key)
        m = mine_by.get(key, [])
        if h is None:
            st["MyKBO만(뺌)"] += len(m)
            if period == "대조" and len(examples["뺌"]) < 5:
                examples["뺌"].append(key)
            continue
        hf_cols = [c for c in cols if c in h]
        if not m:
            if batting and all(h[c] == 0 for c in hf_cols if c != "G"):
                st["수집본만·기록 0(뺌)"] += 1
                continue
            row = {**{c: None for c in cols}, **h, "stint": 1}
            if batting:
                exact_zeros(row)
            st["수집본만"] += 1
            out.append(row)
            continue
        if len(m) == 1:
            row = dict(m[0])
            bad = [c for c in hf_cols if row.get(c) is not None and row[c] != h[c]]
            for c in bad:
                cf[c] += 1
            for c in hf_cols:
                row[c] = h[c]
            if bad and not batting:
                for c in PIT_BASIC_MYKBO_ONLY:
                    if c not in hf_cols:
                        row[c] = None
            if bad and period == "대조" and len(examples["고침"]) < 5:
                examples["고침"].append(key)
            if row["teamID"] != h["teamID"]:
                cf["팀"] += 1
                row["teamID"] = h["teamID"]
            st["둘 다·값 고침" if bad else "둘 다"] += 1
            out.append(row)
            continue
        # MyKBO가 이적 시즌을 팀별로 나눈 경우: 합이 수집본과 같으면 나눈 행을 그대로 둔다
        if all(sum((x.get(c) or 0) for x in m) == h[c] for c in hf_cols):
            st["둘 다(팀별 행 유지)"] += 1
            out.extend(m)
        else:
            st["둘 다(수집본 한 행으로)"] += 1
            out.append({**{c: None for c in cols}, **h, "stint": 1})
    for period, label in (("보강", f"보강 {SUPPLEMENT_YEARS.start}–{SUPPLEMENT_YEARS.stop - 1}"),
                          ("대조", f"대조 {SUPPLEMENT_YEARS.stop}–{HF_YEARS.stop - 1}")):
        line = f"  {what} {label}: {dict(stats[period])}"
        if conflicts[period]:
            line += f" · 수집본 값으로 바꾼 칸 {dict(conflicts[period])}"
        print(line)
    if examples["뺌"] or examples["고침"]:
        print(f"    대조 예 — 뺀 행 {examples['뺌']} · 고친 행 {examples['고침']}")
    return out


NULLABLE_BAT = ["G", "PA", "AB", "R", "H", "2B", "3B", "HR", "RBI", "SB", "CS", "BB", "SO", "IBB", "HBP", "SH", "SF", "GIDP"]
NULLABLE_PIT = ["W", "L", "G", "GS", "CG", "SHO", "SV", "HLD", "BSV", "QS", "IPouts", "H", "ER", "HR", "BB", "SO",
                "IBB", "WP", "HBP", "BK", "BFP", "R", "NP", "H2B", "H3B"]


def null_columns(rows: list[dict], cols: list[str]) -> list[str]:
    return [c for c in cols if any(r.get(c) is None for r in rows)]


def load_matrix_records() -> dict[int, dict[str, tuple[int, int, int]]]:
    """상대 전적표 → {연도: {팀 코드: (승, 패, 무)}} (행의 상대 팀별 'W-L-T'를 더한 값)"""
    out: dict[int, dict[str, tuple[int, int, int]]] = {}
    if not MATRIX_DIR.exists():
        return out
    for p in sorted(MATRIX_DIR.glob("*.html.gz")):
        page = gzip.decompress(p.read_bytes()).decode("utf-8")
        table = re.search(r'<table class="stats matrix">.*?</table>', page, re.S)
        body = re.search(r"<tbody.*?</tbody>", table.group(0), re.S) if table else None
        if not body:
            raise SystemExit(f"상대 전적표 {p.name}에서 표를 찾지 못했다 — 화면 구조가 바뀌었는지 볼 것")
        teams: dict[str, tuple[int, int, int]] = {}
        for row in re.findall(r"<tr[^>]*>(.*?)</tr>", body.group(0), re.S):
            name = clean_text(re.search(r'visible-no-logos">(.*?)</span>', row).group(1))
            if name not in MATRIX_TEAMS:
                raise SystemExit(f"상대 전적표의 모르는 팀 이름: {name} — MATRIX_TEAMS 표에 추가할 것")
            cells = [tuple(map(int, c)) for c in re.findall(r"<small>(\d+)-(\d+)-(\d+)</small>", row)]
            teams[MATRIX_TEAMS[name]] = tuple(sum(c[i] for c in cells) for i in range(3))
        out[int(p.name.split(".")[0])] = teams
    return out


def load_team_records() -> dict[tuple[int, str], dict]:
    """MyKBO 구단 시즌 쪽 → {(연도, 프랜차이즈): {W, L, T, Rank, teams}}. 쪽이 없으면 빈 사전.
    선수 페이지는 트레이드 시즌을 마지막 팀 한 행으로 실어 선수 합으로는 팀 승패를 낼 수 없다(2021 LG 66–56 vs 공식 72–58–14).
    구단 쪽에 성적이 없는 팀(넥센 2014–18·SK 2014–20 — MyKBO가 옛 구단 이름 시절을 현 구단 쪽에 싣지 않는다)은
    시즌 상대 전적표 합으로 채운다. 단 그 시즌 **구단 쪽 성적이 있는 모든 팀이 전적표 합과 같을 때만**
    (전적표는 경기 기록으로 만들어 빠진 경기가 있을 수 있다 — 2026은 LG·삼성·한화가 공식보다 한두 경기 적다)"""
    out: dict[tuple[int, str], dict] = {}
    if not TEAM_DIR.exists():
        return out
    pat = re.compile(r"<dt>Ranking</dt>\s*<dd>\s*#(\d+) of (\d+)[^<]*</dd>.*?<dt>Record</dt>\s*<dd>\s*"
                     r"(\d+)W (\d+)L(?: (\d+)D)?", re.S)
    no_record = []
    for p in sorted(TEAM_DIR.glob("*.html.gz")):
        tid, year = (int(x) for x in p.name.split(".")[0].split("-"))
        m = pat.search(gzip.decompress(p.read_bytes()).decode("utf-8"))
        if not m:
            # 1군 시즌이 아닌 해(KT 2014)와 옛 구단 이름 시절(넥센·SK)은 성적이 없다 → 아래 전적표로 채운다
            no_record.append(p.name.split(".")[0])
            continue
        rank, n, w, l, t = (int(x) if x else 0 for x in m.groups())
        out[(year, TEAMS[tid][1])] = {"W": w, "L": l, "T": t, "Rank": rank, "teams": n}
    franch_of = {code: franch for code, franch, _ in TEAMS.values()}
    filled, refused = [], []
    for year, teams in sorted(load_matrix_records().items()):
        tot = {franch_of[code]: v for code, v in teams.items()}
        missing = [f for f in tot if (year, f) not in out]
        if not missing:
            continue
        known = [f for f in tot if (year, f) in out]
        if not known or any((out[(year, f)]["W"], out[(year, f)]["L"], out[(year, f)]["T"]) != tot[f] for f in known):
            refused.append(year)
            continue
        n = len(tot)
        free = sorted(set(range(1, n + 1)) - {out[(year, f)]["Rank"] for f in known})
        # 남은 순위를 승률(무승부 제외) 순으로 준다 — 구단 쪽 순위가 있는 팀은 그 값 그대로
        missing.sort(key=lambda f: -tot[f][0] / (tot[f][0] + tot[f][1]))
        for f, rank in zip(missing, free):
            w, l, t = tot[f]
            out[(year, f)] = {"W": w, "L": l, "T": t, "Rank": rank, "teams": n}
            filled.append(f"{year} {f}")
    print(f"  구단 쪽 성적 없음 {len(no_record)}쪽 · 상대 전적표로 채움 {len(filled)}팀"
          + (f" · 전적표가 구단 쪽과 달라 안 씀 {refused}" if refused else ""))
    return out


def season_completeness(bat: list[dict], pit: list[dict], records: dict[tuple[int, str], dict]) -> list[dict]:
    """시즌별 수준. 타자 쪽과 투수 쪽은 서로 독립인 기록이라, 선수가 빠지면 리그 합이 어긋난다.
    full: 안타·홈런 리그 합이 양쪽에서 같고(모든 행에 값이 있는 칸 — 수집본이 없는 해는 타자 쪽 합 = 공식 리그 합계),
          구단 쪽 팀 성적이 모든 팀에 있고 팀 경기 수가 같고,
          출전이 적지 않은 행에 리더보드 칸이 비지 않음. 보강 시즌은 full이 아니다(수집본에 없는 칸이 리그 전체에서 빈다)
    core: 보강 시즌 — 수집본 칸만으로 리그 전체가 맞음(안타·홈런 양쪽 합, 승 = 패, 공식 팀 경기 수 안의 승패)"""
    years = sorted({r["yearID"] for r in bat} | {r["yearID"] for r in pit})
    franch_of = {code: franch for code, franch, _ in TEAMS.values()}
    out = []
    for y in years:
        b = [r for r in bat if r["yearID"] == y]
        p = [r for r in pit if r["yearID"] == y]
        s = lambda rows, k: sum(r[k] or 0 for r in rows)  # noqa: E731
        diffs = {k: s(b, k) - s(p, k) for k in ("H", "HR", "BB", "SO")}
        team_ids = sorted({r["teamID"] for r in b + p})
        n_teams = len(team_ids)
        recs = [records.get((y, franch_of[t])) for t in team_ids]
        games = {r["W"] + r["L"] + r["T"] for r in recs if r}
        # (구단 쪽 'of N'은 현 구단 수라 2014년에도 10이다 — 팀 수는 비교하지 않는다)
        records_ok = n_teams > 0 and all(recs) and len(games) == 1
        bat_null = null_columns(b, NULLABLE_BAT)
        pit_null = null_columns(p, NULLABLE_PIT)
        major_null = (null_columns([r for r in b if (r["PA"] or 0) >= MINOR_PA], KEY_BAT)
                      + [f"p:{c}" for c in null_columns([r for r in p if (r["IPouts"] or 0) >= MINOR_OUTS], KEY_PIT)])
        official = OFFICIAL_LEAGUE_TOTALS.get(y) if y not in HF_YEARS else None
        if official:
            # 수집본이 없는 해: 타자 쪽을 공식 리그 합계와 맞춘다(MyKBO는 야수의 투구 등판 등을 싣지 않아 투수 쪽이 모자랄 수 있다)
            all_batters = s(b, "H") == official["H"] and s(b, "HR") == official["HR"]
        else:
            all_batters = diffs["H"] == 0 and diffs["HR"] == 0
        pit_gap = {k: s(p, k) - v for k, v in official.items() if s(p, k) != v} if official else {}
        complete = (y not in SUPPLEMENT_YEARS and all_batters and records_ok and not major_null and n_teams >= 4)
        core = False
        if not complete and y in SUPPLEMENT_YEARS and y in TEAM_GAMES_OFFICIAL and n_teams >= 4:
            # 리그 단위로만 본다: 수집본은 이적 선수의 한 해를 한 팀에 몰아 실어 팀별 승패는 공식과 다를 수 있다
            league_games = n_teams * TEAM_GAMES_OFFICIAL[y] // 2
            core = (
                diffs["H"] == 0 and diffs["HR"] == 0
                and not {"H", "HR"} & set(bat_null)
                and not {"W", "L", "H", "HR", "BB", "SO", "IPouts", "ER"} & set(pit_null)
                and s(p, "W") == s(p, "L") <= league_games
            )
        team_games = next(iter(games)) if records_ok else TEAM_GAMES_OFFICIAL.get(y) if core else None
        level = "full" if complete else "core" if core else "partial"
        out.append({
            "yearID": y, "level": level, "complete": int(complete), "core": int(complete or core), "teams": n_teams,
            "teamGames": team_games if team_games is not None else "",
            "batNull": " ".join(bat_null), "pitNull": " ".join(pit_null), "majorNull": " ".join(major_null),
            "batH": s(b, "H"), "pitH": s(p, "H"), "dH": diffs["H"], "dHR": diffs["HR"],
            "dBB": diffs["BB"], "dSO": diffs["SO"],
            # 선발 등판 합 = 팀 수 × 팀 경기 수 이어야 한다(한 경기에 선발 둘). 차이는 알려 두기만 한다(2014: 4)
            "gsGap": n_teams * team_games - s(p, "GS") if records_ok and "GS" not in pit_null else "",
            "teamRecords": int(records_ok),
            # 공식 합계와 비교한 투수 쪽 차이(우리 − 공식). 수집본이 없는 해만
            "pitGap": " ".join(f"{k}{v:+d}" for k, v in pit_gap.items()),
        })
    return out


def team_seasons(bat: list[dict], pit: list[dict], seasons: list[dict],
                 records: dict[tuple[int, str], dict]) -> list[dict]:
    """팀 시즌. 승·패·무·순위는 MyKBO 구단 쪽(2014–) 값, 그 전 보강 시즌은 공식 팀 경기 수만.
    득점·실점은 선수 합으로 내지 않는다: 선수 페이지·수집본 모두 트레이드 시즌을 한 팀에 몰아 실어 팀별 합이 틀린다.
    경기 기록으로 만든 구단 나눔 쪽(kbo_splits.py)이 있으면 거기서 득점·실점·구장 계수를 채운다"""
    level = {s["yearID"]: s for s in seasons}
    keys = sorted({(r["yearID"], r["teamID"]) for r in bat + pit})
    team_by_code = {code: (mykbo, franch, name) for mykbo, (code, franch, name) in TEAMS.items()}
    rows = []
    for y, team in keys:
        rec = records.get((y, team_by_code[team][1])) if level[y]["teamRecords"] else None
        games = rec["W"] + rec["L"] + rec["T"] if rec else level[y]["teamGames"]
        rows.append({
            "yearID": y, "lgID": LEAGUE, "teamID": team, "franchID": team_by_code[team][1], "divID": "",
            "Rank": rec["Rank"] if rec else "", "G": games,
            "W": rec["W"] if rec else "", "L": rec["L"] if rec else "", "T": rec["T"] if rec else "",
            "R": "", "RA": "", "attendance": "", "name": team_by_code[team][2],
            "DivWin": "", "WCWin": "", "LgWin": "", "WSWin": "", "BPF": "", "PPF": "", "complete": int(rec is not None),
        })
    extras = kbo_splits.team_extras({(r["yearID"], r["franchID"]): r["G"] for r in rows if r["complete"]})
    for r in rows:
        if r["complete"]:
            r.update(extras.get((r["yearID"], r["franchID"]), {}))
    return rows


# ---------------------------------------------------------------- MLB 연결

def load_lahman_people() -> tuple[dict[str, str], dict[tuple[int, int, int], list[dict]]]:
    """bbrefID → Lahman playerID, 생년월일 → 인물 목록"""
    by_bbref: dict[str, str] = {}
    by_birth: dict[tuple[int, int, int], list[dict]] = defaultdict(list)
    with (LAHMAN_DIR / "People.csv").open(encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            if r["bbrefID"]:
                by_bbref[r["bbrefID"]] = r["playerID"]
            if r["birthYear"] and r["birthMonth"] and r["birthDay"]:
                by_birth[(int(r["birthYear"]), int(r["birthMonth"]), int(r["birthDay"]))].append(r)
    return by_bbref, by_birth


def load_wikidata() -> dict[str, str]:
    """KBO 선수 ID → bbref 메이저리그 ID (Wikidata P4370·P4371 ↔ P1825)"""
    if not WIKIDATA_LINKS.exists():
        return {}
    with WIKIDATA_LINKS.open(encoding="utf-8", newline="") as f:
        return {r["kboID"]: r["bbrefID"] for r in csv.DictReader(f)}


def match_mlb(pages: list[Page], ids: dict[int, str]) -> tuple[list[dict], dict]:
    """KBO 선수 ↔ Lahman 선수. 1순위 Wikidata(공식 ID 대응), 2순위 생년월일 + 성(姓) 일치"""
    by_bbref, by_birth = load_lahman_people()
    wd = load_wikidata()
    links = []
    stats = Counter()
    for p in pages:
        pid = ids[p.mykbo_id]
        lahman_wd = by_bbref.get(wd[p.kbo_id]) if p.kbo_id and p.kbo_id in wd else None
        lahman_nb = None
        if p.birth and p.birth in by_birth:
            # 성과 이름이 모두 맞아야 한다. 성만 보면 흔한 성(Lee·Kim)에서 생일이 같은 다른 사람이 걸린다
            # (실제: 이원석 1986-10-21 ↔ 대만 투수 C. C. Lee 같은 날 출생)
            toks = name_tokens(p.name_en)
            cands = [r["playerID"] for r in by_birth[p.birth]
                     if norm_name(r["nameLast"]) in toks and norm_name(r["nameFirst"]) in toks]
            if len(cands) == 1:
                lahman_nb = cands[0]
        if lahman_wd and lahman_nb:
            stats["both_agree" if lahman_wd == lahman_nb else "both_disagree"] += 1
        elif lahman_wd:
            stats["wikidata_only"] += 1
        elif lahman_nb:
            stats["name_birth_only"] += 1
        chosen = lahman_wd or lahman_nb
        if chosen:
            links.append({"playerID": pid, "lahmanID": chosen, "source": "wikidata" if lahman_wd else "name_birth"})
    only_nb = [(p.name_ko, p.name_en, ids[p.mykbo_id]) for p in pages
               for l in links if l["playerID"] == ids[p.mykbo_id] and l["source"] == "name_birth"]
    if only_nb:
        print(f"  이름·생년월일로만 이은 선수 {len(only_nb)}명: " + ", ".join(f"{k}({e})" for k, e, _ in only_nb[:20]))
    dup = [k for k, n in Counter(l["lahmanID"] for l in links).items() if n > 1]
    if dup:
        raise SystemExit(f"한 MLB 선수가 KBO 선수 여럿에 연결됨: {dup[:5]}")
    return links, dict(stats)


# ---------------------------------------------------------------- 쓰기

def write_csv(name: str, rows: list[dict], cols: list[str]) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    tmp = OUT_DIR / f"{name}.tmp"
    with tmp.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(cols)
        for r in rows:
            vals = []
            for c in cols:
                v = r.get(c)
                v = "" if v is None else str(v)
                if "," in v or '"' in v or "\n" in v:
                    raise SystemExit(f"{name}.{c}에 쉼표·따옴표가 들어감: {v!r} (앱 csv.ts가 해석하지 못한다)")
                vals.append(v)
            w.writerow(vals)
    tmp.replace(OUT_DIR / name)
    print(f"  → data/kbo/{name}  ({len(rows):,}행)")


def safe(s: str) -> str:
    return s.replace(",", " ").strip()


def load_manual_pitching(ids: dict[int, str], pit: list[dict]) -> list[dict]:
    """손으로 적은 투구 행. MyKBO에 그 선수 시즌이 생기면 MyKBO를 쓰고 수동 행은 버린다"""
    if not MANUAL_PIT.exists():
        return []
    have = {(r["playerID"], r["yearID"]) for r in pit}
    codes = {code for code, _, _ in TEAMS.values()}
    out = []
    with MANUAL_PIT.open(encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            pid, year = ids.get(int(r["mykboID"])), int(r["yearID"])
            if pid is None or r["teamID"] not in codes:
                raise SystemExit(f"수동 투구 행의 선수·팀을 모른다: {r}")
            if (pid, year) in have:
                print(f"수동 투구 행 무시 — MyKBO에 {year} {pid} 기록이 생겼다")
                continue
            stats = {k: to_int(r.get(k) or "") for k in PIT_OUT if k not in ("playerID", "yearID", "stint", "teamID", "lgID")}
            out.append({**stats, "playerID": pid, "yearID": year, "stint": 1, "teamID": r["teamID"], "lgID": LEAGUE})
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--report", action="store_true", help="파일을 쓰지 않고 요약만")
    args = ap.parse_args()

    pages = load_pages()
    if not pages:
        print("MyKBO 원본이 없습니다 — pipeline/fetch_kbo.py 를 먼저 실행하세요")
        return 1
    ids = assign_ids(pages)
    print(f"MyKBO 선수 페이지 {len(pages):,}개 (KBO 공식 ID 없음 {sum(1 for p in pages if not p.kbo_id)}명)")

    unknown = {r["team"] for p in pages for r in p.batting + p.pitching} - set(TEAMS)
    if unknown:
        raise SystemExit(f"모르는 MyKBO 팀 ID: {sorted(unknown)} — TEAMS 표에 추가할 것")

    bat, pit, short_ip = [], [], []
    for p in pages:
        pid = ids[p.mykbo_id]
        for r in with_stints(p.batting):
            bat.append({**{k: r.get(k) for k in BAT_COLS.values()}, "playerID": pid, "yearID": r["year"],
                        "stint": r["stint"], "teamID": TEAMS[r["team"]][0], "lgID": LEAGUE})
        for r in with_stints(p.pitching):
            if fix_short_innings(r):
                short_ip.append(f"{r['year']} {p.name_ko}")
            pit.append({**{k: r.get(k) for k in PIT_COLS.values() if k != "IP"}, "IPouts": r.get("IPouts"),
                        "playerID": pid, "yearID": r["year"], "stint": r["stint"],
                        "teamID": TEAMS[r["team"]][0], "lgID": LEAGUE})
    print(f"1이닝 미만 표기를 고친 투구 행 {len(short_ip)}개: " + ", ".join(short_ip))
    manual = load_manual_pitching(ids, pit)
    if manual:
        pit += manual
        print(f"수동 투구 행 {len(manual)}개 추가: " + ", ".join(f"{r['yearID']} {r['playerID']}" for r in manual))
    hf_names: dict[str, str] = {}
    supplement = load_hf()
    if supplement:
        hf_bat, hf_pit, hf_names = supplement
        print(f"수집본({HF_YEARS.start}–{HF_YEARS.stop - 1}) 병합")
        bat = merge_hf(bat, hf_bat, NULLABLE_BAT, "타격")
        pit = merge_hf(pit, hf_pit, NULLABLE_PIT, "투구")
    else:
        print("보강 수집본 없음 (data/raw/hf_juhonov) — MyKBO만")

    for rows, what in ((bat, "타격"), (pit, "투구")):
        dup = [k for k, n in Counter((r["playerID"], r["yearID"], r["stint"]) for r in rows).items() if n > 1]
        if dup:
            raise SystemExit(f"{what} 키 중복: {dup[:5]}")

    records = load_team_records()
    print(f"구단 시즌 성적 {len(records)}개" + ("" if records else " — fetch_kbo.py --teams 를 먼저 실행하세요(팀 승패가 빈다)"))
    seasons = season_completeness(bat, pit, records)
    teams = team_seasons(bat, pit, seasons, records)
    print(f"구장 계수 {sum(r['BPF'] != '' for r in teams)}팀-시즌 · 팀 득점·실점 {sum(r['R'] != '' for r in teams)}팀-시즌"
          + ("" if any(r["BPF"] != "" for r in teams) else " — fetch_kbo.py --splits 를 먼저 실행하세요(구장 보정이 빠진다)"))
    links, link_stats = match_mlb(pages, ids)

    first_year: dict[str, int] = {}
    last_year: dict[str, int] = {}
    for r in bat + pit:
        first_year[r["playerID"]] = min(first_year.get(r["playerID"], 9999), r["yearID"])
        last_year[r["playerID"]] = max(last_year.get(r["playerID"], 0), r["yearID"])
    mlb_of = {l["playerID"]: l["lahmanID"] for l in links}
    people = []
    for p in pages:
        pid = ids[p.mykbo_id]
        by, bm, bd = p.birth if p.birth else ("", "", "")
        people.append({
            "playerID": pid, "nameFull": safe(p.name_ko or p.name_en), "nameKor": safe(p.name_ko),
            "nameEng": safe(p.name_en), "birthYear": by, "birthMonth": bm, "birthDay": bd,
            "height": p.height_cm, "weight": p.weight_kg, "bats": p.bats, "throws": p.throws,
            "position": safe(p.position or ""), "debut": first_year.get(pid, ""), "finalGame": "",
            "lastSeason": last_year.get(pid, ""), "kboID": p.kbo_id or "", "mykboID": p.mykbo_id,
            "lahmanID": mlb_of.get(pid, ""), "source": "mykbo",
        })
    # 수집본에만 있는 선수(그 전에 은퇴): 이름만 있다. 2000년 이전 시즌은 없다
    in_people = {x["playerID"] for x in people}
    pitchers = {r["playerID"] for r in pit}
    batters_ab = Counter()
    for r in bat:
        batters_ab[r["playerID"]] += r["AB"] or 0
    for pid in sorted({r["playerID"] for r in bat + pit} - in_people):
        people.append({
            "playerID": pid, "nameFull": hf_names.get(pid, pid), "nameKor": hf_names.get(pid, ""), "nameEng": "",
            "birthYear": "", "birthMonth": "", "birthDay": "", "height": "", "weight": "", "bats": "", "throws": "",
            # 대표 포지션: 투구 기록이 있고 타수가 거의 없으면 투수
            "position": "P" if pid in pitchers and batters_ab[pid] < 50 else "",
            "debut": first_year.get(pid, ""), "finalGame": "", "lastSeason": last_year.get(pid, ""),
            "kboID": pid, "mykboID": "", "lahmanID": "", "source": "hf",
        })
    # 보강 선수의 MLB 연결: Wikidata 공식 ID 대응만 (인물 정보가 없어 생년월일 맞춤은 못 한다)
    by_bbref, _ = load_lahman_people()
    wd = load_wikidata()
    linked = {l["lahmanID"] for l in links}
    for person in people:
        if person["source"] != "hf":
            continue
        lahman = by_bbref.get(wd.get(person["playerID"], ""))
        if lahman and lahman not in linked:
            person["lahmanID"] = lahman
            links.append({"playerID": person["playerID"], "lahmanID": lahman, "source": "wikidata"})
            linked.add(lahman)
            link_stats["wikidata_hf"] = link_stats.get("wikidata_hf", 0) + 1

    complete_years = [s["yearID"] for s in seasons if s["complete"]]
    core_years = [s["yearID"] for s in seasons if s["level"] == "core"]
    print(f"시즌 {len(seasons)}개 · 완전한 시즌 {len(complete_years)}개"
          + (f" ({min(complete_years)}–{max(complete_years)})" if complete_years else "")
          + f" · 보강 시즌(core) {len(core_years)}개" + (f" {core_years}" if core_years else ""))
    gaps = [y for y in range(min(complete_years), max(complete_years) + 1) if y not in complete_years] if complete_years else []
    if gaps:
        print(f"  완전한 시즌 사이에 빠진 해: {gaps}")
    for srow in seasons:
        if srow["pitGap"]:
            print(f"  {srow['yearID']} 투수 쪽 합 − 공식 합계: {srow['pitGap']} (수준 {srow['level']})")
        if srow["yearID"] >= SUPPLEMENT_YEARS.stop and not srow["complete"]:
            print(f"  {srow['yearID']} 완전하지 않음: 리그 합 차(타−투) H {srow['dH']} HR {srow['dHR']} · "
                  f"팀 성적 {'있음' if srow['teamRecords'] else '없음'} · 주요 빈 칸 [{srow['majorNull']}]")
    print(f"MLB 연결 {len(links)}명 — {link_stats}")

    if args.report:
        for s in seasons:
            print("  ", s)
        return 0

    write_csv("People.csv", people, list(people[0].keys()))
    write_csv("Batting.csv", sorted(bat, key=lambda r: (r["playerID"], r["yearID"], r["stint"])), BAT_OUT)
    write_csv("Pitching.csv", sorted(pit, key=lambda r: (r["playerID"], r["yearID"], r["stint"])), PIT_OUT)
    write_csv("Teams.csv", teams, list(teams[0].keys()))
    write_csv("TeamsFranchises.csv",
              [{"franchID": k, "franchName": v[0], "active": "Y" if v[1] else "N", "NAassoc": ""}
               for k, v in FRANCHISES.items()],
              ["franchID", "franchName", "active", "NAassoc"])
    write_csv("Seasons.csv", seasons, list(seasons[0].keys()))
    write_csv("MlbLinks.csv", links, ["playerID", "lahmanID", "source"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
