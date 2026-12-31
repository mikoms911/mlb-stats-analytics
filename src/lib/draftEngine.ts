// 판타지 모의 드래프트 규칙 — 화면(MockDraft)이 쓰는 순수 함수만 둔다. 파일을 읽지 않는다.
// 자리·포지션·뽑는 순서는 pipeline/fantasy.py 와 같다. 한쪽을 고치면 다른 쪽도 고칠 것
// (잡음 없이 돌리면 두 쪽의 결과가 같아야 한다 — docs/fantasy.md '모의 드래프트 화면').

export interface DraftPlayer {
  id: string;
  name: string;
  /** 지난해 20경기 이상 나온 자리 ("OF/DH"), 투수는 SP·RP */
  pos: string;
  pitcher: boolean;
  /** 이 사이트의 가치(대체 선수보다 나은 정도)와 순위 */
  value: number;
  rank: number;
  /** 사람들이 뽑을 순서의 어림 (클수록 먼저) */
  market: number;
  /** 모의 드래프트 500번에서 뽑힌 순번: 평균과 80% 범위 */
  pick: number;
  lo: number;
  hi: number;
  /** S 슬리퍼 · B 버스트 */
  kind: "S" | "B" | null;
  star: number | null;
  flop: number | null;
  /** 시즌 예상 합계: 득점 홈런 타점 도루 안타 타수 승 세이브 삼진 자책 출루허용 이닝 */
  s: number[];
}

export const TEAMS = 12;
export const SLOTS: readonly (readonly [string, number])[] = [
  ["C", 2], ["1B", 1], ["2B", 1], ["3B", 1], ["SS", 1], ["CI", 1], ["MI", 1], ["OF", 5], ["UT", 1], ["P", 9],
];
export const SLOT_NAMES: Record<string, string> = {
  C: "포수", "1B": "1루", "2B": "2루", "3B": "3루", SS: "유격", CI: "1·3루", MI: "2루·유격", OF: "외야", UT: "타자 아무나", P: "투수",
};
export const ROUNDS = SLOTS.reduce((n, [, k]) => n + k, 0);
export const TOTAL_PICKS = TEAMS * ROUNDS;
export const CATEGORIES = ["득점", "홈런", "타점", "도루", "타율", "승", "세이브", "삼진", "평균자책점", "WHIP"] as const;

const FITS: Record<string, string[]> = {
  C: ["C"], "1B": ["1B", "CI"], "2B": ["2B", "MI"], "3B": ["3B", "CI"], SS: ["SS", "MI"], OF: ["OF"], DH: [],
};

/** 이 선수가 들어갈 수 있는 자리 번호 (앞자리부터 채운다) */
export function slotsOf(p: Pick<DraftPlayer, "pos" | "pitcher">): number[] {
  const names = p.pitcher ? new Set(["P"]) : new Set([...p.pos.split("/").flatMap((q) => FITS[q] ?? []), "UT"]);
  return SLOTS.flatMap(([name], i) => (names.has(name) ? [i] : []));
}

export interface DraftPick {
  player: number;
  team: number;
  slot: number;
}

export interface DraftState {
  picks: DraftPick[];
  /** 선수 번호 → 뽑은 팀 (-1 = 남아 있음) */
  owner: number[];
  /** 팀 → 자리마다 남은 칸 */
  room: number[][];
}

export const newDraft = (players: number): DraftState => ({
  picks: [],
  owner: Array.from({ length: players }, () => -1),
  room: Array.from({ length: TEAMS }, () => SLOTS.map(([, k]) => k)),
});

const copy = (d: DraftState): DraftState => ({ picks: [...d.picks], owner: [...d.owner], room: d.room.map((r) => [...r]) });

/** n번째(0부터) 순번에 뽑는 팀 — 홀수 라운드는 거꾸로 돈다 */
export function teamAt(n: number): number {
  const round = Math.floor(n / TEAMS);
  const k = n % TEAMS;
  return round % 2 === 0 ? k : TEAMS - 1 - k;
}

const openSlot = (room: number[], fits: number[]) => fits.find((s) => room[s] > 0) ?? -1;

export const canPick = (d: DraftState, team: number, i: number, fits: number[][]) => d.owner[i] < 0 && openSlot(d.room[team], fits[i]) >= 0;

