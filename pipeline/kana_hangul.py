"""일본 인명의 가나 읽기 → 한글 (외래어 표기법 일본어 규정).

    kana_to_hangul("えなつ ゆたか")  → "에나쓰 유타카"

규정의 뼈대
  * 어두의 か·た행은 예사소리(가·다), 어중은 거센소리(카·타). つ는 늘 '쓰'
  * 촉음(っ)은 ㅅ 받침, 발음(ん)은 ㄴ 받침
  * 장모음은 따로 적지 않는다: とうきょう → 도쿄, おおの → 오노. えい는 '에이'로 적는다

가나만으로는 장모음과 '우연히 이어진 모음'을 가를 수 없다(井上 いの+うえ는 '이노우에', 能見 のう+み는 '노미').
한자 경계를 모르므로 이름에 자주 나오는 뒷말(上·浦·内·岡·雄·明·一)로 가른다. Wikidata 한국어 이름과 견준 일치율은
npb.py 실행 때 출력한다(어긋나는 것의 대부분은 그쪽이 표기법을 따르지 않은 경우다).
"""

from __future__ import annotations

import re

# 어두 / 어중
_BASE = {
    "あ": "아", "い": "이", "う": "우", "え": "에", "お": "오",
    "か": ("가", "카"), "き": ("기", "키"), "く": ("구", "쿠"), "け": ("게", "케"), "こ": ("고", "코"),
    "さ": "사", "し": "시", "す": "스", "せ": "세", "そ": "소",
    "た": ("다", "타"), "ち": ("지", "치"), "つ": "쓰", "て": ("데", "테"), "と": ("도", "토"),
    "な": "나", "に": "니", "ぬ": "누", "ね": "네", "の": "노",
    "は": "하", "ひ": "히", "ふ": "후", "へ": "헤", "ほ": "호",
    "ま": "마", "み": "미", "む": "무", "め": "메", "も": "모",
    "や": "야", "ゆ": "유", "よ": "요",
    "ら": "라", "り": "리", "る": "루", "れ": "레", "ろ": "로",
    "わ": "와", "ゐ": "이", "ゑ": "에", "を": "오",
    "が": "가", "ぎ": "기", "ぐ": "구", "げ": "게", "ご": "고",
    "ざ": "자", "じ": "지", "ず": "즈", "ぜ": "제", "ぞ": "조",
    "だ": "다", "ぢ": "지", "づ": "즈", "で": "데", "ど": "도",
    "ば": "바", "び": "비", "ぶ": "부", "べ": "베", "ぼ": "보",
    "ぱ": "파", "ぴ": "피", "ぷ": "푸", "ぺ": "페", "ぽ": "포", "ゔ": "부",
}
_YOON = {
    "き": (("갸", "규", "교"), ("캬", "큐", "쿄")), "ち": (("자", "주", "조"), ("차", "추", "초")),
    "し": (("샤", "슈", "쇼"),) * 2, "じ": (("자", "주", "조"),) * 2, "ぢ": (("자", "주", "조"),) * 2,
    "に": (("냐", "뉴", "뇨"),) * 2, "ひ": (("햐", "휴", "효"),) * 2, "み": (("먀", "뮤", "묘"),) * 2,
    "り": (("랴", "류", "료"),) * 2, "ぎ": (("갸", "규", "교"),) * 2, "び": (("뱌", "뷰", "뵤"),) * 2,
    "ぴ": (("퍄", "퓨", "표"),) * 2,
}
_O_ROW = "おこそとのほもよろをごぞどぼぽょ"
_U_ROW = "うくすつぬふむゆるぐずづぶぷゅ"


def _to_hiragana(s: str) -> str:
    return "".join(chr(ord(c) - 0x60) if "ァ" <= c <= "ヶ" else c for c in s)


def _is_long(word: str, i: int) -> bool:
    """word[i]가 앞 모음을 늘인 것(장모음)인지"""
    prev, cur, rest = word[i - 1], word[i], word[i + 1:]
    if cur == "ー":
        return True
    # 앞 글자가 이미 장모음 표시였으면 새 음절이다 (おおうち → 오+우치, けいいち → 게이+이치)
    if i >= 2 and word[i - 1] in "うおい" and _is_long(word, i - 1):
        return False
    if cur == "う" and prev in _O_ROW:
        # 井上·尾上(の+うえ), 堀之内(の+うち), 坪内(つぼ+うち), 浦(うら). 河内(こうち)는 장모음이다
        return not (rest.startswith("ら") or (prev == "の" and rest[:1] == "え") or (prev in "のぼご" and rest[:1] == "ち"))
    if cur == "う" and prev in _U_ROW:
        # 松浦·福浦·安内: う가 뒷말(浦·内·上)의 첫소리
        return rest[:1] not in ("ら", "ち", "え", "め")
    if cur == "お" and prev in _O_ROW:
        if not rest:                 # 広雄(ひろ+お)·横尾(よこ+お)
            return False
        # 広岡(ひろ+おか). 大岡(おお+おか)는 위에서 갈린다. 어두의 おおか…(大川)는 장모음
        return not (rest.startswith("か") and prev != "お")
    if cur == "い" and prev == "に" and i == 1:
        return True                   # 新沼(にいぬま)·新美: 니누마·니미
    return False                      # ああ(高明 たか+あき)·いい(石井 いし+い)·ええ는 이어진 모음으로 적는다


def _final(syllable: str, jong: int) -> str:
    """받침 없는 글자에 받침을 붙인다 (ㄴ=4, ㅅ=19)"""
    return chr(ord(syllable) + jong) if (ord(syllable) - 0xAC00) % 28 == 0 else syllable


def _word(word: str) -> str:
    out: list[str] = []
    i = 0
    while i < len(word):
        c = word[i]
        if i and _is_long(word, i):
            i += 1
            continue
        if c in "んっ" and out:
            out[-1] = _final(out[-1], 4 if c == "ん" else 19)
        elif c in _YOON and word[i + 1:i + 2] in ("ゃ", "ゅ", "ょ"):
            out.append(_YOON[c][bool(out)]["ゃゅょ".index(word[i + 1])])
            i += 1
        elif c in _BASE:
            v = _BASE[c]
            out.append(v if isinstance(v, str) else v[bool(out)])
        else:
            return ""                 # 모르는 글자가 있으면 통째로 포기한다
        i += 1
    return "".join(out)


def kana_to_hangul(kana: str) -> str:
    """'성 이름' 가나 읽기 → 한글. 바꿀 수 없는 글자가 있으면 빈 문자열"""
    words = [w for w in re.split(r"[\s　・･]+", _to_hiragana(kana.strip())) if w]
    parts = [_word(w) for w in words]
    return " ".join(parts) if parts and all(parts) else ""


def loose_key(name: str) -> str:
    """표기법만 다른 이름을 같게 보는 열쇠: 거센소리 = 예사소리, 츠 = 쓰 (카토 테츠로 = 가토 데쓰로)"""
    out = []
    for c in name.replace("츠", "쓰").replace("쯔", "쓰"):
        n = ord(c) - 0xAC00
        if 0 <= n < 11172:
            cho = {15: 0, 16: 3, 14: 12}.get(n // 588, n // 588)   # ㅋ→ㄱ, ㅌ→ㄷ, ㅊ→ㅈ
            c = chr(0xAC00 + cho * 588 + n % 588)
        out.append(c)
    return "".join(out)
