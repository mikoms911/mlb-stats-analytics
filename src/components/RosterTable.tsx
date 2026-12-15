import Link from "next/link";
import { BattingSeason, Stat } from "@/lib/types";
import { requireLeague, playerHref, type LeagueId } from "@/lib/leagues";
import { formatAvg } from "@/lib/stats";

/** 그 시대에 기록되지 않은 스탯은 0이 아니라 "—"로 보여준다. */
const stat = (value: Stat) => (value === null ? "—" : String(value));

export function RosterTable({ seasons, league = "mlb" }: { seasons: BattingSeason[]; league?: LeagueId }) {
  const { records } = requireLeague(league);
  if (seasons.length === 0) {
    return <p className="text-gray-500 text-sm">이 시즌 타격 기록이 없습니다.</p>;
  }

  const sorted = [...seasons].sort((a, b) => b.AB - a.AB);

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
