import type { Metadata } from "next";
import { LeadersView, type LeadersSearchParams } from "@/components/views/LeadersView";

export const metadata: Metadata = { title: "KBO 리더보드" };

// KBO 리더보드 (로컬 열람판 전용 — 꺼져 있으면 404)
export default async function KboLeadersPage({ searchParams }: { searchParams: Promise<LeadersSearchParams> }) {
  return <LeadersView league="kbo" sp={await searchParams} />;
}
