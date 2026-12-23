import Link from "next/link";
import { BattingSeason, PitchingSeason, Stat } from "@/lib/types";
import { requireLeague, playerHref, type LeagueId } from "@/lib/leagues";
import { computeBattingTotals, computePitchingTotals, formatAvg, formatIP, formatRate2 } from "@/lib/stats";

/** 그 시대에 기록되지 않은 스탯은 0이 아니라 "—"로 보여준다. */
const stat = (value: Stat) => (value === null ? "—" : String(value));

/** 한 해에 봄·가을 시즌이 따로였던 때(NPB 1936–38년)는 같은 선수의 행을 하나로 더한다 */
function mergeHalves<T extends { playerID: string; half?: string }>(rows: T[], total: (group: T[]) => Partial<T>): T[] {
  if (!rows.some((r) => r.half)) return rows;
  const byPlayer = new Map<string, T[]>();
  for (const r of rows) byPlayer.set(r.playerID, [...(byPlayer.get(r.playerID) ?? []), r]);
  return [...byPlayer.values()].map((g) => (g.length === 1 ? g[0] : { ...g[0], ...total(g) }));
}

export function RosterTable({ seasons, league = "mlb" }: { seasons: BattingSeason[]; league?: LeagueId }) {
  const { records } = requireLeague(league);
  if (seasons.length === 0) {
    return <p className="text-gray-500 text-sm">이 시즌 타격 기록이 없습니다.</p>;
  }

  const sorted = mergeHalves(seasons, computeBattingTotals).sort((a, b) => b.AB - a.AB);

  return (
    <div className="overflow-x-auto border border-gray-300 rounded">
      <table className="stat-table min-w-full text-sm">
        <thead className="bg-gray-100 text-gray-700">
          <tr>
            <th className="px-2 py-2 text-left font-semibold whitespace-nowrap">선수</th>
            <th className="px-2 py-2 text-right font-semibold">G</th>
            <th className="px-2 py-2 text-right font-semibold">AB</th>
            <th className="px-2 py-2 text-right font-semibold">R</th>
            <th className="px-2 py-2 text-right font-semibold">H</th>
            <th className="px-2 py-2 text-right font-semibold">HR</th>
            <th className="px-2 py-2 text-right font-semibold">RBI</th>
            <th className="px-2 py-2 text-right font-semibold">SB</th>
            <th className="px-2 py-2 text-right font-semibold">BA</th>
            <th className="px-2 py-2 text-right font-semibold">OPS</th>
          </tr>
        </thead>
        <tbody>
          {sorted.map((s, i) => {
            const bio = records.getPlayerBio(s.playerID);
            return (
              <tr
                key={`${s.playerID}-${s.stint}`}
                className={i % 2 === 0 ? "bg-white" : "bg-gray-50"}
              >
                <td className="px-2 py-1.5 whitespace-nowrap">
                  <Link href={playerHref(league, s.playerID)} className="text-blue-600 hover:underline">
                    {bio?.fullName ?? s.playerID}
                  </Link>
                </td>
                <td className="px-2 py-1.5 text-right">{s.G}</td>
                <td className="px-2 py-1.5 text-right">{s.AB}</td>
                <td className="px-2 py-1.5 text-right">{s.R}</td>
                <td className="px-2 py-1.5 text-right">{s.H}</td>
                <td className="px-2 py-1.5 text-right">{s.HR}</td>
                <td className="px-2 py-1.5 text-right">{stat(s.RBI)}</td>
                <td className="px-2 py-1.5 text-right">{stat(s.SB)}</td>
                <td className="px-2 py-1.5 text-right">{formatAvg(s.BA)}</td>
                <td className="px-2 py-1.5 text-right">{s.OPS === null ? "—" : formatAvg(s.OPS)}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}

const PITCHING_HEAD = ["G", "GS", "W", "L", "SV", "IP", "SO", "BB", "ERA", "ERA+"] as const;

/** 투수 로스터 — 투수의 타격 행이 없어 위 표에 투수가 보이지 않는 리그(NPB)에서 따로 보인다 */
export function PitchingRosterTable({ seasons, league }: { seasons: PitchingSeason[]; league: LeagueId }) {
  const { records } = requireLeague(league);
  if (seasons.length === 0) return <p className="text-gray-500 text-sm">이 시즌 투구 기록이 없습니다.</p>;
  // 봄·가을을 더한 행은 ERA+를 비운다(두 시즌 값을 평균 낼 수 없다 — 선수 페이지 합계 행에 있다)
  const sorted = mergeHalves(seasons, (g) => ({ ...computePitchingTotals(g), ERAplus: null })).sort((a, b) => b.IPouts - a.IPouts);

  return (
    <div className="overflow-x-auto border border-gray-300 rounded">
      <table data-stat-table="roster-pitching" className="stat-table min-w-full text-sm">
        <thead className="bg-gray-100 text-gray-700">
          <tr>
            <th className="px-2 py-2 text-left font-semibold whitespace-nowrap">선수</th>
            {PITCHING_HEAD.map((h) => (
              <th key={h} className="px-2 py-2 text-right font-semibold">
                {h}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {sorted.map((s, i) => (
            <tr key={`${s.playerID}-${s.stint}`} className={i % 2 === 0 ? "bg-white" : "bg-gray-50"}>
              <td className="px-2 py-1.5 whitespace-nowrap">
                <Link href={playerHref(league, s.playerID)} className="text-blue-600 hover:underline">
                  {records.getPlayerBio(s.playerID)?.fullName ?? s.playerID}
                </Link>
              </td>
              {[
                String(s.G), stat(s.GS), String(s.W), String(s.L), stat(s.SV), formatIP(s.IPouts), String(s.SO), String(s.BB),
                s.IPouts > 0 ? formatRate2(s.ERA) : "—", stat(s.ERAplus),
              ].map((v, k) => (
                <td key={PITCHING_HEAD[k]} className="px-2 py-1.5 text-right">
                  {v}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
