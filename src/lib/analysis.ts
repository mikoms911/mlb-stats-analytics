import fs from "node:fs";
import path from "node:path";
import { readCsv } from "./csv";
import { DERIVED_DIR } from "./edition";

// 분석 파이프라인(pipeline/analyses/)의 결과 표. pipeline/run.py가 data/derived/analysis/에
// 목록(analyses.json)과 뷰별 CSV(<id>__<view>.csv)를 쓴다. 앱은 목록을 보고 /analysis 페이지를 그린다 —
// 분석을 추가할 때 앱 코드를 고칠 필요가 없다(사용자 지표와 같은 방식).
//
// CSV에는 ID·숫자·짧은 코드만 있다(csv.ts는 따옴표를 해석하지 않는다). 선수·팀 이름은 lahman.ts에서 찾는다.
const ANALYSIS_DIR = path.join(DERIVED_DIR, "analysis");

/** 행 단위 — pipeline/analyses.py 의 GRAINS 와 같아야 한다 */
export type AnalysisGrain = "player_season" | "player_career" | "team_season" | "league_season" | "category";

import type { AnalysisFormat } from "./analysisFormat";
export type { AnalysisFormat } from "./analysisFormat";
export { formatAnalysisValue, isNumericFormat } from "./analysisFormat";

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
  /** 주제 묶음 (분석 목록·사이트맵의 절). 옛 analyses.json 에는 없다 */
  topic?: string;
  /** 대표 수치로 쓸 요약 수치 key (정의의 headline) */
  headline?: string | null;
  title: string;
  summary: string;
  description: string;
  grain: AnalysisGrain;
  keys: string[];
  columns: AnalysisColumn[];
  views: AnalysisView[];
  stats: AnalysisStat[];
  checks: { description: string; reference: boolean }[];
  /** 시계열 선 그래프 (정의의 charts[]). 옛 analyses.json 에는 없다 */
  charts?: AnalysisChart[];
}

export interface AnalysisChart {
  id: string;
  title: string;
  description: string;
  file: string;
  x: string;
  series: { key: string; label: string; format: AnalysisFormat }[];
  /** 이 컬럼 값마다 선 하나 (series는 1개) */
  group_by: string | null;
  groups: { value: string; label: string }[];
  events: { x: number; label: string }[];
  /** 세로축 시작값 (없으면 0) */
  y_min?: number | null;
  /** 가로 기준선 */
  baseline?: { y: number; label: string } | null;
}

/** 그래프에 넘길 값: x 하나에 선마다 값(없으면 null — 선이 끊긴다) */
export interface ChartData {
  xs: number[];
  lines: { label: string; values: (number | null)[] }[];
  format: AnalysisFormat;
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

/** 주제별 묶음. 절 순서 = 그 주제 분석들의 가장 작은 order (정의만 바꾸면 순서가 따라온다) */
export function getAnalysisTopics(): { topic: string; analyses: AnalysisDef[] }[] {
  const groups = new Map<string, AnalysisDef[]>();
  for (const a of manifest()) {
    const topic = a.topic ?? "기타";
    groups.set(topic, [...(groups.get(topic) ?? []), a]);
  }
  return [...groups.entries()]
    .map(([topic, analyses]) => ({ topic, analyses: [...analyses].sort((x, y) => x.order - y.order) }))
    .sort((x, y) => x.analyses[0].order - y.analyses[0].order);
}

/** 카드·홈에 크게 보일 대표 수치: 첫 요약 값은 대개 표본 수(int)라 답이 되는 첫 비율·소수 값을 고른다 */
export function getHeadlineStat(a: AnalysisDef): AnalysisStat | undefined {
  const chosen = a.headline ? a.stats.find((s) => s.key === a.headline && s.value !== null) : undefined;
  return chosen ?? a.stats.find((s) => s.format !== "int" && s.value !== null) ?? a.stats.find((s) => s.value !== null);
}

/** 주제 이름 → 페이지 안 앵커 id (한글은 그대로 두고 공백만 바꾼다) */
export const topicAnchor = (topic: string) => `topic-${topic.replace(/\s+/g, "-")}`;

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

const chartCache = new Map<string, ChartData>();

/** 그래프 CSV를 선 목록으로 바꾼다. group_by가 있으면 그 값마다 선, 없으면 series마다 선.
 *  뷰 CSV(getViewRows)처럼 파일마다 한 번만 읽는다 — 파이프라인을 다시 돌리면 서버를 재시작한다 */
export function getChartData(chart: AnalysisChart): ChartData {
  const cached = chartCache.get(chart.file);
  if (cached) return cached;
  const data = readChartData(chart);
  if (data.xs.length > 0) chartCache.set(chart.file, data); // 파일이 아직 없을 때의 빈 결과는 담아 두지 않는다
  return data;
}

function readChartData(chart: AnalysisChart): ChartData {
  const file = path.join(ANALYSIS_DIR, chart.file);
  const format = chart.series[0]?.format ?? "dec1";
  if (!fs.existsSync(file)) return { xs: [], lines: [], format };
  const t = readCsv(file);
  const num = (v: string | undefined) => (v === undefined || v === "" ? null : Number(v));
  const xi = t.col(chart.x);
  const xs = [...new Set(t.rows.map((r) => Number(r[xi])))].sort((a, b) => a - b);
  const at = new Map(xs.map((x, i) => [x, i]));
  if (chart.group_by) {
    const gi = t.col(chart.group_by);
    const si = t.col(chart.series[0].key);
    const lines = chart.groups.map((g) => ({ label: g.label, values: xs.map((): number | null => null) }));
    const index = new Map(chart.groups.map((g, i) => [g.value, i]));
    for (const r of t.rows) {
      const li = index.get(r[gi]);
      if (li !== undefined) lines[li].values[at.get(Number(r[xi]))!] = num(r[si]);
    }
    return { xs, lines, format };
  }
  const lines = chart.series.map((s) => {
    const si = t.col(s.key);
    const values = xs.map((): number | null => null);
    for (const r of t.rows) values[at.get(Number(r[xi]))!] = num(r[si]);
    return { label: s.label, values };
  });
  return { xs, lines, format };
}
