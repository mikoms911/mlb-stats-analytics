import { PitchingSeason } from "@/lib/types";
import { computePitchingTotals, formatIP, formatRate2 } from "@/lib/stats";
import { withLeagueTotals } from "@/lib/seasonRows";
import { TeamLink } from "./TeamLink";

type ColumnKey = keyof PitchingSeason | "IPdisplay";

const COLUMNS: { key: ColumnKey; label: string }[] = [
  { key: "year", label: "연도" },
  { key: "teamID", label: "Tm" },
  { key: "lgID", label: "Lg" },
  { key: "W", label: "W" },
  { key: "L", label: "L" },
  { key: "ERA", label: "ERA" },
  { key: "G", label: "G" },
  { key: "GS", label: "GS" },
  { key: "CG", label: "CG" },
  { key: "SHO", label: "SHO" },
  { key: "SV", label: "SV" },
  { key: "IPdisplay", label: "IP" },
  { key: "H", label: "H" },
  { key: "R", label: "R" },
  { key: "ER", label: "ER" },
  { key: "HR", label: "HR" },
  { key: "BB", label: "BB" },
  { key: "SO", label: "SO" },
  { key: "WHIP", label: "WHIP" },
];

const LEFT_ALIGN: Set<ColumnKey> = new Set(["teamID", "lgID"]);
const RATE2_KEYS: Set<ColumnKey> = new Set(["ERA", "WHIP"]);
const BLANK_ON_CAREER: Set<ColumnKey> = new Set(["teamID", "lgID"]);

function renderCell(key: ColumnKey, season: PitchingSeason): string {
  if (key === "IPdisplay") return formatIP(season.IPouts);
  const value = season[key as keyof PitchingSeason];
  if (value === null || value === undefined) return "—";
  if (RATE2_KEYS.has(key) && typeof value === "number") return formatRate2(value);
  return String(value);
}

function toLeagueTotal(group: PitchingSeason[]): PitchingSeason {
  const first = group[0];
  return {
    ...computePitchingTotals(group),
    playerID: first.playerID,
    year: first.year,
    stint: 0,
    teamID: `${group.length}TM`,
    lgID: first.lgID,
  };
}

function Row({
  season,
  variant,
}: {
  season: PitchingSeason;
  variant: "stint" | "total" | "career";
}) {
  const isCareer = variant === "career";
  const rowClass =
    variant === "career"
      ? "bg-blue-50 font-bold border-t-2 border-gray-400"
      : variant === "total"
        ? "bg-gray-100 font-semibold"
        : undefined;

  return (
    <tr className={rowClass}>
      {COLUMNS.map((col) => {
        if (isCareer && col.key === "year") {
          return (
            <td key={col.key} className="px-2 py-2 text-left whitespace-nowrap">
              통산
            </td>
          );
        }
        if (isCareer && BLANK_ON_CAREER.has(col.key)) {
          return <td key={col.key} className="px-2 py-2" />;
        }
        return (
          <td
            key={col.key}
            className={`px-2 py-1.5 whitespace-nowrap ${
              LEFT_ALIGN.has(col.key) ? "text-left" : "text-right"
            }`}
          >
            {col.key === "teamID" && variant === "stint" ? (
              <TeamLink teamID={season.teamID} year={season.year} />
            ) : (
              renderCell(col.key, season)
            )}
          </td>
        );
      })}
    </tr>
  );
}

export function PitchingStatsTable({ seasons }: { seasons: PitchingSeason[] }) {
  const rows = withLeagueTotals(seasons, (s) => s.lgID, toLeagueTotal);

  const careerRow: PitchingSeason = {
    ...computePitchingTotals(seasons),
    playerID: seasons[0]?.playerID ?? "",
    year: 0,
    stint: 0,
    teamID: "",
    lgID: "",
  };

  return (
    <div className="overflow-x-auto border border-gray-300 rounded">
      <table className="min-w-full text-sm">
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
          {rows.map((row) => (
            <Row
              key={`${row.value.year}-${row.value.lgID}-${row.isTotal ? "T" : row.value.stint}`}
              season={row.value}
              variant={row.isTotal ? "total" : "stint"}
            />
          ))}
          <Row season={careerRow} variant="career" />
        </tbody>
      </table>
    </div>
  );
}
