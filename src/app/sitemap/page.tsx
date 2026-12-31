import Link from "next/link";
import type { Metadata } from "next";
import { pageMetadata } from "@/lib/seo";
import { getActiveFranchises, getFranchiseCurrentName, getPlayerBio } from "@/lib/lahman";
import { getAvailableYears, getSeasonLeagues } from "@/lib/leaders";
import { getAnalysisTopics, topicAnchor } from "@/lib/analysis";
import { getGlossarySections } from "@/lib/glossary";
import { getEditionInfo } from "@/lib/edition";
import { getLeague, npbPeerNames } from "@/lib/leagues";

// 사이트맵: 모든 화면을 한 장에. 분석 목록·용어집 절은 파이프라인 출력에 따라 바뀌므로 요청 때 그린다
export const dynamic = "force-dynamic";

export const metadata: Metadata = pageMetadata({
  title: "사이트맵",
  description: "기록실의 모든 화면 — 리더보드·구단·분석 주제·용어집·자주 찾는 선수로 가는 길.",
  path: "/sitemap",
});

// 자주 찾는 선수 — 기록표의 여러 경우(타격·투구·수비 다 있음, 트레이드, 니그로리그 등)를 고루 보여 준다
const FEATURED_PLAYERS = [
  ["ruthba01", "타격·투구·수비"],
  ["bondsba01", "홈런 762"],
  ["mayswi01", "골드글러브 12회"],
  ["henderi01", "도루 1,406"],
  ["gibsojo99", "니그로리그"],
  ["ohtansh01", "투타 겸업"],
  ["judgeaa01", "2022 62홈런"],
  ["riverma01", "세이브 652"],
  ["martipe02", "2000 ERA 1.74"],
  ["rogerty01", "잠수함"],
] as const;

function Section({ id, title, href, children }: { id: string; title: string; href?: string; children: React.ReactNode }) {
  return (
    <section id={id} aria-labelledby={`${id}-title`} className="break-inside-avoid mb-8">
      {/* '열기' 링크는 제목 밖에 둔다 — 제목 안에 있으면 화면 읽기에서 '리더보드열기'로 붙어 읽힌다 */}
      <div className="border-b-2 border-board pb-1 mb-2 flex items-baseline justify-between">
        <h2 id={`${id}-title`} className="text-base font-bold text-gray-900">
          {title}
        </h2>
        {href && (
          <Link href={href} className="text-xs text-blue-600 hover:underline" aria-label={`${title} 화면 열기`}>
            열기 →
          </Link>
        )}
      </div>
      {children}
    </section>
  );
}

const linkCls = "text-blue-600 hover:underline";

/** 다른 리그 기록실 절의 문구 — 켜져 있는 리그만 보인다 */
const roomTexts = () => ({
  kbo: {
    title: "KBO 기록실",
    desc: "KBO 리그 선수 기록 — 로컬 열람판 전용(MyKBO Stats)",
    crossed: { hash: "mlb-kbo", label: "MLB와 KBO를 모두 뛴 선수" },
    guide: "KBO 기록 안내",
  },
  npb: {
    title: "NPB 기록실",
    desc: "일본프로야구 선수 기록 1936년~ (일본어 위키백과, CC BY-SA 4.0)",
    crossed: { hash: "crossed", label: `${npbPeerNames()}에서도 뛴 선수` },
    guide: "NPB 기록 안내",
  },
});

