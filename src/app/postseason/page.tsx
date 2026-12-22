import Link from "next/link";
import type { Metadata } from "next";
import { mlbRecords } from "@/lib/lahman";
import { JsonLd } from "@/components/JsonLd";
import { MODERN_WS_FIRST_YEAR, getPostseasonOverview, roundLabel, roundShort, roundStage, seriesScore } from "@/lib/postseason";
import { postseasonAnswer, postseasonJsonLd, postseasonMetadata } from "@/lib/seoPages";

// 역대 포스트시즌 결과 (Lahman SeriesPost, 1884–). 질문 = '월드시리즈 우승 팀은?', 첫 줄이 답(docs/seo.md AEO 원칙).
// 데이터만 읽는 정적 화면이다 — Lahman을 바꾸면 다시 빌드할 것.

export function generateMetadata(): Metadata {
  return postseasonMetadata();
}

const linkCls = "text-blue-600 hover:underline";

/** 시리즈 팀 칸 — 현존 구단이면 그 시즌 구단 페이지(시즌 정보·로스터)로 */
function TeamCell({ teamID, year }: { teamID: string; year: number }) {
  const name = mlbRecords.getTeamSeasonName(teamID, year);
  const href = mlbRecords.getTeamSeasonHref(teamID, year);
  return href ? (
    <Link href={href} className={linkCls}>
      {name}
    </Link>
  ) : (
    <>{name}</>
  );
}

