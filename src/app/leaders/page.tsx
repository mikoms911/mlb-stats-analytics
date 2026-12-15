import { LeadersView, type LeadersSearchParams } from "@/components/views/LeadersView";

// MLB 리더보드. 본문은 KBO와 같이 쓰는 LeadersView
export default async function LeadersPage({ searchParams }: { searchParams: Promise<LeadersSearchParams> }) {
  return <LeadersView league="mlb" sp={await searchParams} />;
}
