import { getAllBattingStints, getPlayerBio, BattingStint } from "./lahman";
import { computeRates } from "./stats";
import { Stat } from "./types";

export type LeaderCategoryKey = "HR" | "RBI" | "H" | "SB" | "BA" | "OPS";

export interface LeaderCategory {
  key: LeaderCategoryKey;
  label: string;
  isAvg: boolean;
}

export const LEADER_CATEGORIES: LeaderCategory[] = [
  { key: "HR", label: "홈런", isAvg: false },
  { key: "RBI", label: "타점", isAvg: false },
  { key: "H", label: "안타", isAvg: false },
  { key: "SB", label: "도루", isAvg: false },
  { key: "BA", label: "타율", isAvg: true },
  { key: "OPS", label: "OPS", isAvg: true },
];

const CATEGORY_BY_KEY = new Map(LEADER_CATEGORIES.map((c) => [c.key, c]));

export function isLeaderCategoryKey(key: string): key is LeaderCategoryKey {
  return CATEGORY_BY_KEY.has(key as LeaderCategoryKey);
}

const isRateCategory = (category: LeaderCategoryKey) => CATEGORY_BY_KEY.get(category)!.isAvg;

// 비율 스탯(타율·OPS) 순위는 최소 타수를 채워야 자격 — 적은 타수의 우연한 고타율이 1위로 왜곡되는 것 방지
export const SEASON_MIN_AB = 300;
const CAREER_MIN_AB = 1000;

export interface LeaderEntry {
  rank: number;
  playerId: string;
  playerName: string;
  team: string;
  value: number;
}

function lazy<T>(create: () => T): () => T {
  let value: T;
  let created = false;
  return () => {
    if (!created) {
      value = create();
      created = true;
    }
    return value;
  };
}

/** 한 선수가 어떤 범위(한 리그의 한 시즌, 한 시즌 전체, 커리어)에 쌓은 타격 합계. */
interface BatterAggregate {
  playerID: string;
  team: string;
  AB: number;
  values: Record<LeaderCategoryKey, Stat>;
}

function aggregate(playerID: string, stints: BattingStint[]): BatterAggregate {
  let AB = 0,
    H = 0,
    doubles = 0,
    triples = 0,
    HR = 0,
    BB = 0;
  // 미기록 구간이 섞이면 합계도 미기록으로 두기 위해 따로 센다.
  let RBI: Stat = null,
    SB: Stat = null,
    HBP: Stat = null,
    SF: Stat = null;
  const add = (acc: Stat, v: Stat): Stat => (v === null ? acc : (acc ?? 0) + v);

  // 같은 범위에서 여러 팀을 거친 선수는 타수가 가장 많은 팀을 대표 팀으로 표시
  let team = stints[0].teamID;
  let teamAB = -1;

  for (const s of stints) {
    AB += s.AB;
    H += s.H;
    doubles += s.doubles;
    triples += s.triples;
    HR += s.HR;
    BB += s.BB;
    RBI = add(RBI, s.RBI);
    SB = add(SB, s.SB);
    HBP = add(HBP, s.HBP);
    SF = add(SF, s.SF);
    if (s.AB > teamAB) {
      teamAB = s.AB;
      team = s.teamID;
    }
  }

  const { BA, OPS } = computeRates({ AB, H, BB, doubles, triples, HR, HBP, SF });

  return { playerID, team, AB, values: { HR, RBI, H, SB, BA, OPS } };
}

function groupAggregates<K>(keyOf: (s: BattingStint) => K): Map<K, BatterAggregate[]> {
  const stintsByKeyPlayer = new Map<K, Map<string, BattingStint[]>>();

  for (const s of getAllBattingStints()) {
    const key = keyOf(s);
    let byPlayer = stintsByKeyPlayer.get(key);
    if (!byPlayer) {
      byPlayer = new Map();
      stintsByKeyPlayer.set(key, byPlayer);
    }
    const list = byPlayer.get(s.playerID);
    if (list) list.push(s);
    else byPlayer.set(s.playerID, [s]);
  }

  const result = new Map<K, BatterAggregate[]>();
  for (const [key, byPlayer] of stintsByKeyPlayer) {
    const aggregates: BatterAggregate[] = [];
    for (const [playerID, stints] of byPlayer) {
      aggregates.push(aggregate(playerID, stints));
    }
    result.set(key, aggregates);
  }
  return result;
}

export const seasonLeagueKey = (year: number, lgID: string) => `${year}|${lgID}`;

/** 리그별 시즌 합계 — 기록표의 1위 강조는 같은 리그 안에서만 비교한다. */
const aggregatesByYearLeague = lazy(() =>
  groupAggregates((s) => seasonLeagueKey(s.year, s.lgID))
);

/** 시즌 전체(리그 구분 없이) 합계 — 리더보드 화면이 쓴다. */
const aggregatesByYear = lazy(() => groupAggregates((s) => s.year));

const careerAggregates = lazy(() => {
  const byPlayer = new Map<string, BattingStint[]>();
  for (const s of getAllBattingStints()) {
    const list = byPlayer.get(s.playerID);
    if (list) list.push(s);
    else byPlayer.set(s.playerID, [s]);
  }

  const aggregates: BatterAggregate[] = [];
  for (const [playerID, stints] of byPlayer) {
    aggregates.push(aggregate(playerID, stints));
  }
  return aggregates;
});

