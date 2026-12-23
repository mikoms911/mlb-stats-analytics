import type { Metadata } from "next";
import { getLeague, playerHref, type LeagueId } from "./leagues";
import { describePlayer } from "./careerSummary";
import { computeTeamCareerTotals } from "./teamStats";
import { formatAvg } from "./stats";
import { formatAnalysisValue } from "./analysisFormat";
import { bbrefPlayerUrl, formatPlace, npbPlayerUrl, retrosheetPlayerUrl } from "./places";
import { getPostseasonOverview, seriesScore } from "./postseason";
import { mlbRecords } from "./lahman";
import { getHeadlineStat, type AnalysisDef } from "./analysis";
import type { GlossarySection } from "./glossary";
import {
  LAHMAN_SOURCE,
  SITE_PUBLISHER,
  absoluteUrl,
  breadcrumbLd,
  pageMetadata,
} from "./seo";
import { SITE_NAME } from "./site";

// 페이지 종류별 제목·설명·구조화 데이터(JSON-LD). 값은 화면과 같은 함수에서 가져온다 — 따로 계산하지 말 것.
// 규칙과 이유는 docs/seo.md.

const leagueHome = (leagueId: LeagueId) => {
  const league = leagueId === "mlb" ? null : getLeague(leagueId);
  return league ? [{ name: `${league.name} 기록실`, path: league.basePath }] : [];
};

/** 제목에 붙는 리그 이름: '이대호 KBO 기록'. MLB는 빈 문자열 */
const titleLeague = (league: { text: { titleName: string } }) => (league.text.titleName ? `${league.text.titleName} ` : "");

// ---------------------------------------------------------------- 선수

export function playerMetadata(leagueId: LeagueId, playerID: string): Metadata {
  const league = getLeague(leagueId);
  const bio = league?.records.getPlayerBio(playerID);
  const summary = league && bio ? describePlayer(leagueId, playerID) : null;
  if (!league || !bio || !summary) return {};
  const name = bio.altName ? `${bio.fullName}(${bio.altName})` : bio.fullName;
  // 화면에 실제로 있는 표만 적는다 (감독만 한 사람은 감독 기록뿐)
  const played = league.records.getPlayerBattingSeasons(playerID).length + league.records.getPlayerPitchingSeasons(playerID).length > 0;
  const managed = league.records.getManagerSeasons(playerID).length > 0;
  const tables = [
    played ? `시즌별 타격·투구${league.features.fielding ? "·수비" : ""}` : "",
    league.records.getPlayerPostseasonBatting(playerID).length + league.records.getPlayerPostseasonPitching(playerID).length > 0 ? "포스트시즌" : "",
    managed ? "감독" : "",
  ].filter(Boolean);
  return pageMetadata({
    title: `${bio.fullName} ${titleLeague(league)}기록`,
    description: `${name} — ${summary.text}${tables.length > 0 ? ` ${tables.join("·")} 기록.` : ""}`,
    path: playerHref(leagueId, playerID),
    type: "profile",
  });
}

/** 선수 페이지(ProfilePage + Person) + 빵 부스러기 */
export function playerJsonLd(leagueId: LeagueId, playerID: string): object[] {
  const league = getLeague(leagueId);
  const bio = league?.records.getPlayerBio(playerID);
  const summary = league && bio ? describePlayer(leagueId, playerID) : null;
  if (!league || !bio || !summary) return [];
  const path = playerHref(leagueId, playerID);
  const birthPlace = formatPlace(bio.birthCity, bio.birthState, bio.birthCountry);
  const deathPlace = formatPlace(bio.deathCity, bio.deathState, bio.deathCountry);
  // 같은 인물의 다른 기록 사이트 — 화면의 외부 기록 링크와 같은 주소 (docs/seo.md)
  const sameAs = [bbrefPlayerUrl(bio.bbrefID), retrosheetPlayerUrl(bio.retroID), npbPlayerUrl(bio.npbID)].filter((u): u is string => u !== null);
  const person: Record<string, unknown> = {
    "@type": "Person",
    name: bio.fullName,
    ...(bio.altName ? { alternateName: bio.altName } : {}),
    ...(bio.birthDate ? { birthDate: bio.birthDate } : {}),
    ...(bio.deathDate ? { deathDate: bio.deathDate } : {}),
    ...(birthPlace ? { birthPlace: { "@type": "Place", name: birthPlace } } : {}),
    ...(deathPlace ? { deathPlace: { "@type": "Place", name: deathPlace } } : {}),
    ...(bio.heightCm ? { height: { "@type": "QuantitativeValue", value: bio.heightCm, unitCode: "CMT" } } : {}),
    ...(bio.weightKg ? { weight: { "@type": "QuantitativeValue", value: bio.weightKg, unitCode: "KGM" } } : {}),
    jobTitle: `야구 ${summary.role}`,
    description: summary.text,
    url: absoluteUrl(path),
    ...(sameAs.length > 0 ? { sameAs } : {}),
  };
  return [
    {
      "@context": "https://schema.org",
      "@type": "ProfilePage",
      name: `${bio.fullName} 기록`,
      url: absoluteUrl(path),
      inLanguage: "ko",
      isPartOf: { "@type": "WebSite", name: SITE_NAME, url: absoluteUrl("/") },
      mainEntity: person,
    },
    breadcrumbLd([...leagueHome(leagueId), { name: bio.fullName, path }]),
  ];
}

