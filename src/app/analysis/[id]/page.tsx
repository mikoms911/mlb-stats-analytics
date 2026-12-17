import { notFound } from "next/navigation";
import Link from "next/link";
import {
  getAnalysis,
  getViewRows,
  getChartData,
  formatAnalysisValue,
  isNumericFormat,
  AnalysisDef,
  AnalysisRow,
} from "@/lib/analysis";
import { getPlayerBio, getTeamSeasonHref, getTeamSeasonName } from "@/lib/lahman";
import AnalysisLineChart from "@/components/AnalysisLineChart";
import { JsonLd } from "@/components/JsonLd";
import { analysisJsonLd, analysisMetadata } from "@/lib/seoPages";
import type { Metadata } from "next";

export const dynamic = "force-dynamic";

// 제목은 질문, 설명은 답(대표 수치 + 요약). 탭(?view=)은 같은 분석의 다른 보기라 정규 주소에서 뺀다
export async function generateMetadata({ params }: { params: Promise<{ id: string }> }): Promise<Metadata> {
  const analysis = getAnalysis((await params).id);
  return analysis ? analysisMetadata(analysis) : {};
}

function PlayerCell({ playerID }: { playerID: string }) {
  if (!playerID) return <>—</>;
  const name = getPlayerBio(playerID)?.fullName ?? playerID;
  return (
    <Link href={`/players/${playerID}`} className="text-blue-600 hover:underline">
      {name}
    </Link>
  );
}

function TeamCell({ teamID, year }: { teamID: string; year: number }) {
  const name = getTeamSeasonName(teamID, year);
  const href = getTeamSeasonHref(teamID, year);
  return href ? (
    <Link href={href} className="text-blue-600 hover:underline">
      {name}
    </Link>
  ) : (
    <>{name}</>
  );
}

/** 행 단위(grain)별 키 컬럼: 헤더와 셀 그리는 법 */
function keyColumns(a: AnalysisDef): { label: string; render: (r: AnalysisRow) => React.ReactNode }[] {
  const year = { label: "연도", render: (r: AnalysisRow) => r.yearID };
  const league = { label: "리그", render: (r: AnalysisRow) => r.lgID };
  const player = { label: "선수", render: (r: AnalysisRow) => <PlayerCell playerID={r.playerID} /> };
  switch (a.grain) {
    case "team_season":
      return [year, { label: "팀", render: (r) => <TeamCell teamID={r.teamID} year={Number(r.yearID)} /> }, league];
    case "league_season":
      return [year, league];
    case "player_season":
      return [player, year];
    case "player_career":
      return [player];
    case "category":
      return [{ label: "구분", render: (r) => r.category }];
  }
}

