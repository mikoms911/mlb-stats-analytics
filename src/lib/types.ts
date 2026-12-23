/**
 * Lahman 원본은 "기록되지 않음"(빈 값)과 "0"을 구분한다.
 * 예) 도루는 1886년, 희생플라이는 1954년부터 공식 기록이라 그 이전은 빈 값이다.
 * 이를 0으로 뭉개지 않고 null로 두어 표에는 "—"로 보여준다.
 */
export type Stat = number | null;

// KBO 보강 시즌(2000–2013)은 원본 수집본에 없는 칸이 있다(타격 볼넷·삼진·도루, 투구 선발·완투 등).
// '그 시대 미기록'이 아니라 '이 자료에 없음'이라 합계·비율에서 0으로 보지 않는다 — 하나라도 비면 합계·출루율도 비운다.
// Lahman(MLB)은 이 칸들이 늘 있어 값이 그대로다.

export interface BattingSeason {
  playerID: string;
  year: number;
  stint: number;
  /** 한 해에 시즌이 둘 이상이던 때의 시즌(NPB 1936–38년: 春·夏·秋). 그 밖에는 빈 문자열 */
  half?: string;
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
  /** 볼넷 — KBO 보강 행은 없을 수 있다(그때 출루율·OPS도 null) */
  BB: Stat;
  SO: Stat;
  HBP: Stat;
  SH: Stat;
  SF: Stat;
  BA: number;
  OBP: number | null;
  SLG: number;
  OPS: number | null;
  // 아래는 분석 파이프라인 파생값 (없으면 null)
  OPSplus: number | null;
  wOBA: number | null;
  wRCplus: number | null;
  /** 사용자 지표 값 (pipeline/metrics, 출력 키 → 값) */
  custom: Record<string, number | null>;
}

export interface PitchingSeason {
  playerID: string;
  year: number;
  stint: number;
  /** BattingSeason.half 와 같다 */
  half?: string;
  teamID: string;
  lgID: string;
  W: number;
  L: number;
  G: number;
  /** 선발·완투·완봉 — KBO 보강 행은 없을 수 있다 */
  GS: Stat;
  CG: Stat;
  SHO: Stat;
  /** 세이브 — NPB는 1974년부터 기록했다(그 전은 null). Lahman은 옛 시즌도 채워 두어 늘 있다 */
  SV: Stat;
  /** 홀드 — KBO·NPB(2005년~)만 기록이 있다(Lahman에는 컬럼이 없어 null) */
  HLD: Stat;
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
  // 아래는 분석 파이프라인 파생값 (없으면 null)
  /** 리그·구장 보정 ERA */
  ERAplus: number | null;
  /** 수비 무관 평균자책점 */
  FIP: number | null;
  /** 사용자 지표 값 (pipeline/metrics, 출력 키 → 값) */
  custom: Record<string, number | null>;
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
