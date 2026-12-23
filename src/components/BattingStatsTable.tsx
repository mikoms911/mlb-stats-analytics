import { BattingSeason } from "@/lib/types";
import { computeBattingTotals, formatAvg, formatCustom } from "@/lib/stats";
import { totalRowLabel, withLeagueTotals, yearLabel } from "@/lib/seasonRows";
import type { CustomOutputDef, ColumnGroup } from "@/lib/derived";
import { requireLeague, type League, type LeagueId } from "@/lib/leagues";
import { buildTabs, sortByGroup } from "@/lib/columnGroups";
import { ColumnGroupTabs } from "./ColumnGroupTabs";
import { TeamLink } from "./TeamLink";

type ColumnKey = keyof BattingSeason;

// group: 컬럼 묶음 탭 (fixed는 항상 보임). 탭 동작은 ColumnGroupTabs + globals.css
const COLUMNS: { key: ColumnKey; label: string; group: ColumnGroup }[] = [
  { key: "year", label: "연도", group: "fixed" },
  { key: "age", label: "나이", group: "fixed" },
  { key: "teamID", label: "Tm", group: "fixed" },
  { key: "lgID", label: "Lg", group: "fixed" },
  { key: "G", label: "G", group: "standard" },
  { key: "PA", label: "PA", group: "standard" },
  { key: "AB", label: "AB", group: "standard" },
  { key: "R", label: "R", group: "standard" },
  { key: "H", label: "H", group: "standard" },
  { key: "doubles", label: "2B", group: "standard" },
  { key: "triples", label: "3B", group: "standard" },
  { key: "HR", label: "HR", group: "standard" },
  { key: "RBI", label: "RBI", group: "standard" },
  { key: "SB", label: "SB", group: "standard" },
  { key: "CS", label: "CS", group: "standard" },
  { key: "BB", label: "BB", group: "standard" },
  { key: "SO", label: "SO", group: "standard" },
  { key: "BA", label: "BA", group: "standard" },
  { key: "OBP", label: "OBP", group: "standard" },
  { key: "SLG", label: "SLG", group: "standard" },
  { key: "OPS", label: "OPS", group: "standard" },
  { key: "OPSplus", label: "OPS+", group: "advanced" },
  { key: "wOBA", label: "wOBA", group: "advanced" },
  { key: "wRCplus", label: "wRC+", group: "advanced" },
];

const LEFT_ALIGN: Set<ColumnKey> = new Set(["teamID", "lgID"]);
const RATE_KEYS: Set<ColumnKey> = new Set(["BA", "OBP", "SLG", "OPS", "wOBA"]);
const BLANK_ON_CAREER: Set<ColumnKey> = new Set(["age", "teamID", "lgID"]);

function renderCell(key: ColumnKey, value: BattingSeason[ColumnKey]): string {
  if (value === null || value === undefined) return "—";
  if (RATE_KEYS.has(key) && typeof value === "number") return formatAvg(value);
  return String(value);
}

function toLeagueTotal(L: League, group: BattingSeason[]): BattingSeason {
  const first = group[0];
  return {
    ...computeBattingTotals(group),
    playerID: first.playerID,
    year: first.year,
    stint: 0,
    age: first.age,
    // bbref처럼 합쳐진 팀 수를 팀 칸에 표시한다(2TM = 두 팀 합계).
    teamID: totalRowLabel(group),
    lgID: first.lgID,
    // OPS+·wOBA·wRC+는 팀별 값을 평균 내면 틀린다(구장이 다름). 파이프라인의 합계 행(stint 0) 값을 쓴다.
    ...L.derived.getBattingDerived(first.playerID, first.year, first.lgID, 0),
    custom: L.derived.getCustomValues("batting", first.playerID, first.year, first.lgID, 0),
  };
}

const LEADER_CLASS = "font-bold bg-amber-100 text-amber-900 rounded";

/** 표기 범례: 호박색 칸의 뜻을 용어집까지 가지 않고 알 수 있게 */
function LeaderLegend() {
  return (
    <p className="text-xs text-gray-600 flex items-center gap-1.5">
      <span aria-hidden className="inline-block w-4 h-3.5 rounded-sm bg-amber-100 ring-1 ring-amber-300" />
      그해 리그 1위
      <span className="text-gray-400">· — 미기록</span>
    </p>
  );
}

function Row({
  L,
  columns,
  season,
  variant,
  highlightable,
  customColumns,
}: {
  L: League;
  columns: typeof COLUMNS;
  season: BattingSeason;
  variant: "stint" | "total" | "career";
  highlightable: boolean;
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

        const value = season[col.key];
        const isLeader =
          highlightable &&
          L.leaders.isBattingLeaderKey(col.key) &&
          L.leaders.isSeasonBattingLeader(season.year, season.lgID, col.key, season.playerID, value as number | null);

        return (
          <td
            key={col.key}
            data-col-group={col.group}
            className={`px-2 py-1.5 whitespace-nowrap ${
              LEFT_ALIGN.has(col.key) ? "text-left" : "text-right"
            } ${isLeader ? LEADER_CLASS : ""}`}
          >
            {col.key === "teamID" && variant === "stint" ? (
              <TeamLink teamID={season.teamID} year={season.year} league={L.id} />
            ) : col.key === "year" ? (
              yearLabel(season)
            ) : (
              renderCell(col.key, value)
            )}
          </td>
        );
      })}
      {/* 사용자 지표 — 리더보드 부문과 같은 키·같은 값이라 1위 강조도 같은 규칙을 쓴다 */}
      {customColumns.map((col) => {
        const value = season.custom[col.key] ?? null;
        const isLeader =
          highlightable && L.leaders.isSeasonBattingLeader(season.year, season.lgID, col.key, season.playerID, value);
        return (
          <td
            key={`custom-${col.key}`}
            data-col-group={col.columnGroup}
            className={`px-2 py-1.5 whitespace-nowrap text-right ${isLeader ? LEADER_CLASS : ""}`}
          >
            {formatCustom(value, col.format)}
          </td>
        );
      })}
    </tr>
  );
}

export function BattingStatsTable({ seasons, league = "mlb" }: { seasons: BattingSeason[]; league?: LeagueId }) {
  const L = requireLeague(league);
  // 리그가 하나뿐인 리그(KBO)는 Lg 칸이 늘 같은 값이라 뺀다
  const columns = COLUMNS.filter((c) => c.key !== "lgID" || L.features.leagueFilter);
  const rows = withLeagueTotals(seasons, (s) => s.lgID, (group) => toLeagueTotal(L, group));
  const customColumns = sortByGroup(L.derived.getCustomOutputs("batting"));
  const playerID = seasons[0]?.playerID ?? "";

  const careerRow: BattingSeason = {
    ...computeBattingTotals(seasons),
    playerID,
    year: 0,
    stint: 0,
    age: null,
    teamID: "",
    lgID: "",
    ...L.derived.getCareerBattingDerived(playerID),
    custom: L.derived.getCareerCustomValues("batting", playerID),
  };

  return (
    <ColumnGroupTabs
      tabs={buildTabs(customColumns)}
      defaultTab="standard"
      label="타격 기록 컬럼 묶음"
      aside={<LeaderLegend />}
    >
    <div className="overflow-x-auto border border-gray-300 rounded">
      <table data-stat-table="batting" className="stat-table min-w-full text-sm">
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
              highlightable={row.isGroupTotal}
              customColumns={customColumns}
            />
          ))}
          <Row L={L} columns={columns} season={careerRow} variant="career" highlightable={false} customColumns={customColumns} />
        </tbody>
      </table>
    </div>
    </ColumnGroupTabs>
  );
}