function place(d: DraftState, team: number, i: number, fits: number[][]) {
  const slot = openSlot(d.room[team], fits[i]);
  d.owner[i] = team;
  d.room[team][slot] -= 1;
  d.picks.push({ player: i, team, slot });
}

/** 남은 선수 가운데 점수가 가장 높고 자리가 있는 선수. 없으면 -1 */
export function bestFor(d: DraftState, team: number, score: ArrayLike<number>, fits: number[][]): number {
  let best = -1;
  for (let i = 0; i < d.owner.length; i++) {
    if ((best < 0 || score[i] > score[best]) && canPick(d, team, i, fits)) best = i;
  }
  return best;
}

/** 내 차례가 올 때까지(또는 끝까지) 다른 팀이 뽑는다. me 가 -1 이면 끝까지. player 를 주면 내가 그 선수를 먼저 뽑는다 */
export function advance(before: DraftState, boards: ArrayLike<number>[], fits: number[][], me: number, player?: number): DraftState {
  const d = copy(before);
  if (player !== undefined) place(d, teamAt(d.picks.length), player, fits);
  while (d.picks.length < TOTAL_PICKS) {
    const team = teamAt(d.picks.length);
    if (team === me) break;
    const i = bestFor(d, team, boards[team], fits);
    if (i < 0) break;
    place(d, team, i, fits);
  }
  return d;
}

/** 되풀이할 수 있는 난수 (mulberry32) → 표준정규 */
export function normalSource(seed: number): () => number {
  let a = seed >>> 0;
  const uniform = () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
  return () => Math.sqrt(-2 * Math.log(1 - uniform())) * Math.cos(2 * Math.PI * uniform());
}

/** 팀마다 보는 눈이 다르다: 시장 순서에 팀별 잡음을 더한다 */
export const makeBoards = (market: number[], spread: number, seed: number): Float64Array[] => {
  const next = normalSource(seed);
  return Array.from({ length: TEAMS }, () => Float64Array.from(market, (m) => m + spread * next()));
};

/** 지금 뽑지 않으면 내 다음 차례까지 남아 있을 확률. 상대의 속마음(잡음)은 모르므로 매번 새로 뽑는다 */
export function survival(d: DraftState, me: number, market: number[], spread: number, fits: number[][], mine: ArrayLike<number>, runs = 200): number[] {
  const left = Array.from({ length: d.owner.length }, () => 0);
  const next = normalSource(d.picks.length * 7919 + me + 1);
  const first = bestFor(d, me, mine, fits);
  if (first < 0) return left;
  // 이번 차례와 다음 차례 사이에 뽑힐 만한 선수만 본다
  const near = d.owner.flatMap((o, i) => (o < 0 ? [i] : [])).sort((a, b) => market[b] - market[a]).slice(0, 140);
  for (let r = 0; r < runs; r++) {
    const s = copy(d);
    place(s, me, first, fits);
    while (s.picks.length < TOTAL_PICKS && teamAt(s.picks.length) !== me) {
      const team = teamAt(s.picks.length);
      let best = -1;
      let top = -Infinity;
      for (const i of near) {
        if (!canPick(s, team, i, fits)) continue;
        const v = market[i] + spread * next();
        if (v > top) [best, top] = [i, v];
      }
      if (best < 0) break;
      place(s, team, best, fits);
    }
    for (let i = 0; i < left.length; i++) if (s.owner[i] < 0) left[i] += 1 / runs;
  }
  // 내가 뽑는다고 친 선수의 확률은 따로 센다: 내가 다른 선수를 뽑았을 때 남는 비율
  left[first] = survivalOf(d, me, first, market, spread, fits, next, near, runs);
  return left;
}

function survivalOf(d: DraftState, me: number, target: number, market: number[], spread: number, fits: number[][], next: () => number, near: number[], runs: number): number {
  let alive = 0;
  const other = bestFor(d, me, Float64Array.from(market, (m, i) => (i === target ? -Infinity : m)), fits);
  for (let r = 0; r < runs; r++) {
    const s = copy(d);
    if (other >= 0) place(s, me, other, fits);
    while (s.picks.length < TOTAL_PICKS && teamAt(s.picks.length) !== me && s.owner[target] < 0) {
      const team = teamAt(s.picks.length);
      let best = -1;
      let top = -Infinity;
      for (const i of near) {
        if (!canPick(s, team, i, fits)) continue;
        const v = market[i] + spread * next();
        if (v > top) [best, top] = [i, v];
      }
      if (best < 0) break;
      place(s, team, best, fits);
    }
    if (s.owner[target] < 0) alive += 1 / runs;
  }
  return alive;
}

