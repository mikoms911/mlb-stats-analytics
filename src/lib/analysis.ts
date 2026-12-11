import fs from "node:fs";
import path from "node:path";
import { readCsv } from "./csv";
import { formatAvg, formatRate2 } from "./stats";
import { DERIVED_DIR } from "./edition";

// 분석 파이프라인(pipeline/analyses/)의 결과 표. pipeline/run.py가 data/derived/analysis/에
// 목록(analyses.json)과 뷰별 CSV(<id>__<view>.csv)를 쓴다. 앱은 목록을 보고 /analysis 페이지를 그린다 —
// 분석을 추가할 때 앱 코드를 고칠 필요가 없다(사용자 지표와 같은 방식).
//
// CSV에는 ID·숫자·짧은 코드만 있다(csv.ts는 따옴표를 해석하지 않는다). 선수·팀 이름은 lahman.ts에서 찾는다.
const ANALYSIS_DIR = path.join(DERIVED_DIR, "analysis");

/** 행 단위 — pipeline/analyses.py 의 GRAINS 와 같아야 한다 */
export type AnalysisGrain = "player_season" | "player_career" | "team_season" | "league_season";

export type AnalysisFormat =
  | "int" | "year" | "dec1" | "rate2" | "avg" | "pct" | "signed1" | "player" | "flag" | "text";

export interface AnalysisColumn {
  key: string;
  label: string;
  format: AnalysisFormat;
  description: string;
}

export interface AnalysisView {
  id: string;
  label: string;
  description: string;
  file: string;
}

export interface AnalysisStat {
  key: string;
  label: string;
  format: AnalysisFormat;
  description: string;
  value: number | null;
}

export interface AnalysisDef {
  id: string;
  /** 목록 순서 (작을수록 앞) */
  order: number;
  title: string;
  summary: string;
  description: string;
  grain: AnalysisGrain;
  keys: string[];
  columns: AnalysisColumn[];
  views: AnalysisView[];
  stats: AnalysisStat[];
  checks: { description: string; reference: boolean }[];
}

/** 표 한 행: 컬럼 키 → CSV 원문(빈 칸 = "") */
export type AnalysisRow = Record<string, string>;

function once<T>(create: () => T): () => T {
  let value: T | undefined;
  return () => (value ??= create());
}

const manifest = once((): AnalysisDef[] => {
  const file = path.join(ANALYSIS_DIR, "analyses.json");
  // 파이프라인을 아직 안 돌렸어도 앱은 떠야 한다 → 분석 목록이 비어 보인다
  if (!fs.existsSync(file)) {
    console.warn("[analysis] analyses.json 이 없습니다. pipeline/run.py 를 실행하세요.");
    return [];
  }
  return JSON.parse(fs.readFileSync(file, "utf-8")) as AnalysisDef[];
});

export function getAnalyses(): AnalysisDef[] {
  return manifest();
}

export function getAnalysis(id: string): AnalysisDef | undefined {
  return manifest().find((a) => a.id === id);
}

const viewCache = new Map<string, AnalysisRow[]>();

/** 뷰 CSV를 읽는다(파일마다 한 번). 컬럼이 없으면 csv.ts가 예외 — 목록과 파일이 어긋난 상태를 숨기지 않는다. */
export function getViewRows(analysis: AnalysisDef, view: AnalysisView): AnalysisRow[] {
  const cached = viewCache.get(view.file);
  if (cached) return cached;
  const file = path.join(ANALYSIS_DIR, view.file);
  if (!fs.existsSync(file)) return [];
  const t = readCsv(file);
  const keys = [...analysis.keys, ...analysis.columns.map((c) => c.key)];
  const idx = keys.map((k) => t.col(k));
  const rows = t.rows.map((r) => Object.fromEntries(keys.map((k, i) => [k, r[idx[i]] ?? ""])));
  viewCache.set(view.file, rows);
  return rows;
}

/** 숫자·플래그·코드 값 표시. player 형식은 화면에서 링크로 그리므로 여기서는 원문을 돌려준다. */
export function formatAnalysisValue(raw: string | number | null, format: AnalysisFormat): string {
  if (raw === null || raw === "") return "—";
  if (format === "text" || format === "player") return String(raw);
  const parsed = Number(raw);
  if (Number.isNaN(parsed)) return String(raw);
  // 반올림하면 0이 되는 작은 음수가 "-0.0"으로 보이지 않게
  const v = Math.abs(parsed) < 0.05 && format !== "avg" && format !== "pct" && format !== "rate2" ? 0 : parsed;
  switch (format) {
    case "flag":
      return v === 1 ? "✓" : "";
    case "int":
      return Math.round(v).toLocaleString("ko-KR");
    case "year":
      return String(Math.round(v));
    case "dec1":
      return v.toFixed(1);
    case "signed1":
      return `${v > 0 ? "+" : v < 0 ? "−" : "±"}${Math.abs(v).toFixed(1)}`;
    case "rate2":
      return formatRate2(v);
    case "avg":
      return formatAvg(v);
    case "pct":
      return `${(v * 100).toFixed(1)}%`;
  }
}

/** 오른쪽 정렬할 형식(숫자) */
export const isNumericFormat = (format: AnalysisFormat) =>
  format !== "text" && format !== "player" && format !== "flag";
