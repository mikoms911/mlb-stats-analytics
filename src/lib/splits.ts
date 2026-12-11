import fs from "node:fs";
import path from "node:path";
import { readCsv } from "./csv";
import { DERIVED_DIR } from "./edition";

// 스플릿(상대 투수 손·주자 상황별) — Chadwick retrosplits(Retrosheet 타석 단위 기록, 1969년~)를
// 파이프라인(pipeline/retrosplits.py)이 Lahman 선수 ID로 붙여 data/derived*/splits_*.csv 로 낸다.
// 파일이 없으면 빈 값 → 선수 페이지의 스플릿 칸이 안 보인다.
// 출처 표시: ODbL + Retrosheet 고지문 (components/SiteFooter.tsx, SplitsTable)

export type SplitGroup = "batting" | "pitching";
export type SplitKey = "vsL" | "vsR" | "empty" | "menon" | "scoring" | "loaded";

/** 표시 순서와 이름. 투구는 '상대 타자' 손이라 이름이 다르다 */
export const SPLIT_LABELS: Record<SplitGroup, Record<SplitKey, string>> = {
  batting: {
    vsL: "상대 좌투수", vsR: "상대 우투수",
    empty: "주자 없음", menon: "주자 있음", scoring: "득점권", loaded: "만루",
  },
  pitching: {
    vsL: "상대 좌타자", vsR: "상대 우타자",
    empty: "주자 없음", menon: "주자 있음", scoring: "득점권", loaded: "만루",
  },
};
const SPLIT_ORDER: SplitKey[] = ["vsL", "vsR", "empty", "menon", "scoring", "loaded"];

const COUNT_KEYS = ["PA", "AB", "H", "b2", "b3", "HR", "BB", "SO", "HBP", "SF", "TB"] as const;
type CountKey = (typeof COUNT_KEYS)[number];
export type SplitCounts = Record<CountKey, number>;

export interface SplitRow extends SplitCounts {
  split: SplitKey;
  label: string;
  BA: number | null;
  OBP: number | null;
  SLG: number | null;
  OPS: number | null;
}

/** 선수 → 연도 → 스플릿 → 기록 */
type Store = Map<string, Map<number, Map<SplitKey, SplitCounts>>>;

function load(group: SplitGroup): Store {
  const out: Store = new Map();
  const file = path.join(DERIVED_DIR, `splits_${group}.csv`);
  if (!fs.existsSync(file)) return out;
  const t = readCsv(file);
  const [iP, iY, iS] = [t.col("playerID"), t.col("yearID"), t.col("split")];
  const idx = COUNT_KEYS.map((k) => t.col(k));
  for (const r of t.rows) {
    let byYear = out.get(r[iP]);
    if (!byYear) out.set(r[iP], (byYear = new Map()));
    const year = Number(r[iY]);
    let bySplit = byYear.get(year);
    if (!bySplit) byYear.set(year, (bySplit = new Map()));
    const counts = {} as SplitCounts;
    COUNT_KEYS.forEach((k, i) => (counts[k] = Number(r[idx[i]]) || 0));
    bySplit.set(r[iS] as SplitKey, counts);
  }
  return out;
}

const stores: Partial<Record<SplitGroup, Store>> = {};
const store = (g: SplitGroup) => (stores[g] ??= load(g));

/** 스플릿 기록이 있는 연도(오름차순) */
export function getSplitYears(group: SplitGroup, playerID: string): number[] {
  return [...(store(group).get(playerID)?.keys() ?? [])].sort((a, b) => a - b);
}

function withRates(split: SplitKey, label: string, c: SplitCounts): SplitRow {
  const obpDen = c.AB + c.BB + c.HBP + c.SF;
  const BA = c.AB > 0 ? c.H / c.AB : null;
  const OBP = obpDen > 0 ? (c.H + c.BB + c.HBP) / obpDen : null;
  const SLG = c.AB > 0 ? c.TB / c.AB : null;
  return { split, label, ...c, BA, OBP, SLG, OPS: OBP !== null && SLG !== null ? OBP + SLG : null };
}

/** year = null 이면 스플릿 기록이 있는 전 시즌 합(1969년~ 통산) */
export function getPlayerSplits(group: SplitGroup, playerID: string, year: number | null): SplitRow[] {
  const byYear = store(group).get(playerID);
  if (!byYear) return [];
  const years = year === null ? [...byYear.keys()] : byYear.has(year) ? [year] : [];
  if (years.length === 0) return [];
  return SPLIT_ORDER.flatMap((split) => {
    const sum = Object.fromEntries(COUNT_KEYS.map((k) => [k, 0])) as SplitCounts;
    let seen = false;
    for (const y of years) {
      const c = byYear.get(y)?.get(split);
      if (!c) continue;
      seen = true;
      for (const k of COUNT_KEYS) sum[k] += c[k];
    }
    return seen ? [withRates(split, SPLIT_LABELS[group][split], sum)] : [];
  });
}
