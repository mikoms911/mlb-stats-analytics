import Link from "next/link";
import { isNpbEnabled } from "@/lib/leagues";

// NPB 기록실 공통 머리: 하위 메뉴 + 출처. 페이지 자체는 꺼져 있으면(데이터 없음) 각자 404를 낸다
export default function NpbLayout({ children }: LayoutProps<"/npb">) {
  if (!isNpbEnabled()) return children;
  return (
    <>
      <div className="border-b border-gray-200 bg-gray-50">
        <nav aria-label="NPB 메뉴" className="max-w-6xl mx-auto px-4 flex flex-wrap items-center gap-x-4 gap-y-1 py-1.5 text-sm">
          <Link href="/npb" className="font-bold text-board">
            NPB 기록실
          </Link>
          <Link href="/npb/leaders" className="text-gray-700 hover:text-board">
            리더보드
          </Link>
          <Link href="/npb/teams" className="text-gray-700 hover:text-board">
            구단
          </Link>
          <Link href="/glossary#npb" className="text-gray-700 hover:text-board">
            NPB 기록 안내
          </Link>
          <span className="ml-auto text-xs text-gray-600">
            기록 출처{" "}
            <a className="underline" href="https://ja.wikipedia.org/">
              일본어 위키백과
            </a>{" "}
            ·{" "}
            <a className="underline" href="https://creativecommons.org/licenses/by-sa/4.0/deed.ko">
              CC BY-SA 4.0
            </a>
          </span>
        </nav>
      </div>
      {children}
    </>
  );
}
