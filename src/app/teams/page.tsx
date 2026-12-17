import type { Metadata } from "next";
import { TeamsView } from "@/components/views/TeamsView";
import { pageMetadata } from "@/lib/seo";

export const metadata: Metadata = pageMetadata({
  title: "MLB 구단",
  description: "현존 MLB 30개 구단의 시즌별 승패·순위와 연도별 로스터. 프랜차이즈 단위라 옛 이름·옛 연고지 시절 기록까지 이어 본다.",
  path: "/teams",
});

// MLB 구단 목록. 본문은 KBO와 같이 쓰는 TeamsView
export default function TeamsPage() {
  return <TeamsView league="mlb" />;
}
