import Link from "next/link";
import { notFound } from "next/navigation";
import type { Metadata } from "next";
import { pageMetadata } from "@/lib/seo";
import { PlayerSearch } from "@/components/PlayerSearch";
import { getLeague, getMlbPlayerForKbo, playerHref } from "@/lib/leagues";
import { formatAvg, formatRate2 } from "@/lib/stats";

// KBO 기록실 첫 화면. 데이터가 실행 중에 생기거나 바뀌므로(수집·파이프라인) 빌드 때 고정하지 않는다
export const dynamic = "force-dynamic";

export const metadata: Metadata = pageMetadata({
  title: "KBO 기록실",
  description: "KBO 리그 선수·구단 기록과 리더보드. MLB 기록실과 같은 화면 규칙으로 보고, 두 리그를 모두 뛴 선수는 서로 연결한다.",
  path: "/kbo",
});

/** 최근 시즌 부문 1위 카드 */
const HEADLINE: { group: "batting" | "pitching"; key: string; label: string; fmt?: (v: number) => string }[] = [
  { group: "batting", key: "BA", label: "타율", fmt: formatAvg },
  { group: "batting", key: "HR", label: "홈런" },
  { group: "batting", key: "RBI", label: "타점" },
  { group: "batting", key: "OPS", label: "OPS", fmt: formatAvg },
  { group: "pitching", key: "ERA", label: "평균자책점", fmt: formatRate2 },
  { group: "pitching", key: "W", label: "승" },
  { group: "pitching", key: "SV", label: "세이브" },
  { group: "pitching", key: "HLD", label: "홀드" },
];