export default function SitemapPage() {
  const latest = getAvailableYears()[0];
  const leagues = getSeasonLeagues(latest);
  const franchises = getActiveFranchises()
    .map((f) => ({ ...f, name: getFranchiseCurrentName(f.franchID) }))
    .sort((a, b) => a.name.localeCompare(b.name));
  const topics = getAnalysisTopics();
  const glossary = getGlossarySections();
  const edition = getEditionInfo();
  const room = roomTexts();
  const rooms = (["kbo", "npb"] as const).flatMap((id) => {
    const league = getLeague(id);
    if (!league) return [];
    const teams = league.records
      .getActiveFranchises()
      .map((f) => ({ ...f, name: league.records.getFranchiseCurrentName(f.franchID) }))
      .sort((a, b) => a.name.localeCompare(b.name, "ko"));
    return [{ ...room[id], id, base: league.basePath, latest: league.leaders.getAvailableYears()[0], teams }];
  });

  return (
    <main className="w-full max-w-6xl mx-auto px-4 py-8">
      <h1 className="text-2xl font-bold text-gray-900 mb-1">사이트맵</h1>
      <p className="text-gray-600 mb-6">
        이 사이트의 모든 화면. 선수는 어느 화면에서나 위쪽 검색칸으로 찾을 수 있다.
      </p>

      <div className="sm:columns-2 lg:columns-3 gap-8 text-sm">
        <Section id="players" title="선수">
          <p className="text-gray-600 mb-2">이름으로 검색 → 선수 페이지(통산 요약 · 수상 · 기록표 · 스플릿 · 포스트시즌 · 감독 기록)</p>
          <ul className="space-y-1">
            {FEATURED_PLAYERS.map(([id, note]) => (
              <li key={id}>
                <Link href={`/players/${id}`} className={linkCls}>
                  {getPlayerBio(id)?.fullName ?? id}
                </Link>{" "}
                <span className="text-gray-500">{note}</span>
              </li>
            ))}
          </ul>
        </Section>

        <Section id="leaders" title="리더보드" href="/leaders">
          <ul className="space-y-1">
            <li>
              시즌 {latest}:{" "}
              <Link href="/leaders?view=season&group=batting" className={linkCls}>
                타격
              </Link>{" "}
              ·{" "}
              <Link href="/leaders?view=season&group=pitching" className={linkCls}>
                투구
              </Link>
            </li>
            {leagues.map((lg) => (
              <li key={lg}>
                시즌 {latest} {lg}:{" "}
                <Link href={`/leaders?view=season&group=batting&lg=${lg}`} className={linkCls}>
                  타격
                </Link>{" "}
                ·{" "}
                <Link href={`/leaders?view=season&group=pitching&lg=${lg}`} className={linkCls}>
                  투구
                </Link>
              </li>
            ))}
            <li>
              통산:{" "}
              <Link href="/leaders?view=career&group=batting" className={linkCls}>
                타격
              </Link>{" "}
              ·{" "}
              <Link href="/leaders?view=career&group=pitching" className={linkCls}>
                투구
              </Link>
            </li>
            <li className="text-gray-500">옛 시즌은 리더보드의 연도 선택(1871–{latest})</li>
          </ul>
        </Section>

        <Section id="analysis" title={`분석 (${topics.reduce((n, t) => n + t.analyses.length, 0)})`} href="/analysis">
          <div className="space-y-3">
            {topics.map(({ topic, analyses }) => (
              <div key={topic}>
                <h3 className="font-semibold text-gray-800">
                  <Link href={`/analysis#${topicAnchor(topic)}`} className="hover:underline">
                    {topic}
                  </Link>
                </h3>
                <ul className="mt-1 space-y-0.5">
                  {topic === "판타지 야구" && (
                    <li>
                      <Link href="/fantasy" className={linkCls}>
                        모의 드래프트
                      </Link>
                    </li>
                  )}
                  {analyses.map((a) => (
                    <li key={a.id}>
                      <Link href={`/analysis/${a.id}`} className={linkCls}>
                        {a.title}
                      </Link>
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        </Section>

        <Section id="teams" title={`팀 (${franchises.length})`} href="/teams">
          <p className="text-gray-600 mb-2">구단 페이지: 연도별 성적 · 감독 · 포스트시즌 결과 · 홈구장 관중 · 시즌 로스터</p>
          <ul className="grid grid-cols-2 gap-x-3 gap-y-0.5">
            {franchises.map((f) => (
              <li key={f.franchID} className="truncate" title={f.name}>
                <Link href={`/teams/${f.franchID}`} className={linkCls}>
                  {f.name}
                </Link>
              </li>
            ))}
          </ul>
        </Section>

        <Section id="postseason" title="포스트시즌" href="/postseason">
          <ul className="space-y-1">
            <li>
              <Link href="/postseason#titles" className={linkCls}>
                구단별 월드시리즈 우승
              </Link>
            </li>
            <li>
              <Link href={`/postseason#y${latest}`} className={linkCls}>
                {latest} 포스트시즌
              </Link>{" "}
              <span className="text-gray-500">연도별 시리즈 결과 1884–{latest}</span>
            </li>
            <li>
              감독:{" "}
              <Link href="/players/mackco01#managing" className={linkCls}>
                {getPlayerBio("mackco01")?.fullName ?? "mackco01"}
              </Link>{" "}
              <span className="text-gray-500">최다승</span> ·{" "}
              <Link href="/players/torrejo01#managing" className={linkCls}>
                {getPlayerBio("torrejo01")?.fullName ?? "torrejo01"}
              </Link>{" "}
              <span className="text-gray-500">선수·감독</span>
            </li>
          </ul>
        </Section>

        {rooms.map((r) => (
          <Section key={r.id} id={r.id} title={r.title} href={r.base}>
            <p className="text-gray-600 mb-2">{r.desc}</p>
            <ul className="space-y-1">
              {r.latest !== undefined && (
                <li>
                  리더보드 {r.latest}:{" "}
                  <Link href={`${r.base}/leaders?view=season&group=batting`} className={linkCls}>
                    타격
                  </Link>{" "}
                  ·{" "}
                  <Link href={`${r.base}/leaders?view=season&group=pitching`} className={linkCls}>
                    투구
                  </Link>{" "}
                  · 통산{" "}
                  <Link href={`${r.base}/leaders?view=career&group=batting`} className={linkCls}>
                    타격
                  </Link>{" "}
                  ·{" "}
                  <Link href={`${r.base}/leaders?view=career&group=pitching`} className={linkCls}>
                    투구
                  </Link>
                </li>
              )}
              <li>
                <Link href={`${r.base}#${r.crossed.hash}`} className={linkCls}>
                  {r.crossed.label}
                </Link>
              </li>
              <li>
                <Link href={`/glossary#${r.id}`} className={linkCls}>
                  {r.guide}
                </Link>
              </li>
            </ul>
            <ul className="mt-2 grid grid-cols-2 gap-x-3 gap-y-0.5">
              {r.teams.map((f) => (
                <li key={f.franchID} className="truncate" title={f.name}>
                  <Link href={`${r.base}/teams/${f.franchID}`} className={linkCls}>
                    {f.name}
                  </Link>
                </li>
              ))}
            </ul>
          </Section>
        ))}

        <Section id="glossary" title="용어집" href="/glossary">
          <ul className="space-y-1">
            {glossary.map((s) => (
              <li key={s.id}>
                <Link href={`/glossary#${s.id}`} className={linkCls}>
                  {s.title}
                </Link>{" "}
                <span className="text-gray-500">{s.terms.length}개</span>
              </li>
            ))}
          </ul>
        </Section>

        <Section id="about" title="이 사이트">
          <ul className="space-y-1 text-gray-600">
            <li>
              {edition.savant
                ? "판: 로컬 열람판 (Baseball Savant 포함 — 공개 배포 금지)"
                : "재배포할 수 있는 공개 자료로만 만들었다"}
            </li>
            <li>MLB 기록: Lahman Baseball Database 1871–{latest} (CC BY-SA 3.0)</li>
            {rooms.some((r) => r.id === "npb") && <li>NPB 기록: 일본어 위키백과 (CC BY-SA 4.0)</li>}
            {edition.retrosheet && <li>스플릿·상황 기록: Retrosheet · Chadwick retrosplits</li>}
            <li>출처·라이선스 전문은 모든 화면 맨 아래에 있다</li>
          </ul>
        </Section>
      </div>
    </main>
  );
}
