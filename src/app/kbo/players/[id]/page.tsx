import { playerMetadata } from "@/lib/seoPages";
import { PlayerView } from "@/components/views/PlayerView";
import type { Metadata } from "next";

// KBO 선수 페이지 (로컬 열람판 전용 — 공개판·데이터 없음이면 PlayerView가 404)
export async function generateMetadata({ params }: { params: Promise<{ id: string }> }): Promise<Metadata> {
  const { id } = await params;
  return playerMetadata("kbo", id);
}

export default async function KboPlayerPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return <PlayerView league="kbo" playerID={id} splitYear={null} />;
}
