import { getPlayerBio } from "@/lib/lahman";
import { PlayerView } from "@/components/views/PlayerView";
import type { Metadata } from "next";

// MLB 선수 페이지. 본문은 KBO와 같이 쓰는 PlayerView
export async function generateMetadata({ params }: { params: Promise<{ id: string }> }): Promise<Metadata> {
  const { id } = await params;
  const bio = getPlayerBio(id);
  return bio ? { title: bio.fullName } : {};
}

export default async function PlayerPage({
  params,
  searchParams,
}: {
  params: Promise<{ id: string }>;
  searchParams: Promise<{ splitYear?: string }>;
}) {
  const { id } = await params;
  // 스플릿 연도 (없거나 잘못되면 통산 — SplitsTable이 기록 있는 해인지 다시 본다)
  const splitYearParam = Number((await searchParams).splitYear);
  const splitYear = Number.isInteger(splitYearParam) ? splitYearParam : null;
  return <PlayerView league="mlb" playerID={id} splitYear={splitYear} />;
}
