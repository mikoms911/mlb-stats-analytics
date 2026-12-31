import Link from "next/link";
import type { Metadata } from "next";
import { pageMetadata } from "@/lib/seo";
import { getAnalysisTopics, getHeadlineStat, formatAnalysisValue, topicAnchor } from "@/lib/analysis";

// 파이프라인을 다시 돌리면 목록이 바뀐다 → 빌드 때 고정하지 않고 요청 때 그린다
// (서버는 첫 요청에 파일을 캐시하므로 파이프라인 재실행 후에는 서버 재시작)
export const dynamic = "force-dynamic";

export const metadata: Metadata = pageMetadata({
  title: "분석",
  description: "질문 하나에 결과 표 하나 — 시대별 홈런·삼진, WAR 검증, 사이드암 투수, 베테랑 반등 등 MLB 기록으로 답한 분석. 모든 분석은 알려진 기준값과 대조해 통과한 것만 싣는다.",
  path: "/analysis",
});

export default function AnalysisIndexPage() {
  const topics = getAnalysisTopics();
  const total = topics.reduce((n, t) => n + t.analyses.length, 0);
  return (
    <main className="w-full max-w-5xl mx-auto px-4 py-8">
      <h1 className="text-2xl font-bold text-gray-900 mb-1">분석</h1>
      <p className="text-gray-600 mb-4">
        한 가지 질문에 기록으로 답해 본 표 {total}개. 분석 파이프라인이 만들고, 공개 기록과 대조하는 기준값
        검사를 통과한 결과만 보여 준다.
      </p>

      {topics.length === 0 && (
        <p className="text-sm text-gray-500">분석 결과가 없습니다. 파이프라인(pipeline/run.py)을 먼저 실행하세요.</p>
      )}

      {/* 주제 바로가기 — 절이 길어 아래로 내려가야 보이는 주제가 있다 */}
      {topics.length > 1 && (
        <nav aria-label="주제" className="flex flex-wrap gap-2 mb-8 text-sm">
          {topics.map(({ topic, analyses }) => (
            <a
              key={topic}
              href={`#${topicAnchor(topic)}`}
              className="px-3 py-1 rounded-full border border-gray-300 text-gray-700 hover:border-board hover:text-board"
            >
              {topic} <span className="text-gray-400">{analyses.length}</span>
            </a>
          ))}
        </nav>
      )}

      <div className="space-y-10">
        {topics.map(({ topic, analyses }) => (
          <section key={topic} id={topicAnchor(topic)} className="scroll-mt-4">
            <h2 className="text-lg font-bold text-gray-900 mb-3 border-b-2 border-board pb-1">{topic}</h2>
            {topic === "판타지 야구" && (
              <p className="text-sm mb-3">
                <Link href="/fantasy" className="text-blue-600 hover:underline">모의 드래프트 해 보기 →</Link>
              </p>
            )}
            <div className="grid sm:grid-cols-2 gap-4">
              {analyses.map((a) => {
                const stat = getHeadlineStat(a);
                return (
                  <Link
                    key={a.id}
                    href={`/analysis/${a.id}`}
                    className="flex gap-4 border border-gray-300 rounded p-4 hover:border-board hover:bg-gray-50"
                  >
                    {stat && (
                      <span className="shrink-0 w-24 text-right">
                        <span className="block font-num text-3xl font-bold text-board tabular-nums leading-none">
                          {formatAnalysisValue(stat.value, stat.format)}
                        </span>
                        <span className="block text-[11px] leading-tight text-gray-500 mt-1">{stat.label}</span>
                      </span>
                    )}
                    <span className="min-w-0">
                      <span className="block font-semibold text-gray-900">{a.title}</span>
                      <span className="block text-sm text-gray-600 mt-1">{a.summary}</span>
                    </span>
                  </Link>
                );
              })}
            </div>
          </section>
        ))}
      </div>
    </main>
  );
}
