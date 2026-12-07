import { FieldingSeason } from "@/lib/types";
import { computeFieldingTotals, formatAvg, formatIP } from "@/lib/stats";
import { withLeagueTotals } from "@/lib/seasonRows";
import { TeamLink } from "./TeamLink";

type ColumnKey = keyof FieldingSeason | "innDisplay";

const COLUMNS: { key: ColumnKey; label: string }[] = [
  { key: "year", label: "연도" },
  { key: "teamID", label: "Tm" },
  { key: "lgID", label: "Lg" },
  { key: "pos", label: "Pos" },
  { key: "G", label: "G" },
  { key: "GS", label: "GS" },
  { key: "innDisplay", label: "Inn" },
  { key: "PO", label: "PO" },
  { key: "A", label: "A" },
  { key: "E", label: "E" },
  { key: "DP", label: "DP" },
  { key: "fldPct", label: "Fld%" },
];

const LEFT_ALIGN: Set<ColumnKey> = new Set(["teamID", "lgID", "pos"]);

function renderCell(key: ColumnKey, season: FieldingSeason): string {
  if (key === "innDisplay") {
    return season.innOuts === null ? "—" : formatIP(season.innOuts);
  }
  const value = season[key as keyof FieldingSeason];
  if (value === null || value === undefined) return "—";
  if (key === "fldPct" && typeof value === "number") return formatAvg(value);
  return String(value);
}

// 수비는 포지션별로 행이 나뉘므로 같은 해·같은 리그·같은 포지션만 합친다.
function toLeagueTotal(group: FieldingSeason[]): FieldingSeason {
  const first = group[0];
  return {
    ...computeFieldingTotals(group),
    playerID: first.playerID,
    year: first.year,
    stint: 0,
    teamID: `${group.length}TM`,
    lgID: first.lgID,
    pos: first.pos,
  };
}

export function FieldingStatsTable({ seasons }: { seasons: FieldingSeason[] }) {
  const rows = withLeagueTotals(seasons, (s) => `${s.lgID}|${s.pos}`, toLeagueTotal);

  return (
    <div className="overflow-x-auto border border-gray-300 rounded">
      <table data-stat-table="fielding" className="stat-table min-w-full text-sm">
        <thead className="bg-gray-100 text-gray-700">
          <tr>
            {COLUMNS.map((col) => (
              <th
                key={col.key}
                className={`px-2 py-2 font-semibold whitespace-nowrap ${
                  LEFT_ALIGN.has(col.key) ? "text-left" : "text-right"
                }`}
              >
                {col.label}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, i) => (
            <tr
              key={`${row.value.year}-${row.value.lgID}-${row.value.pos}-${
                row.isTotal ? "T" : row.value.stint
              }`}
              className={
                row.isTotal ? "bg-gray-100 font-semibold" : i % 2 === 0 ? "bg-white" : "bg-gray-50"
              }
            >
              {COLUMNS.map((col) => (
                <td
                  key={col.key}
                  className={`px-2 py-1.5 whitespace-nowrap ${
                    LEFT_ALIGN.has(col.key) ? "text-left" : "text-right"
                  }`}
                >
                  {col.key === "teamID" && !row.isTotal ? (
                    <TeamLink teamID={row.value.teamID} year={row.value.year} />
                  ) : (
                    renderCell(col.key, row.value)
                  )}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
