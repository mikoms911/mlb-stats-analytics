import Link from "next/link";
import { getAnalyses, formatAnalysisValue } from "@/lib/analysis";

// 파이프라인을 다시 돌리면 목록이 바뀐다 → 빌드 때 고정하지 않고 요청 때 그린다
// (서버는 첫 요청에 파일을 캐시하므로 파이프라인 재실행 후에는 서버 재시작)
export const dynamic = "force-dynamic";

export default function AnalysisIndexPage() {
  const analyses = getAnalyses();
  return (
    <main className="w-full max-w-5xl mx-auto px-4 py-8">
      <h1 className="text-2xl font-bold text-gray-900 mb-1">분석</h1>
      <p className="text-gray-600 mb-6">
        한 가지 질문에 기록으로 답해 본 표들. 분석 파이프라인(pipeline/analyses)이 만들고, 공개 기록과 대조하는
        기준값 검사를 통과한 결과만 보여 준다.
      </p>

      {analyses.length === 0 && (
        <p className="text-sm text-gray-500">분석 결과가 없습니다. 파이프라인(pipeline/run.py)을 먼저 실행하세요.</p>
      )}

      <div className="grid sm:grid-cols-2 gap-4">
        {analyses.map((a) => (
          <Link
            key={a.id}
            href={`/analysis/${a.id}`}
            className="block border border-gray-300 rounded p-4 hover:border-blue-400 hover:bg-blue-50/40"
          >
            <h2 className="font-semibold text-gray-900">{a.title}</h2>
            <p className="text-sm text-gray-600 mt-1">{a.summary}</p>
            {a.stats.length > 0 && (
              <dl className="mt-3 flex flex-wrap gap-x-4 gap-y-1 text-xs text-gray-500">
                {a.stats.slice(0, 3).map((s) => (
                  <div key={s.key} className="flex gap-1">
                    <dt>{s.label}</dt>
                    <dd className="font-semibold text-gray-800">{formatAnalysisValue(s.value, s.format)}</dd>
                  </div>
                ))}
              </dl>
            )}
          </Link>
        ))}
      </div>
    </main>
  );
}
