import Link from "next/link";
import { getPlayerSplits, getSplitYears, SplitGroup } from "@/lib/splits";
import { formatAvg } from "@/lib/stats";

// 선수 페이지 스플릿 표 (1969년~, Retrosheet). 연도는 ?splitYear= 로 고르고 기본은 합계(1969년 전 시즌은 없어 '통산'이 아니다).
// 행이 6개뿐이라 묶음 탭 없이 한 표로. 타자는 성적, 투수는 상대 타자 성적(피안타율 등)

const RETROSHEET_NOTICE =
  "The information used here was obtained free of charge from and is copyrighted by Retrosheet. Interested parties may contact Retrosheet at www.retrosheet.org.";

const rate = (v: number | null) => (v === null ? "—" : formatAvg(v));

export function SplitsTable({
  group,
  playerID,
  year,
}: {
  group: SplitGroup;
  playerID: string;
  /** null = 스플릿 기록이 있는 전 시즌 합계(1969년~). 고른 해에 기록이 없으면 합계로 */
  year: number | null;
}) {
  const years = getSplitYears(group, playerID);
  if (years.length === 0) return null;
  const selected = year !== null && years.includes(year) ? year : null;
  const rows = getPlayerSplits(group, playerID, selected);
  const isPitching = group === "pitching";
  const anchor = `splits-${group}`;
  const href = (y: number | null) => `/players/${playerID}${y === null ? "" : `?splitYear=${y}`}#${anchor}`;
  const columns = ["PA", "AB", "H", "2B", "3B", "HR", "BB", "SO", isPitching ? "피안타율" : "BA", "OBP", "SLG", "OPS"];

  return (
    <section id={anchor} className="mb-10 scroll-mt-4">
      <div className="flex items-baseline justify-between mb-2 gap-3 flex-wrap">
        <h2 className="text-xl font-bold text-gray-900">
          {isPitching ? "투구 스플릿 (상대 타자 성적)" : "타격 스플릿"}
          <span className="ml-2 text-sm font-normal text-gray-500">
            {selected ?? `합계 ${years[0]}–${years[years.length - 1]}`}
          </span>
        </h2>
      </div>
      <nav aria-label="스플릿 연도" className="flex flex-wrap gap-1 mb-2 text-xs">
        {[null, ...years.slice().reverse()].map((y) => (
          <Link
            key={y ?? "career"}
            href={href(y)}
            scroll={false}
            aria-current={y === selected ? "page" : undefined}
            className={`px-2 py-0.5 rounded border font-num tabular-nums ${
              y === selected ? "bg-gray-800 text-white border-gray-800" : "border-gray-300 text-gray-700 hover:bg-gray-100"
            }`}
          >
            {y ?? "합계"}
          </Link>
        ))}
      </nav>
      <div className="overflow-x-auto border border-gray-300 rounded">
        <table data-stat-table={`splits-${group}`} className="stat-table min-w-full text-sm">
          <thead className="bg-gray-100 text-gray-700">
            <tr>
              <th className="px-2 py-2 text-left font-semibold whitespace-nowrap">구분</th>
              {columns.map((c) => (
                <th key={c} className="px-2 py-2 text-right font-semibold whitespace-nowrap">{c}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.split} className={r.split === "empty" ? "border-t-2 border-gray-300" : undefined}>
                <td className="px-2 py-1.5 whitespace-nowrap">{r.label}</td>
                {[r.PA, r.AB, r.H, r.b2, r.b3, r.HR, r.BB, r.SO].map((v, j) => (
                  <td key={j} className="px-2 py-1.5 text-right whitespace-nowrap">{v.toLocaleString("en-US")}</td>
                ))}
                {[r.BA, r.OBP, r.SLG, r.OPS].map((v, j) => (
                  <td key={`r${j}`} className="px-2 py-1.5 text-right whitespace-nowrap">{rate(v)}</td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="mt-1.5 text-xs text-gray-500">
        1969년부터, 정규 시즌. 득점권·만루는 주자 있음에 포함. 자료: Chadwick retrosplits (ODbL) ·{" "}
        <span lang="en">{RETROSHEET_NOTICE}</span>
      </p>
    </section>
  );
}
