import Link from "next/link";
import { getTeamSeasonHref } from "@/lib/lahman";

/** 선수 기록표의 팀 칸. 현존 구단이면 그 시즌 로스터로 연결하고, 해체 구단은 글자만 보여준다. */
export function TeamLink({ teamID, year }: { teamID: string; year: number }) {
  const href = getTeamSeasonHref(teamID, year);
  if (!href) return <>{teamID}</>;
  return (
    <Link href={href} className="text-blue-600 hover:underline">
      {teamID}
    </Link>
  );
}
