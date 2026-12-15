import Link from "next/link";
import { notFound } from "next/navigation";
import { getLeague, type LeagueId } from "@/lib/leagues";

// 구단 목록 — MLB(/teams)와 KBO(/kbo/teams)가 같이 쓴다. 현존 프랜차이즈만(해체 구단 페이지는 없다)
export function TeamsView({ league: leagueId }: { league: LeagueId }) {
  const league = getLeague(leagueId);
  if (!league) notFound();
  const { records, basePath } = league;
  const franchises = records
    .getActiveFranchises()
    .map((f) => ({ ...f, currentName: records.getFranchiseCurrentName(f.franchID) }))
    .sort((a, b) => a.currentName.localeCompare(b.currentName, "ko"));

  return (
    <main className="w-full max-w-3xl mx-auto px-4 py-8">
      <h1 className="text-2xl font-bold text-gray-900 mb-1">{leagueId === "kbo" ? "KBO 구단" : "팀"}</h1>
      <p className="text-gray-600 mb-6">
        {leagueId === "kbo"
          ? `현존 KBO ${franchises.length}개 구단의 연혁 — 옛 이름(OB·MBC·해태·빙그레·SK 등)은 같은 구단으로 묶었다`
          : "Lahman Baseball Database 기반 — 현존하는 MLB 30개 구단의 프랜차이즈 역사"}
      </p>
      <ul className="grid grid-cols-1 sm:grid-cols-2 gap-2">
        {franchises.map((f) => (
          <li key={f.franchID}>
            <Link
              href={`${basePath}/teams/${f.franchID}`}
              className="block px-3 py-2 border border-gray-200 rounded hover:bg-gray-50 text-blue-600 hover:underline"
            >
              {f.currentName}
            </Link>
          </li>
        ))}
      </ul>
    </main>
  );
}
