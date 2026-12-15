import type { Metadata } from "next";
import { TeamsView } from "@/components/views/TeamsView";

export const metadata: Metadata = { title: "KBO 구단" };

// KBO 구단 목록 (로컬 열람판 전용 — 꺼져 있으면 404). 데이터가 실행 중에 생기므로 정적으로 굳히지 않는다
export const dynamic = "force-dynamic";

export default function KboTeamsPage() {
  return <TeamsView league="kbo" />;
}
