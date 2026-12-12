import { notFound } from "next/navigation";
import Link from "next/link";
import {
  getActiveFranchise,
  getFranchiseSeasons,
  getFranchiseCurrentName,
  getTeamYearBattingSeasons,
} from "@/lib/lahman";
import { computeTeamCareerTotals } from "@/lib/teamStats";
import { formatAvg } from "@/lib/stats";
import { TeamStatsTable } from "@/components/TeamStatsTable";
import { RosterTable } from "@/components/RosterTable";
import { YearSelector } from "@/components/YearSelector";

export default async function TeamPage({
  params,
  searchParams,
}: {
  params: Promise<{ franchID: string }>;
  searchParams: Promise<{ rosterYear?: string }>;
}) {
  const { franchID } = await params;

  if (!getActiveFranchise(franchID)) notFound();

  const seasons = getFranchiseSeasons(franchID);
  const currentName = getFranchiseCurrentName(franchID);
  const totals = computeTeamCareerTotals(seasons);
  const firstYear = seasons[0]?.year;
  const lastYear = seasons[seasons.length - 1]?.year;

  const requestedYear = Number((await searchParams).rosterYear);
  const rosterSeason =
    seasons.find((s) => s.year === requestedYear) ?? seasons[seasons.length - 1];
  const roster = rosterSeason
    ? getTeamYearBattingSeasons(rosterSeason.teamID, rosterSeason.year)
    : [];

  return (
    <main className="w-full max-w-5xl mx-auto px-4 py-8">
      <header className="border-b border-gray-300 pb-4 mb-6">
        <h1 className="text-3xl font-bold text-gray-900">{currentName}</h1>
        <p className="text-gray-600 mt-1">
          {firstYear}–{lastYear} · 통산 {totals.W}승 {totals.L}패 ({formatAvg(totals.winPct)})
        </p>
      </header>

      <section>
        <div className="flex items-baseline justify-between mb-3">
          <h2 className="text-xl font-bold text-gray-900">시즌별 팀 성적</h2>
          <Link href="/glossary#team" className="text-sm text-blue-600 hover:underline">
            용어 설명 보기
          </Link>
        </div>
        <TeamStatsTable seasons={seasons} />
      </section>

      {/* 선수 기록표의 팀 링크가 #roster 로 이 위치를 연다 */}
      <section id="roster" className="mt-10 scroll-mt-4">
        <h2 className="text-xl font-bold text-gray-900 mb-3">로스터</h2>
        {rosterSeason ? (
          <>
            <div className="mb-4">
              <YearSelector
                years={seasons.map((s) => s.year)}
                selected={rosterSeason.year}
                basePath={`/teams/${franchID}`}
                paramName="rosterYear"
              />
            </div>
            <p className="text-gray-600 text-sm mb-3">
              {rosterSeason.year}년 {rosterSeason.teamID} 타격 기록 (타수 많은 순)
            </p>
            <RosterTable seasons={roster} />
          </>
        ) : (
          <p className="text-gray-500 text-sm">시즌 기록이 없습니다.</p>
        )}
      </section>
    </main>
  );
}
