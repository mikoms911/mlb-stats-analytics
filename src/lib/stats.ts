import { BattingSeason, PitchingSeason, FieldingSeason, Stat } from "./types";
import type { CustomFormat } from "./derived";

/** 비율 계산에서는 기록되지 않은 값(null)을 0으로 본다 — bbref도 옛 시즌의 OBP를 이렇게 낸다. */
const z = (v: Stat): number => v ?? 0;

/** 하나라도 비면 null — '이 자료에 없음'(KBO 보강 행) 칸의 합계. 일부만 더한 값은 실제보다 작아 보인다 */
function sumAll(values: Stat[]): Stat {
  let sum = 0;
  for (const v of values) {
    if (v === null) return null;
    sum += v;
  }
  return sum;
}

/** 합계는 기록이 있는 값만 더한다. 전 구간이 미기록이면 합계도 미기록(null). */
function sumStat(values: Stat[]): Stat {
  let sum = 0;
  let hasAny = false;
  for (const v of values) {
    if (v !== null) {
      sum += v;
      hasAny = true;
    }
  }
  return hasAny ? sum : null;
}

interface RateInput {
  AB: number;
  H: number;
  /** 볼넷이 없으면(KBO 보강 행) 출루율·OPS를 내지 않는다 */
  BB: Stat;
  doubles: number;
  triples: number;
  HR: number;
  HBP: Stat;
  SF: Stat;
}

export function computeRates({ AB, H, BB, doubles, triples, HR, HBP, SF }: RateInput) {
  const singles = H - doubles - triples - HR;
  const totalBases = singles + doubles * 2 + triples * 3 + HR * 4;
  const BA = AB > 0 ? H / AB : 0;
  const SLG = AB > 0 ? totalBases / AB : 0;
  if (BB === null) return { BA, OBP: null, SLG, OPS: null };
  const obpDenom = AB + BB + z(HBP) + z(SF);
  const OBP = obpDenom > 0 ? (H + BB + z(HBP)) / obpDenom : 0;
  const OPS = OBP + SLG;

  return { BA, OBP, SLG, OPS };
}

export function computePlateAppearances(s: {
  AB: number;
  BB: Stat;
  HBP: Stat;
  SH: Stat;
  SF: Stat;
}): number {
  return s.AB + z(s.BB) + z(s.HBP) + z(s.SH) + z(s.SF);
}

// bbref 스타일 (.321) 표기 - 1 미만일 때 앞의 0 생략
export function formatAvg(value: number): string {
  const fixed = value.toFixed(3);
  return value < 1 ? fixed.replace(/^0/, "") : fixed;
}

/** 사용자 지표 값 표시 (형식은 pipeline/metrics/*.json 의 format) */
export function formatCustom(value: number | null | undefined, format: CustomFormat): string {
  if (value === null || value === undefined) return "—";
  if (format === "avg") return formatAvg(value);
  if (format === "rate2") return formatRate2(value);
  if (format === "pct") return `${(value * 100).toFixed(1)}%`;
  if (format === "dec1") return value.toFixed(1);
  return String(value);
}

/** 여러 시즌(또는 한 시즌의 여러 팀)을 하나로 합친 타격 기록. */
export type BattingTotals = Pick<
  BattingSeason,
  | "G"
  | "PA"
  | "AB"
  | "R"
  | "H"
  | "doubles"
  | "triples"
  | "HR"
  | "RBI"
  | "SB"
  | "CS"
  | "BB"
  | "SO"
  | "HBP"
  | "SH"
  | "SF"
  | "BA"
  | "OBP"
  | "SLG"
  | "OPS"
  | "OPSplus"
  | "wOBA"
  | "wRCplus"
  | "custom"
>;

