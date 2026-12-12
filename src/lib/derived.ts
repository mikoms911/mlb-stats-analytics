import fs from "node:fs";
import path from "node:path";
import { readCsv } from "./csv";

// 분석 파이프라인(pipeline/run.py)이 만든 파생 지표. 원본 CSV에서 바로 계산할 수 없는 값
// (리그 평균·구장 보정·득점 가중치가 필요한 OPS+·wOBA·wRC+·ERA+·FIP)을 여기서 읽는다.
//
// 키 규칙(파이프라인 출력과 동일)
//   시즌 행: playerID | yearID | lgID | stint
//     stint 0 + 실제 lgID = 같은 해·같은 리그 여러 팀 합계(2TM 행)
//     stint 0 + lgID TOT  = 같은 해 여러 리그 통합(리더보드 '전체' 보기)
//   통산   : playerID
// 값이 없으면 null → 화면에 '—'. 파이프라인을 아직 안 돌렸거나, 리그 기준이 없는
// 소규모 리그 시즌(1~3팀)이거나, 계산 불가(0타수·자책점 0 등)인 경우다.
// 폴더는 판(로컬 열람판·공개판)에 따라 다르다 — lib/edition.ts
import { DERIVED_DIR } from "./edition";

export type BattingMetric = "OPSplus" | "wOBA" | "wRCplus";
export type PitchingMetric = "ERAplus" | "FIP";

type MetricMaps<M extends string> = {
  season: Map<string, Record<M, number | null>>;
  career: Map<string, Record<M, number | null>>;
};

export const seasonKey = (playerID: string, year: number, lgID: string, stint: number) =>
  `${playerID}|${year}|${lgID}|${stint}`;

/** 빈 칸 = null. 정수(OPS+)와 소수(wOBA·FIP)를 함께 읽는다. */
const toNumberOrNull = (value: string | undefined): number | null =>
  value === undefined || value === "" ? null : Number(value);

function readMetrics<M extends string>(row: string[], idx: Record<M, number>) {
  const out = {} as Record<M, number | null>;
  for (const m of Object.keys(idx) as M[]) out[m] = toNumberOrNull(row[idx[m]]);
  return out;
}

function loadMetrics<M extends string>(fileStem: string, metrics: readonly M[]): MetricMaps<M> {
  const season = new Map<string, Record<M, number | null>>();
  const career = new Map<string, Record<M, number | null>>();
  const seasonFile = path.join(DERIVED_DIR, `${fileStem}.csv`);
  const careerFile = path.join(DERIVED_DIR, `${fileStem}_career.csv`);

  // 파이프라인 결과가 없어도 앱은 떠야 한다. 그때는 전부 '—'로 보인다.
  if (!fs.existsSync(seasonFile) || !fs.existsSync(careerFile)) {
    console.warn(`[derived] ${fileStem} 파생 파일이 없습니다. pipeline/run.py 를 실행하세요.`);
    return { season, career };
  }

  // 컬럼이 없으면 csv.ts가 예외를 던진다 — 파이프라인과 앱이 어긋난 상태를 조용히 넘기지 않는다.
  const s = readCsv(seasonFile);
  const sKey = { playerID: s.col("playerID"), year: s.col("yearID"), lgID: s.col("lgID"), stint: s.col("stint") };
  const sIdx = Object.fromEntries(metrics.map((m) => [m, s.col(m)])) as Record<M, number>;
  for (const r of s.rows) {
    season.set(
      seasonKey(r[sKey.playerID], Number(r[sKey.year]), r[sKey.lgID], Number(r[sKey.stint])),
      readMetrics(r, sIdx),
    );
  }

  const c = readCsv(careerFile);
  const cPlayer = c.col("playerID");
  const cIdx = Object.fromEntries(metrics.map((m) => [m, c.col(m)])) as Record<M, number>;
  for (const r of c.rows) career.set(r[cPlayer], readMetrics(r, cIdx));

  return { season, career };
}

/** 첫 호출에서 한 번만 읽는다(lahman.ts의 lazy와 같은 방식). */
function once<T>(create: () => T): () => T {
  let value: T | undefined;
  return () => (value ??= create());
}

