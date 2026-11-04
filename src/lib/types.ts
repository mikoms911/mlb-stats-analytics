/**
 * Lahman 원본은 "기록되지 않음"(빈 값)과 "0"을 구분한다.
 * 예) 도루는 1886년, 희생플라이는 1954년부터 공식 기록이라 그 이전은 빈 값이다.
 * 이를 0으로 뭉개지 않고 null로 두어 표에는 "—"로 보여준다.
 */
export type Stat = number | null;

export interface BattingSeason {
  playerID: string;
  year: number;
  stint: number;
  age: number | null;
  teamID: string;
  lgID: string;
  G: number;
  PA: number;
  AB: number;
  R: number;
  H: number;
  doubles: number;
  triples: number;
  HR: number;
  RBI: Stat;
  SB: Stat;
  CS: Stat;
  BB: number;
  SO: Stat;
  HBP: Stat;
  SH: Stat;
  SF: Stat;
  BA: number;
  OBP: number;
  SLG: number;
  OPS: number;
  OPSplus: number | null;
}

export interface PitchingSeason {
  playerID: string;
  year: number;
  stint: number;
  teamID: string;
  lgID: string;
  W: number;
  L: number;
  G: number;
  GS: number;
  CG: number;
  SHO: number;
  SV: number;
  IPouts: number;
  H: number;
  R: number;
  ER: number;
  HR: Stat;
  BB: number;
  SO: number;
  IP: number;
  ERA: number;
  WHIP: number;
}

export interface FieldingSeason {
  playerID: string;
  year: number;
  stint: number;
  teamID: string;
  lgID: string;
  pos: string;
  G: number;
  GS: Stat;
  innOuts: Stat;
  PO: Stat;
  A: Stat;
  E: Stat;
  DP: Stat;
  fldPct: number | null;
}