export function computeBattingTotals(seasons: BattingSeason[]): BattingTotals {
  const sum = (pick: (s: BattingSeason) => number) =>
    seasons.reduce((acc, s) => acc + pick(s), 0);

  const counting = {
    G: sum((s) => s.G),
    AB: sum((s) => s.AB),
    R: sum((s) => s.R),
    H: sum((s) => s.H),
    doubles: sum((s) => s.doubles),
    triples: sum((s) => s.triples),
    HR: sum((s) => s.HR),
    BB: sumAll(seasons.map((s) => s.BB)),
    RBI: sumStat(seasons.map((s) => s.RBI)),
    SB: sumStat(seasons.map((s) => s.SB)),
    CS: sumStat(seasons.map((s) => s.CS)),
    SO: sumStat(seasons.map((s) => s.SO)),
    HBP: sumStat(seasons.map((s) => s.HBP)),
    SH: sumStat(seasons.map((s) => s.SH)),
    SF: sumStat(seasons.map((s) => s.SF)),
  };

  return {
    ...counting,
    PA: computePlateAppearances(counting),
    ...computeRates(counting),
    // 파이프라인 파생값은 합계를 내도 다시 계산되지 않는다(구장·연도 가중이 필요).
    // 호출 측(표의 2TM·통산 행)이 derived.ts에서 그 범위의 값을 찾아 덮어쓴다.
    OPSplus: null,
    wOBA: null,
    wRCplus: null,
    custom: {},
  };
}

interface PitchingRateInput {
  IPouts: number;
  H: number;
  BB: number;
  ER: number;
}

export function computePitchingRates({ IPouts, H, BB, ER }: PitchingRateInput) {
  const IP = IPouts / 3;
  const ERA = IPouts > 0 ? (27 * ER) / IPouts : 0;
  const WHIP = IPouts > 0 ? (3 * (BB + H)) / IPouts : 0;

  return { IP, ERA, WHIP };
}

// 이닝은 1/3 단위(아웃수)로 표기 - 123.2 = 123과 2/3이닝
export function formatIP(ipouts: number): string {
  const whole = Math.floor(ipouts / 3);
  const remainder = ipouts % 3;
  return `${whole}.${remainder}`;
}

// ERA/WHIP 표기 - 타율과 달리 앞의 0을 생략하지 않음 (예: 3.91)
export function formatRate2(value: number): string {
  return value.toFixed(2);
}

export function computeFieldingPct({ PO, A, E }: { PO: Stat; A: Stat; E: Stat }): number | null {
  if (PO === null && A === null && E === null) return null;
  const chances = z(PO) + z(A) + z(E);
  return chances > 0 ? (z(PO) + z(A)) / chances : 0;
}

export type FieldingTotals = Pick<
  FieldingSeason,
  "G" | "GS" | "innOuts" | "PO" | "A" | "E" | "DP" | "fldPct"
>;

export function computeFieldingTotals(seasons: FieldingSeason[]): FieldingTotals {
  const counting = {
    G: seasons.reduce((acc, s) => acc + s.G, 0),
    GS: sumStat(seasons.map((s) => s.GS)),
    innOuts: sumStat(seasons.map((s) => s.innOuts)),
    PO: sumStat(seasons.map((s) => s.PO)),
    A: sumStat(seasons.map((s) => s.A)),
    E: sumStat(seasons.map((s) => s.E)),
    DP: sumStat(seasons.map((s) => s.DP)),
  };

  return { ...counting, fldPct: computeFieldingPct(counting) };
}

export type PitchingTotals = Pick<
  PitchingSeason,
  | "W"
  | "L"
  | "G"
  | "GS"
  | "CG"
  | "SHO"
  | "SV"
  | "HLD"
  | "IPouts"
  | "H"
  | "R"
  | "ER"
  | "HR"
  | "BB"
  | "SO"
  | "IP"
  | "ERA"
  | "WHIP"
>;

export function computePitchingTotals(seasons: PitchingSeason[]): PitchingTotals {
  const sum = (pick: (s: PitchingSeason) => number) =>
    seasons.reduce((acc, s) => acc + pick(s), 0);

  const counting = {
    W: sum((s) => s.W),
    L: sum((s) => s.L),
    G: sum((s) => s.G),
    GS: sumAll(seasons.map((s) => s.GS)),
    CG: sumAll(seasons.map((s) => s.CG)),
    SHO: sumAll(seasons.map((s) => s.SHO)),
    SV: sumStat(seasons.map((s) => s.SV)),
    IPouts: sum((s) => s.IPouts),
    H: sum((s) => s.H),
    R: sum((s) => s.R),
    ER: sum((s) => s.ER),
    BB: sum((s) => s.BB),
    SO: sum((s) => s.SO),
    HR: sumStat(seasons.map((s) => s.HR)),
    HLD: sumStat(seasons.map((s) => s.HLD)),
  };

  return { ...counting, ...computePitchingRates(counting) };
}
