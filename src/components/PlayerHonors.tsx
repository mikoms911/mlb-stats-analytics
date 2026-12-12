import { getPlayerHonors } from "@/lib/lahman";

// 선수 이름 아래 수상·영예 줄: 명예의 전당 · 올스타 · 주요 상(Lahman AwardsPlayers)
// 연도는 칩 아래에 작게 — 여러 번 받은 상도 언제 받았는지 바로 보이게

/** 연속 연도는 범위로 묶는다: 1957, 1958, 1959, 1962 → 1957–59, 1962 */
function formatYears(years: number[]): string {
  const parts: string[] = [];
  for (let i = 0; i < years.length; ) {
    let j = i;
    while (j + 1 < years.length && years[j + 1] === years[j] + 1) j++;
    parts.push(j > i ? `${years[i]}–${String(years[j]).slice(-2)}` : String(years[i]));
    i = j + 1;
  }
  return parts.join(", ");
}

function Chip({ label, count, years, strong }: { label: string; count?: number; years?: string; strong?: boolean }) {
  return (
    <li
      className={`rounded border px-2.5 py-1 ${
        strong ? "bg-amber-board/15 border-amber-board text-gray-900" : "bg-white border-gray-300 text-gray-800"
      }`}
    >
      <span className="text-sm font-semibold">
        {label}
        {count !== undefined && count > 1 && <span className="font-num ml-1 tabular-nums">×{count}</span>}
      </span>
      {years && <span className="block font-num text-xs text-gray-500 tabular-nums">{years}</span>}
    </li>
  );
}

export function PlayerHonors({ playerID }: { playerID: string }) {
  const h = getPlayerHonors(playerID);
  if (!h.hallOfFameYear && h.allStarCount === 0 && h.awards.length === 0) return null;

  return (
    <section aria-label="수상·영예" className="mb-6">
      <ul className="flex flex-wrap gap-2">
        {h.hallOfFameYear && <Chip label="명예의 전당" years={String(h.hallOfFameYear)} strong />}
        {h.allStarCount > 0 && (
          <Chip label="올스타" count={h.allStarCount} years={formatYears(h.allStarYears)} />
        )}
        {h.awards.map((a) => (
          <Chip
            key={a.label}
            label={a.label}
            count={a.years.length}
            years={formatYears(a.years)}
            strong={a.label === "MVP" || a.label === "사이영상"}
          />
        ))}
      </ul>
    </section>
  );
}
