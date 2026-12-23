import type { Metadata } from "next";
import { TeamView } from "@/components/views/TeamView";
import { teamMetadata } from "@/lib/seoPages";

export async function generateMetadata({ params }: { params: Promise<{ franchID: string }> }): Promise<Metadata> {
  return teamMetadata("npb", (await params).franchID);
}

// NPB 구단 페이지 (꺼져 있으면 404)
export default async function NpbTeamPage({
  params,
  searchParams,
}: {
  params: Promise<{ franchID: string }>;
  searchParams: Promise<{ rosterYear?: string }>;
}) {
  const { franchID } = await params;
  return <TeamView league="npb" franchID={franchID} rosterYear={Number((await searchParams).rosterYear)} />;
}
