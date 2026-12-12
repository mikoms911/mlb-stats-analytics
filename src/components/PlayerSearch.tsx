"use client";

import { useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";

interface SearchResult {
  playerID: string;
  fullName: string;
  debut: string;
}

/** variant="nav": 상단 점수판 내비 안의 작은 검색칸 */
export function PlayerSearch({ variant = "page" }: { variant?: "page" | "nav" }) {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<SearchResult[]>([]);
  const [open, setOpen] = useState(false);
  const router = useRouter();
  const containerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (query.trim().length < 2) {
      setResults([]);
      return;
    }

    const controller = new AbortController();
    const timer = setTimeout(() => {
      fetch(`/api/players/search?q=${encodeURIComponent(query)}`, { signal: controller.signal })
        .then((res) => res.json())
        .then((data) => setResults(data.results ?? []))
        .catch(() => {});
    }, 250);

    return () => {
      clearTimeout(timer);
      controller.abort();
    };
  }, [query]);

  useEffect(() => {
    function handleClickOutside(e: MouseEvent) {
      if (containerRef.current && !containerRef.current.contains(e.target as Node)) {
        setOpen(false);
      }
    }
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  function goTo(playerID: string) {
    setOpen(false);
    setQuery("");
    setResults([]);
    router.push(`/players/${playerID}`);
  }

  return (
    <div ref={containerRef} className="relative">
      <input
        type="text"
        value={query}
        onChange={(e) => {
          setQuery(e.target.value);
          setOpen(true);
        }}
        onFocus={() => setOpen(true)}
        placeholder={variant === "nav" ? "선수 검색" : "선수 이름 검색 (예: Trout, Ruth, Bonds)"}
        aria-label="선수 이름 검색"
        className={
          variant === "nav"
            ? "w-full rounded px-3 py-1.5 text-sm bg-white/10 text-white placeholder:text-white/60 border border-white/20 focus:outline-none focus:bg-white focus:text-gray-900 focus:placeholder:text-gray-400"
            : "w-full border border-gray-300 rounded px-4 py-3 text-base shadow-sm focus:outline-none focus:ring-2 focus:ring-blue-400"
        }
      />
      {open && results.length > 0 && (
        <ul className="absolute z-30 mt-1 w-full min-w-64 right-0 text-gray-900 bg-white border border-gray-300 rounded shadow-md max-h-72 overflow-y-auto">
          {results.map((r) => (
            <li key={r.playerID}>
              <button
                type="button"
                onClick={() => goTo(r.playerID)}
                className="w-full text-left px-3 py-2 text-sm hover:bg-gray-100 flex items-baseline justify-between"
              >
                <span>{r.fullName}</span>
                <span className="text-gray-400 text-xs">{r.debut}</span>
              </button>
            </li>
          ))}
        </ul>
      )}
      {open && query.trim().length >= 2 && results.length === 0 && (
        <div className="absolute z-30 mt-1 w-full min-w-64 right-0 bg-white border border-gray-300 rounded shadow-md px-3 py-2 text-sm text-gray-500">
          검색 결과가 없습니다.
        </div>
      )}
    </div>
  );
}