export default function KboHome() {
  const league = getLeague("kbo");
  if (!league) notFound();
  const { records, leaders } = league;

  const latest = leaders.getAvailableYears()[0];
  const first = league.firstCompleteSeason;
  const firstCore = league.firstCoreSeason;
  const firstData = Math.min(...records.getAllBattingStints().map((s) => s.year));
  const players = records.getAllPlayers();
  const franchises = records
    .getActiveFranchises()
    .map((f) => ({ ...f, name: records.getFranchiseCurrentName(f.franchID) }))
    .sort((a, b) => a.name.localeCompare(b.name, "ko"));

  // MLB와 KBO를 모두 뛴 선수 (pipeline/kbo.py 연결) — 마지막 KBO 시즌이 최근인 순
  const lastSeason = new Map<string, number>();
  for (const s of [...records.getAllBattingStints(), ...records.getAllPitchingStints()]) {
    lastSeason.set(s.playerID, Math.max(lastSeason.get(s.playerID) ?? 0, s.year));
  }
  const crossed = players
    .filter((p) => getMlbPlayerForKbo(p.playerID))
    .sort((a, b) => (lastSeason.get(b.playerID) ?? 0) - (lastSeason.get(a.playerID) ?? 0) || a.fullName.localeCompare(b.fullName, "ko"));

  return (
    <main className="w-full max-w-4xl mx-auto px-4 py-10">
      <h1 className="text-3xl sm:text-4xl font-extrabold text-gray-900 tracking-tight">KBO 기록실</h1>
      <p className="text-gray-600 mt-2 mb-6">
        KBO 리그 선수 기록 {firstData}–{records.getLatestSeasonYear()}. MLB 기록실과 같은 기록표·리더보드 규칙으로 보고, 두
        리그를 모두 뛴 선수는 서로 오갈 수 있습니다. 한글·로마자 이름으로 찾아보세요.
      </p>
      <div className="mb-8">
        <PlayerSearch />
      </div>

      {latest !== undefined && (
        <section className="mb-10">
          <div className="flex items-baseline justify-between mb-2">
            <h2 className="text-lg font-bold text-gray-900">{latest}시즌 부문 1위</h2>
            <Link href={`/kbo/leaders?view=season&group=batting&year=${latest}`} className="text-sm text-blue-600 hover:underline">
              리더보드 전체 →
            </Link>
          </div>
          <ul className="grid grid-cols-2 sm:grid-cols-4 gap-2">
            {HEADLINE.map((h) => {
              const category = leaders.getCategories(h.group).find((c) => c.key === h.key);
              const top = category ? leaders.getSeasonLeaders(h.group, latest, category, 1)[0] : undefined;
              return (
                <li key={h.key} className="border border-gray-200 rounded px-3 py-2">
                  <div className="text-xs text-gray-500">{h.label}</div>
                  {top ? (
                    <>
                      <div className="font-num text-2xl font-bold text-board tabular-nums">
                        {h.fmt ? h.fmt(top.value) : top.value}
                      </div>
                      <Link href={playerHref("kbo", top.playerId)} className="text-sm text-blue-600 hover:underline">
                        {top.playerName}
                      </Link>
                    </>
                  ) : (
                    <div className="text-gray-400">—</div>
                  )}
                </li>
              );
            })}
          </ul>
        </section>
      )}

      <section className="mb-10">
        <div className="flex items-baseline justify-between mb-2">
          <h2 className="text-lg font-bold text-gray-900">구단</h2>
          <Link href="/kbo/teams" className="text-sm text-blue-600 hover:underline">
            구단 목록 →
          </Link>
        </div>
        <ul className="flex flex-wrap gap-2">
          {franchises.map((f) => (
            <li key={f.franchID}>
              <Link href={`/kbo/teams/${f.franchID}`} className="block px-3 py-1.5 border border-gray-200 rounded text-sm text-blue-600 hover:bg-gray-50">
                {f.name}
              </Link>
            </li>
          ))}
        </ul>
      </section>

      <section className="mb-10" id="mlb-kbo">
        <h2 className="text-lg font-bold text-gray-900 mb-1">MLB와 KBO를 모두 뛴 선수 ({crossed.length.toLocaleString("ko-KR")}명)</h2>
        <p className="text-xs text-gray-500 mb-3">
          Wikidata(KBO 선수 ID ↔ Baseball-Reference ID)로 맞추고, 없으면 생년월일과 성이 같은 선수를 이었다. 최근에 KBO에서 뛴 순.
        </p>
        <ul className="grid grid-cols-2 sm:grid-cols-3 gap-x-4 gap-y-1 text-sm">
          {crossed.slice(0, 60).map((p) => (
            <li key={p.playerID} className="flex items-baseline gap-1.5 min-w-0">
              <Link href={playerHref("kbo", p.playerID)} className="text-blue-600 hover:underline truncate">
                {p.fullName}
              </Link>
              <Link
                href={playerHref("mlb", getMlbPlayerForKbo(p.playerID)!)}
                className="text-xs text-gray-500 hover:text-board shrink-0"
                title="MLB 기록"
              >
                MLB
              </Link>
            </li>
          ))}
        </ul>
        {crossed.length > 60 && (
          <details className="mt-2 text-sm">
            <summary className="cursor-pointer text-blue-600">나머지 {crossed.length - 60}명</summary>
            <ul className="mt-2 grid grid-cols-2 sm:grid-cols-3 gap-x-4 gap-y-1">
              {crossed.slice(60).map((p) => (
                <li key={p.playerID} className="truncate">
                  <Link href={playerHref("kbo", p.playerID)} className="text-blue-600 hover:underline">
                    {p.fullName}
                  </Link>
                </li>
              ))}
            </ul>
          </details>
        )}
      </section>

      <section className="text-xs text-gray-600 space-y-1 border-t border-gray-200 pt-4">
        <p>
          기록 출처: <a className="underline" href="https://mykbostats.com">MyKBO Stats</a> 선수 페이지(개인·비상업 열람 —
          재배포 금지)와 2000–2013 보강용{" "}
          <a className="underline" href="https://huggingface.co/datasets/juhonov/KBOresearch">KBO 기록실 수집본</a>(라이선스 없음).
          이 화면은 로컬 열람판에만 있다.
        </p>
        {firstCore !== null && (
          <p>
            리그 전체 선수가 있는 시즌은 {firstCore}년부터다.{" "}
            {first !== null && first > firstCore && (
              <>
                {firstCore}–{first - 1}년은 보강 시즌이라 원본에 없는 칸(타격 볼넷·삼진·도루, 투구 선발·완투 등)의 부문과 OPS+·wOBA·wRC+는
                순위를 내지 않는다.{" "}
              </>
            )}
            그 전 시즌은 {firstCore}년 이후에도 뛴 선수의 기록만 있어 리더보드·리그 1위 표시·리그 평균 기준 지표를 내지 않는다.
          </p>
        )}
        <p>
          <Link href="/glossary#kbo" className="text-blue-600 hover:underline">
            KBO 기록 안내(규정·표기·한계)
          </Link>
        </p>
      </section>
    </main>
  );
}
