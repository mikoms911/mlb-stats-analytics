import Link from "next/link";
import { PlayerSearch } from "@/components/PlayerSearch";
import { HomeDiscovery } from "@/components/HomeDiscovery";
import { getAnalysisTopics, getHeadlineStat, formatAnalysisValue } from "@/lib/analysis";
import { SITE_NAME } from "@/lib/site";
import { enabledRecordRooms, npbPeerNames } from "@/lib/leagues";
import { pageMetadata, SITE_DESCRIPTION } from "@/lib/seo";
import type { Metadata } from "next";

// 분석 결과(파이프라인 출력)를 보여 주므로 빌드 때 고정하지 않는다 (analysis 페이지와 같은 이유)
export const dynamic = "force-dynamic";

export const metadata: Metadata = {
  ...pageMetadata({ title: SITE_NAME, description: SITE_DESCRIPTION, path: "/" }),
  title: { absolute: `${SITE_NAME} — MLB·니그로리그 기록과 세이버메트릭스 분석` },
};

const SECTIONS = [
  { href: "/leaders", title: "리더보드", desc: "시즌·통산 부문별 순위" },
  { href: "/teams", title: "팀", desc: "프랜차이즈·시즌·로스터" },
  { href: "/analysis", title: "분석", desc: "질문 하나, 기록으로 답한 표" },
  { href: "/glossary", title: "용어집", desc: "약어·지표 정의·표기" },
] as const;

/** 다른 리그 기록실 안내 — 데이터가 있는 판에서만 보인다(enabledRecordRooms) */
const roomTexts = (): Record<string, { title: string; desc: string }> => ({
  kbo: { title: "KBO 기록실", desc: "KBO 리그 선수·구단 기록과 리더보드 · MLB와 KBO를 모두 뛴 선수는 서로 연결" },
  npb: { title: "NPB 기록실", desc: `일본프로야구 1936년부터의 선수·구단 기록과 리더보드 · ${npbPeerNames()} 선수와 서로 연결` },
});

export default function Home() {
  const rooms = enabledRecordRooms();
  const ROOM = roomTexts();
  // 주제마다 대표 분석 하나(그 주제의 첫 분석)와 대표 수치 하나. 전체 목록은 /analysis
  const topics = getAnalysisTopics();
  const total = topics.reduce((n, t) => n + t.analyses.length, 0);
  const analyses = topics.flatMap(({ topic, analyses: list }) => {
    const a = list[0];
    const stat = getHeadlineStat(a);
    return stat ? [{ ...a, topic, stat, more: list.length - 1 }] : [];
  });

  return (
    <main className="w-full max-w-3xl mx-auto px-4 py-10 sm:py-14">
      <h1 className="text-3xl sm:text-4xl font-extrabold text-gray-900 tracking-tight">{SITE_NAME}</h1>
      <p className="text-gray-600 mt-2 mb-6">
        1871년부터 2025년까지 MLB·니그로리그의 실제 기록. 선수 이름으로 찾아보세요.
      </p>

      <div className="mb-8">
        <PlayerSearch />
      </div>

      {rooms.length > 0 && (
        <div className="mb-8 grid gap-3 sm:grid-cols-2">
          {rooms.map((r) => (
            <Link
              key={r.id}
              href={r.href}
              className="flex items-center justify-between gap-3 rounded border border-board/30 bg-board/5 px-4 py-3 hover:bg-board/10"
            >
              <span>
                <span className="block font-bold text-board">{ROOM[r.id].title}</span>
                <span className="block text-xs text-gray-600">{ROOM[r.id].desc}</span>
              </span>
              <span aria-hidden className="text-board">→</span>
            </Link>
          ))}
        </div>
      )}

      {analyses.length > 0 && (
        <section className="mb-10">
          <div className="flex items-baseline justify-between mb-2">
            <h2 className="text-lg font-bold text-gray-900">분석: 기록으로 답한 질문</h2>
            <Link href="/analysis" className="text-sm text-blue-600 hover:underline">
              전체 {total}개 보기
            </Link>
          </div>
          <ul className="divide-y divide-gray-200 border-y border-gray-200">
            {analyses.map(({ stat, topic, more, ...a }) => {
              return (
                <li key={a.id}>
                  <Link
                    href={`/analysis/${a.id}`}
                    className="flex items-center gap-4 py-3 hover:bg-gray-50 px-1"
                  >
                    <span className="font-num text-3xl font-bold text-board tabular-nums w-20 shrink-0 text-right">
                      {formatAnalysisValue(stat.value, stat.format)}
                    </span>
                    <span className="min-w-0">
                      <span className="block text-xs font-medium text-board">
                        {topic}
                        {more > 0 && <span className="text-gray-400 font-normal"> · 분석 {more + 1}개</span>}
                      </span>
                      <span className="block font-medium text-gray-900">{a.title}</span>
                      <span className="block text-xs text-gray-500">{stat.label}</span>
                    </span>
                  </Link>
                </li>
              );
            })}
          </ul>
        </section>
      )}

      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mb-10">
        {SECTIONS.map((s) => (
          <Link
            key={s.href}
            href={s.href}
            className="block px-3 py-3 border border-gray-200 rounded hover:border-board hover:bg-gray-50"
          >
            <div className="font-semibold text-gray-900">{s.title}</div>
            <div className="text-xs text-gray-500 mt-0.5">{s.desc}</div>
          </Link>
        ))}
      </div>

      <p className="-mt-6 mb-10 text-sm">
        <Link href="/sitemap" className="text-blue-600 hover:underline">
          사이트맵 — 모든 화면을 한눈에 →
        </Link>
      </p>

      <HomeDiscovery />
    </main>
  );
}