// ---------------------------------------------------------------- 구단

function teamSummary(leagueId: LeagueId, franchID: string) {
  const league = getLeague(leagueId);
  if (!league || !league.records.getActiveFranchise(franchID)) return null;
  const seasons = league.records.getFranchiseSeasons(franchID);
  const name = league.records.getFranchiseCurrentName(franchID);
  // 화면(TeamView)과 같은 기준: 팀 성적을 믿을 수 있는 시즌만
  const counted = seasons.filter((s) => s.complete);
  const totals = computeTeamCareerTotals(counted);
  const first = seasons[0]?.year;
  const last = seasons[seasons.length - 1]?.year;
  const n = (v: number) => v.toLocaleString("en-US");
  const record = counted.length > 0 ? ` 통산 ${n(totals.W)}승 ${n(totals.L)}패(승률 ${formatAvg(totals.winPct)}).` : "";
  return { league, name, first, last, text: `${first}–${last} ${league.name} 구단.${record}` };
}

export function teamMetadata(leagueId: LeagueId, franchID: string): Metadata {
  const t = teamSummary(leagueId, franchID);
  if (!t) return {};
  return pageMetadata({
    title: `${t.name} ${titleLeague(t.league)}구단 기록`,
    description: `${t.name} — ${t.text} 시즌별 승패·순위와 연도별 로스터.`,
    path: `${t.league.basePath}/teams/${franchID}`,
  });
}

export function teamJsonLd(leagueId: LeagueId, franchID: string): object[] {
  const t = teamSummary(leagueId, franchID);
  if (!t) return [];
  const path = `${t.league.basePath}/teams/${franchID}`;
  return [
    {
      "@context": "https://schema.org",
      "@type": "SportsTeam",
      name: t.name,
      sport: "Baseball",
      memberOf: { "@type": "SportsOrganization", name: t.league.name },
      ...(t.first ? { foundingDate: String(t.first) } : {}),
      description: t.text,
      url: absoluteUrl(path),
    },
    breadcrumbLd([...leagueHome(leagueId), { name: "구단", path: `${t.league.basePath}/teams` }, { name: t.name, path }]),
  ];
}

// ---------------------------------------------------------------- 분석

/** 검색 결과 설명: 질문(제목)에 대한 답을 먼저 — 대표 수치 + 요약 */
export function analysisAnswer(a: AnalysisDef): string {
  const h = getHeadlineStat(a);
  const head = h ? `${h.label} ${formatAnalysisValue(h.value, h.format)}. ` : "";
  return `${head}${a.summary}.`;
}

export function analysisMetadata(a: AnalysisDef): Metadata {
  return pageMetadata({
    title: a.title,
    description: analysisAnswer(a),
    path: `/analysis/${a.id}`,
    type: "article",
  });
}

