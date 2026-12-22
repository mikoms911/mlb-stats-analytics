import { mlbRecords, type PostseasonSeries } from "./lahman";

// 포스트시즌 라운드 이름·순서·결과 문구 — /postseason, 구단 페이지, 선수 페이지 포스트시즌 표·감독 표가 같이 쓴다.
// 라운드 코드는 Lahman SeriesPost·BattingPost·PitchingPost·FieldingPost의 round 칸(readme2025.txt 'SeriesPost and other Post tables')

/** 근대 월드시리즈(AL·NL 우승 팀 대결)의 첫해. 1884–1890년 NL·AA 대결도 원본은 WS로 적는다 */
export const MODERN_WS_FIRST_YEAR = 1903;

/** 라운드 코드 → 화면 이름. 1981년 분할 시즌·니그로리그 라운드 포함 */
export function roundLabel(round: string, year: number): string {
  if (round === "WS") return year < MODERN_WS_FIRST_YEAR ? "월드시리즈 (19세기 NL·AA)" : "월드시리즈";
  const fixed: Record<string, string> = {
    ALCS: "AL 챔피언십 시리즈",
    NLCS: "NL 챔피언십 시리즈",
    CS: "챔피언십 시리즈 (분할 시즌)",
    AEDIV: "AL 동부 지구 결정전",
    AWDIV: "AL 서부 지구 결정전",
    NEDIV: "NL 동부 지구 결정전",
    NWDIV: "NL 서부 지구 결정전",
    NWS: "니그로리그 월드시리즈",
    NNC: "NNL 챔피언십 시리즈",
    NLC: "NNL 챔피언십 시리즈",
    ALC: "NAL 챔피언십 시리즈",
    NSC: "NSL 챔피언십 시리즈",
  };
  if (fixed[round]) return fixed[round];
  if (/^(AL|NL)DS\d$/.test(round)) return `${round.slice(0, 2)} 디비전 시리즈`;
  if (/^(AL|NL)WC\d?$/.test(round)) return `${round.slice(0, 2)} 와일드카드 시리즈`;
  if (/^NLP\d$/.test(round)) return "NNL 플레이오프";
  return round;
}

/** 짧은 표기 (ALDS1 → ALDS, ALWC2 → ALWC) — 표 칸·결과 문구용 */
export function roundShort(round: string): string {
  return round.replace(/^((?:AL|NL)(?:DS|WC)|NLP)\d$/, "$1");
}

/**
 * 한 해 안에서의 진행 순서 (작을수록 먼저 치른다): 와일드카드 → 디비전(1981 지구 결정전) → 리그 챔피언십 → 월드시리즈.
 * 니그로리그 리그 챔피언십·플레이오프는 챔피언십 단계로 본다
 */
export function roundStage(round: string): number {
  if (/WC\d?$/.test(round)) return 1;
  if (/DS\d$/.test(round) || /DIV$/.test(round) || /^NLP\d$/.test(round)) return 2;
  if (round === "WS" || round === "NWS") return 4;
  return 3;
}

/** 연도 오름차순, 같은 해는 진행 순서 → 라운드 코드 */
export function compareRounds(a: { year: number; round: string }, b: { year: number; round: string }): number {
  return a.year - b.year || roundStage(a.round) - roundStage(b.round) || a.round.localeCompare(b.round);
}

/** 시리즈 전적 — 승리 팀 기준 '4–3' (무승부가 있으면 '4–3–1') */
export function seriesScore(s: PostseasonSeries): string {
  return `${s.wins}–${s.losses}${s.ties > 0 ? `–${s.ties}` : ""}`;
}

/**
 * 한 팀의 그해 포스트시즌 최종 결과 한 줄 — 마지막(가장 높은 단계) 시리즈 기준.
 * 예) 'WS 우승', 'ALCS 패', 'NLDS 패'. 포스트시즌에 나가지 않았으면 null
 */
export function teamPostseasonResult(teamID: string, series: PostseasonSeries[]): string | null {
  if (series.length === 0) return null;
  const last = [...series].sort(compareRounds)[series.length - 1];
  const short = roundShort(last.round);
  if (last.winner === teamID) return roundStage(last.round) === 4 ? `${short} 우승` : `${short} 승`;
  return `${short} 패`;
}

// ---------------------------------------------------------------- /postseason 요약 (화면과 메타 설명이 같이 쓴다)

export interface WorldSeriesTitles {
  franchID: string;
  /** 프랜차이즈 현재 이름 */
  name: string;
  /** 근대 월드시리즈(1903~) 우승 연도 */
  years: number[];
  active: boolean;
}

export interface PostseasonOverview {
  /** 연도 → 그해 시리즈 (월드시리즈 먼저 — 진행 순서의 역순) */
  byYear: [number, PostseasonSeries[]][];
  /** 가장 최근 월드시리즈 */
  latestWS: PostseasonSeries | null;
  /** 근대 월드시리즈 우승 횟수 (많은 순, 같으면 최근 우승 순) */
  titles: WorldSeriesTitles[];
}

let overview: PostseasonOverview | null = null;

/**
 * 역대 포스트시즌 한 벌 (MLB, Lahman SeriesPost). 우승 횟수는 근대 월드시리즈(1903~)만 센다 —
 * MLB 공식 집계(양키스 27회 등)와 같은 기준. 1884–1890년 NL·AA 대결은 표에는 싣고 횟수에서는 뺀다
 */
export function getPostseasonOverview(): PostseasonOverview {
  if (overview) return overview;
  const series = mlbRecords.getPostseasonSeries();
  const years = new Map<number, PostseasonSeries[]>();
  for (const s of series) {
    const list = years.get(s.year);
    if (list) list.push(s);
    else years.set(s.year, [s]);
  }
  const byYear = [...years.entries()]
    .sort((a, b) => b[0] - a[0])
    .map(([y, list]) => [y, [...list].sort((a, b) => -compareRounds(a, b))] as [number, PostseasonSeries[]]);
  const ws = series.filter((s) => s.round === "WS" && s.year >= MODERN_WS_FIRST_YEAR);
  const latestWS = ws.reduce<PostseasonSeries | null>((best, s) => (!best || s.year > best.year ? s : best), null);
  const byFranchise = new Map<string, number[]>();
  for (const s of ws) {
    const franchID = mlbRecords.getTeamSeasonFranchID(s.winner, s.year) ?? s.winner;
    byFranchise.set(franchID, [...(byFranchise.get(franchID) ?? []), s.year]);
  }
  const titles = [...byFranchise.entries()]
    .map(([franchID, ys]) => ({
      franchID,
      name: mlbRecords.getFranchiseCurrentName(franchID),
      years: ys.sort((a, b) => a - b),
      active: mlbRecords.getActiveFranchise(franchID) !== undefined,
    }))
    .sort((a, b) => b.years.length - a.years.length || b.years[b.years.length - 1] - a.years[a.years.length - 1]);
  overview = { byYear, latestWS, titles };
  return overview;
}
