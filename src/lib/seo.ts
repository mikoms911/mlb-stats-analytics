import type { Metadata } from "next";
import { EDITION } from "./edition";
import { SITE_NAME } from "./site";

// 검색엔진(SEO)·답변 엔진(AEO) 공통 규칙. 설계와 이유는 docs/seo.md.
//
// - 색인은 공개판에서만 한다. 로컬 열람판(Savant·KBO 자료 포함)은 공개 배포 금지라 robots.txt·meta 모두 막는다
// - 절대 주소(정규 주소·sitemap·JSON-LD)는 환경 변수 SITE_URL(예: https://example.org)로 만든다.
//   없으면 정규 주소는 상대 경로로 두고 sitemap은 비운다 — 호스팅이 정해지면 빌드·실행에 같은 값을 줄 것

/** 사이트 주소 (끝 슬래시 없음). 정해지지 않았으면 null */
export const SITE_URL: string | null = (() => {
  const raw = process.env.SITE_URL?.trim();
  if (!raw) return null;
  try {
    const u = new URL(raw);
    return u.origin + u.pathname.replace(/\/+$/, "");
  } catch {
    return null;
  }
})();

/** 검색엔진에 색인을 허락하나 — 공개판만 */
export const INDEXABLE = EDITION === "public";

/** 사이트 설명 (홈·OG 기본값) */
export const SITE_DESCRIPTION =
  "MLB(1871–2025)·니그로리그 선수와 구단의 시즌별 기록, OPS+·wRC+·ERA+·FIP·WAR 같은 세이버메트릭스 지표, 리더보드와 질문별 분석을 한국어로 보는 기록실";

/** 경로 → 절대 주소 (SITE_URL이 없으면 경로 그대로) */
export function absoluteUrl(path: string): string {
  return SITE_URL ? `${SITE_URL}${path}` : path;
}

/** 검색 결과 설명 길이 — 한글은 120자 안팎에서 잘린다 */
const DESCRIPTION_MAX = 155;

export function clampDescription(text: string): string {
  const t = text.replace(/\s+/g, " ").trim();
  return t.length <= DESCRIPTION_MAX ? t : `${t.slice(0, DESCRIPTION_MAX - 1).trimEnd()}…`;
}

/**
 * 페이지 메타데이터: 제목·설명·정규 주소·Open Graph·Twitter 카드를 한 번에.
 * path는 쿼리 중 내용이 달라지는 것만 남긴 정규 경로(예: 분석의 ?view= 는 뺀다).
 */
export function pageMetadata({
  title,
  description,
  path,
  type = "website",
}: {
  title: string;
  description: string;
  path: string;
  type?: "website" | "article" | "profile";
}): Metadata {
  const desc = clampDescription(description);
  return {
    title,
    description: desc,
    alternates: { canonical: path },
    openGraph: { title: `${title} · ${SITE_NAME}`, description: desc, url: path, type, siteName: SITE_NAME, locale: "ko_KR" },
    twitter: { card: "summary", title: `${title} · ${SITE_NAME}`, description: desc },
  };
}

/** 빵 부스러기(BreadcrumbList) — 홈 다음부터 적는다 */
export function breadcrumbLd(items: { name: string; path: string }[]) {
  const all = [{ name: SITE_NAME, path: "/" }, ...items];
  return {
    "@context": "https://schema.org",
    "@type": "BreadcrumbList",
    itemListElement: all.map((it, i) => ({
      "@type": "ListItem",
      position: i + 1,
      name: it.name,
      item: absoluteUrl(it.path),
    })),
  };
}

/** 사이트를 만든 쪽 (JSON-LD publisher·creator) */
export const SITE_PUBLISHER = { "@type": "Organization", name: SITE_NAME } as const;

/** Lahman 데이터베이스 — 파생 지표·분석의 원 자료(CC BY-SA 3.0) */
export const LAHMAN_SOURCE = {
  "@type": "Dataset",
  name: "Lahman Baseball Database",
  url: "https://sabr.org/lahman-database/",
  license: "https://creativecommons.org/licenses/by-sa/3.0/",
} as const;