/** 분석 = 질문 하나에 결과 표 하나 → Dataset(구글 데이터셋 검색·답변 엔진이 읽는 형태) */
export function analysisJsonLd(a: AnalysisDef): object[] {
  const path = `/analysis/${a.id}`;
  const measured = a.stats
    .filter((s) => s.value !== null)
    .map((s) => ({
      "@type": "PropertyValue",
      name: s.label,
      value: formatAnalysisValue(s.value, s.format),
      ...(s.description ? { description: s.description } : {}),
    }));
  return [
    {
      "@context": "https://schema.org",
      "@type": "Dataset",
      name: a.title,
      // 구글 데이터셋 설명은 50–5,000자
      description: `${a.summary}. ${a.description || "결과 표와 검증 기준값을 함께 싣는다."}`.slice(0, 5000),
      url: absoluteUrl(path),
      inLanguage: "ko",
      keywords: [a.topic ?? "분석", "야구 기록", "세이버메트릭스"],
      creator: SITE_PUBLISHER,
      isBasedOn: LAHMAN_SOURCE,
      license: "https://creativecommons.org/licenses/by-sa/3.0/",
      isAccessibleForFree: true,
      variableMeasured: [
        ...measured,
        ...a.columns.map((c) => ({ "@type": "PropertyValue", name: c.label, ...(c.description ? { description: c.description } : {}) })),
      ],
    },
    breadcrumbLd([{ name: "분석", path: "/analysis" }, { name: a.title, path }]),
  ];
}

// ---------------------------------------------------------------- 용어집

/** 용어집 = 정의 목록 → DefinedTermSet ("OPS+란?" 같은 질문에 답변 엔진이 그대로 인용한다) */
export function glossaryJsonLd(sections: GlossarySection[]): object {
  const url = absoluteUrl("/glossary");
  return {
    "@context": "https://schema.org",
    "@type": "DefinedTermSet",
    name: `${SITE_NAME} 용어집`,
    url,
    inLanguage: "ko",
    hasDefinedTerm: sections.flatMap((s) => {
      const ids = glossaryTermIds(s);
      return s.terms.map((t, i) => ({
        "@type": "DefinedTerm",
        name: t.abbr,
        ...(t.name && t.name !== t.abbr ? { alternateName: t.name } : {}),
        description: t.description,
        termCode: t.abbr,
        url: `${url}#${ids[i]}`,
        inDefinedTermSet: url,
      }));
    }),
  };
}

/** 용어 행의 앵커 id(절 안 순서대로) — 화면(용어집 표의 행)과 JSON-LD가 같이 쓴다. 같은 약어가 겹치면 번호를 붙인다 */
export function glossaryTermIds(section: GlossarySection): string[] {
  const seen = new Map<string, number>();
  return section.terms.map((t) => {
    const slug = t.abbr
      .toLowerCase()
      .replace(/\+/g, "-plus")
      .replace(/%/g, "-pct")
      .replace(/[^a-z0-9가-힣]+/g, "-")
      .replace(/^-+|-+$/g, "") || "term";
    const n = (seen.get(slug) ?? 0) + 1;
    seen.set(slug, n);
    return `${section.id}-${slug}${n > 1 ? `-${n}` : ""}`;
  });
}

// ---------------------------------------------------------------- 포스트시즌

/** 질문 '올해 월드시리즈 우승 팀은? 최다 우승 팀은?'에 대한 답 한 줄 — /postseason 화면 첫 줄과 같은 값 */
export function postseasonAnswer(): string {
  const { latestWS, titles } = getPostseasonOverview();
  const parts: string[] = [];
  if (latestWS) {
    parts.push(
      `${latestWS.year} 월드시리즈 우승 ${mlbRecords.getTeamSeasonName(latestWS.winner, latestWS.year)}(${seriesScore(latestWS)}, 상대 ${mlbRecords.getTeamSeasonName(latestWS.loser, latestWS.year)}).`,
    );
  }
  if (titles[0]) parts.push(`월드시리즈 최다 우승 ${titles[0].name} ${titles[0].years.length}회.`);
  return parts.join(" ");
}

export function postseasonMetadata(): Metadata {
  return pageMetadata({
    title: "역대 포스트시즌 결과 — 월드시리즈 우승 팀",
    description: `${postseasonAnswer()} 1884년부터 월드시리즈·리그 챔피언십·디비전·와일드카드·니그로리그 시리즈 결과 전체.`,
    path: "/postseason",
  });
}

export function postseasonJsonLd(): object[] {
  return [breadcrumbLd([{ name: "포스트시즌", path: "/postseason" }])];
}
