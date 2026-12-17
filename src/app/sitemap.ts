import type { MetadataRoute } from "next";
import { INDEXABLE, SITE_URL } from "@/lib/seo";
import { getActiveFranchises, getPlayerSearchIndex } from "@/lib/lahman";
import { getAnalyses } from "@/lib/analysis";

// sitemap.xml — 공개판 + SITE_URL이 있을 때만 채운다(절대 주소가 필요하다). docs/seo.md
// 선수 약 2만 4천 명 + 구단·분석·고정 화면 → 한 파일 상한(5만 개) 안이라 나누지 않는다.
// 리더보드의 연도·리그(?year=·?lg=)와 분석 탭(?view=)은 같은 화면의 다른 보기라 넣지 않는다.
export default function sitemap(): MetadataRoute.Sitemap {
  if (!INDEXABLE || !SITE_URL) return [];
  const url = (path: string) => `${SITE_URL}${path}`;
  const fixed: MetadataRoute.Sitemap = [
    { url: url("/"), changeFrequency: "monthly", priority: 1 },
    { url: url("/leaders"), changeFrequency: "monthly", priority: 0.8 },
    { url: url("/analysis"), changeFrequency: "monthly", priority: 0.8 },
    { url: url("/teams"), changeFrequency: "yearly", priority: 0.7 },
    { url: url("/glossary"), changeFrequency: "yearly", priority: 0.7 },
    { url: url("/sitemap"), changeFrequency: "yearly", priority: 0.3 },
  ];
  const analyses = getAnalyses().map((a) => ({ url: url(`/analysis/${a.id}`), changeFrequency: "yearly" as const, priority: 0.7 }));
  const teams = getActiveFranchises().map((f) => ({ url: url(`/teams/${f.franchID}`), changeFrequency: "yearly" as const, priority: 0.6 }));
  // 경기 기록이 있는 선수만(데뷔일 없는 인물 — 감독·심판 등 — 은 빈 화면이라 뺀다)
  const players = getPlayerSearchIndex()
    .filter((p) => p.debut)
    .map((p) => ({ url: url(`/players/${p.playerID}`), changeFrequency: "yearly" as const, priority: 0.5 }));
  return [...fixed, ...analyses, ...teams, ...players];
}
