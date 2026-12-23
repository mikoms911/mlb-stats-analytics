import Link from "next/link";
import { notFound } from "next/navigation";
import type { Metadata } from "next";
import { pageMetadata } from "@/lib/seo";
import { PlayerSearch } from "@/components/PlayerSearch";
import { getLeague, getOtherLeagueRecords, isKboEnabled, npbPeerNames, playerHref } from "@/lib/leagues";
import { formatAvg, formatRate2 } from "@/lib/stats";

// NPB 기록실 첫 화면. 데이터가 실행 중에 생기거나 바뀌므로(수집·파이프라인) 빌드 때 고정하지 않는다
export const dynamic = "force-dynamic";

export function generateMetadata(): Metadata {
  return pageMetadata({
    title: "NPB 기록실",
    description: `일본프로야구(NPB) 1936년부터의 선수·구단 기록과 리더보드. ${npbPeerNames()}에서도 뛴 선수는 서로 연결한다.`,
    path: "/npb",
  });
}

/** 최근 시즌 부문 1위. 타이틀이 리그마다 따로라 센트럴·퍼시픽을 나란히 보인다 */
const HEADLINE: { group: "batting" | "pitching"; key: string; label: string; fmt?: (v: number) => string }[] = [
  { group: "batting", key: "BA", label: "타율", fmt: formatAvg },
  { group: "batting", key: "HR", label: "홈런" },
  { group: "batting", key: "RBI", label: "타점" },
  { group: "batting", key: "OPS", label: "OPS", fmt: formatAvg },
  { group: "pitching", key: "ERA", label: "평균자책점", fmt: formatRate2 },
  { group: "pitching", key: "W", label: "승" },
  { group: "pitching", key: "SO", label: "탈삼진" },
  { group: "pitching", key: "SV", label: "세이브" },
];

const LEAGUE_NAME = { mlb: "MLB", kbo: "KBO", npb: "NPB" } as const;

