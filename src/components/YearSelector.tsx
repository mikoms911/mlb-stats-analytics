"use client";

import { useRouter } from "next/navigation";

export function YearSelector({
  years,
  selected,
  basePath,
  paramName,
  extraParams,
}: {
  years: number[];
  selected: number;
  basePath: string;
  paramName: string;
  extraParams?: Record<string, string>;
}) {
  const router = useRouter();

  function hrefFor(year: number): string {
    const params = new URLSearchParams(extraParams);
    params.set(paramName, String(year));
    return `${basePath}?${params.toString()}`;
  }

  const ascending = [...years].sort((a, b) => a - b);
  const idx = ascending.indexOf(selected);
  const prevYear = idx > 0 ? ascending[idx - 1] : null;
  const nextYear = idx >= 0 && idx < ascending.length - 1 ? ascending[idx + 1] : null;

  return (
    <div className="flex items-center gap-2">
      <button
        type="button"
        disabled={prevYear === null}
        onClick={() => prevYear !== null && router.push(hrefFor(prevYear))}
        className="px-2 py-1 border border-gray-300 rounded text-sm hover:bg-gray-100 disabled:opacity-40 disabled:hover:bg-transparent"
        aria-label="이전 연도"
      >
        ◀
      </button>
      <select
        value={selected}
        onChange={(e) => router.push(hrefFor(Number(e.target.value)))}
        className="border border-gray-300 rounded px-2 py-1 text-sm"
      >
        {[...years]
          .sort((a, b) => b - a)
          .map((y) => (
            <option key={y} value={y}>
              {y}
            </option>
          ))}
      </select>
      <button
        type="button"
        disabled={nextYear === null}
        onClick={() => nextYear !== null && router.push(hrefFor(nextYear))}
        className="px-2 py-1 border border-gray-300 rounded text-sm hover:bg-gray-100 disabled:opacity-40 disabled:hover:bg-transparent"
        aria-label="다음 연도"
      >
        ▶
      </button>
    </div>
  );
}
