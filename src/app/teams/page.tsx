import { TeamsView } from "@/components/views/TeamsView";

// MLB 구단 목록. 본문은 KBO와 같이 쓰는 TeamsView
export default function TeamsPage() {
  return <TeamsView league="mlb" />;
}
