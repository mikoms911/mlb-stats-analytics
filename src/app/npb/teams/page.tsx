import type { Metadata } from "next";
import { pageMetadata } from "@/lib/seo";
import { TeamsView } from "@/components/views/TeamsView";

export const metadata: Metadata = pageMetadata({
  title: "NPB 구단",
  description: "일본프로야구 구단별 시즌 승패·순위·우승과 연도별 로스터.",
  path: "/npb/teams",
});

// NPB 구단 목록 (꺼져 있으면 404). 데이터가 실행 중에 생기므로 정적으로 굳히지 않는다
export const dynamic = "force-dynamic";

export default function NpbTeamsPage() {
  return <TeamsView league="npb" />;
}
