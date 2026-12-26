"use client";

import { useEffect, useRef, useState } from "react";
import { formatAnalysisValue, type AnalysisFormat } from "@/lib/analysisFormat";

// 분석 시계열 선 그래프. 서버가 값을 넘기고 여기서는 그리기·마우스 위치 표시만 한다.
//
// 색: 검증된 3색(파랑·주황·청록 — 색맹 구분 ΔE 12.6 이상). 주황·청록은 흰 바탕 대비가 3:1 아래라
// 선 이름을 글자로 함께 달고(범례 + 선 끝 이름표), 같은 값의 표가 바로 아래에 있다.
// 선 수 상한(3)은 pipeline/analyses.py 의 MAX_CHART_LINES 와 같아야 한다.
const COLORS = ["#257de0", "#f47230", "#00b894"];

const HEIGHT = 260;
const TOP = 30; // 사건 이름표 두 줄
const BOTTOM = 24;
const LEFT = 44;

export interface AnalysisLineChartProps {
  id: string;
  title: string;
  description?: string;
  xs: number[];
  lines: { label: string; values: (number | null)[] }[];
  format: AnalysisFormat;
  events: { x: number; label: string }[];
  /** 세로축 시작값 (기본 0) */
  yMin?: number;
  /** 가로 기준선 */
  baseline?: { y: number; label: string };
}

/** 1·2·2.5·5 × 10^n 중 target 개수 안팎으로 나누는 눈금 간격 */
function niceStep(range: number, target: number): number {
  const raw = range / Math.max(1, target);
  const mag = 10 ** Math.floor(Math.log10(raw));
  for (const m of [1, 2, 2.5, 5, 10]) if (m * mag >= raw) return m * mag;
  return 10 * mag;
}

function tickLabel(v: number, format: AnalysisFormat, step: number): string {
  if (format === "pct") {
    const dec = Number.isInteger(Math.round(step * 1000) / 10) ? 0 : 1;   // 2.5%p 간격이면 소수까지 (52.5%)
    return `${(v * 100).toFixed(dec)}%`;
  }
  if (format === "avg") return v.toFixed(3).replace(/^0/, "");
  return v.toFixed(step >= 1 ? 0 : step >= 0.1 ? 1 : 2);
}

