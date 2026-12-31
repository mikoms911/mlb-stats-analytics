import { getCustomMetricDefs } from "./derived";
import { getLeague, isKboEnabled, isNpbEnabled } from "./leagues";

export interface GlossaryTerm {
  abbr: string;
  name: string;
  description: string;
}

export interface GlossarySection {
  id: string;
  title: string;
  terms: GlossaryTerm[];
}

export const GLOSSARY_SECTIONS: GlossarySection[] = [
  {
    id: "legend",
    title: "표기 범례",
    terms: [
      {
        abbr: "굵은 글씨 + 노란 배경",
        name: "타격 기록",
        description:
          "표에 적힌 그 기록이 같은 해 같은 리그(AL·NL 등)의 1위 기록과 같을 때 (동률 포함). 타율·OPS는 규정 타수(시즌 300타수)를 채운 기록만 1위로 인정하며, 그 시대에 공식 기록되지 않은 부문은 1위로 보지 않습니다. 시즌 중 트레이드된 선수는 팀별 행이 부분 기록이므로 강조하지 않고, 아래 TOTAL 행의 합계를 리그 1위와 비교합니다",
      },
      {
        abbr: "🏆 + 노란 배경",
        name: "팀 기록",
        description: "월드시리즈 우승 시즌",
      },
      {
        abbr: "파란 배경",
        name: "팀 기록",
        description: "리그 우승(월드시리즈 진출) 시즌",
      },
      {
        abbr: "회색 배경",
        name: "팀 기록",
        description: "포스트시즌 진출(디비전 우승 또는 와일드카드 우승) 시즌",
      },
      {
        abbr: "2TM·3TM 행",
        name: "선수 기록",
        description:
          "같은 해 같은 리그에서 여러 팀을 거친 경우, 그 리그에서의 합계를 보여주는 TOTAL 행입니다(숫자는 합쳐진 팀 수). 리그를 옮긴 시즌은 합치지 않고 리그별로 따로 합계를 냅니다. 수비는 포지션까지 같은 기록만 합칩니다",
      },
      {
        abbr: "나이",
        name: "선수 기록",
        description:
          "그 시즌 6월 30일 현재 만 나이입니다(baseball-reference와 같은 기준). 생년월일 중 월·일이 기록되지 않은 옛 선수는 연도 차이로 어림합니다. 선수 정보의 '만 34세 75일'은 오늘 기준, '향년'은 사망일 기준 나이입니다",
      },
      {
        abbr: "현역",
        name: "선수 정보",
        description:
          "데이터의 마지막 시즌(2025)에 출전 기록이 있는 선수입니다. 원본에 마지막 경기 날짜가 없고 그 전에 출전이 끝난 선수는 '2023 시즌'처럼 마지막 출전 시즌을 보여줍니다",
      },
      {
        abbr: "Tm 링크",
        name: "선수 기록",
        description:
          "팀 약어를 누르면 그 시즌의 구단 페이지 로스터로 이동합니다. 해체된 구단과 여러 팀 합계(2TM 등) 행은 링크가 없습니다",
      },
      {
        abbr: "—",
        name: "모든 기록",
        description:
          "그 시대에 공식 기록되지 않아 원본 데이터가 비어 있는 항목입니다(0이 아님). 예: 도루·도루실패는 1886년, 희생플라이는 1954년부터 공식 기록",
      },
      {
        abbr: "🥇",
        name: "리더보드",
        description:
          "해당 부문 1위 선수. 시즌 보기에서는 리그를 골라 AL·NL 등 리그별 순위로 볼 수 있고, 통산은 커리어가 여러 리그에 걸치므로 리그를 나누지 않습니다. ↓ 표시는 평균자책점처럼 낮을수록 좋은 부문입니다",
      },
      {
        abbr: "규정타석·규정이닝",
        name: "리더보드·1위 강조",
        description:
          "비율 부문(타율·출루율·평균자책점 등)은 이 기준을 채워야 순위에 듭니다. 시즌 규정타석은 소속 팀 경기 수 × 3.1(162경기 → 502타석), 규정이닝은 팀 경기 수 × 1이닝, 통산은 3,000타석·1,000이닝 이상입니다(baseball-reference와 같은 기준). 시즌 중 이적했으면 경기 수가 많은 팀을 기준으로 합니다",
      },
      {
        abbr: "Rk 옆 ※",
        name: "팀 기록",
        description:
          "정규시즌 성적은 리그 1위였지만 포스트시즌 타이틀을 하나도 차지하지 못한 시즌 (예: 1994년 파업으로 시즌이 조기 종료된 경우, 1981년 분할 시즌 규정으로 전체 1위가 반기 우승을 놓친 경우)",
      },
    ],
  },
  {
    id: "batting-basic",
    title: "기본 타격 기록",
    terms: [
      { abbr: "G", name: "경기수", description: "시즌에 출전한 경기 수" },
      { abbr: "PA", name: "타석", description: "타석에 들어선 횟수 (타수 + 볼넷 등)" },
      { abbr: "AB", name: "타수", description: "안타·아웃으로 이어진 타석 수 (볼넷·희생타 등은 제외)" },
      { abbr: "R", name: "득점", description: "홈을 밟아 득점으로 연결된 횟수" },
      { abbr: "H", name: "안타", description: "1루 이상 진루에 성공한 타격 횟수" },
      { abbr: "2B", name: "2루타", description: "2루까지 진루한 안타" },
      { abbr: "3B", name: "3루타", description: "3루까지 진루한 안타" },
      { abbr: "HR", name: "홈런", description: "담장을 넘기거나 한 바퀴 돌아 득점한 안타" },
      { abbr: "RBI", name: "타점", description: "타자의 타격으로 주자가 득점한 횟수" },
      { abbr: "SB", name: "도루", description: "성공한 도루 횟수" },
      { abbr: "CS", name: "도루 실패", description: "실패한 도루 횟수" },
      { abbr: "BB", name: "볼넷", description: "4개의 볼을 골라 얻어낸 진루" },
      { abbr: "SO", name: "삼진", description: "스트라이크 3개로 물러난 횟수" },
    ],
  },
  {
    id: "batting-composite",
    title: "복합 타격 스탯",
    terms: [
      { abbr: "BA", name: "타율", description: "H / AB — 타수 대비 안타 비율" },
      {
        abbr: "OBP",
        name: "출루율",
        description: "(H + BB + HBP) / (AB + BB + HBP + SF) — 타석에서 살아나간 비율",
      },
      { abbr: "SLG", name: "장타율", description: "총 진루타(TB) / AB — 안타의 질까지 반영한 비율" },
      { abbr: "OPS", name: "OPS", description: "OBP + SLG — 출루와 장타력을 더한 종합 지표" },
      {
        abbr: "OPS+",
        name: "OPS+",
        description:
          "100 × (OBP / 리그 OBP + SLG / 리그 SLG − 1). 리그 평균은 투수 타격을 뺀 같은 해·같은 리그 값이고, 구장 계수(BPF)의 제곱근만큼 보정한다. 100이 리그 평균, 150이면 평균보다 50% 좋음. 1~3팀 규모 리그 시즌은 기준이 없어 —",
      },
      {
        abbr: "wOBA",
        name: "가중 출루율",
        description:
          "출루 방법마다 득점 가치를 달리 매긴 출루율. (볼넷·사구·1루타·2루타·3루타·홈런 × 각 가중치) / (타수 + 고의사구 뺀 볼넷 + 사구 + 희생플라이). 가중치는 그 해 득점 환경에서 BaseRuns 추정식으로 직접 유도해 FanGraphs 값과 약간 다를 수 있음. 리그 평균 wOBA = 리그 출루율이 되게 맞춘다",
      },
      {
        abbr: "wRC+",
        name: "조정 득점 창출력",
        description:
          "wOBA로 계산한 득점 기여를 리그·구장 보정해 리그 평균 100으로 나타낸 값. 160이면 평균 타자보다 60% 많은 득점을 만들었다는 뜻. 득점 모형이 맞지 않는 1871–73년은 —",
      },
    ],
  },
  {
    id: "pitching",
    title: "투구 기록",
    terms: [
      { abbr: "W", name: "승", description: "투수가 승리 투수 요건을 채운 경기 수" },
      { abbr: "L", name: "패", description: "투수가 패전 투수가 된 경기 수" },
      { abbr: "G", name: "경기수", description: "등판한 경기 수" },
      { abbr: "GS", name: "선발", description: "선발 투수로 등판한 경기 수" },
      { abbr: "CG", name: "완투", description: "교체 없이 경기를 끝낸 횟수" },
      { abbr: "SHO", name: "완봉", description: "완투하며 무실점으로 막은 횟수" },
      { abbr: "SV", name: "세이브", description: "구원 투수로 리드를 지켜낸 횟수" },
      { abbr: "IP", name: "이닝", description: "투구한 이닝 수 (.1 = 1아웃, .2 = 2아웃)" },
      { abbr: "H", name: "피안타", description: "상대에게 허용한 안타 수" },
      { abbr: "R", name: "실점", description: "허용한 득점 (자책점 포함 전체)" },
      { abbr: "ER", name: "자책점", description: "투수 책임으로 인정된 실점 (수비 실책 제외)" },
      { abbr: "HR", name: "피홈런", description: "허용한 홈런 수" },
      { abbr: "BB", name: "볼넷", description: "허용한 볼넷 수" },
      { abbr: "SO", name: "삼진", description: "잡아낸 삼진 수" },
      { abbr: "ERA", name: "평균자책점", description: "9 × ER / IP — 9이닝당 내준 자책점" },
      {
        abbr: "ERA+",
        name: "조정 평균자책점",
        description:
          "100 × 리그 ERA × 구장 계수(PPF) / ERA. 100이 리그 평균이고 높을수록 좋음. 자책점이 0이면 계산할 수 없어 —, 1~3팀 규모 리그 시즌도 —",
      },
      {
        abbr: "FIP",
        name: "수비 무관 평균자책점",
        description:
          "(13 × 피홈런 + 3 × (볼넷 + 사구) − 2 × 탈삼진) / 이닝 + 상수. 수비의 영향을 받지 않는 결과만으로 ERA와 같은 눈금에 맞춘 값(FanGraphs 정의). 상수는 그 해 메이저리그 전체 FIP가 리그 ERA와 같아지게 정한다. 낮을수록 좋음",
      },
      { abbr: "WHIP", name: "이닝당 피안타허용률", description: "(BB + H) / IP — 1이닝당 내보낸 주자 수" },
      {
        abbr: "피안타율",
        name: "상대 타율",
        description:
          "H / 상대 타수 — 상대 타수는 상대한 타자 수(BFP)에서 볼넷·사구·희생번트·희생플라이를 뺀 값. 희생타가 기록되지 않은 1969년 이전은 근사값. 원본의 BFP가 비었거나 아웃 수보다 작은(잘못 기록된) 시즌이 섞이면 계산하지 않음(—)",
      },
      {
        abbr: "피출루율",
        name: "상대 출루율",
        description: "(H + BB + HBP) / (BFP − 희생번트) — 상대 타자를 내보낸 비율",
      },
      {
        abbr: "홀드·피장타율",
        name: "미제공",
        description:
          "원본 데이터(Lahman)에 홀드와 투수가 허용한 2루타·3루타 기록이 없어 홀드·피장타율·피OPS는 계산할 수 없습니다",
      },
    ],
  },
  {
    id: "fielding",
    title: "수비 기록",
    terms: [
      { abbr: "Pos", name: "포지션", description: "수비 위치 (P 투수, C 포수, 1B~3B 내야, SS 유격수, OF 외야 등)" },
      { abbr: "G", name: "경기수", description: "해당 포지션으로 출전한 경기 수" },
      { abbr: "GS", name: "선발 출전", description: "해당 포지션으로 선발 출전한 경기 수" },
      { abbr: "Inn", name: "수비 이닝", description: "해당 포지션에서 수비한 이닝 수" },
      { abbr: "PO", name: "putout", description: "직접 아웃을 처리한 횟수 (포구·베이스 커버 등)" },
      { abbr: "A", name: "assist", description: "다른 선수의 아웃 처리를 도운 횟수 (송구 등)" },
      { abbr: "E", name: "실책", description: "수비 실책 횟수" },
      { abbr: "DP", name: "병살", description: "병살(더블플레이)에 관여한 횟수" },
      { abbr: "Fld%", name: "수비율", description: "(PO + A) / (PO + A + E) — 수비 기회 대비 실책 없이 처리한 비율" },
    ],
  },
  {
    id: "team",
    title: "팀 기록",
    terms: [
      { abbr: "W", name: "승", description: "시즌 승리 횟수" },
      { abbr: "L", name: "패", description: "시즌 패배 횟수" },
      { abbr: "W-L%", name: "승률", description: "W / (W + L)" },
      { abbr: "Rk", name: "순위", description: "해당 시즌 리그·디비전 내 순위" },
      { abbr: "Lg", name: "리그", description: "소속 리그 (AL/NL 등)" },
      { abbr: "Div", name: "디비전", description: "소속 디비전 (동부/중부/서부)" },
      { abbr: "득실마진", name: "Run Differential", description: "R − RA — 득점에서 실점을 뺀 값. 양수면 득점력 우위" },
      {
        abbr: "피타고리안 승률",
        name: "Pythagorean W-L%",
        description: "R² / (R² + RA²) — 득점·실점만으로 추정한 기대 승률. 빌 제임스가 고안한 세이버메트릭스 지표",
      },
      { abbr: "관중", name: "관중수", description: "시즌 홈 경기 총 관중 수 (Lahman Teams). 1870–80년대는 기록이 없어 '—'" },
      {
        abbr: "포스트시즌",
        name: "Postseason",
        description: "그해 포스트시즌의 마지막 시리즈 결과 — 'WS 우승', 'ALCS 패'처럼 가장 높은 단계의 시리즈만 적는다. 나가지 않은 시즌은 빈 칸. 라운드 약어는 '포스트시즌' 절",
      },
      {
        abbr: "감독",
        name: "Manager",
        description: "그 시즌 감독(Lahman Managers). 시즌 중 바뀌면 부임 순서대로 적고 각자 맡은 기간의 승–패를 붙인다. 감독이 알려지지 않은 옛 팀은 '—'",
      },
      {
        abbr: "홈구장",
        name: "구단 페이지 시즌 정보",
        description:
          "그 시즌 홈경기를 치른 구장과 경기 수·관중(Lahman HomeGames + Parks). 해외 개막전·임시 구장도 따로 한 줄. 구장별 관중은 경기별 관중을 더한 값이라 시즌 표의 공식 관중과 조금 다를 수 있고, 1910년대 이전 관중 0은 '기록 없음'으로 보고 적지 않는다(2020년의 0은 무관중 시즌의 실제 0)",
      },
    ],
  },
  {
    id: "postseason",
    title: "포스트시즌",
    terms: [
      {
        abbr: "포스트시즌 기록",
        name: "선수 페이지",
        description:
          "시리즈(라운드)마다 한 줄인 포스트시즌 타격·투구·수비 기록(Lahman BattingPost·PitchingPost·FieldingPost). 정규시즌 기록표와 따로 두며 1위 강조·파생 지표(OPS+ 등)가 없다. 통산 행은 기록이 있는 값만 더하고, 수비 통산은 포지션별로 낸다",
      },
      { abbr: "WS", name: "월드시리즈", description: "AL·NL 우승 팀의 대결(1903년~). 1884–1890년 NL·AA 우승 팀 대결도 원본은 WS로 적는다 — 표에는 '19세기 NL·AA'로 싣고 우승 횟수에서는 뺀다(MLB 공식 집계와 같은 기준)" },
      { abbr: "ALCS·NLCS", name: "리그 챔피언십 시리즈", description: "리그 우승 팀(월드시리즈 진출 팀)을 가리는 시리즈(1969년~)" },
      { abbr: "ALDS·NLDS", name: "디비전 시리즈", description: "리그 챔피언십 시리즈 진출 팀을 가리는 시리즈(1995년~). 원본은 한 리그 두 시리즈를 ALDS1·ALDS2로 나눈다" },
      { abbr: "ALWC·NLWC", name: "와일드카드 시리즈", description: "와일드카드 팀 단판·3전 2선승 시리즈(2012년~). 2020년은 리그마다 네 시리즈(WC1~WC4)" },
      { abbr: "AEDIV 등", name: "지구 결정전 (1981)", description: "1981년 파업으로 나뉜 전·후반기 지구 우승 팀끼리 겨룬 시리즈(AEDIV·AWDIV·NEDIV·NWDIV)" },
      { abbr: "CS (1892)", name: "챔피언십 시리즈", description: "1892년 NL 분할 시즌의 전·후반기 우승 팀 대결" },
      {
        abbr: "NWS 등",
        name: "니그로리그 시리즈",
        description: "니그로리그 월드시리즈(NWS, 1924–1948)와 리그 챔피언십 시리즈(NNC·NLC — NNL, ALC — NAL, NSC — NSL), 1939년 NNL 플레이오프(NLP)",
      },
      { abbr: "전적", name: "시리즈 승–패", description: "/postseason 표는 승리 팀 기준 승–패(무승부가 있으면 –무). 구단 페이지는 그 팀 기준으로 뒤집어 적는다" },
    ],
  },
  {
    id: "managing",
    title: "감독 기록",
    terms: [
      { abbr: "G·W·L", name: "경기·승·패", description: "감독으로 지휘한 경기·승·패. 무승부가 있어 G가 W + L보다 클 수 있다" },
      { abbr: "W-L%", name: "승률", description: "W / (W + L)" },
      { abbr: "순위", name: "팀 최종 순위", description: "그 팀의 시즌 최종 순위다. 시즌 중 부임·교체된 감독도 팀 최종 순위를 적는다(원본 정의 — 감독이 맡은 기간의 순위가 아니다)" },
      { abbr: "포스트시즌", name: "감독 표", description: "그해 그 팀의 포스트시즌 최종 결과. 포스트시즌은 그해 마지막 감독이 이끌므로 시즌 중 물러난 감독 행에는 적지 않는다" },
      { abbr: "비고", name: "감독 표", description: "선수 겸 감독, 시즌 중 부임(n번째 감독), 시즌 중 교체(그해 첫 감독이었다가 바뀜)" },
      { abbr: "올해의 감독", name: "감독 수상", description: "BBWAA(1983년~), 스포팅뉴스(1936년~), This Year in Baseball 올해의 감독 (Lahman AwardsManagers)" },
    ],
  },
  {
    id: "person",
    title: "선수 정보",
    terms: [
      { abbr: "출생지·사망지", name: "선수 머리", description: "도시, 주(州) · 국가 (Lahman People). 국가는 한국어 이름으로 바꾸고, 원본에 없는 칸은 빼고 적는다" },
      {
        abbr: "외부 기록",
        name: "선수 머리",
        description:
          "같은 선수의 Baseball-Reference·Retrosheet 페이지 링크 (Lahman People의 bbrefID·retroID). 링크만 달고 그쪽 데이터는 가져오지 않는다. bbref ID는 이 사이트 선수 ID와 다른 선수가 있어(499명) 원본의 bbrefID로 연결한다",
      },
      { abbr: "감독", name: "선수 머리 역할", description: "선수 기록 없이 감독 기록만 있는 사람은 포지션 대신 '감독'으로 적고 감독 기록표가 본문이 된다" },
    ],
  },
];