const availableYears = lazy(() => [...aggregatesByYear().keys()].sort((a, b) => b - a));

export function getAvailableYears(): number[] {
  return availableYears();
}

/** 연도별로 그 해 기록이 있는 리그 코드. 선수가 많은 리그를 앞에 둔다(AL·NL 우선). */
const leaguesByYear = lazy(() => {
  const sizes = new Map<number, Map<string, number>>();
  for (const s of getAllBattingStints()) {
    let byLeague = sizes.get(s.year);
    if (!byLeague) {
      byLeague = new Map();
      sizes.set(s.year, byLeague);
    }
    byLeague.set(s.lgID, (byLeague.get(s.lgID) ?? 0) + 1);
  }

  const result = new Map<number, string[]>();
  for (const [year, byLeague] of sizes) {
    result.set(
      year,
      [...byLeague.entries()]
        .sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]))
        .map(([lgID]) => lgID)
    );
  }
  return result;
});

export function getSeasonLeagues(year: number): string[] {
  return leaguesByYear().get(year) ?? [];
}

function qualifies(a: BatterAggregate, category: LeaderCategoryKey, minAB: number): boolean {
  return !isRateCategory(category) || a.AB >= minAB;
}

function rank(
  aggregates: BatterAggregate[],
  category: LeaderCategoryKey,
  minAB: number,
  limit: number
): LeaderEntry[] {
  const rows: { playerID: string; team: string; value: number }[] = [];
  for (const a of aggregates) {
    const value = a.values[category];
    // 미기록(null) 기록은 순위에서 제외한다.
    if (value === null || !qualifies(a, category, minAB)) continue;
    rows.push({ playerID: a.playerID, team: a.team, value });
  }

  return rows
    .sort((x, y) => y.value - x.value)
    .slice(0, limit)
    .map((row, i) => ({
      rank: i + 1,
      playerId: row.playerID,
      playerName: getPlayerBio(row.playerID)?.fullName ?? row.playerID,
      team: row.team,
      value: row.value,
    }));
}

/** lgID를 주면 그 리그 안에서만, 주지 않으면 시즌 전체(리그 통합)에서 순위를 낸다. */
export function getSeasonLeaders(
  year: number,
  category: LeaderCategoryKey,
  limit = 10,
  lgID?: string
): LeaderEntry[] {
  const aggregates = lgID
    ? (aggregatesByYearLeague().get(seasonLeagueKey(year, lgID)) ?? [])
    : (aggregatesByYear().get(year) ?? []);

  return rank(aggregates, category, SEASON_MIN_AB, limit);
}

export function getCareerLeaders(category: LeaderCategoryKey, limit = 10): LeaderEntry[] {
  return rank(careerAggregates(), category, CAREER_MIN_AB, limit);
}

const leadingValueCache = new Map<string, number | null>();

/**
 * 그 해 그 리그의 해당 부문 1위 기록값. 1위 값이 0 이하이거나 전원 미기록이면 null.
 * 도루처럼 그 시대에 공식 기록되지 않은 부문을 "전원 1위"로 강조하지 않기 위한 장치다
 * (도루는 1886년부터 공식 기록).
 */
function getSeasonLeadingValue(
  year: number,
  lgID: string,
  category: LeaderCategoryKey
): number | null {
  const cacheKey = `${year}|${lgID}|${category}`;
  const cached = leadingValueCache.get(cacheKey);
  if (cached !== undefined) return cached;

  let max = 0;
  for (const a of aggregatesByYearLeague().get(seasonLeagueKey(year, lgID)) ?? []) {
    const value = a.values[category];
    if (value === null || !qualifies(a, category, SEASON_MIN_AB)) continue;
    if (value > max) max = value;
  }

  const result = max > 0 ? max : null;
  leadingValueCache.set(cacheKey, result);
  return result;
}

/**
 * 표에 표시된 이 기록이 그 해 그 리그의 1위 기록과 같은지.
 * 시즌 중 트레이드된 선수는 팀별 행에 부분 기록만 적히므로, 선수가 아니라
 * "표시된 값"을 1위 기록과 비교해야 한다(합계는 TOTAL 행에서 비교된다).
 */
export function isSeasonLeadingValue(
  year: number,
  lgID: string,
  category: LeaderCategoryKey,
  value: Stat,
  AB: number
): boolean {
  if (value === null) return false;
  const leading = getSeasonLeadingValue(year, lgID, category);
  if (leading === null || value !== leading) return false;
  // 비율 스탯은 규정 타수를 채운 기록만 1위로 인정
  return !isRateCategory(category) || AB >= SEASON_MIN_AB;
}

export interface CareerBatterProfile {
  playerID: string;
  AB: number;
  values: Record<LeaderCategoryKey, Stat>;
}

// 통산 타격 프로필 전체 (자격 기준 없음) — 유사 선수 추천 등에서 재사용
export function getAllCareerBatterProfiles(): CareerBatterProfile[] {
  return careerAggregates();
}