export default async function AnalysisPage({
  params,
  searchParams,
}: {
  params: Promise<{ id: string }>;
  searchParams: Promise<{ view?: string }>;
}) {
  const { id } = await params;
  const analysis = getAnalysis(id);
  if (!analysis) notFound();

  // 없는 view는 첫 뷰로 (잘못된 파라미터는 기본값 폴백 — 다른 페이지와 같은 규칙)
  const requested = (await searchParams).view;
  const view = analysis.views.find((v) => v.id === requested) ?? analysis.views[0];
  const rows = getViewRows(analysis, view);
  const keys = keyColumns(analysis);
  const references = analysis.checks.filter((c) => c.reference);

  return (
    <main className="w-full max-w-6xl mx-auto px-4 py-8">
      <JsonLd data={analysisJsonLd(analysis)} />
      <p className="text-sm mb-2">
        <Link href="/analysis" className="text-blue-600 hover:underline">
          ← 분석 목록
        </Link>
      </p>
      <h1 className="text-2xl font-bold text-gray-900 mb-1">{analysis.title}</h1>
      <p className="text-gray-600 mb-4">{analysis.summary}</p>

      {analysis.stats.length > 0 && (
        <dl className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3 mb-6">
          {analysis.stats.map((s) => (
            <div key={s.key} className="border border-gray-300 rounded px-3 py-2" title={s.description || undefined}>
              <dt className="text-xs text-gray-500">{s.label}</dt>
              <dd className="text-lg font-semibold text-gray-900">{formatAnalysisValue(s.value, s.format)}</dd>
            </div>
          ))}
        </dl>
      )}

      {(analysis.charts ?? []).map((ch) => {
        const data = getChartData(ch);
        return (
          <AnalysisLineChart
            key={ch.id}
            id={ch.id}
            title={ch.title}
            description={ch.description || undefined}
            xs={data.xs}
            lines={data.lines}
            format={data.format}
            events={ch.events}
            yMin={ch.y_min ?? undefined}
            baseline={ch.baseline ?? undefined}
          />
        );
      })}

      <nav className="flex flex-wrap gap-2 mb-3 border-b border-gray-300">
        {analysis.views.map((v) => (
          <Link
            key={v.id}
            href={`/analysis/${analysis.id}?view=${v.id}`}
            className={`px-4 py-2 text-sm font-medium border-b-2 -mb-px ${
              v.id === view.id
                ? "border-blue-600 text-blue-600"
                : "border-transparent text-gray-600 hover:text-gray-900"
            }`}
          >
            {v.label}
          </Link>
        ))}
      </nav>
      {view.description && <p className="text-sm text-gray-600 mb-3">{view.description}</p>}

      <div className="border border-gray-300 rounded overflow-x-auto">
        <table className="min-w-full text-sm">
          <thead className="bg-gray-100 text-gray-700">
            <tr>
              <th scope="col" className="px-2 py-2 text-right font-semibold">#</th>
              {keys.map((k) => (
                <th key={k.label} scope="col" className="px-2 py-2 text-left font-semibold whitespace-nowrap">
                  {k.label}
                </th>
              ))}
              {analysis.columns.map((c) => (
                <th
                  key={c.key}
                  scope="col"
                  title={c.description || undefined}
                  className={`px-2 py-2 font-semibold whitespace-nowrap ${
                    isNumericFormat(c.format) ? "text-right" : "text-left"
                  }`}
                >
                  {c.label}
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-200">
            {rows.map((r, i) => (
              <tr key={i} className="hover:bg-gray-50">
                <td className="px-2 py-1.5 text-right text-gray-400">{i + 1}</td>
                {keys.map((k) => (
                  <td key={k.label} className="px-2 py-1.5 whitespace-nowrap">
                    {k.render(r)}
                  </td>
                ))}
                {analysis.columns.map((c) => (
                  <td
                    key={c.key}
                    className={`px-2 py-1.5 whitespace-nowrap ${
                      isNumericFormat(c.format) ? "text-right tabular-nums" : "text-left"
                    }`}
                  >
                    {c.format === "player" ? <PlayerCell playerID={r[c.key]} /> : formatAnalysisValue(r[c.key], c.format)}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
        {rows.length === 0 && <p className="px-3 py-2 text-sm text-gray-500">표시할 행이 없습니다.</p>}
      </div>

      <section className="mt-8 grid md:grid-cols-2 gap-6 text-sm">
        <div>
          <h2 className="font-semibold text-gray-900 mb-1">방법</h2>
          <p className="text-gray-600 leading-relaxed">{analysis.description}</p>
        </div>
        <div>
          <h2 className="font-semibold text-gray-900 mb-1">검증 (모두 통과해야 게시됨)</h2>
          <ul className="list-disc pl-5 text-gray-600 space-y-0.5">
            {analysis.checks.map((c) => (
              <li key={c.description}>
                {c.reference && (
                  <span className="text-xs text-emerald-700 bg-emerald-50 border border-emerald-200 rounded px-1 mr-1">
                    기준값
                  </span>
                )}
                {c.description}
              </li>
            ))}
          </ul>
          <p className="text-xs text-gray-500 mt-2">기준값 검사 {references.length}건 · 전체 {analysis.checks.length}건</p>
        </div>
      </section>
    </main>
  );
}