/**
 * 고정 용어집 + 사용자 지표(pipeline/metrics) 항목.
 * 용어집 페이지는 정적이라 빌드 때 지표 목록을 읽는다 — 지표를 추가했으면 다시 빌드할 것.
 */
export function getGlossarySections(): GlossarySection[] {
  const defs = [...getCustomMetricDefs("batting"), ...getCustomMetricDefs("pitching")];
  const rooms = [kboSection(), npbSection()].filter((s): s is GlossarySection => s !== null);
  if (defs.length === 0) return [...GLOSSARY_SECTIONS, ...rooms];
  return [
    ...GLOSSARY_SECTIONS,
    ...rooms,
    {
      id: "custom",
      title: "사용자 지표",
      terms: defs.flatMap((d) => [
        { abbr: d.title, name: d.group === "batting" ? "타격 · 정의" : "투구 · 정의", description: d.description },
        ...d.outputs.map((o) => ({
          abbr: o.label,
          name: d.title,
          description: o.description + (o.lowerIsBetter ? " (낮을수록 좋음)" : ""),
        })),
      ]),
    },
  ];
}

/** KBO 기록실 안내 — 로컬 열람판에서 KBO가 켜져 있을 때만 (docs/kbo.md) */
function kboSection(): GlossarySection | null {
  if (!isKboEnabled()) return null;
  const first = getLeague("kbo")?.firstCompleteSeason ?? null;
  return {
    id: "kbo",
    title: "KBO 기록실",
    terms: [
      {
        abbr: "기록 출처",
        name: "KBO",
        description:
          "MyKBO Stats 선수 페이지(KBO 공식 기록 기반)를 Lahman과 같은 모양으로 바꿔 쓴다. 2000–2013 시즌은 Hugging Face의 KBO 기록실 수집본(juhonov/KBOresearch, 라이선스 없음)으로 리그 전체를 채웠다. MyKBO 이용 약관이 개인·비상업 이용만 허용하고 재배포를 금지하므로 로컬 열람판에만 있다(공개판에는 KBO 기록이 없다)",
      },
      {
        abbr: "완전한 시즌",
        name: "KBO",
        description:
          `리그 전체 선수의 기록이 있는 시즌${first !== null ? `(${first}년~)` : ""}. 타자 쪽 안타·홈런 합이 투수 쪽 피안타·피홈런 합과 같고(선수가 빠지면 어긋난다), 모든 팀의 시즌 성적이 있고, 출전이 적지 않은 선수의 기록 칸이 비지 않을 때만 완전하다고 본다. 2014–2025년은 수집본(KBO 기록실 사본)과 대조해 MyKBO의 잘못된 행을 바로잡았다. 리더보드·기록표 1위 강조·OPS+ 같은 리그 평균 기준 지표는 이 시즌만 낸다`,
      },
      {
        abbr: "보강 시즌",
        name: "KBO",
        description:
          "2000–2013: 수집본으로 리그 전체 선수를 채운 시즌. 수집본은 시즌마다 타자·투수 안타·홈런 합과 승 = 패가 정확히 맞는다. 다만 연도에 따라 없는 칸이 있다(2002년~ 타격 볼넷·사구·삼진·도루, 투구 선발·완투·완봉·상대 타자 수, 2000–01년 득점·희생타). 그 칸이 필요한 부문(볼넷·도루·출루율·OPS·완봉)과 OPS+·wOBA·wRC+는 순위·1위 표시를 내지 않고, 타율·홈런·평균자책점·ERA+·FIP 등은 리그 전체 기준으로 낸다. 수집본은 이적 선수의 한 해를 한 팀에 몰아 실어 팀 승패는 '—'로 둔다(경기 수만 공식 기록)",
      },
      {
        abbr: "일부 시즌",
        name: "KBO",
        description:
          "1999년 이전 시즌은 2000년 이후에도 뛴 선수의 기록만 있다(그 전에 은퇴한 선수는 데이터에 없다). 선수 기록표에는 보이지만 순위·1위 강조·OPS+ 등은 내지 않는다. 통산 OPS+ 등은 모든 시즌이 완전한 시즌인 선수만, 통산 ERA+·FIP는 모든 시즌이 보강 시즌 이상인 선수만 낸다. 2000년에 이미 뛰고 있던 보강 선수는 그 전 기록이 없어 통산 순위에서 빠진다",
      },
      {
        abbr: "규정타석·규정이닝",
        name: "KBO",
        description:
          "MLB와 같은 기준: 팀 경기 수 × 3.1타석, 팀 경기 수 × 1이닝 (144경기 → 446타석·144이닝). 통산 순위는 3,000타석·1,000이닝(이 사이트 기준)",
      },
      { abbr: "HLD", name: "KBO · 투구", description: "홀드. Lahman(MLB)에는 기록이 없어 KBO 기록표·리더보드에만 있다" },
      {
        abbr: "PA",
        name: "KBO · 타격",
        description: "원본에 적힌 공식 타석 수(타격방해 출루 등 포함). 원본이 비어 있는 옛 시즌은 타수+볼넷+사구+희생타로 계산한다",
      },
      {
        abbr: "OPS+·wRC+·ERA+·FIP",
        name: "KBO · 파생",
        description:
          "MLB와 같은 계산식(분석 파이프라인)에 KBO 리그 평균을 기준으로 낸다. 2014년부터는 구장 보정을 한다: 홈·원정 경기의 득점 비율을 같은 구장의 모든 해에 걸쳐 평균 내고, 표본이 적은 새 구장일수록 중립 쪽으로 줄인 계수다(잠실 95–96, 대구 104–105, 100이 중립). 2013년 이전 ERA+·FIP는 자료가 없어 중립으로 둔다. WAR은 수비 기록이 없어 내지 않는다. 피안타율·피출루율은 투수의 상대 희생타 기록이 없어 내지 않는다",
      },
      {
        abbr: "T · 팀 성적",
        name: "KBO · 팀",
        description:
          "T는 무승부. 승·패·무·순위는 MyKBO 구단 시즌 기록(2014년~)을 쓴다. 선수 기록을 더하지 않는 이유: 원본이 시즌 중 이적한 선수의 한 해를 마지막 팀 한 행으로 실어 팀별 합이 틀린다(2021 LG 투수 승패 합 66–56, 실제 72–58–14). 득점·실점은 MyKBO의 구단별 경기 합계(2014년~)에서 읽고, 원본에 경기가 빠진 7개 팀 시즌은 비운다",
      },
      {
        abbr: "⇄ MLB / KBO",
        name: "연결",
        description:
          "두 리그를 모두 뛴 선수는 선수 페이지에서 다른 리그 기록으로 건너갈 수 있다. Wikidata(KBO 선수 ID ↔ Baseball-Reference ID, CC0)로 맞추고, 없으면 생년월일과 성이 같은 선수 한 명일 때 잇는다",
      },
    ],
  };
}

