import { getCustomMetricDefs } from "./derived";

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
      { abbr: "관중", name: "관중수", description: "시즌 홈 경기 총 관중 수" },
    ],
  },
];

/**
 * 고정 용어집 + 사용자 지표(pipeline/metrics) 항목.
 * 용어집 페이지는 정적이라 빌드 때 지표 목록을 읽는다 — 지표를 추가했으면 다시 빌드할 것.
 */
export function getGlossarySections(): GlossarySection[] {
  const defs = [...getCustomMetricDefs("batting"), ...getCustomMetricDefs("pitching")];
  if (defs.length === 0) return GLOSSARY_SECTIONS;
  return [
    ...GLOSSARY_SECTIONS,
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
