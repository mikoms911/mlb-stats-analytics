import Link from "next/link";
import { notFound } from "next/navigation";
import type { LeaderGroup, ValueFormat } from "@/lib/leaders";
import { formatAvg, formatCustom, formatIP, formatRate2 } from "@/lib/stats";
import { YearSelector } from "@/components/YearSelector";
import { getLeague, playerHref, type League, type LeagueId } from "@/lib/leagues";

// 리더보드 본문 — MLB(/leaders)와 KBO(/kbo/leaders)·NPB(/npb/leaders)가 같이 쓴다. 집계·규정은 리그 한 벌(lib/leagues.ts)의 리더 계층

export interface LeadersSearchParams {
  view?: string;
  group?: string;
  year?: string;
  lg?: string;
}

const GROUP_LABEL: Record<LeaderGroup, string> = { batting: "타격", pitching: "투구" };

/** 맨 앞에 둘 부문 (사용자 지표 WAR의 대표 출력 키) */
const LEAD_KEYS = new Set<string>(["warBat", "warPit"]);

function formatValue(value: number, format: ValueFormat) {
  switch (format) {
    case "avg":
      return formatAvg(value);
    case "rate2":
      return formatRate2(value);
    case "ip":
      return formatIP(value);
    case "pct":
    case "dec1":
      return formatCustom(value, format);
    default:
      return value.toLocaleString("ko-KR");
  }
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

function PillLink({ href, active, children }: { href: string; active: boolean; children: React.ReactNode }) {
  return (
    <Link
      href={href}
      className={`px-3 py-1 rounded text-sm border ${
        active
          ? "bg-blue-600 text-white border-blue-600"
          : "border-gray-300 text-gray-700 hover:bg-gray-100"
      }`}
    >
      {children}
    </Link>
  );
}

/**
 * 주소 파라미터 → 실제 보여 줄 선택(잘못된 값은 기본값으로). 화면과 메타데이터(제목·정규 주소)가 같이 쓴다.
 * 연도가 하나도 없으면 null.
 */
export function resolveLeadersSelection(league: League, sp: LeadersSearchParams) {
  const { leaders, basePath } = league;
  const years = leaders.getAvailableYears();
  if (years.length === 0) return null;
  const view: "season" | "career" = sp.view === "career" ? "career" : "season";
  const group: LeaderGroup = sp.group === "pitching" ? "pitching" : "batting";
  const requestedYear = sp.year ? Number(sp.year) : NaN;
  const year = years.includes(requestedYear) ? requestedYear : years[0];

  // 통산 기록은 한 선수의 커리어가 여러 리그에 걸치므로 리그를 나누지 않는다.
  const leagues = view === "season" && league.features.leagueFilter ? leaders.getSeasonLeagues(year) : [];
  const lgFilter = sp.lg && leagues.includes(sp.lg) ? sp.lg : null;
  const subtitle =
    view === "season"
      ? `${year}시즌 ${lgFilter ? (league.leagueLabels[lgFilter] ?? lgFilter) : league.features.leagueFilter ? "전체" : league.name} ${GROUP_LABEL[group]} 부문별 순위`
      : `통산 ${GROUP_LABEL[group]} 부문별 순위${league.features.leagueFilter ? " (리그 통합)" : ""}`;
  // 정규 주소: 기본 보기(최근 시즌·전체·타격)는 파라미터 없이, 그 밖은 화면 링크와 같은 순서의 파라미터로
  const isDefault = view === "season" && group === "batting" && year === years[0] && !lgFilter;
  const search = new URLSearchParams({ view, group });
  if (view === "season") {
    search.set("year", String(year));
    if (lgFilter) search.set("lg", lgFilter);
  }
  const canonicalPath = isDefault ? `${basePath}/leaders` : `${basePath}/leaders?${search.toString()}`;
  return { view, group, year, leagues, lgFilter, subtitle, canonicalPath };
}

export function LeadersView({ league: leagueId, sp }: { league: LeagueId; sp: LeadersSearchParams }) {
  const league = getLeague(leagueId);
  if (!league) notFound();
  const { leaders, basePath } = league;
  const years = leaders.getAvailableYears();
  if (years.length === 0) {
    return (
      <main className="w-full max-w-6xl mx-auto px-4 py-8">
        <h1 className="text-2xl font-bold text-gray-900 mb-1">{league.text.leadersTitle}</h1>
        <p className="text-gray-600">순위를 낼 시즌이 없습니다(리그 전체 기록이 있는 시즌 없음).</p>
      </main>
    );
  }
  // 위에서 연도가 없는 경우를 걸렀다
  const { view, group, year, leagues, lgFilter, subtitle } = resolveLeadersSelection(league, sp)!;

  /** 현재 선택을 유지한 채 일부만 바꾼 주소 */
  const href = (change: { view?: string; group?: LeaderGroup; year?: number; lg?: string | null }) => {
    const nextView = change.view ?? view;
    const search = new URLSearchParams({ view: nextView, group: change.group ?? group });
    if (nextView === "season") {
      search.set("year", String(change.year ?? year));
      const lg = change.lg === undefined ? lgFilter : change.lg;
      if (lg) search.set("lg", lg);
    }
    return `${basePath}/leaders?${search.toString()}`;
  };

  // 코어 부문 + 사용자 지표 부문(pipeline/metrics)
  // 대표 WAR(타격 warBat·투구 warPit)을 맨 앞 카드로 — 순서만 바꾸고 집계는 그대로
  const categories = [...leaders.getCategories(group)].sort(
    (a, b) => Number(LEAD_KEYS.has(b.key)) - Number(LEAD_KEYS.has(a.key)),
  );
  const note = league.qualificationNote[group][view];
  const coreNote = view === "season" && league.seasonLevel(year) === "core" ? league.text.leadersCoreNote?.(year) : null;
  const leagueLabel = (lg: string) => league.leagueLabels[lg] ?? lg;

  return (
    <main className="w-full max-w-6xl mx-auto px-4 py-8">
      <h1 className="text-2xl font-bold text-gray-900 mb-1">{league.text.leadersTitle}</h1>
      <p className="text-gray-600 mb-6">
        {subtitle}
      </p>

      <nav className="flex gap-2 mb-4 border-b border-gray-300">
        <TabLink href={href({ view: "season" })} active={view === "season"}>
          시즌
        </TabLink>
        <TabLink href={href({ view: "career" })} active={view === "career"}>
          통산
        </TabLink>
      </nav>

      <div className="mb-4 flex flex-wrap items-center gap-3">
        <div className="flex gap-1">
          {(["batting", "pitching"] as const).map((g) => (
            <PillLink key={g} href={href({ group: g })} active={group === g}>
              {GROUP_LABEL[g]}
            </PillLink>
          ))}
        </div>

        {view === "season" && (
          <>
            <YearSelector
              years={years}
              selected={year}
              basePath={`${basePath}/leaders`}
              paramName="year"
              extraParams={lgFilter ? { view: "season", group, lg: lgFilter } : { view: "season", group }}
            />
            {league.features.leagueFilter && (
              <div className="flex flex-wrap gap-1">
                <PillLink href={href({ lg: null })} active={lgFilter === null}>
                  전체
                </PillLink>
                {leagues.map((lg) => (
                  <PillLink key={lg} href={href({ lg })} active={lgFilter === lg}>
                    {leagueLabel(lg)}
                  </PillLink>
                ))}
              </div>
            )}
          </>
        )}
      </div>

      <p className="text-xs text-gray-500 mb-6">
        비율 부문 자격 — {note}. <span className="whitespace-nowrap">↓ 표시는 낮을수록 좋은 부문</span>
        {view === "career" && league.careerScopeNote && <> · {league.careerScopeNote}</>}
        {view === "season" && league.text.leadersSeasonNote && <> · {league.text.leadersSeasonNote}</>}
        {coreNote && (
          <>
            {" "}
            · <strong className="font-semibold text-amber-800">{coreNote.head}</strong>: {coreNote.body}
          </>
        )}
      </p>

      {/* 부문 칩: 누르면 그 카드로 건너간다. 모바일에서 카드가 길게 이어지므로 위에 고정 */}
      <nav
        aria-label="부문 바로가기"
        className="sticky top-0 z-20 -mx-4 px-4 py-2 mb-4 bg-white/95 backdrop-blur border-b border-gray-200 flex gap-1.5 overflow-x-auto"
      >
        {categories.map((c) => (
          <a
            key={c.key}
            href={`#cat-${c.key}`}
            className="shrink-0 px-2.5 py-1 rounded-full text-xs border border-gray-300 text-gray-700 hover:border-board hover:text-board whitespace-nowrap"
          >
            {c.label}
          </a>
        ))}
      </nav>

      <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-6">
        {categories.map((category) => {
          const entries =
            view === "season"
              ? leaders.getSeasonLeaders(group, year, category, 10, lgFilter ?? undefined)
              : leaders.getCareerLeaders(group, category);

          return (
            <section
              key={category.key}
              id={`cat-${category.key}`}
              className="border border-gray-300 rounded scroll-mt-16"
            >
              <h2 className="bg-gray-100 px-3 py-2 font-semibold text-gray-800 border-b border-gray-300 flex justify-between">
                <span>{category.label}</span>
                <span className="flex gap-2 items-center">
                  {category.customTitle && (
                    <span
                      className="text-xs font-normal text-violet-700 bg-violet-50 border border-violet-200 rounded px-1.5"
                      title={`사용자 지표: ${category.customTitle}`}
                    >
                      사용자
                    </span>
                  )}
                  {category.lowerIsBetter && (
                    <span className="text-gray-500 font-normal" title="낮을수록 좋은 부문">
                      ↓
                    </span>
                  )}
                </span>
              </h2>
              {entries.length === 0 && (
                <p className="px-3 py-2 text-sm text-gray-500">
                  {view === "season" && !leaders.isRankable(year, category.key)
                    ? "이 시즌은 이 부문 원본 기록이 모든 선수에게 있지 않아 순위를 내지 않습니다."
                    : "집계할 기록이 없습니다 (해당 부문 미기록 또는 규정 미달)."}
                </p>
              )}
              <ol className="divide-y divide-gray-200 tabular-nums">
                {entries.map((entry) => (
                  <li
                    key={entry.playerId}
                    className={`flex items-center justify-between px-3 py-2 text-sm ${
                      entry.rank === 1 ? "bg-amber-50" : ""
                    }`}
                  >
                    <span className="flex items-center gap-2 min-w-0">
                      <span className="text-gray-400 w-5 text-right shrink-0">
                        {entry.rank === 1 ? "🥇" : entry.rank}
                      </span>
                      <Link
                        href={playerHref(leagueId, entry.playerId)}
                        className={`text-blue-600 hover:underline truncate ${
                          entry.rank === 1 ? "font-bold" : ""
                        }`}
                      >
                        {entry.playerName}
                      </Link>
                      <span className="text-gray-500 shrink-0">{entry.team}</span>
                    </span>
                    <span className="font-semibold shrink-0 ml-2">
                      {formatValue(entry.value, category.format)}
                    </span>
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
