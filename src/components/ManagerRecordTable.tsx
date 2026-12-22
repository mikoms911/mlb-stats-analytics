import Link from "next/link";
import { requireLeague, type LeagueId } from "@/lib/leagues";
import { computeManagerTotals } from "@/lib/lahman";
import { formatAvg } from "@/lib/stats";
import { seasonAge } from "@/lib/age";
import { teamPostseasonResult } from "@/lib/postseason";
import { TeamLink } from "./TeamLink";

// 선수 페이지 감독 기록 (Lahman Managers · AwardsManagers). 선수 기록 없이 감독만 한 사람도 이 표가 페이지의 본문이 된다.
// 순위는 그 팀의 시즌 최종 순위다(감독이 맡은 기간의 순위가 아니다 — 원본 정의). 1위 강조는 하지 않는다.

const winPct = (W: number, L: number) => (W + L > 0 ? formatAvg(W / (W + L)) : "—");

export function ManagerRecordTable({ league: leagueId, playerID }: { league: LeagueId; playerID: string }) {
  const { records } = requireLeague(leagueId);
  const seasons = records.getManagerSeasons(playerID);
  if (seasons.length === 0) return null;
  const awards = records.getManagerAwards(playerID);
  const birthDate = records.getPlayerBio(playerID)?.birthDate ?? null;
  const totals = computeManagerTotals(seasons);

  const rows = seasons.map((s) => {
    const staff = records.getTeamYearManagers(s.teamID, s.year);
    const lastManager = staff.length > 0 && staff[staff.length - 1].inseason === s.inseason;
    // 포스트시즌은 그해 마지막 감독이 이끈다 → 시즌 중 물러난 감독 행에는 적지 않는다
    const post = lastManager ? teamPostseasonResult(s.teamID, records.getTeamYearPostseason(s.teamID, s.year)) : null;
    const notes = [
      s.playerManager ? "선수 겸 감독" : "",
      s.inseason > 1 ? `시즌 중 부임(${s.inseason}번째)` : staff.length > 1 ? "시즌 중 교체" : "",
    ].filter(Boolean);
    return { s, post, notes, age: seasonAge(birthDate, s.year) };
  });

  return (
    <section className="mt-10" id="managing">
      <div className="flex items-baseline justify-between mb-3">
        <h2 className="text-xl font-bold text-gray-900">감독 기록 (Managerial Record)</h2>
        <Link href="/glossary#managing" className="text-sm text-blue-600 hover:underline">
          용어 설명 보기
        </Link>
      </div>
      <p className="text-sm text-gray-600 mb-3">
        {totals.first === totals.last ? totals.first : `${totals.first}–${totals.last}`} · {totals.seasons}시즌 · 통산 {totals.W.toLocaleString("en-US")}승{" "}
        {totals.L.toLocaleString("en-US")}패 (승률 {winPct(totals.W, totals.L)})
      </p>
      {awards.length > 0 && (
        <ul className="flex flex-wrap gap-2 mb-3 text-sm" aria-label="감독 수상">
          {awards.map((a) => (
            <li key={a.label} className="rounded border border-amber-300 bg-amber-50 px-2 py-1 text-amber-900">
              <span className="font-semibold">{a.label}</span>{" "}
              <span className="text-amber-800">{a.years.join(", ")}</span>
            </li>
          ))}
        </ul>
      )}
      <div className="overflow-x-auto border border-gray-300 rounded">
        <table data-stat-table="managing" className="stat-table min-w-full text-sm">
          <thead className="bg-gray-100 text-gray-700">
            <tr>
              {["연도", "나이", "Tm", "Lg", "G", "W", "L", "W-L%", "순위", "포스트시즌", "비고"].map((h, i) => (
                <th key={h} className={`px-2 py-2 font-semibold whitespace-nowrap ${i >= 2 && i <= 3 ? "text-left" : i >= 9 ? "text-left" : "text-right"}`}>
                  {h}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map(({ s, post, notes, age }, i) => (
              <tr key={`${s.year}-${s.teamID}-${s.inseason}`} className={i % 2 === 0 ? "bg-white" : "bg-gray-50"}>
                <td className="px-2 py-1.5 text-right whitespace-nowrap">{s.year}</td>
                <td className="px-2 py-1.5 text-right whitespace-nowrap">{age ?? "—"}</td>
                <td className="px-2 py-1.5 text-left whitespace-nowrap">
                  <TeamLink teamID={s.teamID} year={s.year} league={leagueId} />
                </td>
                <td className="px-2 py-1.5 text-left whitespace-nowrap">{s.lgID}</td>
                <td className="px-2 py-1.5 text-right whitespace-nowrap">{s.G}</td>
                <td className="px-2 py-1.5 text-right whitespace-nowrap">{s.W}</td>
                <td className="px-2 py-1.5 text-right whitespace-nowrap">{s.L}</td>
                <td className="px-2 py-1.5 text-right whitespace-nowrap">{winPct(s.W, s.L)}</td>
                <td className="px-2 py-1.5 text-right whitespace-nowrap">{s.rank ?? "—"}</td>
                <td className="px-2 py-1.5 text-left whitespace-nowrap">{post ?? ""}</td>
                <td className="px-2 py-1.5 text-left whitespace-nowrap text-gray-600">{notes.join(" · ")}</td>
              </tr>
            ))}
            <tr className="bg-gray-100 font-semibold border-t-2 border-gray-800">
              <td className="px-2 py-1.5 text-right whitespace-nowrap">통산</td>
              <td className="px-2 py-1.5" />
              <td className="px-2 py-1.5 text-left whitespace-nowrap">{totals.seasons}시즌</td>
              <td className="px-2 py-1.5" />
              <td className="px-2 py-1.5 text-right whitespace-nowrap">{totals.G}</td>
              <td className="px-2 py-1.5 text-right whitespace-nowrap">{totals.W}</td>
              <td className="px-2 py-1.5 text-right whitespace-nowrap">{totals.L}</td>
              <td className="px-2 py-1.5 text-right whitespace-nowrap">{winPct(totals.W, totals.L)}</td>
              <td className="px-2 py-1.5" />
              <td className="px-2 py-1.5" />
              <td className="px-2 py-1.5" />
            </tr>
          </tbody>
        </table>
      </div>
    </section>
  );
}
