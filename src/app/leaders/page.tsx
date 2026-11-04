import Link from "next/link";
import {
  LEADER_CATEGORIES,
  getAvailableYears,
  getSeasonLeagues,
  getSeasonLeaders,
  getCareerLeaders,
} from "@/lib/leaders";
import { formatAvg } from "@/lib/stats";
import { YearSelector } from "@/components/YearSelector";

interface LeadersSearchParams {
  view?: string;
  year?: string;
  lg?: string;
}

function formatValue(value: number, isAvg: boolean) {
  return isAvg ? formatAvg(value) : String(value);
}

function TabLink({
  href,
  active,
  children,
}: {
  href: string;
  active: boolean;
  children: React.ReactNode;
}) {
  return (
    <Link
      href={href}
      className={`px-4 py-2 text-sm font-medium border-b-2 -mb-px ${
        active
          ? "border-blue-600 text-blue-600"
          : "border-transparent text-gray-600 hover:text-gray-900"
      }`}
    >
      {children}
    </Link>
  );
}

export default async function LeadersPage({
  searchParams,
}: {
  searchParams: Promise<LeadersSearchParams>;
}) {
  const sp = await searchParams;
  const years = getAvailableYears();
  const view = sp.view === "career" ? "career" : "season";
  const requestedYear = sp.year ? Number(sp.year) : NaN;
  const year = years.includes(requestedYear) ? requestedYear : years[0];

  // 통산 기록은 한 선수의 커리어가 여러 리그에 걸치므로 리그를 나누지 않는다.
  const leagues = view === "season" ? getSeasonLeagues(year) : [];
  const league = sp.lg && leagues.includes(sp.lg) ? sp.lg : null;

  const seasonHref = (params: { year?: number; lg?: string | null }) => {
    const search = new URLSearchParams({ view: "season" });
    search.set("year", String(params.year ?? year));
    const lg = params.lg === undefined ? league : params.lg;
    if (lg) search.set("lg", lg);
    return `/leaders?${search.toString()}`;
  };

  return (
    <main className="max-w-5xl mx-auto px-4 py-8">
      <h1 className="text-2xl font-bold text-gray-900 mb-1">리더보드</h1>
      <p className="text-gray-600 mb-6">
        {view === "season"
          ? `${year}시즌 ${league ?? "전체"} 부문별 순위`
          : "통산 부문별 순위 (리그 통합)"}
      </p>

      <nav className="flex gap-2 mb-4 border-b border-gray-300">
        <TabLink href={seasonHref({})} active={view === "season"}>
          시즌
        </TabLink>
        <TabLink href="/leaders?view=career" active={view === "career"}>
          통산
        </TabLink>
      </nav>

      {view === "season" && (
        <div className="mb-6 flex flex-wrap items-center gap-3">
          <YearSelector
            years={years}
            selected={year}
            basePath="/leaders"
            paramName="year"
            extraParams={league ? { view: "season", lg: league } : { view: "season" }}
          />
          <div className="flex flex-wrap gap-1">
            <Link
              href={seasonHref({ lg: null })}
              className={`px-3 py-1 rounded text-sm border ${
                league === null
                  ? "bg-blue-600 text-white border-blue-600"
                  : "border-gray-300 text-gray-700 hover:bg-gray-100"
              }`}
            >
              전체
            </Link>
            {leagues.map((lg) => (
              <Link
                key={lg}
                href={seasonHref({ lg })}
                className={`px-3 py-1 rounded text-sm border ${
                  league === lg
                    ? "bg-blue-600 text-white border-blue-600"
                    : "border-gray-300 text-gray-700 hover:bg-gray-100"
                }`}
              >
                {lg}
              </Link>
            ))}
          </div>
        </div>
      )}

      <div className="grid sm:grid-cols-2 gap-6">
        {LEADER_CATEGORIES.map((cat) => {
          const entries =
            view === "season"
              ? getSeasonLeaders(year, cat.key, 10, league ?? undefined)
              : getCareerLeaders(cat.key);

          return (
            <section key={cat.key} className="border border-gray-300 rounded">
              <h2 className="bg-gray-100 px-3 py-2 font-semibold text-gray-800 border-b border-gray-300">
                {cat.label}
              </h2>
              {entries.length === 0 && (
                <p className="px-3 py-2 text-sm text-gray-500">
                  이 시즌에는 집계할 기록이 없습니다 (해당 부문 미기록 또는 규정 타수 미달).
                </p>
              )}
              <ol className="divide-y divide-gray-200">
                {entries.map((entry) => (
                  <li
                    key={entry.playerId}
                    className={`flex items-center justify-between px-3 py-2 text-sm ${
                      entry.rank === 1 ? "bg-amber-50" : ""
                    }`}
                  >
                    <span className="flex items-center gap-2">
                      <span className="text-gray-400 w-5 text-right">
                        {entry.rank === 1 ? "🥇" : entry.rank}
                      </span>
                      <Link
                        href={`/players/${entry.playerId}`}
                        className={`text-blue-600 hover:underline ${
                          entry.rank === 1 ? "font-bold" : ""
                        }`}
                      >
                        {entry.playerName}
                      </Link>
                      <span className="text-gray-500">{entry.team}</span>
                    </span>
                    <span className="font-semibold">{formatValue(entry.value, cat.isAvg)}</span>
                  </li>
                ))}
              </ol>
            </section>
          );
        })}
      </div>
    </main>
  );
}
