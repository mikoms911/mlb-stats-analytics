import { formatAvg, formatRate2 } from "./stats";

// 분석 값 표시 형식 — pipeline/analyses.py 의 FORMATS 와 같아야 한다.
// 파일을 따로 둔 이유: 그래프(클라이언트 컴포넌트)도 쓰는데 analysis.ts 는 fs 를 읽어 브라우저로 보낼 수 없다.

export type AnalysisFormat =
  | "int" | "year" | "dec1" | "rate2" | "avg" | "pct" | "pctp" | "signed1" | "player" | "flag" | "text";

/** 숫자·플래그·코드 값 표시. player 형식은 화면에서 링크로 그리므로 여기서는 원문을 돌려준다. */
export function formatAnalysisValue(raw: string | number | null, format: AnalysisFormat): string {
  if (raw === null || raw === "") return "—";
  if (format === "text" || format === "player") return String(raw);
  const parsed = Number(raw);
  if (Number.isNaN(parsed)) return String(raw);
  // 반올림하면 0이 되는 작은 음수가 "-0.0"으로 보이지 않게
  const v = Math.abs(parsed) < 0.05 && format !== "avg" && format !== "pct" && format !== "pctp" && format !== "rate2" ? 0 : parsed;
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
    case "pct": {
      const p = (v * 100).toFixed(1);
      return `${p === "-0.0" ? "0.0" : p}%`;   // 반올림하면 0이 되는 작은 음수
    }
    case "pctp": {
      // 비율끼리의 차이(0.025 → +2.5%p). 반올림해 0이면 부호 없이
      const p = Math.round(v * 1000) / 10;
      return `${p > 0 ? "+" : p < 0 ? "−" : "±"}${Math.abs(p).toFixed(1)}%p`;
    }
  }
}

/** 오른쪽 정렬할 형식(숫자) */
export const isNumericFormat = (format: AnalysisFormat) =>
  format !== "text" && format !== "player" && format !== "flag";
