export function computeWinPct(W: number, L: number): number {
  return W + L > 0 ? W / (W + L) : 0;
}

/** 득점·실점 중 하나라도 없으면(KBO 일부 시즌) null */
export function computeRunDiff(R: number | null, RA: number | null): number | null {
  return R === null || RA === null ? null : R - RA;
}

// 피타고리안 승률: 득점/실점만으로 추정한 '기대 승률' (빌 제임스가 고안한 세이버메트릭스 공식)
export function computePythagoreanWinPct(R: number | null, RA: number | null): number | null {
  if (R === null || RA === null) return null;
  const rs2 = R * R;
  const ra2 = RA * RA;
  return rs2 + ra2 > 0 ? rs2 / (rs2 + ra2) : 0;
}

export function formatSigned(value: number): string {
  return value > 0 ? `+${value}` : String(value);
}

export interface TeamCareerTotals {
  G: number;
  W: number;
  L: number;
  R: number | null;
  RA: number | null;
  winPct: number;
  runDiff: number | null;
  pythWinPct: number | null;
}

export function computeTeamCareerTotals(
  seasons: { G: number; W: number; L: number; R: number | null; RA: number | null }[]
): TeamCareerTotals {
  // 득점·실점은 한 시즌이라도 비면 통산도 비운다(일부만 더한 득실차는 뜻이 없다)
  const plus = (a: number | null, b: number | null) => (a === null || b === null ? null : a + b);
  const totals = seasons.reduce<{ G: number; W: number; L: number; R: number | null; RA: number | null }>(
    (acc, s) => ({
      G: acc.G + s.G,
      W: acc.W + s.W,
      L: acc.L + s.L,
      R: plus(acc.R, s.R),
      RA: plus(acc.RA, s.RA),
    }),
    { G: 0, W: 0, L: 0, R: 0, RA: 0 }
  );

  return {
    ...totals,
    winPct: computeWinPct(totals.W, totals.L),
    runDiff: computeRunDiff(totals.R, totals.RA),
    pythWinPct: computePythagoreanWinPct(totals.R, totals.RA),
  };
}