/** NPB 기록실 안내 — NPB가 켜져 있을 때만 (docs/npb.md) */
function npbSection(): GlossarySection | null {
  if (!isNpbEnabled()) return null;
  return {
    id: "npb",
    title: "NPB 기록실",
    terms: [
      {
        abbr: "기록 출처",
        name: "NPB",
        description:
          "일본어 위키백과 선수 문서의 연도별 성적표와 연도별 순위표(CC BY-SA 4.0)를 표로 옮긴 것이다. 누구나 고치는 자료라 다른 자료와 견주어 확인했다: 1980–2019년 480개 팀 시즌의 투수 승패 합이 순위표와 모두 같고, 연도별 개인 타이틀의 99% 이상이 이 표의 리그 1위와 같다. 선수 페이지의 '일본어 위키백과(기록 출처)'가 옮겨 온 문서의 그 판을 연다",
      },
      {
        abbr: "빠진 기록",
        name: "NPB",
        description:
          "올해처럼 아직 기록이 추가되지 않은 선수가 많은 시즌은 리더보드·1위 표시·OPS+ 등을 내지 않고, 그 시즌에 뛴 선수의 통산 OPS+·ERA+도 비워 둔다. 1936–44년과 1950–56년은 문서가 없는 선수가 있어 투수 승패는 최대 5%, 타석은 최대 9%쯤 모자란다. 이 시즌의 순위와 지표는 있는 기록으로 내므로 조금 어긋날 수 있다",
      },
      {
        abbr: "리그",
        name: "NPB",
        description:
          "CL은 센트럴리그, PL은 퍼시픽리그(둘 다 1950년~), JBL은 그 전의 1리그 시대(1936–49년). 기록표 1위 강조와 타이틀은 리그별이고, 리더보드의 '전체'는 두 리그를 합친 순위다. 1945년은 전쟁으로 시즌이 없었다",
      },
      {
        abbr: "봄·가을",
        name: "NPB",
        description:
          "1936–38년은 한 해에 봄·가을(1936년은 여름도) 시즌이 따로 있었다. 기록표에는 시즌마다 한 줄로 두고 '합계' 줄을 붙인다. 리더보드와 규정타석은 한 해를 합쳐서 본다 — 당시 타이틀은 시즌마다 따로였다",
      },
      {
        abbr: "이름 표기",
        name: "NPB",
        description:
          "Wikidata의 한국어 이름을 쓰고, 없으면 가나 읽기를 외래어 표기법대로 한글로 옮긴다(江夏豊 えなつ ゆたか → 에나쓰 유타카). 한국어 이름이 없는 외국인 선수는 영문으로 적는다. 이름 옆에 일본어·영문 표기가 함께 있고 검색도 된다",
      },
      {
        abbr: "규정타석·규정이닝",
        name: "NPB",
        description:
          "팀 경기 수 × 3.1타석, 팀 경기 수 × 1이닝 (143경기 → 443타석·143이닝). 실제 규정도 타석은 1957년, 이닝은 1964년부터 이와 같다. 그 전은 해마다 기준이 달라 타율·평균자책점 1위가 당시 타이틀과 다를 수 있다",
      },
      {
        abbr: "ERA",
        name: "NPB · 투구",
        description:
          "자책점 × 9 ÷ 이닝으로 계산한다. 옛 공식 값은 이닝의 끝수를 1963년까지 올리고 1964–82년에는 반올림해서 냈기 때문에 이 표와 조금 다를 수 있다(규정이닝을 채운 투수는 대개 0.01–0.02)",
      },
      {
        abbr: "SV · HLD · CS · SF",
        name: "NPB · 미기록",
        description: "세이브는 1974년, 홀드는 2005년, 도루 실패는 1942년, 희생플라이는 1954년부터 기록이 있다. 그 전은 0이 아니라 '—'로 둔다",
      },
      {
        abbr: "OPS+·wRC+·ERA+·FIP",
        name: "NPB · 파생",
        description:
          "MLB와 같은 계산식에 그해 그 리그의 평균을 기준으로 낸다. 구장 계수 자료가 없어 구장 보정은 하지 않는다(중립) — 타자에게 유리한 구장을 쓴 타자는 조금 높게 나온다. 투수의 타격은 자료에 거의 없지만 리그 평균은 원래 투수의 타격을 빼고 내므로 영향이 없다. WAR은 수비 기록이 없어 내지 않는다",
      },
      {
        abbr: "T · 팀 성적",
        name: "NPB · 팀",
        description:
          "T는 무승부. 승률은 무승부를 뺀 승 ÷ (승 + 패)다. 순위는 그해 최종 순위(플레이오프로 우승을 정한 해는 그 결과)이고 🏆는 일본시리즈 우승이다. 1936–38년은 봄·가을을 더해 순위를 비웠다",
      },
      {
        abbr: isKboEnabled() ? "⇄ MLB / KBO / NPB" : "⇄ MLB / NPB",
        name: "연결",
        description: "여러 리그에서 뛴 선수는 선수 페이지에서 다른 리그 기록으로 건너갈 수 있다. Wikidata에 있는 공식 선수 ID로 잇는다(CC0)",
      },
    ],
  };
}