export default function PostseasonPage() {
  const { byYear, titles } = getPostseasonOverview();
  if (byYear.length === 0) {
    return (
      <main className="w-full max-w-5xl mx-auto px-4 py-8">
        <h1 className="text-3xl font-bold text-gray-900 mb-2">역대 포스트시즌 결과</h1>
        <p className="text-gray-500">포스트시즌 자료(Lahman SeriesPost.csv)가 없습니다. pipeline/fetch_lahman.py로 받으세요.</p>
      </main>
    );
  }
  const first = byYear[byYear.length - 1][0];
  const latest = byYear[0][0];
  const decades = [...new Set(byYear.map(([y]) => Math.floor(y / 10) * 10))];
  // 연대 바로가기 → 그 연대에서 가장 최근 시즌 행
  const decadeAnchor = (d: number) => byYear.find(([y]) => Math.floor(y / 10) * 10 === d)?.[0];
  const seriesCount = byYear.reduce((n, [, list]) => n + list.length, 0);

  return (
    <main className="w-full max-w-5xl mx-auto px-4 py-8">
      <JsonLd data={postseasonJsonLd()} />
      <header className="border-b border-gray-300 pb-4 mb-6">
        <h1 className="text-3xl font-bold text-gray-900">역대 포스트시즌 결과</h1>
        <p className="text-gray-800 mt-2 font-medium">{postseasonAnswer()}</p>
        <p className="text-gray-600 text-sm mt-1">
          {first}–{latest} 시리즈 {seriesCount.toLocaleString("en-US")}개. 1904년(월드시리즈 거부)과 1994년(파업)은 월드시리즈가 없었습니다.
        </p>
      </header>

      <section id="titles" className="mb-10">
        <div className="flex items-baseline justify-between mb-3">
          <h2 className="text-xl font-bold text-gray-900">구단별 월드시리즈 우승 ({MODERN_WS_FIRST_YEAR}년~)</h2>
          <Link href="/glossary#postseason" className="text-sm text-blue-600 hover:underline">
            용어 설명 보기
          </Link>
        </div>
        <div className="overflow-x-auto border border-gray-300 rounded">
          <table data-stat-table="ws-titles" className="stat-table min-w-full text-sm">
            <thead className="bg-gray-100 text-gray-700">
              <tr>
                <th className="px-2 py-2 font-semibold text-left whitespace-nowrap">구단</th>
                <th className="px-2 py-2 font-semibold text-right whitespace-nowrap">우승</th>
                <th className="px-2 py-2 font-semibold text-left">우승 연도</th>
              </tr>
            </thead>
            <tbody>
              {titles.map((t, i) => (
                <tr key={t.franchID} className={i % 2 === 0 ? "bg-white" : "bg-gray-50"}>
                  <td className="px-2 py-1.5 text-left whitespace-nowrap">
                    {t.active ? (
                      <Link href={`/teams/${t.franchID}`} className={linkCls}>
                        {t.name}
                      </Link>
                    ) : (
                      t.name
                    )}
                  </td>
                  <td className="px-2 py-1.5 text-right whitespace-nowrap">{t.years.length}</td>
                  <td className="px-2 py-1.5 text-left text-gray-700">{t.years.join(", ")}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="text-xs text-gray-500 mt-2">
          구단 이름은 프랜차이즈의 현재 이름입니다(옛 이름·연고지 시절 우승 포함). 1884–1890년 NL·AA 우승 팀 대결(19세기 월드시리즈)은 아래 표에는 싣고 횟수에서는 뺍니다 — MLB 공식 집계와 같은 기준.
        </p>
      </section>

      <section id="series">
        <h2 className="text-xl font-bold text-gray-900 mb-2">연도별 시리즈</h2>
        <nav aria-label="연대 바로가기" className="mb-3 flex flex-wrap gap-x-3 gap-y-1 text-sm">
          {decades.map((d) => (
            <a key={d} href={`#y${decadeAnchor(d)}`} className={linkCls}>
              {d}년대
            </a>
          ))}
        </nav>
        <div className="overflow-x-auto border border-gray-300 rounded">
          <table data-stat-table="postseason" className="stat-table min-w-full text-sm">
            <thead className="bg-gray-100 text-gray-700">
              <tr>
                <th className="px-2 py-2 font-semibold text-right whitespace-nowrap">연도</th>
                <th className="px-2 py-2 font-semibold text-left whitespace-nowrap">라운드</th>
                <th className="px-2 py-2 font-semibold text-left whitespace-nowrap">승리 팀</th>
                <th className="px-2 py-2 font-semibold text-right whitespace-nowrap">전적</th>
                <th className="px-2 py-2 font-semibold text-left whitespace-nowrap">패배 팀</th>
              </tr>
            </thead>
            <tbody>
              {byYear.flatMap(([year, list], yi) =>
                list.map((s, i) => (
                  <tr
                    key={`${year}-${s.round}`}
                    id={i === 0 ? `y${year}` : undefined}
                    className={`scroll-mt-4 ${yi % 2 === 0 ? "bg-white" : "bg-gray-50"} ${i === 0 ? "border-t border-gray-300" : ""} ${
                      roundStage(s.round) === 4 ? "font-semibold" : ""
                    }`}
                  >
                    <td className="px-2 py-1.5 text-right whitespace-nowrap">{i === 0 ? year : ""}</td>
                    <td className="px-2 py-1.5 text-left whitespace-nowrap">
                      {roundLabel(s.round, s.year)} <span className="text-xs font-normal text-gray-400">{roundShort(s.round)}</span>
                    </td>
                    <td className="px-2 py-1.5 text-left whitespace-nowrap">
                      <TeamCell teamID={s.winner} year={s.year} />
                    </td>
                    <td className="px-2 py-1.5 text-right whitespace-nowrap">{seriesScore(s)}</td>
                    <td className="px-2 py-1.5 text-left whitespace-nowrap">
                      <TeamCell teamID={s.loser} year={s.year} />
                    </td>
                  </tr>
                )),
              )}
            </tbody>
          </table>
        </div>
        <p className="text-xs text-gray-500 mt-2">
          전적은 승리 팀 기준 승–패(–무)입니다. 니그로리그 시리즈(1924–1948)와 1981년 분할 시즌 지구 결정전도 함께 싣습니다. 원 자료: Lahman Baseball Database
          SeriesPost.
        </p>
      </section>
    </main>
  );
}