export default function AnalysisLineChart({
  id,
  title,
  description,
  xs,
  lines,
  format,
  events,
  yMin = 0,
  baseline,
}: AnalysisLineChartProps) {
  const wrapRef = useRef<HTMLDivElement>(null);
  const [width, setWidth] = useState(720);
  const [hover, setHover] = useState<number | null>(null);

  useEffect(() => {
    const el = wrapRef.current;
    if (!el) return;
    const ro = new ResizeObserver((entries) => setWidth(Math.max(280, Math.round(entries[0].contentRect.width))));
    ro.observe(el);
    return () => ro.disconnect();
  }, []);

  if (xs.length === 0 || lines.length === 0) return null;

  const narrow = width < 480;
  const lastX = xs[xs.length - 1];
  // 오른쪽 끝까지 이어지는 선만 끝에 이름표를 단다(중간에 끝나는 선은 범례로)
  const endLabeled = lines.map((l) => l.values[l.values.length - 1] !== null);
  // 선 끝 이름표 자리: 가장 긴 이름에 맞춘다(한글은 글자당 약 10px, 그 밖 6px — 좁은 화면은 글자가 작다)
  const textWidth = (t: string) => [...t].reduce((w, c) => w + (c.charCodeAt(0) > 0x2000 ? 10 : 6), 0);
  const labelRoom = Math.max(
    0,
    ...lines.filter((_, i) => endLabeled[i]).map((l) => textWidth(l.label) * (narrow ? 0.9 : 1)),
  );
  const right =
    endLabeled.some(Boolean) && lines.length > 1 ? Math.min(narrow ? 110 : 150, Math.round(labelRoom) + 20) : 12;
  const plotW = width - LEFT - right;
  const plotH = HEIGHT - TOP - BOTTOM;

  const all = lines.flatMap((l) => l.values.filter((v): v is number => v !== null));
  // 세로축은 기본 0부터(크기를 왜곡하지 않게). 상한은 최댓값 바로 위의 눈금, 비율은 100%를 넘기지 않는다.
  // y_min 을 준 그래프(승률 등)는 그 값부터 — 기준선(.500)과 함께 쓴다
  const dataMax = Math.max(...all, baseline?.y ?? -Infinity);
  const yLow = Math.min(yMin, ...all);
  const top = dataMax + (dataMax - yLow) * 0.02 || 1;
  const yStep = niceStep(format === "pct" ? Math.min(top, 1) - yLow : top - yLow, 5);
  const y0 = Math.floor(yLow / yStep + 1e-9) * yStep;
  let yMax = Math.ceil(top / yStep - 1e-9) * yStep;
  if (format === "pct" && Math.max(...all) <= 1) yMax = Math.min(yMax, 1);
  const x0 = xs[0];
  const sx = (x: number) => LEFT + ((x - x0) / Math.max(1, lastX - x0)) * plotW;
  const sy = (v: number) => TOP + plotH - ((v - y0) / (yMax - y0)) * plotH;

  const yTicks: number[] = [];
  for (let k = 0; y0 + k * yStep <= yMax + 1e-9; k++) yTicks.push(y0 + k * yStep);
  // 가로축: 눈금 사이 60px 이상이 되는 가장 작은 간격
  const span = lastX - x0;
  const xStep = [1, 2, 5, 10, 20, 25, 50, 100].find((s) => (s / Math.max(1, span)) * plotW >= (narrow ? 44 : 60)) ?? 100;
  const xTicks: number[] = [];
  for (let t = Math.ceil(x0 / xStep) * xStep; t <= lastX; t += xStep) xTicks.push(t);

  // 선: 값이 이어진 구간마다 path, 앞뒤가 비어 있는 점 하나는 동그라미
  const shapes = lines.map((l) => {
    const segments: { x: number; y: number }[][] = [];
    let cur: { x: number; y: number }[] = [];
    l.values.forEach((v, i) => {
      if (v === null) {
        if (cur.length) segments.push(cur);
        cur = [];
      } else cur.push({ x: sx(xs[i]), y: sy(v) });
    });
    if (cur.length) segments.push(cur);
    return segments;
  });

  // 선 끝 이름표: 세로로 14px 이상 떨어지게 민다
  const endLabels = lines
    .map((l, i) => ({ i, label: l.label, y: endLabeled[i] ? sy(l.values[l.values.length - 1]!) : NaN }))
    .filter((e) => !Number.isNaN(e.y))
    .sort((a, b) => a.y - b.y);
  for (let k = 1; k < endLabels.length; k++) {
    if (endLabels[k].y - endLabels[k - 1].y < 14) endLabels[k].y = endLabels[k - 1].y + 14;
  }

  // 사건 표시: 이름표 폭을 어림해 겹치면 다음 줄로. 좁은 화면은 연도만(전체 이름은 마우스를 올리면)
  const shownEvents = events.filter((e) => e.x >= x0 && e.x <= lastX);
  const eventText = (e: { x: number; label: string }) => (narrow ? String(e.x) : `${e.x} ${e.label}`);
  const eventRows: number[] = [];
  const rowEnd = [-Infinity, -Infinity];
  for (const e of shownEvents) {
    const px = sx(e.x);
    const w = textWidth(eventText(e));
    const nearRight = px > LEFT + plotW - w;
    const [start, end] = nearRight ? [px - 3 - w, px] : [px, px + 3 + w];
    const row = start >= rowEnd[0] + 6 ? 0 : start >= rowEnd[1] + 6 ? 1 : 1;
    rowEnd[row] = end;
    eventRows.push(row);
  }

  const onMove = (clientX: number) => {
    const rect = wrapRef.current?.querySelector("svg")?.getBoundingClientRect();
    if (!rect) return;
    const x = x0 + ((clientX - rect.left - LEFT) / plotW) * (lastX - x0);
    let best = 0;
    for (let i = 1; i < xs.length; i++) if (Math.abs(xs[i] - x) < Math.abs(xs[best] - x)) best = i;
    setHover(best);
  };

  const hx = hover !== null ? sx(xs[hover]) : 0;
  const tooltipLeft = hover !== null && hx > width / 2;
  const showLegend = lines.length > 1;

  return (
    <figure className="mb-6" data-analysis-chart={id}>
      <figcaption className="mb-1">
        <span className="font-semibold text-gray-900">{title}</span>
        {description && <span className="block text-sm text-gray-600">{description}</span>}
      </figcaption>
      {showLegend && (
        <ul className="flex flex-wrap gap-x-4 gap-y-1 text-sm text-gray-700 mb-1">
          {lines.map((l, i) => (
            <li key={l.label} className="flex items-center gap-1.5">
              <span aria-hidden className="inline-block w-4 h-0.5 rounded" style={{ background: COLORS[i] }} />
              {l.label}
            </li>
          ))}
        </ul>
      )}
      <div ref={wrapRef} className="relative w-full">
        <svg
          width={width}
          height={HEIGHT}
          role="img"
          aria-label={`${title} — 같은 값은 아래 표에 있다`}
          className="block select-none touch-pan-y"
          onPointerMove={(e) => onMove(e.clientX)}
          onPointerDown={(e) => onMove(e.clientX)}
          onPointerLeave={() => setHover(null)}
        >
          {/* 가로 격자 + 세로축 값 */}
          {yTicks.map((v) => (
            <g key={v}>
              <line x1={LEFT} x2={LEFT + plotW} y1={sy(v)} y2={sy(v)} stroke={v === y0 ? "#9ca3af" : "#e5e7eb"} />
              <text x={LEFT - 6} y={sy(v) + 4} textAnchor="end" fontSize={11} fill="#6b7280" className="tabular-nums">
                {tickLabel(v, format, yStep)}
              </text>
            </g>
          ))}
          {xTicks.map((t) => (
            <text key={t} x={sx(t)} y={HEIGHT - 6} textAnchor="middle" fontSize={11} fill="#6b7280" className="tabular-nums">
              {t}
            </text>
          ))}
          {/* 기준선 */}
          {baseline && (
            <g>
              <line x1={LEFT} x2={LEFT + plotW} y1={sy(baseline.y)} y2={sy(baseline.y)} stroke="#6b7280" strokeDasharray="5 3" />
              <text x={LEFT + 4} y={sy(baseline.y) - 4} fontSize={10} fill="#4b5563">
                {baseline.label}
              </text>
            </g>
          )}
          {/* 사건(규칙 변경 등) */}
          {shownEvents.map((e, k) => {
            const px = sx(e.x);
            const nearRight = px > LEFT + plotW - textWidth(eventText(e));
            return (
              <g key={`${e.x}-${e.label}`}>
                <title>{`${e.x} ${e.label}`}</title>
                <line x1={px} x2={px} y1={14 + eventRows[k] * 12} y2={TOP + plotH} stroke="#d1d5db" strokeDasharray="3 3" />
                <text
                  x={nearRight ? px - 3 : px + 3}
                  y={10 + eventRows[k] * 12}
                  textAnchor={nearRight ? "end" : "start"}
                  fontSize={10}
                  fill="#6b7280"
                >
                  {eventText(e)}
                </text>
              </g>
            );
          })}
          {/* 선 */}
          {shapes.map((segments, i) =>
            segments.map((seg, k) =>
              seg.length === 1 ? (
                <circle key={`${i}-${k}`} cx={seg[0].x} cy={seg[0].y} r={3} fill={COLORS[i]} />
              ) : (
                <path
                  key={`${i}-${k}`}
                  d={seg.map((p, j) => `${j ? "L" : "M"}${p.x.toFixed(1)},${p.y.toFixed(1)}`).join("")}
                  fill="none"
                  stroke={COLORS[i]}
                  strokeWidth={2}
                  strokeLinejoin="round"
                  strokeLinecap="round"
                />
              ),
            ),
          )}
          {/* 선 끝 이름표 (글자는 본문 색, 색은 옆의 짧은 선이 맡는다) */}
          {lines.length > 1 &&
            endLabels.map((e) => (
              <g key={e.label}>
                <line x1={LEFT + plotW + 4} x2={LEFT + plotW + 12} y1={e.y} y2={e.y} stroke={COLORS[e.i]} strokeWidth={2} />
                <text x={LEFT + plotW + 15} y={e.y + 4} fontSize={narrow ? 10 : 11} fill="#374151">
                  {e.label}
                </text>
              </g>
            ))}
          {/* 마우스 위치 */}
          {hover !== null && (
            <g pointerEvents="none">
              <line x1={hx} x2={hx} y1={TOP} y2={TOP + plotH} stroke="#9ca3af" />
              {lines.map((l, i) =>
                l.values[hover] === null ? null : (
                  <circle key={l.label} cx={hx} cy={sy(l.values[hover]!)} r={4} fill={COLORS[i]} stroke="#fff" strokeWidth={2} />
                ),
              )}
            </g>
          )}
        </svg>
        {hover !== null && (
          <div
            className="absolute top-2 pointer-events-none bg-white border border-gray-300 rounded shadow-sm px-2.5 py-1.5 text-xs text-gray-800 whitespace-nowrap"
            style={tooltipLeft ? { right: width - hx + 10 } : { left: hx + 10 }}
          >
            <div className="font-semibold mb-0.5">{xs[hover]}</div>
            {lines.map((l, i) => (
              <div key={l.label} className="flex items-center gap-1.5">
                <span aria-hidden className="inline-block w-3 h-0.5 rounded" style={{ background: COLORS[i] }} />
                <span className="text-gray-600">{l.label}</span>
                <span className="ml-auto pl-3 tabular-nums font-medium">{formatAnalysisValue(l.values[hover], format)}</span>
              </div>
            ))}
          </div>
        )}
      </div>
      {narrow && shownEvents.length > 0 && (
        <p className="mt-1 text-xs text-gray-500">
          점선: {shownEvents.map((e) => `${e.x} ${e.label}`).join(" · ")}
        </p>
      )}
    </figure>
  );
}
