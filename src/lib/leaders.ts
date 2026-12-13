import {
  getAllBattingStints,
  getAllPitchingStints,
  getPlayerBio,
  getTeamGames,
  BattingStint,
  PitchingStint,
} from "./lahman";
import { computeRates, computePlateAppearances, computePitchingRates } from "./stats";
import {
  getBattingDerivedForStints,
  getPitchingDerivedForStints,
  getCustomMetricDefs,
  getCustomValuesForStints,
} from "./derived";
import { Stat } from "./types";

// ================================================================ 부문 정의

export type LeaderGroup = "batting" | "pitching";
export type ValueFormat = "int" | "avg" | "rate2" | "ip" | "pct" | "dec1";

// 키는 기록표의 컬럼 키와 같게 둔다 → 기록표 1위 강조가 같은 부문 정의를 그대로 쓴다.
export type BattingLeaderKey =
  | "H" | "doubles" | "triples" | "HR" | "RBI" | "R" | "BB" | "SB"
  | "BA" | "OBP" | "SLG" | "OPS" | "OPSplus" | "wOBA" | "wRCplus";
export type PitchingLeaderKey =
  | "W" | "SV" | "SO" | "IPouts" | "SHO" | "ERA" | "ERAplus" | "FIP" | "WHIP" | "oppBA" | "oppOBP";
export type LeaderCategoryKey = BattingLeaderKey | PitchingLeaderKey;

/** 키는 코어 부문(위 유니온) 또는 사용자 지표 출력 키(문자열) */
export interface LeaderCategory<K extends string = string> {
  key: K;
  label: string;
  format: ValueFormat;
  /** 비율 스탯 — 규정타석/규정이닝을 채워야 순위에 든다 */
  rate: boolean;
  /** 평균자책점처럼 낮을수록 좋은 부문 */
  lowerIsBetter: boolean;
  /** 사용자 지표면 지표 제목 (리더보드에서 구분 표시) */
  customTitle?: string;
}

const cat = <K extends string>(
  key: K,
  label: string,
  format: ValueFormat = "int",
  opts: { rate?: boolean; lowerIsBetter?: boolean } = {}
): LeaderCategory<K> => ({ key, label, format, rate: opts.rate ?? false, lowerIsBetter: opts.lowerIsBetter ?? false });

export const BATTING_CATEGORIES: LeaderCategory<BattingLeaderKey>[] = [
  cat("HR", "홈런"),
  cat("H", "안타"),
  cat("doubles", "2루타"),
  cat("triples", "3루타"),
  cat("RBI", "타점"),
  cat("R", "득점"),
  cat("BB", "볼넷"),
  cat("SB", "도루"),
  cat("BA", "타율", "avg", { rate: true }),
  cat("OBP", "출루율", "avg", { rate: true }),
  cat("SLG", "장타율", "avg", { rate: true }),
  cat("OPS", "OPS", "avg", { rate: true }),
  // 리그·구장 보정 지표 — 값은 분석 파이프라인(data/derived)에서 온다
  cat("OPSplus", "OPS+", "int", { rate: true }),
  cat("wOBA", "wOBA", "avg", { rate: true }),
  cat("wRCplus", "wRC+", "int", { rate: true }),
];

export const PITCHING_CATEGORIES: LeaderCategory<PitchingLeaderKey>[] = [
  cat("W", "승"),
  cat("SV", "세이브"),
  cat("SO", "탈삼진"),
  cat("IPouts", "이닝", "ip"),
  cat("SHO", "완봉"),
  cat("ERA", "평균자책점", "rate2", { rate: true, lowerIsBetter: true }),
  cat("ERAplus", "ERA+", "int", { rate: true }),
  cat("FIP", "FIP", "rate2", { rate: true, lowerIsBetter: true }),
  cat("WHIP", "WHIP", "rate2", { rate: true, lowerIsBetter: true }),
  cat("oppBA", "피안타율", "avg", { rate: true, lowerIsBetter: true }),
  cat("oppOBP", "피출루율", "avg", { rate: true, lowerIsBetter: true }),
];

