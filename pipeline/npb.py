"""NPB 정규화: 일본어 위키백과 선수 문서(data/raw/jawiki) → Lahman 모양 CSV (data/npb).

    pipeline/.venv/Scripts/python -I pipeline/npb.py            # 정규화 + 검산
    pipeline/.venv/Scripts/python -I pipeline/npb.py --report   # 쓰지 않고 요약만

원천은 CC BY-SA 4.0 이다. 여기서 나온 표도 같은 조건을 따른다 — 화면에 낼 때 출처(문서 이름·판 번호는 Sources.csv)와
라이선스를 적고, 조건이 다른 자료(MyKBO·Savant)와 한 표에 섞지 않는다. 상세: docs/npb.md

출력 (git 제외, 언제든 다시 만들 수 있다). 컬럼 이름은 Lahman과 같게 두고 NPB에만 있는 값은 덧붙인다 → 앱(src/lib/lahman.ts)이 그대로 읽는다
  People.csv           playerID(NPB 선수 ID) · nameFull(화면 이름) · nameEng(일본어·영문 표기) · 생년월일·사망일 · 투타 · 키·몸무게 ·
                       대표 포지션 · 첫 시즌 · MLB(lahmanID)·KBO(kboID) 연결 · 위키 문서 판 번호(출처 링크)
  Batting.csv          Lahman Batting 컬럼 + PA·GIDP + half(1936–38년의 春·夏·秋)
  Pitching.csv         Lahman Pitching 컬럼 + HLD·NBB(무사사구 완투) + half + ERA(그해 공식 계산법의 값 — 1982년까지 지금 계산과 다르다)
  Teams.csv            팀 시즌 하나에 한 줄 (1936–38년은 봄·가을 합). LgWin = 정규 순위 1위, WSWin = 일본시리즈 우승
  TeamsFranchises.csv  구단 계보
  Seasons.csv          시즌별 완전성 — 투수 승·패 합과 팀 순위표, 선발 수와 팀 경기 수, 타자 타석 ÷ 상대 타자
  Sources.csv          선수 → 위키 문서 이름·판 번호·시각 (출처 표시)
  Issues.csv           검산에서 어긋난 행. '고침'은 두 검산이 같은 칸을 가리켜 바로잡은 것이고, 나머지는 적어만 둔다

규칙
  * `--`·빈 칸 = 미기록(null). 0과 다르다
  * 구단은 링크가 가리키는 문서로 정한다(표기는 '巨人'처럼 줄인 이름이고, 이름을 바꾼 구단은 한 칸에 여러 이름이 겹친다).
    그해 이름은 계보 표(FRANCHISES)에서 읽는다
  * MLB·KBO·독립리그 등 다른 리그 행은 싣지 않는다. MLB 행은 Lahman과 대조하는 검산에만 쓴다
  * 1936–38년은 봄·여름·가을이 따로다 → half 칸에 적고 stint를 나눈다(시즌 합은 같은 해 행의 합)
  * teamID는 그해 구단의 한국어 줄임 이름이다(요미우리·난카이·소프트뱅크). 기록표·순위에 그대로 보인다. 계보는 franchID로 묶는다
  * 화면 이름: Wikidata 한국어 이름 → 가나 읽기를 표기법대로 옮긴 것(kana_hangul.py) → 영문(외국인) → 일본어
"""

from __future__ import annotations

import argparse
import csv
import gzip
import json
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

# -I(격리) 모드는 스크립트 폴더를 import 경로에서 뺀다
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kana_hangul import kana_to_hangul, loose_key  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")

APP_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = APP_DIR / "data" / "raw" / "jawiki"
WIKIDATA_FILE = APP_DIR / "data" / "raw" / "wikidata" / "npb_links.json"
LAHMAN_DIR = APP_DIR / "data" / "lahman"
OUT_DIR = APP_DIR / "data" / "npb"

# ---------------------------------------------------------------- 표 해석

# 머리글을 만드는 틀이 칸 순서를 정한다(틀 원문 확인 2026-12-23). 앞 두 칸은 연도·구단
BAT_COLS = ["G", "PA", "AB", "R", "H", "2B", "3B", "HR", "TB", "RBI", "SB", "CS", "SH", "SF", "BB", "IBB", "HBP", "SO",
            "GIDP", "AVG", "OBP", "SLG", "OPS"]
PIT_COLS = ["G", "GS", "CG", "SHO", "NBB", "W", "L", "SV", "HLD", "WPCT", "BFP", "IPouts", "H", "HR", "BB", "IBB", "HBP",
            "SO", "WP", "BK", "R", "ER", "ERA", "WHIP"]
RATES = {"AVG", "OBP", "SLG", "OPS", "WPCT", "ERA", "WHIP"}
HEADER = re.compile(r"\{\{\s*(?:[Tt]emplate:)?(年度別打撃成績|投手成績)\s*(?:\|[^}]*)?\}\}")

COMMENT = re.compile(r"<!--.*?-->", re.S)
REF = re.compile(r"<ref[^>/]*/>|<ref[^>]*>.*?</ref>", re.S | re.I)
LINK = re.compile(r"\[\[([^\]|]+)(?:\|([^\]]*))?\]\]")


def split_outside(s: str, sep: str) -> list[str]:
    """[[…|…]]·{{…|…}} 안의 구분자는 건드리지 않고 나눈다"""
    out, buf, depth, i = [], "", 0, 0
    while i < len(s):
        two = s[i:i + 2]
        if two in ("[[", "{{"):
            depth, buf, i = depth + 1, buf + two, i + 2
        elif two in ("]]", "}}"):
            depth, buf, i = max(0, depth - 1), buf + two, i + 2
        elif depth == 0 and s.startswith(sep, i):
            out.append(buf)
            buf, i = "", i + len(sep)
        else:
            buf, i = buf + s[i], i + 1
    out.append(buf)
    return out


def parse_cell(raw: str) -> tuple[str, int, int]:
    """칸 → (글, 세로로 합친 수, 가로로 합친 수)"""
    parts = split_outside(raw, "|")
    attr = parts[0] if len(parts) > 1 else ""
    text = "|".join(parts[1:]) if len(parts) > 1 else raw
    span = [re.search(rf"{k}\s*=\s*[\"']?\s*(\d+)", attr, re.I) for k in ("rowspan", "colspan")]
    return text, *(int(m.group(1)) if m else 1 for m in span)


def table_rows(lines: list[str]) -> list[tuple[bool, list[str]]]:
    """위키 표 줄 → (머리줄 여부, 칸 글) 목록. 합친 칸은 펴서 채운다"""
    raw: list[tuple[bool, list[tuple[str, int, int]]]] = []
    cur: list[tuple[str, int, int]] = []
    head = False
    for line in lines + ["|-"]:
        s = line.strip()
        if not s or s.startswith("|+"):
            continue
        if s.startswith("|-"):
            if cur:
                raw.append((head, cur))
            cur, head = [], False
        elif s[0] in "|!":
            if s[0] == "!" and not cur:
                head = True
            for part in split_outside(s[1:], "||"):
                cur += [parse_cell(c) for c in (split_outside(part, "!!") if s[0] == "!" else [part])]
        elif cur:  # 줄이 나뉜 칸
            text, r, c = cur[-1]
            cur[-1] = (text + " " + s, r, c)

    out = []
    pending: dict[int, tuple[str, int]] = {}
    for head, cells in raw:
        line: list[str] = []
        k = 0
        while k < len(cells) or len(line) in pending:
            col = len(line)
            if col in pending:
                text, left = pending.pop(col)
                line.append(text)
                if left > 1:
                    pending[col] = (text, left - 1)
                continue
            text, r, c = cells[k]
            k += 1
            for _ in range(c):
                if r > 1:
                    pending[len(line)] = (text, r - 1)
                line.append(text)
        out.append((head, line))
    return out


def record_tables(text: str):
    """문서의 성적 표마다 (종류, 바로 위 절 제목, 줄 목록)"""
    text = REF.sub("", COMMENT.sub("", text))
    for m in HEADER.finditer(text):
        lines, depth = [], 0
        for line in text[m.end():].split("\n"):
            s = line.strip()
            if s.startswith("{|"):
                depth += 1
            elif s.startswith("|}") and not s.startswith("|}}"):
                if depth == 0:
                    break
                depth -= 1
            elif depth == 0:
                lines.append(line)
        heads = re.findall(r"^=+\s*(.*?)\s*=+\s*$", text[:m.start()], re.M)
        yield ("bat" if m.group(1) == "年度別打撃成績" else "pit"), (heads[-1] if heads else ""), table_rows(lines)


