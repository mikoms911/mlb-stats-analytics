import type { MetadataRoute } from "next";
import { INDEXABLE, SITE_URL } from "@/lib/seo";

// robots.txt — 공개판만 크롤링을 허락한다(로컬 열람판은 공개 배포 금지 자료가 섞여 있다). docs/seo.md
// 답변 엔진(AI 검색) 크롤러도 막지 않는다: 원 자료 Lahman이 CC BY-SA라 인용·재사용이 허락된 내용이다.
export default function robots(): MetadataRoute.Robots {
  if (!INDEXABLE) return { rules: { userAgent: "*", disallow: "/" } };
  return {
    rules: { userAgent: "*", allow: "/", disallow: "/api/" },
    ...(SITE_URL ? { sitemap: `${SITE_URL}/sitemap.xml` } : {}),
  };
}
