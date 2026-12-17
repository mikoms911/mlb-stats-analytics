import type { Metadata } from "next";
import { TeamView } from "@/components/views/TeamView";
import { teamMetadata } from "@/lib/seoPages";

export async function generateMetadata({ params }: { params: Promise<{ franchID: string }> }): Promise<Metadata> {
  return teamMetadata("mlb", (await params).franchID);
}

// MLB 구단 페이지. 본문은 KBO와 같이 쓰는 TeamView
export default async function TeamPage({
  params,
  searchParams,
}: {
  params: Promise<{ franchID: string }>;
  searchParams: Promise<{ rosterYear?: string }>;
}) {
  const { franchID } = await params;
  return <TeamView league="mlb" franchID={franchID} rosterYear={Number((await searchParams).rosterYear)} />;
}
