import { getAllPitchingStints, getPlayerBio, PitchingStint } from "./lahman";
import { computePitchingRates } from "./stats";
import { getAllCareerBatterProfiles } from "./leaders";
import { Stat } from "./types";

// 유사도 비교 대상이 되려면 최소 이 정도 커리어는 쌓여 있어야 함 (단기 백업 선수 노이즈 방지)
const BATTER_MIN_AB = 500;
const PITCHER_MIN_IPOUTS = 300 * 3;

// 투수가 교류전에서 몇 타석 선 것까지 "타자"로 취급하지 않도록,
// 의미 있는 타격 기록이 있을 때만 타격 프로필로 비교한다.
const HAS_BATTING_PROFILE_MIN_AB = 100;

export interface SimilarPlayer {
  playerID: string;
  fullName: string;
  distance: number;
}

function lazy<T>(create: () => T): () => T {
  let value: T;
  let created = false;
  return () => {
    if (!created) {
      value = create();
      created = true;
    }
    return value;
  };
}

/** 선수 한 명을 비교 축 위의 좌표로 나타낸 것. */
interface Point {
  playerID: string;
  stats: Record<string, number>;
}

/** 축마다 후보 전체의 최소~최대 범위로 0~1 정규화해, 단위가 다른 스탯을 같은 비중으로 비교한다. */
function buildNormalizers(points: Point[], axes: string[]) {
  const normalizers = new Map<string, (v: number) => number>();

  for (const axis of axes) {
    let min = Infinity;
    let max = -Infinity;
    for (const p of points) {
      const v = p.stats[axis];
      if (v < min) min = v;
      if (v > max) max = v;
    }
    const range = max - min;
    normalizers.set(axis, (v) => (range > 0 ? (v - min) / range : 0));
  }

  return normalizers;
}

function nearest(
  target: Record<string, number>,
  candidates: Point[],
  axes: string[],
  normalizers: Map<string, (v: number) => number>,
  excludeID: string,
  limit: number
): SimilarPlayer[] {
  const targetVec = axes.map((axis) => normalizers.get(axis)!(target[axis]));

  const scored: SimilarPlayer[] = [];
  for (const c of candidates) {
    if (c.playerID === excludeID) continue;
    let sum = 0;
    for (let i = 0; i < axes.length; i++) {
      const diff = normalizers.get(axes[i])!(c.stats[axes[i]]) - targetVec[i];
      sum += diff * diff;
    }
    scored.push({
      playerID: c.playerID,
      fullName: getPlayerBio(c.playerID)?.fullName ?? c.playerID,
      distance: Math.sqrt(sum),
    });
  }

  return scored.sort((a, b) => a.distance - b.distance).slice(0, limit);
}

// ---------------------------------------------------------------- 타자

const BATTER_AXES = ["HR", "BA", "OPS"];

// 비교 축으로 쓰는 홈런·타율·OPS는 미기록 구간이 없지만, 타입상 null을 허용하므로 0으로 맞춘다.
function batterStats(p: { values: { HR: Stat; BA: Stat; OPS: Stat } }): Record<string, number> {
  return { HR: p.values.HR ?? 0, BA: p.values.BA ?? 0, OPS: p.values.OPS ?? 0 };
}

const batterSpace = lazy(() => {
  const profiles = getAllCareerBatterProfiles();
  const byID = new Map(profiles.map((p) => [p.playerID, p]));

  const candidates: Point[] = profiles
    .filter((p) => p.AB >= BATTER_MIN_AB)
    .map((p) => ({ playerID: p.playerID, stats: batterStats(p) }));

  return { byID, candidates, normalizers: buildNormalizers(candidates, BATTER_AXES) };
});

// ---------------------------------------------------------------- 투수

const PITCHER_AXES = ["ERA", "WHIP", "SV", "ipPerG"];

interface PitcherProfile {
  playerID: string;
  IPouts: number;
  stats: Record<string, number>;
}

const pitcherSpace = lazy(() => {
  const byPlayer = new Map<string, PitchingStint[]>();
  for (const s of getAllPitchingStints()) {
    const list = byPlayer.get(s.playerID);
    if (list) list.push(s);
    else byPlayer.set(s.playerID, [s]);
  }

  const profiles: PitcherProfile[] = [];
  for (const [playerID, stints] of byPlayer) {
    let IPouts = 0,
      H = 0,
      ER = 0,
      BB = 0,
      G = 0,
      SV = 0;
    for (const s of stints) {
      IPouts += s.IPouts;
      H += s.H;
      ER += s.ER;
      BB += s.BB;
      G += s.G;
      SV += s.SV ?? 0;
    }
    const { ERA, WHIP } = computePitchingRates({ IPouts, H, BB, ER });
    // 등판당 평균 이닝 — 선발형/구원형을 가르는 지표
    const ipPerG = G > 0 ? IPouts / 3 / G : 0;
    profiles.push({ playerID, IPouts, stats: { ERA, WHIP, SV, ipPerG } });
  }

  const byID = new Map(profiles.map((p) => [p.playerID, p]));
  const candidates: Point[] = profiles
    .filter((p) => p.IPouts >= PITCHER_MIN_IPOUTS)
    .map((p) => ({ playerID: p.playerID, stats: p.stats }));

  return { byID, candidates, normalizers: buildNormalizers(candidates, PITCHER_AXES) };
});

// ----------------------------------------------------------------

export function getSimilarPlayers(playerID: string, limit = 6): SimilarPlayer[] {
  const batters = batterSpace();
  const batter = batters.byID.get(playerID);

  if (batter && batter.AB >= HAS_BATTING_PROFILE_MIN_AB) {
    return nearest(
      batterStats(batter),
      batters.candidates,
      BATTER_AXES,
      batters.normalizers,
      playerID,
      limit
    );
  }

  const pitchers = pitcherSpace();
  const pitcher = pitchers.byID.get(playerID);
  if (!pitcher) return [];

  return nearest(
    pitcher.stats,
    pitchers.candidates,
    PITCHER_AXES,
    pitchers.normalizers,
    playerID,
    limit
  );
}