export default function NpbHome() {
  const league = getLeague("npb");
  if (!league) notFound();
  const { records, leaders } = league;
  const peers = npbPeerNames();

  const latest = leaders.getAvailableYears()[0];
  const lastData = records.getLatestSeasonYear();
  const firstData = Math.min(...records.getAllBattingStints().map((s) => s.year));
  const players = records.getAllPlayers();
  const seasons = records.getTeamSeasons();
  const franchises = records
    .getActiveFranchises()
    .map((f) => {
      const own = records.getFranchiseSeasons(f.franchID);
      return {
        ...f,
        name: records.getFranchiseCurrentName(f.franchID),
        lgID: own[own.length - 1]?.lgID ?? "",
        titles: own.filter((s) => s.wsWin).length,
      };
    })
    .sort((a, b) => a.lgID.localeCompare(b.lgID) || a.name.localeCompare(b.name, "ko"));
  const champions = seasons.filter((s) => s.wsWin).sort((a, b) => b.year - a.year);

  // 다른 리그에서도 뛴 선수 — 마지막 NPB 시즌이 최근인 순
  const lastSeason = new Map<string, number>();
  for (const s of [...records.getAllBattingStints(), ...records.getAllPitchingStints()]) {
    lastSeason.set(s.playerID, Math.max(lastSeason.get(s.playerID) ?? 0, s.year));
  }
  const crossed = players
    .map((p) => ({ ...p, others: getOtherLeagueRecords("npb", p.playerID) }))
    .filter((p) => p.others.length > 0)
    .sort((a, b) => (lastSeason.get(b.playerID) ?? 0) - (lastSeason.get(a.playerID) ?? 0) || a.fullName.localeCompare(b.fullName, "ko"));
  const crossedItem = (p: (typeof crossed)[number]) => (
    <li key={p.playerID} className="flex items-baseline gap-1.5 min-w-0">
      <Link href={playerHref("npb", p.playerID)} className="text-blue-600 hover:underline truncate">
        {p.fullName}
      </Link>
      {p.others.map((o) => (
        <Link
          key={o.league}
          href={playerHref(o.league, o.playerID)}
          className="text-xs text-gray-500 hover:text-board shrink-0"
          title={`${LEAGUE_NAME[o.league]} 기록`}
        >
          {LEAGUE_NAME[o.league]}
        </Link>
      ))}
    </li>
  );

  return (
    <main className="w-full max-w-4xl mx-auto px-4 py-10">
      <h1 className="text-3xl sm:text-4xl font-extrabold text-gray-900 tracking-tight">NPB 기록실</h1>
      <p className="text-gray-600 mt-2 mb-6">
        일본프로야구 1군 선수 {players.length.toLocaleString("ko-KR")}명의 기록 {firstData}–{lastData}. {peers} 기록실과 같은
        기록표·리더보드 규칙으로 보고, 다른 리그에서도 뛴 선수는 서로 오갈 수 있습니다. 한글·일본어·영문 이름으로 찾아보세요.
      </p>
      <div className="mb-8">
        <PlayerSearch />
      </div>

      {latest !== undefined && (
        <section className="mb-10">
          <div className="flex items-baseline justify-between mb-2">
            <h2 className="text-lg font-bold text-gray-900">{latest}시즌 부문 1위</h2>
            <Link href={`/npb/leaders?view=season&group=batting&year=${latest}`} className="text-sm text-blue-600 hover:underline">
              리더보드 전체 →
            </Link>
          </div>
          {league.text.leadersSeasonNote && <p className="text-xs text-gray-500 mb-3">{league.text.leadersSeasonNote}.</p>}
          <div className="space-y-4">
            {(["CL", "PL"] as const).map((lg) => (
              <div key={lg}>
                <h3 className="text-sm font-semibold text-gray-700 mb-1.5">{league.leagueLabels[lg]}리그</h3>
                <ul className="grid grid-cols-2 sm:grid-cols-4 gap-2">
                  {HEADLINE.map((h) => {
                    const category = leaders.getCategories(h.group).find((c) => c.key === h.key);
                    const top = category ? leaders.getSeasonLeaders(h.group, latest, category, 1, lg)[0] : undefined;
                    return (
                      <li key={h.key} className="border border-gray-200 rounded px-3 py-2">
                        <div className="text-xs text-gray-500">{h.label}</div>
                        {top ? (
                          <>
                            <div className="font-num text-2xl font-bold text-board tabular-nums">{h.fmt ? h.fmt(top.value) : top.value}</div>
                            <Link href={playerHref("npb", top.playerId)} className="text-sm text-blue-600 hover:underline">
                              {top.playerName}
                            </Link>{" "}
                            <span className="text-xs text-gray-500">{top.team}</span>
                          </>
                        ) : (
                          <div className="text-gray-400">—</div>
                        )}
                      </li>
                    );
                  })}
                </ul>
              </div>
            ))}
          </div>
        </section>
      )}

      <section className="mb-10">
        <div className="flex items-baseline justify-between mb-2">
          <h2 className="text-lg font-bold text-gray-900">구단</h2>
          <Link href="/npb/teams" className="text-sm text-blue-600 hover:underline">
            구단 목록 →
          </Link>
        </div>
        <div className="grid sm:grid-cols-2 gap-4">
          {(["CL", "PL"] as const).map((lg) => (
            <div key={lg}>
              <h3 className="text-sm font-semibold text-gray-700 mb-1.5">{league.leagueLabels[lg]}리그</h3>
              <ul className="space-y-1">
                {franchises
                  .filter((f) => f.lgID === lg)
                  .map((f) => (
                    <li key={f.franchID} className="flex items-baseline justify-between border-b border-gray-100 pb-1 text-sm">
                      <Link href={`/npb/teams/${f.franchID}`} className="text-blue-600 hover:underline">
                        {f.name}
                      </Link>
                      <span className="text-xs text-gray-500">일본시리즈 우승 {f.titles}회</span>
                    </li>
                  ))}
              </ul>
            </div>
          ))}
        </div>
      </section>

      <section className="mb-10">
        <h2 className="text-lg font-bold text-gray-900 mb-2">역대 일본시리즈 우승</h2>
        <ul className="grid grid-cols-2 sm:grid-cols-4 gap-x-4 gap-y-1 text-sm">
          {champions.slice(0, 12).map((s) => (
            <li key={s.year}>
              <span className="font-num text-gray-500 tabular-nums mr-1.5">{s.year}</span>
              <Link href={`/npb/teams/${s.franchID}?rosterYear=${s.year}#roster`} className="text-blue-600 hover:underline">
                {s.teamID}
              </Link>
            </li>
          ))}
        </ul>
        {champions.length > 12 && (
          <details className="mt-2 text-sm">
            <summary className="cursor-pointer text-blue-600">1950년까지 나머지 {champions.length - 12}번</summary>
            <ul className="mt-2 grid grid-cols-2 sm:grid-cols-4 gap-x-4 gap-y-1">
              {champions.slice(12).map((s) => (
                <li key={s.year}>
                  <span className="font-num text-gray-500 tabular-nums mr-1.5">{s.year}</span>
                  {s.teamID}
                </li>
              ))}
            </ul>
          </details>
        )}
      </section>

      <section className="mb-10" id="crossed">
        <h2 className="text-lg font-bold text-gray-900 mb-1">
          {peers}에서도 뛴 선수 ({crossed.length.toLocaleString("ko-KR")}명)
        </h2>
        <p className="text-xs text-gray-500 mb-3">
          Wikidata의 공식 선수 ID(NPB ↔ Baseball-Reference{isKboEnabled() ? " ↔ KBO" : ""})로 이었다. 최근에 NPB에서 뛴 순.
        </p>
        <ul className="grid grid-cols-2 sm:grid-cols-3 gap-x-4 gap-y-1 text-sm">{crossed.slice(0, 60).map(crossedItem)}</ul>
        {crossed.length > 60 && (
          <details className="mt-2 text-sm">
            <summary className="cursor-pointer text-blue-600">나머지 {(crossed.length - 60).toLocaleString("ko-KR")}명</summary>
            <ul className="mt-2 grid grid-cols-2 sm:grid-cols-3 gap-x-4 gap-y-1">{crossed.slice(60).map(crossedItem)}</ul>
          </details>
        )}
      </section>

      <section className="text-xs text-gray-600 space-y-1 border-t border-gray-200 pt-4">
        <p>
          기록 출처:{" "}
          <a className="underline" href="https://ja.wikipedia.org/">
            일본어 위키백과
          </a>{" "}
          선수 문서의 연도별 성적표와 연도별 순위표(
          <a className="underline" href="https://creativecommons.org/licenses/by-sa/4.0/deed.ko">
            CC BY-SA 4.0
          </a>
          ). 이 기록실의 표와 계산값도 같은 조건을 따른다. 선수마다 옮겨 온 문서의 판을 선수 페이지에 적어 둔다.
        </p>
        <p>
          <Link href="/glossary#npb" className="text-blue-600 hover:underline">
            NPB 기록 안내(규정·표기·한계)
          </Link>
        </p>
      </section>
    </main>
  );
}