const BATTING_METRICS = ["OPSplus", "wOBA", "wRCplus"] as const satisfies readonly BattingMetric[];
const PITCHING_METRICS = ["ERAplus", "FIP"] as const satisfies readonly PitchingMetric[];

const batting = once(() => loadMetrics<BattingMetric>("batting_plus", BATTING_METRICS));
const pitching = once(() => loadMetrics<PitchingMetric>("pitching_plus", PITCHING_METRICS));

const EMPTY_BATTING: Record<BattingMetric, null> = { OPSplus: null, wOBA: null, wRCplus: null };
const EMPTY_PITCHING: Record<PitchingMetric, null> = { ERAplus: null, FIP: null };

// ---------------------------------------------------------------- 단건 조회

export function getBattingDerived(playerID: string, year: number, lgID: string, stint: number) {
  return batting().season.get(seasonKey(playerID, year, lgID, stint)) ?? EMPTY_BATTING;
}

export function getCareerBattingDerived(playerID: string) {
  return batting().career.get(playerID) ?? EMPTY_BATTING;
}

export function getPitchingDerived(playerID: string, year: number, lgID: string, stint: number) {
  return pitching().season.get(seasonKey(playerID, year, lgID, stint)) ?? EMPTY_PITCHING;
}

export function getCareerPitchingDerived(playerID: string) {
  return pitching().career.get(playerID) ?? EMPTY_PITCHING;
}

// ---------------------------------------------------------------- 행 묶음 → 키

interface StintRef {
  playerID: string;
  year: number;
  lgID: string;
  stint: number;
}

/** 리그 통합 시즌 행의 lgID (파이프라인 03/04 SQL의 'season_all') */
const ALL_LEAGUES = "TOT";

/**
 * 한 선수의 행 묶음이 어느 집계 범위인지 보고 맞는 파생값을 찾는다.
 * 리더보드 집계(leaders.ts)가 어떤 범위로 묶든 기록표와 같은 값을 쓰게 하기 위함.
 *
 *   행 1개                → 그 행 (stint)
 *   같은 해·같은 리그 여러 행 → 합계 행 (stint 0)
 *   같은 해·여러 리그       → 리그 통합 행 (lgID TOT, stint 0)
 *   여러 해               → 통산
 *
 * 통산 집계(career = true)는 행 모양과 상관없이 통산 값을 쓴다. 한 해만 뛴 선수도 통산 값이
 * 시즌 값과 다를 수 있기 때문이다(예: 야수 WAR — 통산은 Total Zone 통산 배율, 시즌은 시즌 배율).
 * 행 모양으로만 판정하면 통산 리더보드가 그 선수의 시즌 값을 써서 기록표 '통산' 행과 어긋난다.
 */
function forStints<M extends string>(
  maps: MetricMaps<M>,
  empty: Record<M, number | null>,
  stints: StintRef[],
  career = false,
): Record<M, number | null> {
  if (stints.length === 0) return empty;
  const first = stints[0];
  if (career) return maps.career.get(first.playerID) ?? empty;
  if (stints.length === 1) {
    return maps.season.get(seasonKey(first.playerID, first.year, first.lgID, first.stint)) ?? empty;
  }
  if (stints.some((s) => s.year !== first.year)) return maps.career.get(first.playerID) ?? empty;
  const lgID = stints.every((s) => s.lgID === first.lgID) ? first.lgID : ALL_LEAGUES;
  return maps.season.get(seasonKey(first.playerID, first.year, lgID, 0)) ?? empty;
}

export const getBattingDerivedForStints = (stints: StintRef[], career = false) =>
  forStints(batting(), EMPTY_BATTING, stints, career);
export const getPitchingDerivedForStints = (stints: StintRef[], career = false) =>
  forStints(pitching(), EMPTY_PITCHING, stints, career);

