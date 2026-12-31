import fs from "node:fs";
import path from "node:path";
import { readCsv } from "./csv";
import { DERIVED_DIR } from "./edition";
import { getPlayerBio } from "./lahman";
import type { DraftPlayer } from "./draftEngine";

// 판타지 모의 드래프트 명단 (pipeline/fantasy.py → fantasy_board.csv). 파일이 없으면 화면은 안내만 보인다

export interface DraftBoard {
  year: number;
  players: DraftPlayer[];
}

const STATS = ["r", "hr", "rbi", "sb", "h", "ab", "w", "sv", "k", "er", "wh", "ip"];
let cached: DraftBoard | null | undefined;

export function getDraftBoard(): DraftBoard | null {
  if (cached !== undefined) return cached;
  const file = path.join(DERIVED_DIR, "fantasy_board.csv");
  if (!fs.existsSync(file)) return (cached = null);
  const t = readCsv(file);
  const at = (name: string) => t.col(name);
  const c = {
    id: at("playerID"), year: at("yearID"), role: at("role"), pos: at("pos"), value: at("value"), market: at("market"), rank: at("rank"),
    pick: at("pick"), lo: at("pick_lo"), hi: at("pick_hi"), kind: at("kind"), star: at("star"), flop: at("flop"), s: STATS.map(at),
  };
  const round = (v: string, digits: number) => Number(Number(v).toFixed(digits));      // 화면으로 보내는 양을 줄인다
  const chance = (v: string) => (v === "" ? null : round(v, 3));
  const players = t.rows.map((r): DraftPlayer => ({
    id: r[c.id],
    name: getPlayerBio(r[c.id])?.fullName ?? r[c.id],
    pos: r[c.pos],
    pitcher: r[c.role] === "투수",
    value: round(r[c.value], 3),
    rank: Number(r[c.rank]),
    market: round(r[c.market], 3),
    pick: round(r[c.pick], 1),
    lo: Math.round(Number(r[c.lo])),
    hi: Math.round(Number(r[c.hi])),
    kind: r[c.kind] === "S" || r[c.kind] === "B" ? r[c.kind] as "S" | "B" : null,
    star: chance(r[c.star]),
    flop: chance(r[c.flop]),
    s: c.s.map((i) => round(r[i], 1)),
  }));
  return (cached = { year: Number(t.rows[0][c.year]), players });
}
