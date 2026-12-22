import { notFound } from "next/navigation";
import Link from "next/link";
import { computeTeamCareerTotals } from "@/lib/teamStats";
import { formatAvg } from "@/lib/stats";
import { TeamStatsTable, type TeamSeasonExtras } from "@/components/TeamStatsTable";
import { TeamSeasonInfo } from "@/components/TeamSeasonInfo";
import { teamPostseasonResult } from "@/lib/postseason";
import { RosterTable } from "@/components/RosterTable";
import { YearSelector } from "@/components/YearSelector";
import { getLeague, type LeagueId } from "@/lib/leagues";
import { JsonLd } from "@/components/JsonLd";
import { teamJsonLd } from "@/lib/seoPages";

// 구단 페이지 — MLB(/teams/[franchID])와 KBO(/kbo/teams/[franchID])가 같이 쓴다
export function TeamView({
  league: leagueId,
  franchID,
  rosterYear,
}: {
  league: LeagueId;
  franchID: string;
  rosterYear: number;
}) {
  const league = getLeague(leagueId);
  if (!league) notFound();
  const { records, basePath } = league;

  if (!records.getActiveFranchise(franchID)) notFound();

  const seasons = records.getFranchiseSeasons(franchID);
  const currentName = records.getFranchiseCurrentName(franchID);
  // 통산 승패는 팀 성적을 믿을 수 있는 시즌만 (KBO 일부 시즌 제외)
  const counted = seasons.filter((s) => s.complete);
  const totals = computeTeamCareerTotals(counted);
  const ties = counted.reduce((acc, s) => acc + (s.T ?? 0), 0);
  const firstYear = seasons[0]?.year;
  const lastYear = seasons[seasons.length - 1]?.year;

  const rosterSeason =
    seasons.find((s) => s.year === rosterYear) ?? seasons[seasons.length - 1];
  const roster = rosterSeason
    ? records.getTeamYearBattingSeasons(rosterSeason.teamID, rosterSeason.year)
    : [];

  // 시즌별 포스트시즌 결과·감독 (Lahman SeriesPost·Managers — 파일이 없는 리그(KBO)는 빈 값이라 칸도 안 보인다)
  const extras = new Map<number, TeamSeasonExtras>(
    seasons.map((s) => [
      s.year,
      {
        post: teamPostseasonResult(s.teamID, records.getTeamYearPostseason(s.teamID, s.year)),
        managers: records.getTeamYearManagers(s.teamID, s.year).map((m) => ({
          playerID: m.playerID,
          name: records.getPlayerBio(m.playerID)?.fullName ?? m.playerID,
          W: m.W,
          L: m.L,
        })),
      },
    ]),
  );

  return (
    <main className="w-full max-w-5xl mx-auto px-4 py-8">
      <JsonLd data={teamJsonLd(leagueId, franchID)} />
      <header className="border-b border-gray-300 pb-4 mb-6">
        <h1 className="text-3xl font-bold text-gray-900">{currentName}</h1>
        <p className="text-gray-600 mt-1">
          {firstYear}–{lastYear} · 통산 {totals.W}승 {totals.L}패{league.features.ties && ties > 0 ? ` ${ties}무` : ""} (
          {formatAvg(totals.winPct)})
          {counted.length < seasons.length && (
            <span className="text-gray-500 text-sm">
              {" "}
              — 리그 전체 기록이 있는 {counted[0]?.year ?? "?"}년 이후 시즌 기준
            </span>
          )}
        </p>
      </header>

      <section>
        <div className="flex items-baseline justify-between mb-3">
          <h2 className="text-xl font-bold text-gray-900">시즌별 팀 성적</h2>
          <Link href={leagueId === "kbo" ? "/glossary#kbo" : "/glossary#team"} className="text-sm text-blue-600 hover:underline">
            용어 설명 보기
          </Link>
        </div>
        <TeamStatsTable seasons={seasons} league={leagueId} extras={extras} />
        {leagueId === "kbo" && (
          <p className="text-xs text-gray-500 mt-2">
            승·패·무·순위는 MyKBO 구단 시즌 기록(2014년~)이다. 그 전 시즌은 &lsquo;—&rsquo;(보강 시즌은 경기 수만 공식 기록).
            득점·실점은 원본이 이적 선수의 한 해를 한 팀에 몰아 실어 팀별로 더할 수 없어 내지 않는다.
          </p>
        )}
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
                basePath={`${basePath}/teams/${franchID}`}
                paramName="rosterYear"
              />
            </div>
            <TeamSeasonInfo league={leagueId} teamID={rosterSeason.teamID} year={rosterSeason.year} />
            <p className="text-gray-600 text-sm mb-3">
              {rosterSeason.year}년 {leagueId === "kbo" ? rosterSeason.name : rosterSeason.teamID} 타격 기록 (타수 많은 순)
              {league.seasonLevel(rosterSeason.year) === "partial" && " — 이 시즌은 데이터에 있는 선수만"}
              {/* KBO 원본은 이적 시즌을 마지막 팀 한 행으로 싣는다(pipeline/kbo.py) */}
              {leagueId === "kbo" && " · 시즌 중 이적한 선수는 그해 마지막 팀에만 보입니다"}
            </p>
            <RosterTable seasons={roster} league={leagueId} />
          </>
        ) : (
          <p className="text-gray-500 text-sm">시즌 기록이 없습니다.</p>
        )}
      </section>
    </main>
  );
}
