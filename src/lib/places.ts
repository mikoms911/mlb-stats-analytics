// 출생지·사망지·구장 위치 표기. 원본(Lahman People·Parks)의 국가 표기를 한국어 이름으로 바꾼다.
// 표에 없는 국가는 원본 표기 그대로 — 틀린 번역보다 원문이 낫다.

/** People.csv birthCountry·deathCountry 표기 → 한국어 (출생 선수 많은 순으로 정리, 2025판) */
const PEOPLE_COUNTRY: Record<string, string> = {
  USA: "미국",
  "D.R.": "도미니카공화국",
  Venezuela: "베네수엘라",
  Cuba: "쿠바",
  "P.R.": "푸에르토리코",
  CAN: "캐나다",
  México: "멕시코",
  Mexico: "멕시코",
  Japan: "일본",
  Panama: "파나마",
  Ireland: "아일랜드",
  England: "잉글랜드",
  Australia: "오스트레일리아",
  Germany: "독일",
  Colombia: "콜롬비아",
  "South Korea": "대한민국",
  Taiwan: "대만",
  "Curaçao": "퀴라소",
  Nicaragua: "니카라과",
  "U.S. Virgin Islands": "미국령 버진아일랜드",
  "West Germany": "서독",
  Netherlands: "네덜란드",
  Italy: "이탈리아",
  Bahamas: "바하마",
  Russia: "러시아",
  Scotland: "스코틀랜드",
  Aruba: "아루바",
  Brazil: "브라질",
  France: "프랑스",
  Wales: "웨일스",
  Jamaica: "자메이카",
  Honduras: "온두라스",
  China: "중국",
  "Hong Kong": "홍콩",
  Philippines: "필리핀",
  "South Africa": "남아프리카공화국",
  Norway: "노르웨이",
  Sweden: "스웨덴",
  Denmark: "덴마크",
  Poland: "폴란드",
  Spain: "스페인",
  Austria: "오스트리아",
  Belgium: "벨기에",
  Switzerland: "스위스",
  Greece: "그리스",
  Lithuania: "리투아니아",
  Peru: "페루",
  Belize: "벨리즈",
  Guam: "괌",
  "American Samoa": "아메리칸사모아",
  "Saudi Arabia": "사우디아라비아",
  Singapore: "싱가포르",
  Indonesia: "인도네시아",
  Vietnam: "베트남",
  Afghanistan: "아프가니스탄",
  Czechoslovakia: "체코슬로바키아",
  "Czech Republic": "체코",
  Latvia: "라트비아",
  Ukraine: "우크라이나",
  Finland: "핀란드",
  Portugal: "포르투갈",
  "New Zealand": "뉴질랜드",
};

/** Parks.csv country 코드 → 한국어 (2025판에 있는 8가지) */
const PARK_COUNTRY: Record<string, string> = {
  US: "미국",
  CA: "캐나다",
  MX: "멕시코",
  UK: "영국",
  PR: "푸에르토리코",
  AU: "오스트레일리아",
  JP: "일본",
  "South Korea": "대한민국",
};

/** '도시, 주' — 도시와 주 이름이 같으면(Seoul·Tokyo) 한 번만 */
function localPart(city: string, state: string): string {
  return [city, state === city ? "" : state].filter(Boolean).join(", ");
}

export function peopleCountryLabel(country: string): string {
  return PEOPLE_COUNTRY[country] ?? country;
}

/**
 * 출생지·사망지 한 줄: '도시, 주 · 국가'. 칸이 비면 그 칸만 빼고, 다 비면 빈 문자열.
 * 예) Baltimore, MD · 미국 / Gongju, South Chungcheong Province · 대한민국
 */
export function formatPlace(city: string, state: string, country: string): string {
  const local = localPart(city, state);
  const nation = country ? peopleCountryLabel(country) : "";
  return [local, nation].filter(Boolean).join(" · ");
}

/** 구장 위치: '도시, 주' — 미국 밖 구장만 국가를 붙인다 (예: Tokyo · 일본) */
export function formatParkPlace(city: string, state: string, country: string): string {
  const local = localPart(city, state);
  if (!country || country === "US") return local;
  return [local, PARK_COUNTRY[country] ?? country].filter(Boolean).join(" · ");
}

/** 외부 선수 페이지 주소 — Baseball-Reference(bbrefID)·Retrosheet(retroID). ID가 없으면 null */
export function bbrefPlayerUrl(bbrefID: string): string | null {
  if (!bbrefID) return null;
  // 점·아포스트로피가 든 ID도 그대로 쓴다 (예: baldwo.01, d'acqjo01 — Wikidata P1825 값과 같은 형식)
  return `https://www.baseball-reference.com/players/${encodeURIComponent(bbrefID[0])}/${encodeURIComponent(bbrefID)}.shtml`;
}

export function retrosheetPlayerUrl(retroID: string): string | null {
  if (!retroID) return null;
  return `https://www.retrosheet.org/boxesetc/${retroID[0].toUpperCase()}/P${encodeURIComponent(retroID)}.htm`;
}

/** NPB 공식 사이트의 선수 페이지 (링크만 — 그쪽 자료는 2차 이용 금지라 가져오지 않는다, docs/npb.md) */
export function npbPlayerUrl(npbID: string): string | null {
  return npbID ? `https://npb.jp/bis/players/${encodeURIComponent(npbID)}.html` : null;
}

/** 일본어 위키백과 문서의 특정 판 — NPB 기록을 옮겨 온 바로 그 판을 가리킨다 (CC BY-SA 출처 표시) */
export function wikipediaRevisionUrl(revision: string): string | null {
  return revision ? `https://ja.wikipedia.org/w/index.php?oldid=${encodeURIComponent(revision)}` : null;
}