/** 코어 부문 뒤에 사용자 지표(pipeline/metrics) 부문을 붙인 전체 목록. 첫 호출 때 한 번 만든다. */
const categoriesByGroup = lazy((): Record<LeaderGroup, LeaderCategory[]> => {
  const custom = (group: LeaderGroup): LeaderCategory[] =>
    getCustomMetricDefs(group).flatMap((d) =>
      d.outputs.map((o) => ({ ...cat(o.key, o.label, o.format, o), customTitle: d.title })),
    );
  return {
    batting: [...BATTING_CATEGORIES, ...custom("batting")],
    pitching: [...PITCHING_CATEGORIES, ...custom("pitching")],
  };
});

export function getCategories(group: LeaderGroup): LeaderCategory[] {
  return categoriesByGroup()[group];
}

const battingCategoryByKey = lazy(() => new Map(getCategories("batting").map((c) => [c.key, c])));

/** 타격 기록표의 컬럼이 리더 부문인지 (투구의 SO 등과 섞이지 않게 그룹별로 판정) */
export function isBattingLeaderKey(key: string): boolean {
  return battingCategoryByKey().has(key);
}

// ================================================================ 규정 기준 (bbref와 동일)

/** 시즌 규정타석 = 팀 경기 수 × 3.1 (162경기 → 502) */
const PA_PER_TEAM_GAME = 3.1;
/** 시즌 규정이닝 = 팀 경기 수 × 1이닝 (아웃카운트로 3) */
const IPOUTS_PER_TEAM_GAME = 3;
/** 통산: 3,000타석 / 1,000이닝 */
const CAREER_MIN_VOLUME: Record<LeaderGroup, number> = { batting: 3000, pitching: 3000 };

export const QUALIFICATION_NOTE: Record<LeaderGroup, { season: string; career: string }> = {
  batting: { season: "규정타석: 팀 경기 수 × 3.1 (162경기 기준 502타석)", career: "통산 3,000타석 이상" },
  pitching: { season: "규정이닝: 팀 경기 수 × 1 (162경기 기준 162이닝)", career: "통산 1,000이닝 이상" },
};

type Scope = "season" | "career";

function minVolume(group: LeaderGroup, scope: Scope, teamGames: number): number {
  if (scope === "career") return CAREER_MIN_VOLUME[group];
  return group === "batting"
    ? Math.round(teamGames * PA_PER_TEAM_GAME)
    : teamGames * IPOUTS_PER_TEAM_GAME;
}

// ================================================================ 집계

/**
 * 한 선수가 어떤 범위(한 리그의 한 시즌, 한 시즌 전체, 커리어)에 쌓은 합계.
 * values에는 코어 부문(K)과 사용자 지표 출력 키가 함께 들어간다.
 */
interface Aggregate<K extends string> {
  playerID: string;
  /** 범위 안에서 가장 많이 뛴 팀 (리더보드 표시용) */
  team: string;
  /** 규정 판정 값 — 타자는 타석(PA), 투수는 아웃카운트(IPouts) */
  volume: number;
  /**
   * 소속 팀 경기 수 — 시즌 규정의 기준. 시즌 중 이적했으면 가장 많은 쪽.
   * 니그로리그는 같은 리그 안에서도 팀 경기 수가 36~70경기로 크게 달라 리그 단위가 아니라 팀 단위로 본다.
   */
  teamGames: number;
  values: Record<K, Stat> & Record<string, Stat>;
}

interface BattingAggregate extends Aggregate<BattingLeaderKey> {
  AB: number;
}
type PitchingAggregate = Aggregate<PitchingLeaderKey>;

const add = (acc: Stat, v: Stat): Stat => (v === null ? acc : (acc ?? 0) + v);
const z = (v: Stat): number => v ?? 0;

