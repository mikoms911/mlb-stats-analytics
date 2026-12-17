import type { Metadata } from "next";
import { LeadersView, resolveLeadersSelection, type LeadersSearchParams } from "@/components/views/LeadersView";
import { getLeague } from "@/lib/leagues";
import { pageMetadata } from "@/lib/seo";

const BATTING_EXAMPLES = "타율·홈런·타점·OPS";
const PITCHING_EXAMPLES = "평균자책점·승·세이브·삼진";

// 제목·정규 주소는 화면과 같은 선택 해석(resolveLeadersSelection)으로 — 잘못된 파라미터는 기본 보기의 주소로 모인다
export async function generateMetadata({ searchParams }: { searchParams: Promise<LeadersSearchParams> }): Promise<Metadata> {
  const league = getLeague("kbo");
  const sel = league ? resolveLeadersSelection(league, await searchParams) : null;
  if (!league || !sel) return { title: "KBO 리더보드" };
  return pageMetadata({
    title: `KBO 리더보드 — ${sel.subtitle}`,
    description: `${sel.subtitle}: ${sel.group === "pitching" ? PITCHING_EXAMPLES : BATTING_EXAMPLES} 등 부문별 상위 10명(비율 부문은 규정타석·규정이닝을 채운 선수만).`,
    path: sel.canonicalPath,
  });
}

// KBO 리더보드 (로컬 열람판 전용 — 꺼져 있으면 404)
export default async function KboLeadersPage({ searchParams }: { searchParams: Promise<LeadersSearchParams> }) {
  return <LeadersView league="kbo" sp={await searchParams} />;
}
