"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

// 상단 내비. 현재 위치를 색·밑줄과 aria-current로 함께 알린다.
const ITEMS = [
  { href: "/", label: "홈" },
  { href: "/leaders", label: "리더보드" },
  { href: "/teams", label: "팀" },
  { href: "/analysis", label: "분석" },
  { href: "/glossary", label: "용어집" },
] as const;

function isCurrent(pathname: string, href: string): boolean {
  if (href === "/") return pathname === "/";
  return pathname === href || pathname.startsWith(`${href}/`);
}

export default function MainNav() {
  const pathname = usePathname() ?? "/";
  return (
    <nav aria-label="주 메뉴" className="border-b border-gray-200 bg-white">
      <div className="max-w-5xl mx-auto px-4 flex gap-4 text-sm font-medium">
        {ITEMS.map(({ href, label }) => {
          const current = isCurrent(pathname, href);
          return (
            <Link
              key={href}
              href={href}
              aria-current={current ? "page" : undefined}
              className={`py-3 border-b-2 -mb-px ${
                current
                  ? "border-blue-600 text-blue-700 font-semibold"
                  : "border-transparent text-gray-700 hover:text-blue-600"
              }`}
            >
              {label}
            </Link>
          );
        })}
      </div>
    </nav>
  );
}