function aggregateBatting(playerID: string, stints: BattingStint[], career: boolean): BattingAggregate {
  let AB = 0, H = 0, doubles = 0, triples = 0, HR = 0, BB = 0, R = 0, PA = 0, teamGames = 0;
  // 미기록 구간이 섞이면 합계도 미기록으로 두기 위해 따로 센다.
  let RBI: Stat = null, SB: Stat = null, HBP: Stat = null, SF: Stat = null;
  let team = stints[0].teamID;
  let teamAB = -1;

  for (const s of stints) {
    AB += s.AB;
    H += s.H;
    doubles += s.doubles;
    triples += s.triples;
    HR += s.HR;
    BB += s.BB;
    R += s.R;
    PA += computePlateAppearances(s);
    RBI = add(RBI, s.RBI);
    SB = add(SB, s.SB);
    HBP = add(HBP, s.HBP);
    SF = add(SF, s.SF);
    teamGames = Math.max(teamGames, getTeamGames(s.teamID, s.year));
    if (s.AB > teamAB) {
      teamAB = s.AB;
      team = s.teamID;
    }
  }

  const { BA, OBP, SLG, OPS } = computeRates({ AB, H, BB, doubles, triples, HR, HBP, SF });
  return {
    playerID, team, AB, volume: PA, teamGames,
    values: {
      H, doubles, triples, HR, RBI, R, BB, SB, BA, OBP, SLG, OPS,
      // 묶음 범위(리그 시즌/리그 통합 시즌/통산)에 맞는 파이프라인 값을 찾는다 — 기록표 값과 같다
      ...getBattingDerivedForStints(stints, career),
      ...getCustomValuesForStints("batting", stints, career),
    },
  };
}

