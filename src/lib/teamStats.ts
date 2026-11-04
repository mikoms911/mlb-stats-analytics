export function computeWinPct(W: number, L: number): number {
  return W + L > 0 ? W / (W + L) : 0;
}

export function computeRunDiff(R: number, RA: number): number {
  return R - RA;
}

// 피타고리안 승률: 득점/실점만으로 추정한 '기대 승률' (빌 제임스가 고안한 세이버메트릭스 공식)
export function computePythagoreanWinPct(R: number, RA: number): number {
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
  R: number;
  RA: number;
  winPct: number;
  runDiff: number;
  pythWinPct: number;
}

export function computeTeamCareerTotals(
  seasons: { G: number; W: number; L: number; R: number; RA: number }[]
): TeamCareerTotals {
  const totals = seasons.reduce(
    (acc, s) => ({
      G: acc.G + s.G,
      W: acc.W + s.W,
      L: acc.L + s.L,
      R: acc.R + s.R,
      RA: acc.RA + s.RA,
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