def plain(s: str) -> str:
    """꾸밈(굵게·색·각주·크기)을 벗긴 글. 링크는 보이는 글로"""
    s = LINK.sub(lambda m: m.group(2) or m.group(1), s)
    s = re.sub(r"'''?", "", s)
    s = re.sub(r"<br\s*/?>", " ", s, flags=re.I)
    s = re.sub(r"<[^>]+>", "", s)
    s = re.sub(r"\{\{\s*(?:efn2?|refnest|r|sfn|注)\s*\|(?:[^{}]|\{\{[^{}]*\}\})*\}\}", "", s, flags=re.I)
    for _ in range(3):  # 겹친 틀은 안쪽부터: 마지막 칸이 보이는 글이다 ({{Color|red|401}} · {{by2|1998}} · {{0}})
        s = re.sub(r"\{\{\s*0\s*(?:\|[^{}]*)?\}\}", "", s)
        s = re.sub(r"\{\{[^{}|]*\|(?:[^{}]*\|)?([^{}|]*)\}\}", r"\1", s)
    s = re.sub(r"\{\{[^{}]*\}\}", "", s)
    return unicodedata.normalize("NFKC", s.replace("&nbsp;", " ")).strip()


def parse_ip(v: str) -> int | None:
    """이닝 → 아웃 수. 소수 첫째 자리는 1/3 단위다(230.1 = 230⅓). 다른 자리면 None"""
    m = re.fullmatch(r"(\d+)(?:\.(\d))?", v)
    if m and (m.group(2) or "0") in "012":
        return int(m.group(1)) * 3 + int(m.group(2) or 0)
    m = re.fullmatch(r"(\d+)?\s*([12])[/⁄]3", v)   # NFKC가 ⅓을 1⁄3으로 푼다
    return int(m.group(1) or 0) * 3 + int(m.group(2)) if m else None


BLANK = re.compile(r"^[-‐−–—ー.\s]*$")


def parse_value(col: str, text: str) -> tuple[object, bool]:
    """(값, 읽었는지). 미기록 표시는 (None, True)"""
    v = plain(text)
    if BLANK.match(v):
        return None, True
    v = v.strip("*※†#'").replace(",", "").strip()
    if v == "∞":   # 아웃 없이 자책점을 준 시즌의 평균자책점
        return None, True
    if col not in RATES:
        v = re.sub(r"\.0+$", "", v)
    if col == "IPouts":
        outs = parse_ip(v)
        return outs, outs is not None
    try:
        return (float(v) if col in RATES else int(v)), True
    except ValueError:
        return None, False


# ---------------------------------------------------------------- 구단 계보

