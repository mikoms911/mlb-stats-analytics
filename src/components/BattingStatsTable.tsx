import { BattingSeason } from "@/lib/types";
import { computeBattingTotals, formatAvg } from "@/lib/stats";
import { isSeasonBattingLeader, isBattingLeaderKey } from "@/lib/leaders";
import { withLeagueTotals } from "@/lib/seasonRows";
import { TeamLink } from "./TeamLink";

type ColumnKey = keyof BattingSeason;

const COLUMNS: { key: ColumnKey; label: string }[] = [
  { key: "year", label: "연도" },
  { key: "age", label: "나이" },
  { key: "teamID", label: "Tm" },
  { key: "lgID", label: "Lg" },
  { key: "G", label: "G" },
  { key: "PA", label: "PA" },
  { key: "AB", label: "AB" },
  { key: "R", label: "R" },
  { key: "H", label: "H" },
  { key: "doubles", label: "2B" },
  { key: "triples", label: "3B" },
  { key: "HR", label: "HR" },
  { key: "RBI", label: "RBI" },
  { key: "SB", label: "SB" },
  { key: "CS", label: "CS" },
  { key: "BB", label: "BB" },
  { key: "SO", label: "SO" },
  { key: "BA", label: "BA" },
  { key: "OBP", label: "OBP" },
  { key: "SLG", label: "SLG" },
  { key: "OPS", label: "OPS" },
  { key: "OPSplus", label: "OPS+" },
];

const LEFT_ALIGN: Set<ColumnKey> = new Set(["teamID", "lgID"]);
const RATE_KEYS: Set<ColumnKey> = new Set(["BA", "OBP", "SLG", "OPS"]);
const BLANK_ON_CAREER: Set<ColumnKey> = new Set(["age", "teamID", "lgID"]);

function renderCell(key: ColumnKey, value: BattingSeason[ColumnKey]): string {
  if (value === null || value === undefined) return "—";
  if (RATE_KEYS.has(key) && typeof value === "number") return formatAvg(value);
  return String(value);
}

function toLeagueTotal(group: BattingSeason[]): BattingSeason {
  const first = group[0];
  return {
    ...computeBattingTotals(group),
    playerID: first.playerID,
    year: first.year,
    stint: 0,
    age: first.age,
    // bbref처럼 합쳐진 팀 수를 팀 칸에 표시한다(2TM = 두 팀 합계).
    teamID: `${group.length}TM`,
    lgID: first.lgID,
  };
}

function Row({
  season,
  variant,
  highlightable,
}: {
  season: BattingSeason;
  variant: "stint" | "total" | "career";
  highlightable: boolean;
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

        const value = season[col.key];
        const isLeader =
          highlightable &&
          isBattingLeaderKey(col.key) &&
          isSeasonBattingLeader(season.year, season.lgID, col.key, season.playerID, value as number | null);

        return (
          <td
            key={col.key}
            className={`px-2 py-1.5 whitespace-nowrap ${
              LEFT_ALIGN.has(col.key) ? "text-left" : "text-right"
            } ${isLeader ? "font-bold bg-amber-100 text-amber-900 rounded" : ""}`}
          >
            {col.key === "teamID" && variant === "stint" ? (
              <TeamLink teamID={season.teamID} year={season.year} />
            ) : (
              renderCell(col.key, value)
            )}
          </td>
        );
      })}
    </tr>
  );
}

export function BattingStatsTable({ seasons }: { seasons: BattingSeason[] }) {
  const rows = withLeagueTotals(seasons, (s) => s.lgID, toLeagueTotal);

  const careerRow: BattingSeason = {
    ...computeBattingTotals(seasons),
    playerID: seasons[0]?.playerID ?? "",
    year: 0,
    stint: 0,
    age: null,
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
              highlightable={row.isGroupTotal}
            />
          ))}
          <Row season={careerRow} variant="career" highlightable={false} />
        </tbody>
      </table>
    </div>
  );
}
