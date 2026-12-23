"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { PlayerSearch } from "./PlayerSearch";
import { SITE_NAME } from "@/lib/site";

// 상단 점수판 내비: 사이트 이름 + 어디서든 쓰는 선수 검색 + 메뉴.
// 현재 위치는 호박색 밑줄과 aria-current로 함께 알린다.
const ITEMS = [
  { href: "/leaders", label: "리더보드" },
  { href: "/teams", label: "팀" },
  { href: "/postseason", label: "포스트시즌" },
  { href: "/analysis", label: "분석" },
  { href: "/kbo", label: "KBO", optional: true },
  { href: "/npb", label: "NPB", optional: true },
  { href: "/glossary", label: "용어집" },
  { href: "/sitemap", label: "사이트맵" },
] as const;

function isCurrent(pathname: string, href: string): boolean {
  return pathname === href || pathname.startsWith(`${href}/`);
}

/** rooms: 켜져 있는 다른 리그 기록실의 주소. KBO·NPB는 데이터가 있는 판에서만 (서버 레이아웃이 lib/leagues.ts로 정해 넘긴다) */
export default function MainNav({ rooms = [] }: { rooms?: string[] }) {
  const pathname = usePathname() ?? "/";
  const items = ITEMS.filter((i) => !("optional" in i) || rooms.includes(i.href));
  return (
    <header className="bg-board text-white">
      <div className="max-w-6xl mx-auto px-4 flex flex-wrap items-center gap-x-6">
        <Link
          href="/"
          aria-current={pathname === "/" ? "page" : undefined}
          className="py-2.5 text-lg font-extrabold tracking-tight flex items-center gap-1.5"
        >
          <span aria-hidden className="inline-block w-2.5 h-2.5 rounded-full bg-amber-board" />
          {SITE_NAME}
        </Link>
        <nav aria-label="주 메뉴" className="order-3 sm:order-2 w-full sm:w-auto -mx-1 flex gap-1 text-sm font-medium overflow-x-auto">
          {items.map(({ href, label }) => {
            const current = isCurrent(pathname, href);
            return (
              <Link
                key={href}
                href={href}
                aria-current={current ? "page" : undefined}
                className={`px-1 sm:px-2 py-2.5 border-b-[3px] whitespace-nowrap ${
                  current
                    ? "border-amber-board text-white font-semibold"
                    : "border-transparent text-white/75 hover:text-white"
                }`}
              >
                {label}
              </Link>
            );
          })}
        </nav>
        {/* 홈에는 큰 검색칸이 있으니 내비 검색은 다른 화면에서만 */}
        {pathname !== "/" && (
          <div className="order-2 sm:order-3 flex-1 min-w-36 max-w-64 ml-auto">
            <PlayerSearch variant="nav" />
          </div>
        )}
      </div>
    </header>
  );
}