# (구단 ID, 한국어 대표 이름, 위키 문서 이름들, [(첫해, 마지막 해, 그해 한국어 이름, 그해 일본어 이름, 리그)])
# 리그: JBL = 1리그 시대(1936–49), CL = 센트럴, PL = 퍼시픽. 해 중간에 이름을 바꾼 구단은 시즌을 마친 이름을 쓴다
FRANCHISES = [
    ("YOM", "요미우리 자이언츠", ["読売ジャイアンツ", "東京巨人軍"], [
        (1936, 1946, "도쿄 교진군", "東京巨人軍", "JBL"), (1947, 1949, "요미우리 자이언츠", "読売ジャイアンツ", "JBL"),
        (1950, 9999, "요미우리 자이언츠", "読売ジャイアンツ", "CL")]),
    ("HAN", "한신 타이거스", ["阪神タイガース", "大阪タイガース"], [
        (1936, 1939, "오사카 타이거스", "大阪タイガース", "JBL"), (1940, 1944, "한신군", "阪神軍", "JBL"),
        (1946, 1949, "오사카 타이거스", "大阪タイガース", "JBL"), (1950, 1960, "오사카 타이거스", "大阪タイガース", "CL"),
        (1961, 9999, "한신 타이거스", "阪神タイガース", "CL")]),
    ("CHU", "주니치 드래건스", ["中日ドラゴンズ", "名古屋ドラゴンズ"], [
        (1936, 1943, "나고야군", "名古屋軍", "JBL"), (1944, 1944, "산교군", "産業軍", "JBL"),
        (1946, 1946, "주부닛폰", "中部日本", "JBL"), (1947, 1949, "주니치 드래건스", "中日ドラゴンズ", "JBL"),
        (1950, 1950, "주니치 드래건스", "中日ドラゴンズ", "CL"), (1951, 1953, "나고야 드래건스", "名古屋ドラゴンズ", "CL"),
        (1954, 9999, "주니치 드래건스", "中日ドラゴンズ", "CL")]),
    ("ORX", "오릭스 버펄로스", ["オリックス・バファローズ", "オリックスバファローズ", "オリックス・ブルーウェーブ", "オリックス・ブレーブス", "阪急ブレーブス"], [
        (1936, 1946, "한큐군", "阪急軍", "JBL"), (1947, 1949, "한큐 브레이브스", "阪急ブレーブス", "JBL"),
        (1950, 1988, "한큐 브레이브스", "阪急ブレーブス", "PL"), (1989, 1990, "오릭스 브레이브스", "オリックス・ブレーブス", "PL"),
        (1991, 2004, "오릭스 블루웨이브", "オリックス・ブルーウェーブ", "PL"),
        (2005, 9999, "오릭스 버펄로스", "オリックス・バファローズ", "PL")]),
    ("SBH", "후쿠오카 소프트뱅크 호크스", ["福岡ソフトバンクホークス", "福岡ダイエーホークス", "南海ホークス"], [
        (1938, 1943, "난카이군", "南海軍", "JBL"), (1944, 1944, "긴키닛폰", "近畿日本", "JBL"),
        (1946, 1946, "긴키 그레이트링", "近畿グレートリング", "JBL"), (1947, 1949, "난카이 호크스", "南海ホークス", "JBL"),
        (1950, 1988, "난카이 호크스", "南海ホークス", "PL"), (1989, 2004, "후쿠오카 다이에 호크스", "福岡ダイエーホークス", "PL"),
        (2005, 9999, "후쿠오카 소프트뱅크 호크스", "福岡ソフトバンクホークス", "PL")]),
    ("NHF", "홋카이도 닛폰햄 파이터스", ["北海道日本ハムファイターズ", "北海道日本ハム", "日本ハムファイターズ", "東映フライヤーズ", "日拓ホームフライヤーズ",
                                   "東急フライヤーズ", "急映フライヤーズ", "セネタース (1946年)", "東京セネタース (1946年)"], [
        (1946, 1946, "세네터스", "セネタース", "JBL"), (1947, 1947, "도큐 플라이어스", "東急フライヤーズ", "JBL"),
        (1948, 1948, "규에이 플라이어스", "急映フライヤーズ", "JBL"), (1949, 1949, "도큐 플라이어스", "東急フライヤーズ", "JBL"),
        (1950, 1953, "도큐 플라이어스", "東急フライヤーズ", "PL"), (1954, 1972, "도에이 플라이어스", "東映フライヤーズ", "PL"),
        (1973, 1973, "닛타쿠홈 플라이어스", "日拓ホームフライヤーズ", "PL"), (1974, 2003, "닛폰햄 파이터스", "日本ハムファイターズ", "PL"),
        (2004, 9999, "홋카이도 닛폰햄 파이터스", "北海道日本ハムファイターズ", "PL")]),
    ("LOT", "지바 롯데 마린스", ["千葉ロッテマリーンズ", "ロッテオリオンズ", "東京オリオンズ", "毎日オリオンズ", "大毎オリオンズ"], [
        (1950, 1957, "마이니치 오리온스", "毎日オリオンズ", "PL"), (1958, 1963, "다이마이 오리온스", "毎日大映オリオンズ", "PL"),
        (1964, 1968, "도쿄 오리온스", "東京オリオンズ", "PL"), (1969, 1991, "롯데 오리온스", "ロッテオリオンズ", "PL"),
        (1992, 9999, "지바 롯데 마린스", "千葉ロッテマリーンズ", "PL")]),
    ("SEI", "사이타마 세이부 라이온스", ["埼玉西武ライオンズ", "西武ライオンズ", "西鉄ライオンズ", "西鉄クリッパース", "太平洋クラブライオンズ",
                                   "クラウンライターライオンズ"], [
        (1950, 1950, "니시테쓰 클리퍼스", "西鉄クリッパース", "PL"), (1951, 1972, "니시테쓰 라이온스", "西鉄ライオンズ", "PL"),
        (1973, 1976, "다이헤이요클럽 라이온스", "太平洋クラブライオンズ", "PL"),
        (1977, 1978, "크라운라이터 라이온스", "クラウンライターライオンズ", "PL"), (1979, 2007, "세이부 라이온스", "西武ライオンズ", "PL"),
        (2008, 9999, "사이타마 세이부 라이온스", "埼玉西武ライオンズ", "PL")]),
    ("DNA", "요코하마 DeNA 베이스타스", ["横浜DeNAベイスターズ", "横浜ベイスターズ", "大洋ホエールズ", "横浜大洋ホエールズ", "洋松ロビンス",
                                    "大洋松竹ロビンス"], [
        (1950, 1952, "다이요 웨일스", "大洋ホエールズ", "CL"), (1953, 1953, "다이요쇼치쿠 로빈스", "大洋松竹ロビンス", "CL"),
        (1954, 1954, "요쇼 로빈스", "洋松ロビンス", "CL"), (1955, 1977, "다이요 웨일스", "大洋ホエールズ", "CL"),
        (1978, 1992, "요코하마 다이요 웨일스", "横浜大洋ホエールズ", "CL"), (1993, 2011, "요코하마 베이스타스", "横浜ベイスターズ", "CL"),
        (2012, 9999, "요코하마 DeNA 베이스타스", "横浜DeNAベイスターズ", "CL")]),
    ("HIR", "히로시마 도요 카프", ["広島東洋カープ", "広島カープ"], [
        (1950, 1967, "히로시마 카프", "広島カープ", "CL"), (1968, 9999, "히로시마 도요 카프", "広島東洋カープ", "CL")]),
    ("YAK", "도쿄 야쿠르트 스왈로스", ["東京ヤクルトスワローズ", "ヤクルトスワローズ", "国鉄スワローズ", "サンケイスワローズ", "サンケイアトムズ",
                                 "アトムズ", "ヤクルトアトムズ"], [
        (1950, 1964, "고쿠테쓰 스왈로스", "国鉄スワローズ", "CL"), (1965, 1965, "산케이 스왈로스", "サンケイスワローズ", "CL"),
        (1966, 1968, "산케이 아톰스", "サンケイアトムズ", "CL"), (1969, 1969, "아톰스", "アトムズ", "CL"),
        (1970, 1973, "야쿠르트 아톰스", "ヤクルトアトムズ", "CL"), (1974, 2005, "야쿠르트 스왈로스", "ヤクルトスワローズ", "CL"),
        (2006, 9999, "도쿄 야쿠르트 스왈로스", "東京ヤクルトスワローズ", "CL")]),
    ("RAK", "도호쿠 라쿠텐 골든이글스", ["東北楽天ゴールデンイーグルス"], [
        (2005, 9999, "도호쿠 라쿠텐 골든이글스", "東北楽天ゴールデンイーグルス", "PL")]),
    ("KIN", "오사카 긴테쓰 버펄로스", ["大阪近鉄バファローズ", "近鉄バファローズ", "近鉄パールス", "近鉄バファロー"], [
        (1950, 1958, "긴테쓰 펄스", "近鉄パールス", "PL"), (1959, 1961, "긴테쓰 버펄로", "近鉄バファロー", "PL"),
        (1962, 1998, "긴테쓰 버펄로스", "近鉄バファローズ", "PL"), (1999, 2004, "오사카 긴테쓰 버펄로스", "大阪近鉄バファローズ", "PL")]),
    ("SHO", "쇼치쿠 로빈스", ["松竹ロビンス", "大東京軍", "ライオン軍", "朝日軍", "パシフィック (プロ野球)", "太陽ロビンス", "大陽ロビンス"], [
        (1936, 1936, "다이도쿄군", "大東京軍", "JBL"), (1937, 1940, "라이온군", "ライオン軍", "JBL"),
        (1941, 1944, "아사히군", "朝日軍", "JBL"), (1946, 1946, "퍼시픽", "パシフィック", "JBL"),
        (1947, 1947, "다이요 로빈스(太陽)", "太陽ロビンス", "JBL"), (1948, 1949, "다이요 로빈스(大陽)", "大陽ロビンス", "JBL"),
        (1950, 1952, "쇼치쿠 로빈스", "松竹ロビンス", "CL")]),
    ("DAI", "다이에이 스타스", ["大映スターズ", "大映ユニオンズ", "金星スターズ", "ゴールドスター", "ゴールドスター (プロ野球)"], [
        (1946, 1946, "골드스타", "ゴールドスター", "JBL"), (1947, 1948, "긴세이 스타스", "金星スターズ", "JBL"),
        (1949, 1949, "다이에이 스타스", "大映スターズ", "JBL"), (1950, 1956, "다이에이 스타스", "大映スターズ", "PL"),
        (1957, 1957, "다이에이 유니온스", "大映ユニオンズ", "PL")]),
    ("TAK", "다카하시 유니온스", ["高橋ユニオンズ", "トンボユニオンズ"], [
        (1954, 1954, "다카하시 유니온스", "高橋ユニオンズ", "PL"), (1955, 1955, "톤보 유니온스", "トンボユニオンズ", "PL"),
        (1956, 1956, "다카하시 유니온스", "高橋ユニオンズ", "PL")]),
    ("NNP", "니시닛폰 파이리츠", ["西日本パイレーツ"], [(1950, 1950, "니시닛폰 파이리츠", "西日本パイレーツ", "CL")]),
    ("KNK", "나고야 긴코군", ["名古屋金鯱軍"], [(1936, 1940, "나고야 긴코군", "名古屋金鯱軍", "JBL")]),
    ("TSB", "도쿄 세네터스", ["東京セネタース", "翼軍"], [
        (1936, 1939, "도쿄 세네터스", "東京セネタース", "JBL"), (1940, 1940, "쓰바사군", "翼軍", "JBL")]),
    ("TYW", "다이요군·니시테쓰군", ["大洋軍", "西鉄軍", "大洋軍 (プロ野球)", "西鉄軍 (プロ野球)"], [
        (1941, 1942, "다이요군", "大洋軍", "JBL"), (1943, 1943, "니시테쓰군", "西鉄軍", "JBL")]),
    ("EAG", "야마토군", ["大和軍", "後楽園イーグルス", "黒鷲軍", "イーグルス (プロ野球)"], [
        (1937, 1940, "이글스", "イーグルス", "JBL"), (1941, 1942, "구로와시군", "黒鷲軍", "JBL"), (1943, 1943, "야마토군", "大和軍", "JBL")]),
]
# 그해 일본어 이름 → 기록표에 쓰는 한국어 줄임 이름 (teamID). 같은 해에 겹치면 안 된다(main에서 확인)
SHORT_NAMES = {
    "東京巨人軍": "교진", "読売ジャイアンツ": "요미우리", "大阪タイガース": "오사카", "阪神軍": "한신", "阪神タイガース": "한신",
    "名古屋軍": "나고야", "産業軍": "산교", "中部日本": "주부닛폰", "中日ドラゴンズ": "주니치", "名古屋ドラゴンズ": "나고야",
    "阪急軍": "한큐", "阪急ブレーブス": "한큐", "オリックス・ブレーブス": "오릭스", "オリックス・ブルーウェーブ": "오릭스",
    "オリックス・バファローズ": "오릭스", "南海軍": "난카이", "近畿日本": "긴키닛폰", "近畿グレートリング": "그레이트링",
    "南海ホークス": "난카이", "福岡ダイエーホークス": "다이에", "福岡ソフトバンクホークス": "소프트뱅크", "セネタース": "세네터스",
    "東急フライヤーズ": "도큐", "急映フライヤーズ": "규에이", "東映フライヤーズ": "도에이", "日拓ホームフライヤーズ": "닛타쿠",
    "日本ハムファイターズ": "닛폰햄", "北海道日本ハムファイターズ": "닛폰햄", "毎日オリオンズ": "마이니치", "毎日大映オリオンズ": "다이마이",
    "東京オリオンズ": "도쿄", "ロッテオリオンズ": "롯데", "千葉ロッテマリーンズ": "롯데", "西鉄クリッパース": "니시테쓰",
    "西鉄ライオンズ": "니시테쓰", "太平洋クラブライオンズ": "다이헤이요", "クラウンライターライオンズ": "크라운", "西武ライオンズ": "세이부",
    "埼玉西武ライオンズ": "세이부", "大洋ホエールズ": "다이요", "大洋松竹ロビンス": "요쇼", "洋松ロビンス": "요쇼",
    "横浜大洋ホエールズ": "다이요", "横浜ベイスターズ": "요코하마", "横浜DeNAベイスターズ": "DeNA", "広島カープ": "히로시마",
    "広島東洋カープ": "히로시마", "国鉄スワローズ": "고쿠테쓰", "サンケイスワローズ": "산케이", "サンケイアトムズ": "산케이",
    "アトムズ": "아톰스", "ヤクルトアトムズ": "야쿠르트", "ヤクルトスワローズ": "야쿠르트", "東京ヤクルトスワローズ": "야쿠르트",
    "東北楽天ゴールデンイーグルス": "라쿠텐", "近鉄パールス": "긴테쓰", "近鉄バファロー": "긴테쓰", "近鉄バファローズ": "긴테쓰",
    "大阪近鉄バファローズ": "긴테쓰", "大東京軍": "다이도쿄", "ライオン軍": "라이온", "朝日軍": "아사히", "パシフィック": "퍼시픽",
    "太陽ロビンス": "다이요", "大陽ロビンス": "다이요", "松竹ロビンス": "쇼치쿠", "ゴールドスター": "골드스타", "金星スターズ": "긴세이",
    "大映スターズ": "다이에이", "大映ユニオンズ": "다이에이", "高橋ユニオンズ": "다카하시", "トンボユニオンズ": "톤보",
    "西日本パイレーツ": "니시닛폰", "名古屋金鯱軍": "긴코", "東京セネタース": "세네터스", "翼軍": "쓰바사", "大洋軍": "다이요",
    "西鉄軍": "니시테쓰", "イーグルス": "이글스", "黒鷲軍": "구로와시", "大和軍": "야마토",
}
ARTICLE_TO_FRANCHISE = {a: f[0] for f in FRANCHISES for a in f[2]}
FRANCHISE_YEARS = {f[0]: f[3] for f in FRANCHISES}


