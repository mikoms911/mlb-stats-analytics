import type { Metadata } from "next";
import Link from "next/link";
import { Geist, Geist_Mono } from "next/font/google";
import "./globals.css";

const geistSans = Geist({
  variable: "--font-geist-sans",
  subsets: ["latin"],
});

const geistMono = Geist_Mono({
  variable: "--font-geist-mono",
  subsets: ["latin"],
});

export const metadata: Metadata = {
  title: "야구 기록 목업",
  description: "baseball-reference.com 스타일의 선수 기록 목업",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html
      lang="en"
      className={`${geistSans.variable} ${geistMono.variable} h-full antialiased`}
    >
      <body className="min-h-full flex flex-col">
        <nav className="border-b border-gray-200 bg-white">
          <div className="max-w-5xl mx-auto px-4 py-3 flex gap-4 text-sm font-medium">
            <Link href="/" className="text-gray-700 hover:text-blue-600">
              홈
            </Link>
            <Link href="/leaders" className="text-gray-700 hover:text-blue-600">
              리더보드
            </Link>
            <Link href="/teams" className="text-gray-700 hover:text-blue-600">
              팀
            </Link>
            <Link href="/analysis" className="text-gray-700 hover:text-blue-600">
              분석
            </Link>
            <Link href="/glossary" className="text-gray-700 hover:text-blue-600">
              용어집
            </Link>
          </div>
        </nav>
        {children}
      </body>
    </html>
  );
}
