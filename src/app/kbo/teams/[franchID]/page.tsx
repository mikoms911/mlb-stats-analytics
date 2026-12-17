import type { Metadata } from "next";
import { TeamView } from "@/components/views/TeamView";
import { teamMetadata } from "@/lib/seoPages";

export async function generateMetadata({ params }: { params: Promise<{ franchID: string }> }): Promise<Metadata> {
  return teamMetadata("kbo", (await params).franchID);
}

// KBO 구단 페이지 (로컬 열람판 전용 — 꺼져 있으면 404)
export default async function KboTeamPage({
  params,
  searchParams,
}: {
  params: Promise<{ franchID: string }>;
  searchParams: Promise<{ rosterYear?: string }>;
}) {
  const { franchID } = await params;
  return <TeamView league="kbo" franchID={franchID} rosterYear={Number((await searchParams).rosterYear)} />;
}