def team_in_year(franch: str, year: int) -> tuple[str, str, str] | None:
    """그해의 (한국어 이름, 일본어 이름, 리그). 구단이 없던 해면 None"""
    for first, last, ko, ja, lg in FRANCHISE_YEARS[franch]:
        if first <= year <= last:
            return ko, ja, lg
    return None


def team_id(franch: str, year: int) -> str:
    return SHORT_NAMES[team_in_year(franch, year)[1]]


# ---------------------------------------------------------------- 문서 읽기

YEAR = re.compile(r"(?:19|20)\d{2}")
HALF = re.compile(r"[春夏秋]")
SUBTOTAL = re.compile(r"計$")


def load_pages() -> list[dict]:
    """받은 문서 전부. 같은 문서가 여러 묶음에 있으면 나중 것이 이긴다"""
    seen: dict[str, dict] = {}
    for path in sorted((RAW_DIR / "shards").glob("*.jsonl.gz")):
        with gzip.open(path, "rt", encoding="utf-8") as f:
            for line in f:
                d = json.loads(line)
                seen[d["requested"]] = d
    # 옛 이름으로 받은 문서와 새 이름으로 받은 문서가 같으면 하나만: 최신 판, 판이 같으면 지금 문서 이름으로 받은 쪽
    pages: dict[int, dict] = {}
    for d in sorted(seen.values(), key=lambda d: (d["revid"], d["requested"] == d["title"])):
        pages[d["pageid"]] = d
    return sorted(pages.values(), key=lambda d: d["title"])


def team_cell(text: str) -> tuple[str | None, str]:
    """구단 칸 → (링크 문서 이름, 보이는 글)"""
    m = LINK.search(text)
    return (m.group(1).split("#")[0].replace("_", " ").strip() if m else None), re.sub(r"\s+", " ", plain(text))


def parse_document(text: str) -> tuple[list[dict], list[dict], list[tuple]]:
    """문서 → (시즌 행, 합계 행, 읽지 못한 칸)"""
    seasons, totals, bad = [], [], []
    for index, (kind, heading, rows) in enumerate(record_tables(text)):
        cols = BAT_COLS if kind == "bat" else PIT_COLS
        for head, cells in rows:
            if len(cells) != len(cols) + 2:
                bad.append((kind, plain(cells[0]), "칸 수", str(len(cells))))
                continue
            values = {}
            label = plain(cells[0])
            for col, cell in zip(cols, cells[2:]):
                values[col], ok = parse_value(col, cell)
                if not ok:
                    bad.append((kind, label, col, plain(cell)[:40]))
            row = {"kind": kind, "table": index, "heading": heading, "label": label, "values": values}
            link, team = team_cell(cells[1])
            years = YEAR.findall(label)
            if head or SUBTOTAL.search(team) or SUBTOTAL.search(label) or not years:
                totals.append(row)
                continue
            half = HALF.search(label)
            seasons.append({**row, "year": int(years[0]), "years": len(set(years)), "half": half.group() if half else "",
                            "link": link, "team": team, "yearText": cells[0]})
    return seasons, totals, bad


# 링크 없이 줄인 이름만 적은 구단 칸
NPB_LABELS = {
    "巨人": "YOM", "阪神": "HAN", "大阪": "HAN", "中日": "CHU", "名古屋": "CHU", "オリックス": "ORX", "阪急": "ORX",
    "ソフトバンク": "SBH", "ダイエー": "SBH", "南海": "SBH", "日本ハム": "NHF", "東映": "NHF", "東急": "NHF", "日拓": "NHF",
    "ロッテ": "LOT", "毎日": "LOT", "大毎": "LOT", "東京": "LOT", "西武": "SEI", "西鉄": "SEI", "太平洋": "SEI", "クラウン": "SEI",
    "DeNA": "DNA", "横浜": "DNA", "大洋": "DNA", "広島": "HIR", "ヤクルト": "YAK", "国鉄": "YAK", "サンケイ": "YAK", "アトムズ": "YAK",
    "楽天": "RAK", "近鉄": "KIN", "松竹": "SHO", "大映": "DAI", "高橋": "TAK", "西日本": "NNP", "洋松": "DNA", "朝日": "SHO",
    "セネタース": "TSB",
}


def label_franchise(label: str) -> str | None:
    """줄인 이름 → 구단. 한 칸에 옛 이름과 새 이름이 겹쳐 있으면('クラウン 西武') 모두 같은 구단일 때만"""
    found = {NPB_LABELS.get(x) for x in label.split()}
    return found.pop() if len(found) == 1 else None


def assign_teams(seasons: list[dict]) -> list[tuple]:
    """시즌 행마다 구단(franch)을 단다. 다른 리그면 None. 구단이 없던 해를 가리키면 문제로 돌려준다"""
    problems = []
    # 이 문서에서 같은 표기가 다른 리그 팀 링크로 쓰였으면 링크 없는 칸도 그 팀이다 ('ロッテ'가 KBO 롯데인 문서)
    foreign = {r["team"] for r in seasons if r["link"] and r["link"] not in ARTICLE_TO_FRANCHISE}
    native = {r["team"]: ARTICLE_TO_FRANCHISE[r["link"]] for r in seasons if r["link"] in ARTICLE_TO_FRANCHISE}
    for r in seasons:
        franch = ARTICLE_TO_FRANCHISE.get(r["link"] or "")
        if franch is None and r["link"] is None:
            franch = native.get(r["team"]) or (None if r["team"] in foreign else label_franchise(r["team"]))
        # 독립리그·2군·윈터리그 절의 표는 1군 기록이 아니다
        if franch and re.search(r"独立|二軍|ファーム|ウィンター|BCリーグ|アイランド", r["heading"]):
            franch = None
        if franch and (r["years"] > 1 or not team_in_year(franch, r["year"])):
            problems.append((r["kind"], r["label"], "구단·연도", f"{r['link'] or ''} {r['team']}"))
            franch = None
        r["franch"] = franch
    return problems


# ---------------------------------------------------------------- 행 안의 검산

