import type { Metadata } from "next";
import { Barlow_Condensed, Noto_Sans_KR } from "next/font/google";
import MainNav from "@/components/MainNav";
import { SiteFooter } from "@/components/SiteFooter";
import { SITE_NAME } from "@/lib/site";
import { enabledRecordRooms } from "@/lib/leagues";
import { INDEXABLE, SITE_DESCRIPTION, SITE_URL, absoluteUrl } from "@/lib/seo";
import { JsonLd } from "@/components/JsonLd";
import "./globals.css";

// 본문·제목: 한글 글꼴. Google CSS가 한글을 unicode-range 조각으로 나눠 주므로
// 미리 불러오기(preload)는 latin 조각만 하고 한글 조각은 쓰일 때 받는다.
const notoSansKr = Noto_Sans_KR({
  variable: "--font-noto-sans-kr",
  subsets: ["latin"],
});

// 기록표 숫자: 좁은 숫자 글꼴 → 같은 폭에 열이 더 들어간다
const barlowCondensed = Barlow_Condensed({
  variable: "--font-barlow-condensed",
  subsets: ["latin"],
  weight: ["400", "600", "700"],
});

// 검색·공유 기본값. 페이지는 lib/seo.ts의 pageMetadata로 제목·설명·정규 주소를 덮는다 (docs/seo.md)
export const metadata: Metadata = {
  ...(SITE_URL ? { metadataBase: new URL(SITE_URL) } : {}),
  title: { default: SITE_NAME, template: `%s · ${SITE_NAME}` },
  description: SITE_DESCRIPTION,
  applicationName: SITE_NAME,
  // 로컬 열람판은 공개 배포 금지 자료(Savant·KBO)가 섞여 있어 어떤 경우에도 색인하지 않는다
  robots: INDEXABLE ? { index: true, follow: true } : { index: false, follow: false },
  openGraph: { siteName: SITE_NAME, locale: "ko_KR", type: "website" },
};

/** 사이트 전체를 설명하는 구조화 데이터 — 답변 엔진이 사이트 이름·언어·주제를 고르게 읽는다 */
const WEBSITE_LD = {
  "@context": "https://schema.org",
  "@type": "WebSite",
  name: SITE_NAME,
  url: absoluteUrl("/"),
  inLanguage: "ko",
  description: SITE_DESCRIPTION,
  about: { "@type": "Thing", name: "야구 기록" },
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html
      lang="ko"
      className={`${notoSansKr.variable} ${barlowCondensed.variable} h-full antialiased`}
    >
      <body className="min-h-full flex flex-col">
        <JsonLd data={WEBSITE_LD} />
        <MainNav rooms={enabledRecordRooms().map((r) => r.href)} />
        {children}
        <SiteFooter />
      </body>
    </html>
  );
}