// ================================================================ 사용자 지표
//
// pipeline/metrics/*.json 으로 정의한 지표. 파이프라인이 data/derived/custom/ 에
// 지표 목록(metrics.json)과 지표별 CSV를 쓴다. 앱은 목록을 보고 기록표 컬럼·리더보드 부문·
// 용어집 항목을 자동으로 만든다 — 지표를 추가할 때 앱 코드를 고칠 필요가 없다.
// (용어집은 정적 페이지라 빌드 때 목록을 읽는다 → 지표를 추가했으면 다시 빌드)

export type MetricGroup = "batting" | "pitching";
export type CustomFormat = "int" | "avg" | "rate2" | "pct" | "dec1";

/** 기록표 컬럼 묶음 탭. pipeline/metrics.py의 COLUMN_GROUPS + 코어 컬럼용 fixed·standard */
export type ColumnGroup = "fixed" | "standard" | "advanced" | "statcast" | "era" | "custom";

export interface CustomOutputDef {
  key: string;
  label: string;
  format: CustomFormat;
  rate: boolean;
  lowerIsBetter: boolean;
  description: string;
  /** 지표 정의에서 물려받은 탭 (getCustomOutputs가 채운다) */
  columnGroup: ColumnGroup;
}

export interface CustomMetricDef {
  id: string;
  group: MetricGroup;
  title: string;
  description: string;
  /** 옛 파이프라인 출력에는 없을 수 있다 → custom */
  columnGroup?: ColumnGroup;
  outputs: Omit<CustomOutputDef, "columnGroup">[];
}

type CustomValues = Record<string, number | null>;
const CUSTOM_DIR = path.join(DERIVED_DIR, "custom");

const customStore = once(() => {
  const manifestFile = path.join(CUSTOM_DIR, "metrics.json");
  const defs: CustomMetricDef[] = fs.existsSync(manifestFile)
    ? // CSV가 아니라 파이프라인이 쓴 JSON 목록이므로 csv.ts를 거치지 않는다
      (JSON.parse(fs.readFileSync(manifestFile, "utf-8")) as CustomMetricDef[])
    : [];
  const maps = new Map<string, MetricMaps<string>>();
  // 값이 없는 선수에게 돌려줄 '키는 있고 값은 null'인 객체.
  // {}를 돌려주면 값이 undefined가 되어 리더보드 정렬이 NaN 비교로 깨진다(실제로 발생했던 버그:
  // 통산 보정 HR 1위가 루스가 아니라 애런으로 나옴).
  const empties = new Map<string, CustomValues>();
  for (const d of defs) {
    const keys = d.outputs.map((o) => o.key);
    maps.set(d.id, loadMetrics(`custom/${d.id}`, keys));
    empties.set(d.id, Object.fromEntries(keys.map((k) => [k, null])));
  }
  return { defs, maps, empties };
});

export function getCustomMetricDefs(group: MetricGroup): CustomMetricDef[] {
  return customStore().defs.filter((d) => d.group === group);
}

export function getCustomOutputs(group: MetricGroup): CustomOutputDef[] {
  return getCustomMetricDefs(group).flatMap((d) =>
    d.outputs.map((o) => ({ ...o, columnGroup: d.columnGroup ?? "custom" })),
  );
}

/** 같은 그룹의 모든 사용자 지표 값을 한 객체로 합친다(출력 키는 파이프라인이 중복을 막는다). */
function mergeCustom(group: MetricGroup, pick: (maps: MetricMaps<string>, empty: CustomValues) => CustomValues) {
  const { maps, empties } = customStore();
  const out: CustomValues = {};
  for (const d of getCustomMetricDefs(group)) Object.assign(out, pick(maps.get(d.id)!, empties.get(d.id)!));
  return out;
}

export function getCustomValues(group: MetricGroup, playerID: string, year: number, lgID: string, stint: number) {
  return mergeCustom(group, (m, empty) => m.season.get(seasonKey(playerID, year, lgID, stint)) ?? empty);
}

export function getCareerCustomValues(group: MetricGroup, playerID: string) {
  return mergeCustom(group, (m, empty) => m.career.get(playerID) ?? empty);
}

export function getCustomValuesForStints(group: MetricGroup, stints: StintRef[], career = false) {
  return mergeCustom(group, (m, empty) => forStints(m, empty, stints, career));
}
