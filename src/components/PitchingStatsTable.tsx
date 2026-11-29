import { PitchingSeason } from "@/lib/types";
import { computePitchingTotals, formatCustom, formatIP, formatRate2 } from "@/lib/stats";
import { withLeagueTotals } from "@/lib/seasonRows";
import {
  getPitchingDerived,
  getCareerPitchingDerived,
  getCustomOutputs,
  getCustomValues,
  getCareerCustomValues,
  CustomOutputDef,
} from "@/lib/derived";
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
  // bbref와 같은 위치·순서(WHIP 앞)
  { key: "ERAplus", label: "ERA+" },
  { key: "FIP", label: "FIP" },
  { key: "WHIP", label: "WHIP" },
];

const LEFT_ALIGN: Set<ColumnKey> = new Set(["teamID", "lgID"]);
const RATE2_KEYS: Set<ColumnKey> = new Set(["ERA", "FIP", "WHIP"]);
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
    // ERA+·FIP는 팀별 값을 평균 내면 틀린다(구장·이닝이 다름). 파이프라인의 합계 행(stint 0) 값을 쓴다.
    ...getPitchingDerived(first.playerID, first.year, first.lgID, 0),
    custom: getCustomValues("pitching", first.playerID, first.year, first.lgID, 0),
  };
}

function Row({
  season,
  variant,
  customColumns,
}: {
  season: PitchingSeason;
  variant: "stint" | "total" | "career";
  customColumns: CustomOutputDef[];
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
      {customColumns.map((col) => (
        <td key={`custom-${col.key}`} className="px-2 py-1.5 whitespace-nowrap text-right">
          {formatCustom(season.custom[col.key], col.format)}
        </td>
      ))}
    </tr>
  );
}

export function PitchingStatsTable({ seasons }: { seasons: PitchingSeason[] }) {
  const rows = withLeagueTotals(seasons, (s) => s.lgID, toLeagueTotal);
  const customColumns = getCustomOutputs("pitching");
  const playerID = seasons[0]?.playerID ?? "";

  const careerRow: PitchingSeason = {
    ...computePitchingTotals(seasons),
    playerID,
    year: 0,
    stint: 0,
    teamID: "",
    lgID: "",
    ...getCareerPitchingDerived(playerID),
    custom: getCareerCustomValues("pitching", playerID),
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
            {customColumns.map((col) => (
              <th
                key={`custom-${col.key}`}
                title={`사용자 지표 — ${col.description}`}
                className="px-2 py-2 font-semibold whitespace-nowrap text-right text-violet-800 bg-violet-50"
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
              customColumns={customColumns}
            />
          ))}
          <Row season={careerRow} variant="career" customColumns={customColumns} />
        </tbody>
      </table>
    </div>
  );
}