def official_era(er: int, outs: int, year: int) -> float | None:
    """그해 공식 계산법의 평균자책점. 이닝의 끝수 처리가 달랐다(받은 문서에서 해마다 확인, 2026-12-23):
    1963년까지 올림 · 1964–82년 반올림(1/3 버림, 2/3 올림) · 1983년부터 끝수 그대로"""
    innings = -(-outs // 3) if year <= 1963 else round(outs / 3) if year <= 1982 else outs / 3
    return er * 9 / innings if innings else None


def check_row(kind: str, v: dict, year: int) -> list[str]:
    """한 줄 안에서 맞아야 하는 관계. 어긋난 것의 설명을 돌려준다(값이 없으면 보지 않는다)"""
    out = []

    def have(*keys: str) -> bool:
        return all(v[k] is not None for k in keys)

    def near(key: str, value: float, tol: float) -> None:
        if v[key] is not None and abs(v[key] - value) > tol:
            out.append(f"{key} {v[key]} ≠ {value:.3f}")

    if kind == "bat":
        if have("H", "2B", "3B", "HR", "TB"):
            tb = v["H"] + v["2B"] + 2 * v["3B"] + 3 * v["HR"]
            if tb != v["TB"]:
                out.append(f"TB {v['TB']} ≠ {tb}")
        if have("AB", "H") and v["H"] > v["AB"]:
            out.append(f"H {v['H']} > AB {v['AB']}")
        if have("AB", "H") and v["AB"]:
            near("AVG", v["H"] / v["AB"], .0011)
            if have("TB"):
                near("SLG", v["TB"] / v["AB"], .0011)
        if have("PA", "AB", "BB", "HBP"):
            # 희생타를 적지 않은 시즌이 있고 타격방해 출루가 몇 개 있을 수 있다
            total = v["AB"] + v["BB"] + v["HBP"] + (v["SH"] or 0) + (v["SF"] or 0)
            if v["PA"] < total or (have("SH", "SF") and v["PA"] - total > 3):
                out.append(f"PA {v['PA']} ≠ {total}")
    else:
        if have("ER", "IPouts") and v["IPouts"]:
            # 원문 값이 옛 규칙과 지금 규칙 어느 쪽으로든 맞으면 된다
            old = official_era(v["ER"], v["IPouts"], year)
            if old is None or v["ERA"] is None or abs(v["ERA"] - old) > .0101:
                near("ERA", v["ER"] * 27 / v["IPouts"], .0101)
        if have("H", "BB", "IPouts") and v["IPouts"]:
            near("WHIP", (v["H"] + v["BB"]) * 3 / v["IPouts"], .0101)
        if have("W", "L") and v["W"] + v["L"]:
            near("WPCT", v["W"] / (v["W"] + v["L"]), .0011)
        for a, b in (("ER", "R"), ("GS", "G"), ("CG", "GS"), ("SHO", "CG")):
            if have(a, b) and v[a] > v[b]:
                out.append(f"{a} {v[a]} > {b} {v[b]}")
        if have("W", "L", "G") and v["W"] + v["L"] > v["G"]:
            out.append(f"W+L > G {v['G']}")
    return out


def add(values: list[int | None]) -> int | None:
    known = [x for x in values if x is not None]
    return sum(known) if known else None


def check_totals(rows: list[dict], totals: list[dict], kind: str) -> dict[str, tuple[int, int]] | None:
    """NPB 통산 줄과 시즌 합이 다른 칸 → (통산, 합). 비교할 통산 줄이 없으면 None"""
    mine = [r for r in rows if r["kind"] == kind and r["franch"]]
    if not mine:
        return None
    others = [r for r in rows if r["kind"] == kind and not r["franch"]]
    labels = [t for t in totals if t["kind"] == kind and not re.match(r"^'?\d", t["label"])]
    row = next((t for t in labels if t["label"].startswith("NPB")), None)
    if row is None and not others:
        row = next((t for t in labels if t["label"].startswith("通算")), None)
    if row is None:
        return None
    cols = [c for c in (BAT_COLS if kind == "bat" else PIT_COLS) if c not in RATES]
    out = {}
    for c in cols:
        total, mysum = row["values"][c], add([r["values"][c] for r in mine])
        if total is not None and mysum is not None and total != mysum:
            out[c] = (total, mysum)
    return out


def fix_typos(rows: list[dict], diff: dict[str, tuple[int, int]], kind: str) -> list[tuple]:
    """시즌 칸의 오타를 고친다. 서로 독립인 두 검산이 같은 칸을 가리킬 때만:
    통산 줄과의 차이만큼 그 칸을 고치면 행 안의 관계(루타·타석·비율)가 어긋났다가 맞는 시즌이 꼭 하나일 때"""
    fixes = []
    for c, (total, mysum) in list(diff.items()):
        hits = []
        for r in rows:
            v = r["values"]
            if r["kind"] != kind or not r["franch"] or v[c] is None or v[c] + total - mysum < 0:
                continue
            before = check_row(kind, v, r["year"])
            if before and len(check_row(kind, {**v, c: v[c] + total - mysum}, r["year"])) < len(before):
                hits.append(r)
        if len(hits) == 1:
            v = hits[0]["values"]
            fixes.append((kind, f"{hits[0]['label']} {hits[0]['team']}", "고침", f"{c} {v[c]} → {v[c] + total - mysum}"))
            v[c] += total - mysum
            del diff[c]
    return fixes


# ---------------------------------------------------------------- 인물 정보

HANDS = {"右": "R", "左": "L", "両": "B"}


def infobox(text: str) -> dict[str, str]:
    text = REF.sub("", COMMENT.sub("", text))
    m = re.search(r"\{\{\s*Infobox baseball player(.*?)\n\s*\}\}", text, re.S | re.I)
    return {k: v.strip() for k, v in re.findall(r"^\s*\|\s*([^=|\n]+?)\s*=[ \t]*(.*)$", m.group(1), re.M)} if m else {}


def metric(text: str, unit: str) -> int | None:
    """키(cm)·몸무게(kg). 야드파운드 틀은 바꾼다"""
    if unit == "cm":
        m = re.search(r"フィートとcm[^|}]*\|\s*(\d+)\s*\|\s*([\d.]+)", text)
        if m:
            return round((int(m.group(1)) * 12 + float(m.group(2))) * 2.54)
    else:
        m = re.search(r"ポンドとkg[^|}]*\|\s*([\d.]+)", text)
        if m:
            return round(float(m.group(1)) * 0.45359237)
    m = re.search(r"\d{2,3}", plain(text))
    value = int(m.group()) if m else None
    low, high = (140, 230) if unit == "cm" else (40, 200)
    return value if value and low <= value <= high else None


def birth_date(box: dict[str, str], wikidata: str | None) -> tuple[int, int, int] | None:
    m = re.search(r"(?:生年月日|没年月日|死亡年月日)[^|}]*\|\s*(\d{4})\s*\|\s*(\d{1,2})\s*\|\s*(\d{1,2})", box.get("生年月日", ""))
    if not m:
        m = re.search(r"(\d{4})年\D{0,12}?(\d{1,2})月\D{0,6}?(\d{1,2})日", plain(box.get("生年月日", "")))
    if not m and wikidata:
        m = re.match(r"(\d{4})-(\d{2})-(\d{2})T", wikidata)
    return tuple(int(x) for x in m.groups()) if m else None


def kana(text: str) -> str:
    """첫 문장의 읽는 법: '''江夏 豊'''（えなつ ゆたか、"""
    m = re.search(r"'''[^'\n]+'''\s*[（(]\s*'*([ぁ-ゖァ-ヺー・･\s　]+?)'*\s*[、,，）)]", REF.sub("", COMMENT.sub("", text)))
    # '성 이름・다른 이름'처럼 읽기가 둘이면 앞의 것 (외국인의 'シャオ・イージェ'는 가타카나라 그대로)
    text = m.group(1) if m else ""
    if re.fullmatch(r"[ぁ-ゖ\s　]+・[ぁ-ゖ\s　]+", text):
        text = text.split("・")[0]
    return re.sub(r"\s+", " ", text).strip()


def death_date(box: dict[str, str]) -> tuple[int, int, int] | None:
    """{{死亡年月日と没年齢|태어난 해|월|일|죽은 해|월|일}}"""
    m = re.search(r"死亡年月日[^|}]*((?:\|\s*\d{1,4}\s*){6})", box.get("没年月日", ""))
    if m:
        return tuple(int(x) for x in re.findall(r"\d+", m.group(1))[3:])
    m = re.search(r"(\d{4})年\D{0,12}?(\d{1,2})月\D{0,6}?(\d{1,2})日", plain(box.get("没年月日", "")))
    return tuple(int(x) for x in m.groups()) if m else None


POSITIONS = {"投手": "P", "捕手": "C", "一塁手": "1B", "二塁手": "2B", "三塁手": "3B", "遊撃手": "SS", "内野手": "IF",
             "外野手": "OF", "指名打者": "DH"}


def main_position(box: dict[str, str], bat: list[dict], pit: list[dict]) -> str:
    """대표 포지션: 정보 상자에 먼저 적힌 것. 투수를 겸한 선수는 등판이 타격 경기의 절반을 넘을 때만 투수로 본다"""
    text = plain(box.get("守備位置", ""))
    found = [POSITIONS[m] for m in re.findall("|".join(POSITIONS), text)]
    games_pit, games_bat = sum(r["G"] or 0 for r in pit), sum(r["G"] or 0 for r in bat)
    if pit and (not bat or games_pit * 2 >= games_bat):
        return "P"
    return next((x for x in found if x != "P" or not bat), "")


def display_name(title: str, reading: str, info: dict, box: dict[str, str]) -> str:
    """화면 이름 (맨 위 규칙 참고). Wikidata 이름이 표기법만 다르면(카토 테츠로) 규정대로 옮긴 쪽을 쓴다"""
    label = re.sub(r"\s*[(（].*", "", info.get("ko", "")).strip()
    if not re.fullmatch(r"[가-힣 ·.A-Za-z0-9\-]+", label or "-"):
        label = ""
    japanese = "JPN" in box.get("国籍", "") or "日本" in box.get("国籍", "") or not box.get("国籍")
    own = kana_to_hangul(reading) if re.fullmatch(r"[ぁ-ゖ\s　]+", reading or "-") else ""
    if label:
        return own if own and loose_key(own) == loose_key(label) else label
    if own and japanese:
        return own
    return english_name(info) or title


def english_name(info: dict) -> str:
    return re.sub(r"\s*[(（].*", "", info.get("en", "")).strip()


def load_wikidata() -> dict[str, dict]:
    """일본어 문서 이름 → {npb, bbref, kbo, birth, ja, en, ko, qid}. 한 인물에 값이 여럿이면 첫 값(여럿인 연결은 뺀다)"""
    out: dict[str, dict[str, set]] = defaultdict(lambda: defaultdict(set))
    for b in json.loads(WIKIDATA_FILE.read_text(encoding="utf-8"))["results"]["bindings"]:
        if "title" not in b:
            continue
        rec = out[b["title"]["value"]]
        for k in ("npb", "bbref", "kboHitter", "kboPitcher", "birth", "ja", "en", "ko"):
            if k in b:
                rec[k].add(b[k]["value"].rsplit("/", 1)[-1] if k == "bbref" else b[k]["value"])
        rec["qid"].add(b["item"]["value"].rsplit("/", 1)[-1])
    return {t: {k: (sorted(v)[0] if len(v) == 1 or k in ("birth", "ja", "en", "ko") else "") for k, v in rec.items()}
            | {"kbo": next(iter(sorted(rec["kboHitter"] | rec["kboPitcher"])), "")
               if len(rec["kboHitter"] | rec["kboPitcher"]) == 1 else ""}
            for t, rec in out.items()}


# ---------------------------------------------------------------- 팀 순위표

def team_names() -> dict[str, str]:
    """순위표에 적힌 구단 이름 → 구단. 그해 이름·문서 이름을 모두 받는다"""
    out = dict(ARTICLE_TO_FRANCHISE)
    for franch, _, _, spans in FRANCHISES:
        out.update({ja: franch for _, _, _, ja, _ in spans})
    # 순위표마다 조금씩 다르게 적은 이름
    out.update({"イーグルス": "EAG", "後楽園イーグルス": "EAG", "黒鷲": "EAG", "大和": "EAG", "近畿グレートリング": "SBH", "グレートリング": "SBH",
                "毎日大映オリオンズ": "LOT", "金鯱軍": "KNK", "太平洋クラブ・ライオンズ": "SEI", "中部日本軍": "CHU", "中部日本ドラゴンズ": "CHU",
                "近畿日本軍": "SBH", "阪神": "HAN", "ライオン軍(大東京)": "SHO", "パシフィック": "SHO", "パシフィック太陽": "SHO", "セネタース": "NHF", "翼": "TSB"})
    return out


# 1936–38년은 봄·가을 순위표뿐이라 연간 우승을 따로 적는다 (연도 문서의 '年度優勝決定戦': 1936 교진 · 1937–38 타이거스)
ANNUAL_CHAMPIONS = {1936: "YOM", 1937: "HAN", 1938: "HAN"}


def load_standings() -> tuple[list[dict], dict[int, str], list[str]]:
    """연도별 순위표 틀 → 팀 시즌 (승·패·무·순위·감독), 연도 문서 → 일본시리즈 우승 구단. 읽지 못한 이름도 돌려준다"""
    path = RAW_DIR / "seasons.jsonl.gz"
    if not path.exists():
        return [], {}, []
    names = team_names()
    out, champions, unread = [], {}, []
    marked: dict[int, list[str]] = defaultdict(list)   # 순위표에 일본시리즈 우승(v) 표시가 있는 구단
    with gzip.open(path, "rt", encoding="utf-8") as f:
        docs = {d["requested"]: d["text"] for d in map(json.loads, f)}
    for title, text in sorted(docs.items()):
        m = re.fullmatch(r"(\d{4})年の日本プロ野球", title)
        if m and int(m.group(1)) >= 1950:
            year = int(m.group(1))
            c = re.search(r"\|\s*日本一\s*=\s*\[\[[^\]|]*\|([^\]]+)\]\]", text)
            if c and names.get(plain(c.group(1))):
                champions[year] = names[plain(c.group(1))]
            continue
        m = re.fullmatch(r"Template:(\d{4})年の(.*リーグ順位表|日本野球連盟(?:成績表|順位表))", title)
        if not m:
            continue
        year = int(m.group(1))
        text = REF.sub("", COMMENT.sub("", text)).split("<noinclude>")[0]
        found, half, ranks, winner = [], "", {}, None
        if re.search(r"\{\{\s*NPB順位表", text):
            # |구단|승|패|무|감독. 순위는 |3結果=2r 의 숫자(공동 순위가 있다), 뒤 글자는 포스트시즌 결과
            ranks = {int(a): int(b) for a, b in re.findall(r"(\d)結果\s*=\s*(\d)", text)}
            winner = next((int(a) for a in re.findall(r"(\d)結果\s*=\s*\d\w*v", text)), None)
            for line in text.split("\n"):
                cells = [plain(c) for c in split_outside(line.strip().lstrip("|"), "|")]
                if len(cells) >= 4 and all(c.isdigit() for c in cells[1:4]):
                    found.append((half, cells[0], *map(int, cells[1:4]), cells[4] if len(cells) > 4 else ""))
        else:
            text = re.sub(r"\{\{#switch:(?:[^{}]|\{\{\{[^{}]*\}\}\})*\}\}", "", text)
            for line in text.split("\n"):
                s = line.strip()
                if s.startswith("|+") and HALF.search(s):
                    half = HALF.search(s).group()
                cells = [plain(parse_cell(c)[0]) for c in split_outside(s.lstrip("|"), "||")]
                for i, c in enumerate(cells):
                    nums = cells[i + 1:i + 4]
                    if len(nums) == 3 and all(x.isdigit() for x in nums):
                        found.append((half, c, *map(int, nums), ""))
                        break
        order = Counter()
        for half, name, w, l, tie, manager in found:
            franch = names.get(name)
            if franch is None or team_in_year(franch, year) is None:
                unread.append(f"{title}: {name}")
                continue
            order[half] += 1
            if order[half] == winner:
                marked[year].append(franch)
            out.append({"yearID": year, "half": half, "franchID": franch, "Rank": ranks.get(order[half], order[half]),
                        "W": w, "L": l, "T": tie, "manager": manager})
        if not found:
            unread.append(title)
    # 연도 문서의 '日本一' 칸은 1993년부터 있다. 그 전은 순위표의 v 표시(해마다 한 구단뿐일 때만 — 1998·2026년 표에는 둘 다 붙어 있다)
    for year, teams in marked.items():
        if year not in champions and len(teams) == 1:
            champions[year] = teams[0]
    return out, champions, unread


def team_seasons(standings: list[dict], champions: dict[int, str], pitching: list[dict]) -> list[dict]:
    """팀 시즌 하나에 한 줄. 1936–38년은 봄·가을을 더하고 순위는 비운다.
    1936년은 순위표가 없어(대회별 성적뿐) 경기 수만 선발 투수 수로 채우고 성적은 비운다(complete = 0)"""
    groups: dict[tuple[int, str], list[dict]] = defaultdict(list)
    for r in standings:
        groups[(r["yearID"], r["franchID"])].append(r)
    starts: Counter = Counter()
    for r in pitching:
        starts[(r["yearID"], r["franch"])] += r["GS"] or 0
    for key in starts:
        groups.setdefault(key, [])
    rows = []
    for (year, franch), parts in sorted(groups.items()):
        ko, ja, lg = team_in_year(franch, year)
        w, l, tie = (sum(p[c] for p in parts) for c in ("W", "L", "T"))
        rank = parts[0]["Rank"] if len(parts) == 1 and not parts[0]["half"] else None
        league_win = ANNUAL_CHAMPIONS.get(year) == franch or rank == 1
        rows.append({
            "yearID": year, "lgID": lg, "teamID": team_id(franch, year), "franchID": franch, "Rank": rank,
            "G": w + l + tie if parts else starts[(year, franch)],
            **({"W": w, "L": l, "T": tie} if parts else {}),
            "name": ko, "nameJa": ja, "DivWin": "N", "WCWin": "N", "LgWin": "Y" if league_win else "N",
            "WSWin": "Y" if champions.get(year) == franch else "N", "complete": 1 if parts else 0,
        })
    return rows


# ---------------------------------------------------------------- 출력

BAT_OUT = ["playerID", "yearID", "stint", "teamID", "lgID", "G", "PA", "AB", "R", "H", "2B", "3B", "HR", "RBI", "SB", "CS",
           "BB", "SO", "IBB", "HBP", "SH", "SF", "GIDP", "half"]
PIT_OUT = ["playerID", "yearID", "stint", "teamID", "lgID", "W", "L", "G", "GS", "CG", "SHO", "SV", "HLD", "NBB", "IPouts",
           "H", "ER", "HR", "BB", "SO", "IBB", "WP", "HBP", "BK", "BFP", "R", "SH", "SF", "half", "ERA"]
HALF_ORDER = {"春": 0, "夏": 1, "秋": 2, "": 3}


def safe(s: object) -> str:
    """앱의 csv.ts는 따옴표를 해석하지 않는다 → 쉼표·줄바꿈을 공백으로"""
    return "" if s is None else re.sub(r"[,\"\r\n]+", " ", str(s)).strip()


def write_csv(name: str, rows: list[dict], cols: list[str]) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with (OUT_DIR / name).open("w", encoding="utf-8", newline="") as f:
        f.write(",".join(cols) + "\n")
        for r in rows:
            f.write(",".join(safe(r.get(c)) for c in cols) + "\n")


def record_rows(player: str, seasons: list[dict]) -> tuple[list[dict], list[dict]]:
    """NPB 시즌 행 → (타격 행, 투구 행). 같은 표가 두 번 실린 문서의 똑같은 행은 한 번만.
    표 순서가 곧 시간 순서다. stint 번호는 타격·투구가 같은 (팀, 봄·가을)에 같은 번호를 쓴다 — 파이프라인이 둘을 맞붙인다"""
    kept: dict[str, dict[int, list[tuple[tuple[str, str], dict]]]] = {"bat": defaultdict(list), "pit": defaultdict(list)}
    seen = set()
    for r in seasons:
        key = (r["kind"], r["year"], r["half"], r["franch"], tuple(r["values"].items()))
        if r["franch"] and key not in seen:
            seen.add(key)
            kept[r["kind"]][r["year"]].append(((r["half"], r["franch"]), r))
    out: dict[str, list[dict]] = {"bat": [], "pit": []}
    for year in sorted(set(kept["bat"]) | set(kept["pit"])):
        lists = sorted((kept["bat"][year], kept["pit"][year]), key=len, reverse=True)
        order: list[tuple[str, str]] = []
        for rows in lists:
            order += [k for k, _ in rows if k not in order]
        order.sort(key=lambda k: HALF_ORDER[k[0]])   # 안정 정렬: 같은 시기 안에서는 표 순서
        for kind in ("bat", "pit"):
            used: Counter = Counter()
            for k, r in kept[kind][year]:
                used[k] += 1
                stint = order.index(k) + 1 + (used[k] - 1) * len(order)   # 같은 팀으로 돌아온 선수
                out[kind].append({"playerID": player, "yearID": year, "stint": stint, "teamID": team_id(r["franch"], year),
                                  "franch": r["franch"], "lgID": team_in_year(r["franch"], year)[2], "half": r["half"], **r["values"]})
    return out["bat"], out["pit"]


# ---------------------------------------------------------------- 다른 자료와 대조

def check_lahman(foreign: list[tuple[str, dict]]) -> tuple[Counter, list[tuple]]:
    """MLB 시즌 행을 Lahman과 맞춰 본다: 해석기와 위키 값의 정확도를 재는 독립 검산"""
    def total(name: str, cols: dict[str, str]) -> dict:
        out: dict = {}
        with (LAHMAN_DIR / name).open(encoding="utf-8-sig") as f:
            for r in csv.DictReader(f):
                key = (r["playerID"], int(r["yearID"]))
                rec = out.setdefault(key, dict.fromkeys(cols, 0))
                for c, src in cols.items():
                    rec[c] += int(r[src] or 0)
        return out

    with (LAHMAN_DIR / "People.csv").open(encoding="utf-8-sig") as f:
        ids = {r["bbrefID"]: r["playerID"] for r in csv.DictReader(f) if r["bbrefID"]}
    cols = {"bat": {c: c for c in ("G", "AB", "R", "H", "2B", "3B", "HR", "RBI", "SB", "BB", "SO", "HBP")},
            "pit": {c: c for c in ("W", "L", "G", "GS", "SV", "IPouts", "H", "ER", "HR", "BB", "SO")}}
    truth = {"bat": total("Batting.csv", cols["bat"]), "pit": total("Pitching.csv", cols["pit"])}
    mine: dict = {}
    for bbref, r in foreign:
        if bbref in ids and re.fullmatch(r"[A-Z0-9 /・&]+", r["team"]) and r["years"] == 1:
            key = (r["kind"], ids[bbref], r["year"])
            rec = mine.setdefault(key, dict.fromkeys(cols[r["kind"]], 0))
            for c in rec:
                rec[c] += r["values"][c] or 0
    result, diffs = Counter(), []
    for (kind, pid, year), rec in sorted(mine.items()):
        t = truth[kind].get((pid, year))
        if t is None:
            result[(kind, "Lahman에 없음")] += 1
            continue
        bad = [f"{c} {rec[c]}≠{t[c]}" for c in rec if rec[c] != t[c]]
        result[(kind, "시즌")] += 1
        result[(kind, "같음")] += not bad
        result[(kind, "칸")] += len(rec)
        result[(kind, "다른 칸")] += len(bad)
        if bad:
            diffs.append((kind, pid, year, " · ".join(bad)))
    return result, diffs


def season_check(teams: list[dict], batting: list[dict], pitching: list[dict]) -> list[dict]:
    """시즌이 얼마나 빠짐없이 모였는지. 팀 승·패 = 그 팀 투수의 승·패 합, 팀 경기 수 = 선발 투수 수는
    선수 문서와 따로 만든 순위표로 보는 독립 검산이다.
    타자 쪽은 '타자들의 타석 ÷ 투수들이 상대한 타자'로 본다. 투수의 타격이 자료에 없어 원래 1보다 작은데, 빠진 타자가 없는
    1957–2025년에는 지명타자가 없는 리그가 .922–.953, 있는 리그가 .988–1.001로 일정하다 → 그보다 낮으면 타자가 빠진 것이다"""
    wins, losses = Counter(), Counter()
    out: dict[int, Counter] = defaultdict(Counter)
    faced: dict[int, dict[str, list[int]]] = defaultdict(lambda: defaultdict(lambda: [0, 0]))   # 해 → 리그 → [타석, 상대 타자]
    for r in batting:
        faced[r["yearID"]][r["lgID"]][0] += r["PA"] or 0
    for r in pitching:
        faced[r["yearID"]][r["lgID"]][1] += r["BFP"] or 0
        k = (r["yearID"], r["teamID"])
        wins[k] += r["W"] or 0
        losses[k] += r["L"] or 0
        out[r["yearID"]]["starts"] += r["GS"] or 0
    official: dict = defaultdict(Counter)
    for r in teams:
        if r["complete"]:
            official[(r["yearID"], r["teamID"])].update({"W": r["W"], "L": r["L"], "G": r["G"]})
    for (year, team), o in official.items():
        gap = abs(wins[(year, team)] - o["W"]) + abs(losses[(year, team)] - o["L"])
        out[year].update({"teams": 1, "teamGames": o["G"], "decisions": o["W"] + o["L"], "decisionGap": gap, "exactTeams": gap == 0})
    rows = []
    for year, c in sorted(out.items()):
        # full: 승패가 1%까지 어긋나고 타자도 다 있는 시즌 · core: 승패 5%까지이거나 타자가 조금 빠진 시즌 · partial: 그 밖(덜 모인 시즌)
        # 1936년은 순위표가 없어 승패를 견줄 수 없다 → 투수 승 합 = 패 합(차이 1)을 확인하고 core로 둔다
        gap = c["decisionGap"] / c["decisions"] if c["decisions"] else None
        shares = {lg: pa / bf for lg, (pa, bf) in faced[year].items() if bf}
        batters_ok = all(s >= (.985 if lg == "PL" and year >= 1975 else .92) for lg, s in shares.items())
        level = "partial" if gap is not None and gap > .05 else "full" if gap is not None and gap <= .01 and batters_ok else "core"
        rows.append({"yearID": year, "level": level, **{k: c[k] for k in SEASON_COLS[2:-1]},
                     "batterShare": round(min(shares.values()), 3)})
    return rows


def dh_check(batting: list[dict], pitching: list[dict]) -> str:
    """타자가 빠짐없이 모였는지. 퍼시픽리그 1975–2004년은 지명타자제이고 교류전이 없어 투수가 타석에 서지 않는다
    → 타자 쪽 합이 투수가 허용한 합과 같아야 한다"""
    def total(rows: list[dict], col: str) -> Counter:
        out: Counter = Counter()
        for r in rows:
            if r["lgID"] == "PL" and 1975 <= r["yearID"] <= 2004:
                out[r["yearID"]] += r[col] or 0
        return out

    parts = []
    for name, b, p in (("안타", "H", "H"), ("홈런", "HR", "HR"), ("볼넷", "BB", "BB"), ("삼진", "SO", "SO"), ("득점", "R", "R")):
        bat, pit = total(batting, b), total(pitching, p)
        parts.append(f"{name} {sum(abs(bat[y] - pit[y]) for y in pit)}/{sum(pit.values())}")
    return " · ".join(parts)


SEASON_COLS = ["yearID", "level", "teams", "exactTeams", "teamGames", "starts", "decisions", "decisionGap", "batterShare"]


def main() -> int:
    ap = argparse.ArgumentParser(description="NPB 정규화 (일본어 위키백과 → data/npb)")
    ap.add_argument("--report", action="store_true", help="쓰지 않고 요약만")
    args = ap.parse_args()

    wiki = load_wikidata()
    people, batting, pitching, sources, issues, foreign = [], [], [], [], [], []
    with (LAHMAN_DIR / "People.csv").open(encoding="utf-8-sig") as f:
        lahman_ids = {r["bbrefID"]: r["playerID"] for r in csv.DictReader(f) if r["bbrefID"]}
    for year in range(1936, 2100):
        short = [team_id(f[0], year) for f in FRANCHISES if team_in_year(f[0], year)]
        assert len(short) == len(set(short)), (year, short)
    count = Counter()
    for page in load_pages():
        info = wiki.get(page["requested"]) or wiki.get(page["title"])
        seasons, totals, bad = parse_document(page["text"])
        problems = [(k, y, "읽지 못한 칸", f"{c}: {t}") for k, y, c, t in bad]
        problems += [(k, y, what, t) for k, y, what, t in assign_teams(seasons)]
        if not info:
            # Wikidata에 NPB ID가 없는 문서: NPB 행이 있을 때만 싣는다. ID는 문서 아래 외부 링크 틀, 그것도 없으면 문서 번호
            if not any(r["franch"] for r in seasons):
                continue
            m = re.search(r"\{\{\s*NPB\s*\|\s*(\d{8})\b", page["text"])
            info = {"npb": m.group(1) if m else f"w{page['pageid']}", "kbo": "", "qid": ""}
            count["연결표에 없던 선수"] += 1
        pid = info["npb"]
        for kind in ("bat", "pit"):
            diff = check_totals(seasons, totals, kind)
            if diff is not None:
                count[f"{kind} 통산 대조"] += 1
                count[f"{kind} 통산 일치"] += not diff
                problems += fix_typos(seasons, diff, kind)
                problems += [(kind, "통산", "통산 검산", f"{c} 통산 {a} ≠ 합 {b}") for c, (a, b) in diff.items()]
        for r in seasons:
            if r["franch"]:
                problems += [(r["kind"], f"{r['label']} {r['team']}", "행 검산", t) for t in check_row(r["kind"], r["values"], r["year"])]
            elif info.get("bbref"):
                foreign.append((info["bbref"], r))
        bat, pit = record_rows(pid, seasons)
        batting += bat
        pitching += pit
        years = [r["yearID"] for r in bat + pit]
        count["문서"] += 1
        if years:
            count["NPB 기록 있음"] += 1
            box = infobox(page["text"])
            birth = birth_date(box, info.get("birth")) or ("", "", "")
            death = death_date(box) or ("", "", "")
            title = re.sub(r"\s*[（(][^）)]*[）)]$", "", page["title"])
            reading = kana(page["text"])
            name = display_name(title, reading, info, box)
            other = [x for x in (title, english_name(info)) if x and x != name]
            people.append({
                "playerID": pid, "nameFull": name, "nameEng": " · ".join(other), "nameJa": title, "nameKana": reading,
                **dict(zip(("birthYear", "birthMonth", "birthDay"), birth)),
                **dict(zip(("deathYear", "deathMonth", "deathDay"), death)),
                "height": metric(box.get("身長", ""), "cm"), "weight": metric(box.get("体重", ""), "kg"),
                "bats": HANDS.get(plain(box.get("打席", ""))[:1], ""), "throws": HANDS.get(plain(box.get("利き腕", ""))[:1], ""),
                "position": main_position(box, bat, pit), "debut": min(years), "lastSeason": max(years),
                "lahmanID": lahman_ids.get(info.get("bbref", ""), ""), "kboID": info["kbo"],
                "npbID": pid if pid.isdigit() else "", "wikiRev": page["revid"],
            })
            sources.append({"playerID": pid, "title": page["title"], "pageid": page["pageid"], "revid": page["revid"],
                            "timestamp": page["timestamp"], "wikidata": info["qid"]})
        issues += [{"playerID": pid, "title": page["title"], "kind": k, "season": y, "check": what, "detail": t}
                   for k, y, what, t in problems]

    standings, champions, unread = load_standings()
    teams = team_seasons(standings, champions, pitching)
    if unread:
        print("읽지 못한 순위표:", unread)
    seasons_out = season_check(teams, batting, pitching)
    for first in range(1930, 2030, 10):
        part = [r for r in seasons_out if first <= r["yearID"] < first + 10 and r["teams"]]
        total = {k: sum(r[k] for r in part) for k in SEASON_COLS[2:-1]}
        print(f"  {first}년대: 팀 승패가 투수 합과 같은 팀 시즌 {total['exactTeams']}/{total['teams']} · "
              f"어긋난 승패 {total['decisionGap']}/{total['decisions']} · 선발 {total['starts']}/팀 경기 {total['teamGames']} · "
              f"덜 모인 시즌 {[r['yearID'] for r in part if r['level'] != 'full']}")
    lahman, diffs = check_lahman(foreign)
    issues += [{"playerID": p, "title": "", "kind": k, "season": y, "check": "Lahman 대조", "detail": t} for k, p, y, t in diffs]
    print(f"  퍼시픽리그 1975–2004 타자 합과 투수 합의 차이: {dh_check(batting, pitching)}")
    ids = Counter(p["playerID"] for p in people)
    assert max(ids.values()) == 1, [i for i, n in ids.items() if n > 1]
    print(f"문서 {count['문서']}개 (연결표에 없던 선수 {count['연결표에 없던 선수']}명) · NPB 1군 기록 있음 {count['NPB 기록 있음']}명 · 타격 {len(batting)}행 · 투구 {len(pitching)}행")
    for kind, name in (("bat", "타격"), ("pit", "투구")):
        print(f"{name}: 통산 줄 = 시즌 합 {count[f'{kind} 통산 일치']}/{count[f'{kind} 통산 대조']} · "
              f"MLB 시즌 = Lahman {lahman[(kind, '같음')]}/{lahman[(kind, '시즌')]} "
              f"(칸 {lahman[(kind, '다른 칸')]}/{lahman[(kind, '칸')]} 다름, Lahman에 없음 {lahman[(kind, 'Lahman에 없음')]})")
    print("검산에서 어긋난 것:", dict(Counter(i["check"] for i in issues)))
    if args.report:
        return 0

    write_csv("People.csv", people, ["playerID", "nameFull", "nameEng", "nameJa", "nameKana", "birthYear", "birthMonth", "birthDay",
                                     "deathYear", "deathMonth", "deathDay", "height", "weight", "bats", "throws", "position", "debut",
                                     "finalGame", "lastSeason", "npbID", "kboID", "lahmanID", "wikiRev"])
    write_csv("Batting.csv", batting, BAT_OUT)
    write_csv("Pitching.csv", pitching, PIT_OUT)
    write_csv("Teams.csv", teams, ["yearID", "lgID", "teamID", "franchID", "divID", "Rank", "G", "W", "L", "T", "R", "RA", "attendance",
                                   "name", "nameJa", "DivWin", "WCWin", "LgWin", "WSWin", "BPF", "PPF", "complete"])
    write_csv("Seasons.csv", seasons_out, SEASON_COLS)
    write_csv("TeamsFranchises.csv", [{"franchID": f[0], "franchName": f[1], "active": "Y" if f[3][-1][1] == 9999 else "N"}
                                      for f in FRANCHISES], ["franchID", "franchName", "active", "NAassoc"])
    write_csv("Sources.csv", sources, ["playerID", "title", "pageid", "revid", "timestamp", "wikidata"])
    write_csv("Issues.csv", issues, ["playerID", "title", "kind", "season", "check", "detail"])
    print(f"→ {OUT_DIR.relative_to(APP_DIR).as_posix()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
