import Link from "next/link";
import { isKboEnabled } from "@/lib/leagues";

// KBO 기록실 공통 머리: 하위 메뉴 + 이용 조건. 페이지 자체는 꺼져 있으면(공개판·데이터 없음) 각자 404를 낸다
export default function KboLayout({ children }: LayoutProps<"/kbo">) {
  if (!isKboEnabled()) return children;
  return (
    <>
      <div className="border-b border-gray-200 bg-gray-50">
        <nav aria-label="KBO 메뉴" className="max-w-6xl mx-auto px-4 flex flex-wrap items-center gap-x-4 gap-y-1 py-1.5 text-sm">
          <Link href="/kbo" className="font-bold text-board">
            KBO 기록실
          </Link>
          <Link href="/kbo/leaders" className="text-gray-700 hover:text-board">
            리더보드
          </Link>
          <Link href="/kbo/teams" className="text-gray-700 hover:text-board">
            구단
          </Link>
          <Link href="/glossary#kbo" className="text-gray-700 hover:text-board">
            KBO 기록 안내
          </Link>
          <span className="ml-auto text-xs text-amber-800">로컬 열람판 전용 · 기록 출처 MyKBO Stats</span>
        </nav>
      </div>
      {children}
    </>
  );
}
