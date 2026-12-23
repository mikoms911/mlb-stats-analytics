import { playerMetadata } from "@/lib/seoPages";
import { PlayerView } from "@/components/views/PlayerView";
import type { Metadata } from "next";

// NPB 선수 페이지 (꺼져 있거나 없는 선수면 PlayerView가 404)
export async function generateMetadata({ params }: { params: Promise<{ id: string }> }): Promise<Metadata> {
  const { id } = await params;
  return playerMetadata("npb", id);
}

export default async function NpbPlayerPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return <PlayerView league="npb" playerID={id} splitYear={null} />;
}
