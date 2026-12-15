import Link from "next/link";
import { requireLeague, type LeagueId } from "@/lib/leagues";

/** 선수 기록표의 팀 칸. 현존 구단이면 그 시즌 로스터로 연결하고, 해체 구단은 글자만 보여준다. */
export function TeamLink({ teamID, year, league = "mlb" }: { teamID: string; year: number; league?: LeagueId }) {
  const href = requireLeague(league).records.getTeamSeasonHref(teamID, year);
  if (!href) return <>{teamID}</>;
  return (
    <Link href={href} className="text-blue-600 hover:underline">
      {teamID}
    </Link>
  );
}
