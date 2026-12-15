import { TeamView } from "@/components/views/TeamView";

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