function aggregatePitching(playerID: string, stints: PitchingStint[], career: boolean): PitchingAggregate {
  let W = 0, SV = 0, SO = 0, IPouts = 0, SHO = 0, H = 0, ER = 0, BB = 0, teamGames = 0;
  let HBP: Stat = null, SH: Stat = null, SF: Stat = null;
  // 상대 타자 수(BFP)가 한 구간이라도 비면 피안타율·피출루율의 분모를 알 수 없어 미기록으로 둔다.
  let BFP: Stat = 0;
  let team = stints[0].teamID;
  let teamOuts = -1;

  for (const s of stints) {
    W += s.W;
    SV += s.SV;
    SO += s.SO;
    IPouts += s.IPouts;
    SHO += s.SHO;
    H += s.H;
    ER += s.ER;
    BB += s.BB;
    HBP = add(HBP, s.HBP);
    SH = add(SH, s.SH);
    SF = add(SF, s.SF);
    BFP = BFP === null || s.BFP === null ? null : BFP + s.BFP;
    teamGames = Math.max(teamGames, getTeamGames(s.teamID, s.year));
    if (s.IPouts > teamOuts) {
      teamOuts = s.IPouts;
      team = s.teamID;
    }
  }

  const { ERA, WHIP } = computePitchingRates({ IPouts, H, BB, ER });
  // 상대 타수 = 상대 타자 수 − 볼넷 − 사구 − 희생번트 − 희생플라이 (미기록은 0으로 — 옛 시즌은 근사값)
  const oppAB = BFP === null ? 0 : BFP - BB - z(HBP) - z(SH) - z(SF);
  // 출루율 분모(타수+볼넷+사구+희생플라이) = 상대 타자 수 − 희생번트
  const oppOBPDenom = BFP === null ? 0 : BFP - z(SH);

  return {
    playerID, team, volume: IPouts, teamGames,
    values: {
      W, SV, SO, IPouts, SHO, ERA, WHIP,
      ...getPitchingDerivedForStints(stints, career),
      ...getCustomValuesForStints("pitching", stints, career),
      oppBA: oppAB > 0 ? H / oppAB : null,
      oppOBP: oppOBPDenom > 0 ? (H + BB + z(HBP)) / oppOBPDenom : null,
    },
  };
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

function groupBy<T, K>(items: T[], keyOf: (item: T) => K): Map<K, T[]> {
  const map = new Map<K, T[]>();
  for (const item of items) {
    const key = keyOf(item);
    const list = map.get(key);
    if (list) list.push(item);
    else map.set(key, [item]);
  }
  return map;
}

export const seasonLeagueKey = (year: number, lgID: string) => `${year}|${lgID}`;

/** 범위별 합계를 한 번만 만들어 두는 저장소 — 셀마다 재집계하지 않기 위함. */
function aggregateStore<S extends { playerID: string; year: number; lgID: string }, A>(
  stints: () => S[],
  // career: 통산 범위인지 — 파생값을 행 모양이 아니라 범위로 고르게 한다(derived.ts forStints)
  aggregate: (playerID: string, stints: S[], career: boolean) => A
) {
  const build = (keyOf: (s: S) => string | number) =>
    new Map(
      [...groupBy(stints(), keyOf)].map(([key, list]) => [
        key,
        [...groupBy(list, (s) => s.playerID)].map(([id, own]) => aggregate(id, own, false)),
      ])
    );
  return {
    /** 리그별 시즌 — 기록표 1위 강조와 리더보드 리그 필터 */
    byYearLeague: lazy(() => build((s) => seasonLeagueKey(s.year, s.lgID)) as Map<string, A[]>),
    /** 시즌 전체(리그 통합) */
    byYear: lazy(() => build((s) => s.year) as Map<number, A[]>),
    career: lazy(() => [...groupBy(stints(), (s) => s.playerID)].map(([id, own]) => aggregate(id, own, true))),
  };
}

const stores = {
  batting: aggregateStore(getAllBattingStints, aggregateBatting),
  pitching: aggregateStore(getAllPitchingStints, aggregatePitching),
};

// ================================================================ 순위

export interface LeaderEntry {
  rank: number;
  playerId: string;
  playerName: string;
  team: string;
  value: number;
}

function qualifies(a: Aggregate<string>, category: LeaderCategory, group: LeaderGroup, scope: Scope): boolean {
  return !category.rate || a.volume >= minVolume(group, scope, a.teamGames);
}

/**
 * 순위에 들 수 있는 값. 미기록(null)·규정 미달은 제외하고,
 * 누적 부문의 0은 제외한다(세이브가 없던 시대에 "0세이브 1위"가 나오지 않도록).
 */
function rankableValue(a: Aggregate<string>, category: LeaderCategory, group: LeaderGroup, scope: Scope): number | null {
  const value = (a.values as Record<string, Stat | undefined>)[category.key];
  // undefined·NaN도 막는다 — 정렬 비교에 섞이면 순위 전체가 조용히 뒤틀린다
  if (value === null || value === undefined || Number.isNaN(value)) return null;
  if (!qualifies(a, category, group, scope)) return null;
  if (!category.rate && value <= 0) return null;
  return value;
}

function rank(
  aggregates: Aggregate<string>[],
  category: LeaderCategory,
  group: LeaderGroup,
  scope: Scope,
  limit: number
): LeaderEntry[] {
  const rows: { playerID: string; team: string; value: number }[] = [];
  for (const a of aggregates) {
    const value = rankableValue(a, category, group, scope);
    if (value !== null) rows.push({ playerID: a.playerID, team: a.team, value });
  }
  const dir = category.lowerIsBetter ? 1 : -1;

  return rows
    .sort((x, y) => dir * (x.value - y.value))
    .slice(0, limit)
    .map((row, i) => ({
      rank: i + 1,
      playerId: row.playerID,
      playerName: getPlayerBio(row.playerID)?.fullName ?? row.playerID,
      team: row.team,
      value: row.value,
    }));
}

// 순위 결과 캐시: 데이터는 서버가 떠 있는 동안 바뀌지 않는다(파이프라인을 다시 돌리면 서버를 재시작한다).
// 통산 타격은 선수 약 2만 3천 명을 부문 40여 개마다 전부 정렬해 요청마다 55ms가 들었다 → 한 번만 계산한다.
// 크기 상한: 연도 155 × 리그(전체 포함) 3~4 × 부문 약 45 × 타격·투구 2 — 수만 개, 각 10행
const rankCache = new Map<string, readonly LeaderEntry[]>();

function cachedRank(cacheKey: string, compute: () => LeaderEntry[]): LeaderEntry[] {
  let hit = rankCache.get(cacheKey);
  if (!hit) rankCache.set(cacheKey, (hit = Object.freeze(compute())));
  // 호출 측이 배열을 고쳐도 캐시가 오염되지 않게 복사본을 준다(10행이라 비용이 없다)
  return [...hit];
}

/** lgID를 주면 그 리그 안에서만, 주지 않으면 시즌 전체(리그 통합)에서 순위를 낸다. */
export function getSeasonLeaders(
  group: LeaderGroup,
  year: number,
  category: LeaderCategory,
  limit = 10,
  lgID?: string
): LeaderEntry[] {
  return cachedRank(`${group}|season|${year}|${lgID ?? "*"}|${category.key}|${limit}`, () => {
    const store = stores[group];
    const aggregates = lgID
      ? (store.byYearLeague().get(seasonLeagueKey(year, lgID)) ?? [])
      : (store.byYear().get(year) ?? []);
    return rank(aggregates, category, group, "season", limit);
  });
}

export function getCareerLeaders(group: LeaderGroup, category: LeaderCategory, limit = 10): LeaderEntry[] {
  return cachedRank(`${group}|career|${category.key}|${limit}`, () =>
    rank(stores[group].career(), category, group, "career", limit),
  );
}

// ================================================================ 기록표 1위 강조

const leaderIdsCache = new Map<string, { value: number; ids: Set<string> } | null>();

/** 그 해 그 리그 해당 부문의 1위 값과 1위 선수들(동률 포함). 순위에 들 기록이 없으면 null. */
function getSeasonLeaderSet(group: LeaderGroup, year: number, lgID: string, category: LeaderCategory) {
  const cacheKey = `${group}|${year}|${lgID}|${category.key}`;
  const cached = leaderIdsCache.get(cacheKey);
  if (cached !== undefined) return cached;

  let best: number | null = null;
  let ids = new Set<string>();
  for (const a of stores[group].byYearLeague().get(seasonLeagueKey(year, lgID)) ?? []) {
    const value = rankableValue(a, category, group, "season");
    if (value === null) continue;
    const better = best === null || (category.lowerIsBetter ? value < best : value > best);
    if (better) {
      best = value;
      ids = new Set([a.playerID]);
    } else if (value === best) {
      ids.add(a.playerID);
    }
  }

  const result = best === null ? null : { value: best, ids };
  leaderIdsCache.set(cacheKey, result);
  return result;
}

/**
 * 타격 기록표의 이 셀이 그 해 그 리그 1위 기록인지.
 *
 * 호출 측은 **선수의 그 리그 시즌 전체 기록 행**(단일 팀 시즌 또는 2TM 합계 행)에서만 불러야 한다.
 * 이적 시즌의 팀별 부분 행은 선수 합계와 다르므로 강조하면 안 된다(실제로 발생했던 버그).
 * 그 행은 리더 집계와 같은 범위이므로, "규정을 채운 1위 선수 + 표시 값이 1위 값과 같음"으로 판정한다.
 */
export function isSeasonBattingLeader(
  year: number,
  lgID: string,
  key: string,
  playerID: string,
  value: Stat
): boolean {
  const category = battingCategoryByKey().get(key);
  if (value === null || category === undefined) return false;
  const leader = getSeasonLeaderSet("batting", year, lgID, category);
  return leader !== null && leader.value === value && leader.ids.has(playerID);
}

// ================================================================ 연도·리그 목록

const availableYears = lazy(() => [...stores.batting.byYear().keys()].sort((a, b) => b - a));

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

// ================================================================ 재사용

export interface CareerBatterProfile {
  playerID: string;
  AB: number;
  values: Record<BattingLeaderKey, Stat> & Record<string, Stat>;
}

// 통산 타격 프로필 전체 (자격 기준 없음) — 유사 선수 추천 등에서 재사용
export function getAllCareerBatterProfiles(): CareerBatterProfile[] {
  return stores.batting.career();
}
