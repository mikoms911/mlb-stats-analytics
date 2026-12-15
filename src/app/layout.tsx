import type { Metadata } from "next";
import { Barlow_Condensed, Noto_Sans_KR } from "next/font/google";
import MainNav from "@/components/MainNav";
import { SiteFooter } from "@/components/SiteFooter";
import { SITE_NAME, SITE_TAGLINE } from "@/lib/site";
import { isKboEnabled } from "@/lib/leagues";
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

export const metadata: Metadata = {
  title: { default: SITE_NAME, template: `%s · ${SITE_NAME}` },
  description: SITE_TAGLINE,
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html
      lang="ko"
      className={`${notoSansKr.variable} ${barlowCondensed.variable} h-full antialiased`}
    >
      <body className="min-h-full flex flex-col">
        <MainNav kboEnabled={isKboEnabled()} />
        {children}
        <SiteFooter />
      </body>
    </html>
  );
}