export interface TeamLine {
  team: number;
  /** 부문 값 (CATEGORIES 순서) */
  values: number[];
  /** 부문 점수: 1등 12점 … 꼴찌 1점, 동점은 평균 */
  points: number[];
  total: number;
}

/** 예상 기록으로 매긴 로티세리 순위 */
export function standings(d: DraftState, players: DraftPlayer[]): TeamLine[] {
  const sums = Array.from({ length: TEAMS }, () => Array.from({ length: 12 }, () => 0));
  for (const { player, team } of d.picks) players[player].s.forEach((v, k) => (sums[team][k] += v));
  const ratio = (a: number, b: number) => (b > 0 ? a / b : 0);
  const values = sums.map((s) => [s[0], s[1], s[2], s[3], ratio(s[4], s[5]), s[6], s[7], s[8], 9 * ratio(s[9], s[11]), ratio(s[10], s[11])]);
  const points = values.map((v) =>
    v.map((x, c) => {
      const sign = c >= 8 ? -1 : 1;                 // 평균자책점·WHIP 은 낮을수록 좋다
      let p = 1;
      for (const o of values) p += sign * x > sign * o[c] ? 1 : x === o[c] ? 0.5 : 0;
      return p - 0.5;                               // 자기 자신과의 동점 몫을 뺀다
    }),
  );
  return values
    .map((v, team) => ({ team, values: v, points: points[team], total: points[team].reduce((a, b) => a + b, 0) }))
    .sort((a, b) => b.total - a.total);
}

/** 이름 비교용: 악센트·점·Jr. 를 빼고 붙임표는 띄우고 'J. T.'는 'jt'로 */
const plain = (s: string) =>
  s.normalize("NFD").replace(/[\u0300-\u036f.'’]/g, "").replace(/-/g, " ").replace(/\b(jr|sr|ii|iii)\b/gi, "").replace(/\s+/g, " ").trim().toLowerCase()
    .replace(/\b(\w) (?=\w\b)/g, "$1");

/**
 * 붙여넣은 순번 목록("1, Shohei Ohtani" · "Shohei Ohtani 1.4" · 이름만 한 줄씩)을 읽어 시장 순서를 바꾼다.
 * 목록에 없는 선수는 예상 순번 자리에 그대로 둔다. 값은 원래 시장 값을 새 순서대로 다시 나눠 준다(잡음의 크기가 그대로 맞게)
 */
export function applyOrder(players: DraftPlayer[], text: string): { market: number[]; matched: number; missed: string[] } {
  const byName = new Map<string, number>();
  players.forEach((p, i) => {
    const k = plain(p.name);
    if (!byName.has(k)) byName.set(k, i);            // 동명이인은 순서가 앞선 선수
  });
  const order = players.map((p) => p.pick);
  const missed: string[] = [];
  let matched = 0;
  text.split(/\r?\n/).forEach((line, n) => {
    if (!line.trim()) return;
    const number = line.match(/\d+(?:\.\d+)?/);
    const name = line.replace(/\d+(?:\.\d+)?/g, " ").replace(/[,;\t|()"]+/g, " ");
    const words = plain(name).split(" ");
    // 이름 뒤에 팀·포지션이 붙은 목록도 읽는다: 앞에서부터 가장 길게 맞는 이름
    let hit: number | undefined;
    for (let a = 0; a < words.length && hit === undefined; a++) {
      for (let b = words.length; b > a + 1 && hit === undefined; b--) hit = byName.get(words.slice(a, b).join(" "));
    }
    if (hit === undefined) missed.push(line.trim());
    else {
      order[hit] = number ? Number(number[0]) : n + 1;
      matched += 1;
    }
  });
  const sorted = players.map((p) => p.market).sort((a, b) => b - a);
  const market = Array.from({ length: players.length }, () => 0);
  players.map((_, i) => i).sort((a, b) => order[a] - order[b] || players[b].market - players[a].market).forEach((i, k) => (market[i] = sorted[k]));
  return { market, matched, missed };
}
