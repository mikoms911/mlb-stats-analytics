import { PitchingSeason } from "@/lib/types";
import { computePitchingTotals, formatCustom, formatIP, formatRate2 } from "@/lib/stats";
import { totalRowLabel, withLeagueTotals, yearLabel } from "@/lib/seasonRows";
import type { CustomOutputDef, ColumnGroup } from "@/lib/derived";
import { requireLeague, type League, type LeagueId } from "@/lib/leagues";
import { buildTabs, sortByGroup } from "@/lib/columnGroups";
import { ColumnGroupTabs } from "./ColumnGroupTabs";
import { TeamLink } from "./TeamLink";

type ColumnKey = keyof PitchingSeason | "IPdisplay";

// group: 컬럼 묶음 탭 (fixed는 항상 보임). 탭 동작은 ColumnGroupTabs + globals.css
const COLUMNS: { key: ColumnKey; label: string; group: ColumnGroup }[] = [
  { key: "year", label: "연도", group: "fixed" },
  { key: "teamID", label: "Tm", group: "fixed" },
  { key: "lgID", label: "Lg", group: "fixed" },
  { key: "W", label: "W", group: "standard" },
  { key: "L", label: "L", group: "standard" },
  { key: "ERA", label: "ERA", group: "standard" },
  { key: "G", label: "G", group: "standard" },
  { key: "GS", label: "GS", group: "standard" },
  { key: "CG", label: "CG", group: "standard" },
  { key: "SHO", label: "SHO", group: "standard" },
  { key: "SV", label: "SV", group: "standard" },
  // 홀드: 기록이 있는 리그(KBO·NPB)만 보인다 — PitchingStatsTable이 리그 features.holds로 거른다
  { key: "HLD", label: "HLD", group: "standard" },
  { key: "IPdisplay", label: "IP", group: "standard" },
  { key: "H", label: "H", group: "standard" },
  { key: "R", label: "R", group: "standard" },
  { key: "ER", label: "ER", group: "standard" },
  { key: "HR", label: "HR", group: "standard" },
  { key: "BB", label: "BB", group: "standard" },
  { key: "SO", label: "SO", group: "standard" },
  // bbref와 같은 위치·순서(WHIP 앞)
  { key: "ERAplus", label: "ERA+", group: "advanced" },
  { key: "FIP", label: "FIP", group: "advanced" },
  { key: "WHIP", label: "WHIP", group: "standard" },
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

function toLeagueTotal(L: League, group: PitchingSeason[]): PitchingSeason {
  const first = group[0];
  return {
    ...computePitchingTotals(group),
    playerID: first.playerID,
    year: first.year,
    stint: 0,
    teamID: totalRowLabel(group),
    lgID: first.lgID,
    // ERA+·FIP는 팀별 값을 평균 내면 틀린다(구장·이닝이 다름). 파이프라인의 합계 행(stint 0) 값을 쓴다.
    ...L.derived.getPitchingDerived(first.playerID, first.year, first.lgID, 0),
    custom: L.derived.getCustomValues("pitching", first.playerID, first.year, first.lgID, 0),
  };
}

function Row({
  L,
  columns,
  season,
  variant,
  customColumns,
}: {
  L: League;
  columns: typeof COLUMNS;
  season: PitchingSeason;
  variant: "stint" | "total" | "career";
  customColumns: CustomOutputDef[];
}) {
  const isCareer = variant === "career";
  const rowClass =
    variant === "career"
      ? "font-bold border-t-2 border-gray-800"
      : variant === "total"
        ? "bg-gray-100 font-semibold"
        : undefined;

  return (
    <tr className={rowClass}>
      {columns.map((col) => {
        if (isCareer && col.key === "year") {
          return (
            <td key={col.key} data-col-group={col.group} className="px-2 py-2 text-left whitespace-nowrap">
              통산
            </td>
          );
        }
        if (isCareer && BLANK_ON_CAREER.has(col.key)) {
          return <td key={col.key} data-col-group={col.group} className="px-2 py-2" />;
        }
        return (
          <td
            key={col.key}
            data-col-group={col.group}
            className={`px-2 py-1.5 whitespace-nowrap ${
              LEFT_ALIGN.has(col.key) ? "text-left" : "text-right"
            }`}
          >
            {col.key === "teamID" && variant === "stint" ? (
              <TeamLink teamID={season.teamID} year={season.year} league={L.id} />
            ) : col.key === "year" ? (
              yearLabel(season)
            ) : (
              renderCell(col.key, season)
            )}
          </td>
        );
      })}
      {customColumns.map((col) => (
        <td key={`custom-${col.key}`} data-col-group={col.columnGroup} className="px-2 py-1.5 whitespace-nowrap text-right">
          {formatCustom(season.custom[col.key], col.format)}
        </td>
      ))}
    </tr>
  );
}

export function PitchingStatsTable({ seasons, league = "mlb" }: { seasons: PitchingSeason[]; league?: LeagueId }) {
  const L = requireLeague(league);
  // 홀드는 기록이 있는 리그만, Lg는 리그가 여럿인 리그만
  const columns = COLUMNS.filter(
    (c) => (c.key !== "HLD" || L.features.holds) && (c.key !== "lgID" || L.features.leagueFilter),
  );
  const rows = withLeagueTotals(seasons, (s) => s.lgID, (group) => toLeagueTotal(L, group));
  const customColumns = sortByGroup(L.derived.getCustomOutputs("pitching"));
  const playerID = seasons[0]?.playerID ?? "";

  const careerRow: PitchingSeason = {
    ...computePitchingTotals(seasons),
    playerID,
    year: 0,
    stint: 0,
    teamID: "",
    lgID: "",
    ...L.derived.getCareerPitchingDerived(playerID),
    custom: L.derived.getCareerCustomValues("pitching", playerID),
  };

  return (
    <ColumnGroupTabs tabs={buildTabs(customColumns)} defaultTab="standard" label="투구 기록 컬럼 묶음">
    <div className="overflow-x-auto border border-gray-300 rounded">
      <table data-stat-table="pitching" className="stat-table min-w-full text-sm">
        <thead className="bg-gray-100 text-gray-700">
          <tr>
            {columns.map((col) => (
              <th
                key={col.key}
                data-col-group={col.group}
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
                data-col-group={col.columnGroup}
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
              L={L}
              columns={columns}
              season={row.value}
              variant={row.isTotal ? "total" : "stint"}
              customColumns={customColumns}
            />
          ))}
          <Row L={L} columns={columns} season={careerRow} variant="career" customColumns={customColumns} />
        </tbody>
      </table>
    </div>
    </ColumnGroupTabs>
  );
}
