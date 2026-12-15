import { TeamSeason } from "@/lib/lahman";
import {
  computeTeamCareerTotals,
  computeWinPct,
  computeRunDiff,
  computePythagoreanWinPct,
  formatSigned,
} from "@/lib/teamStats";
import { formatAvg } from "@/lib/stats";
import type { LeagueId } from "@/lib/leagues";

interface TeamRow {
  year: number | "통산";
  teamID: string;
  lgID: string;
  divID: string;
  rank: number | null;
  G: number;
  W: number;
  L: number;
  /** 무승부 (KBO) */
  T: number | null;
  winPct: number;
  runDiff: number | null;
  pythWinPct: number | null;
  attendance: number | null;
  divWin: boolean;
  wcWin: boolean;
  lgWin: boolean;
  wsWin: boolean;
  /** 팀 성적을 믿을 수 있는 시즌인지 (KBO 일부 시즌은 false → 성적 칸 '—') */
  complete: boolean;
}

type ColumnKey = keyof TeamRow;

const COLUMNS: { key: ColumnKey; label: string }[] = [
  { key: "year", label: "연도" },
  { key: "teamID", label: "Tm" },
  { key: "lgID", label: "Lg" },
  { key: "divID", label: "Div" },
  { key: "rank", label: "Rk" },
  { key: "G", label: "G" },
  { key: "W", label: "W" },
  { key: "L", label: "L" },
  { key: "T", label: "T" },
  { key: "winPct", label: "W-L%" },
  { key: "runDiff", label: "득실마진" },
  { key: "pythWinPct", label: "피타고리안 승률" },
  { key: "attendance", label: "관중" },
];

const LEFT_ALIGN: Set<ColumnKey> = new Set(["teamID", "lgID", "divID"]);

/** 리그마다 있는 칸: KBO는 리그·지구·관중 기록이 없고 무승부가 있다 */
function columnsFor(league: LeagueId) {
  // KBO: 리그·지구·관중 자료가 없고, 팀 득실점을 내지 않는다(원본이 이적 선수를 한 팀에 몰아 실어 팀별 합이 틀린다 — pipeline/kbo.py)
  return COLUMNS.filter((c) =>
    league === "kbo"
      ? !["lgID", "divID", "attendance", "runDiff", "pythWinPct"].includes(c.key)
      : c.key !== "T",
  );
}

/** 성적 칸 — 팀 성적을 믿을 수 없는 시즌(KBO 일부 시즌)은 '—' */
const RESULT_KEYS: Set<ColumnKey> = new Set(["rank", "G", "W", "L", "T", "winPct", "runDiff", "pythWinPct"]);

function renderCell(key: ColumnKey, value: TeamRow[ColumnKey]): string {
  if (value === null || value === undefined || value === "") return "—";
  if (key === "winPct" || key === "pythWinPct") return formatAvg(value as number);
  if (key === "runDiff") return formatSigned(value as number);
  if (key === "attendance") return (value as number).toLocaleString("ko-KR");
  return String(value);
}

// 포스트시즌 성과에 따른 행 강조 (월드시리즈 우승 > 리그 우승 > 포스트시즌 진출)
function getPostseasonRowClass(row: TeamRow): string {
  if (row.wsWin) return "bg-amber-100 font-bold";
  if (row.lgWin) return "bg-blue-50 font-semibold";
  if (row.divWin || row.wcWin) return "bg-gray-100";
  return "";
}

// 정규시즌 성적 1위였지만 포스트시즌 타이틀을 하나도 챙기지 못한 시즌
// (예: 1994년 파업으로 시즌 자체가 조기 종료, 1981년 분할 시즌 규정으로 전체 1위가 반기 우승을 못함)
const UNCLAIMED_BEST_RECORD_NOTE =
  "정규시즌 성적은 리그 1위였지만 포스트시즌 타이틀을 차지하지 못한 시즌입니다 (파업으로 인한 시즌 조기 종료, 분할 시즌 규정 등 사정으로 포스트시즌에 진출하지 못함).";

function hasUnclaimedBestRecord(row: TeamRow): boolean {
  return row.rank === 1 && !row.wsWin && !row.lgWin && !row.divWin && !row.wcWin;
}

function renderCellContent(col: ColumnKey, row: TeamRow, isCareer: boolean, league: LeagueId) {
  if (!row.complete && RESULT_KEYS.has(col)) return "—";
  const text = renderCell(col, row[col]);

  if (col === "year" && !isCareer && row.wsWin) {
    return `${text} 🏆`;
  }

  // KBO는 포스트시즌 기록이 없어 이 표시를 하지 않는다
  if (col === "rank" && !isCareer && league === "mlb" && hasUnclaimedBestRecord(row)) {
    return (
      <span title={UNCLAIMED_BEST_RECORD_NOTE} className="cursor-help">
        {text}
        <sup className="text-gray-400">※</sup>
      </span>
    );
  }

  return text;
}

function RowView({
  row,
  isCareer,
  columns,
  league,
}: {
  row: TeamRow;
  isCareer: boolean;
  columns: typeof COLUMNS;
  league: LeagueId;
}) {
  const rowClass = isCareer
    ? "font-bold border-t-2 border-gray-800"
    : getPostseasonRowClass(row) || undefined;

  return (
    <tr className={rowClass}>
      {columns.map((col) => (
        <td
          key={col.key}
          className={`px-2 py-1.5 whitespace-nowrap ${
            LEFT_ALIGN.has(col.key) ? "text-left" : "text-right"
          }`}
        >
          {renderCellContent(col.key, row, isCareer, league)}
        </td>
      ))}
    </tr>
  );
}

export function TeamStatsTable({ seasons, league = "mlb" }: { seasons: TeamSeason[]; league?: LeagueId }) {
  const columns = columnsFor(league);
  // 최근 시즌이 먼저 보이도록 내림차순
  const sorted = [...seasons].sort((a, b) => b.year - a.year);
  // 통산은 팀 성적을 믿을 수 있는 시즌만 더한다(KBO 일부 시즌 제외)
  const counted = sorted.filter((s) => s.complete);

  const rows: TeamRow[] = sorted.map((s) => ({
    year: s.year,
    teamID: s.teamID,
    lgID: s.lgID,
    divID: s.divID || "",
    rank: s.rank,
    G: s.G,
    W: s.W,
    L: s.L,
    T: s.T,
    winPct: computeWinPct(s.W, s.L),
    runDiff: computeRunDiff(s.R, s.RA),
    pythWinPct: computePythagoreanWinPct(s.R, s.RA),
    attendance: s.attendance,
    divWin: s.divWin,
    wcWin: s.wcWin,
    lgWin: s.lgWin,
    wsWin: s.wsWin,
    complete: s.complete,
  }));

  const careerTotals = computeTeamCareerTotals(counted);
  const careerTies = counted.some((s) => s.T !== null) ? counted.reduce((acc, s) => acc + (s.T ?? 0), 0) : null;
  const careerRow: TeamRow = {
    year: "통산",
    teamID: "",
    lgID: "",
    divID: "",
    rank: null,
    G: careerTotals.G,
    W: careerTotals.W,
    L: careerTotals.L,
    T: careerTies,
    winPct: careerTotals.winPct,
    runDiff: careerTotals.runDiff,
    pythWinPct: careerTotals.pythWinPct,
    attendance: null,
    divWin: false,
    wcWin: false,
    lgWin: false,
    wsWin: false,
    complete: true,
  };

  return (
    <div className="overflow-x-auto border border-gray-300 rounded">
      <table className="stat-table min-w-full text-sm">
        <thead className="bg-gray-100 text-gray-700">
          <tr>
            {columns.map((col) => (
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
            <RowView key={`${row.year}-${row.teamID}`} row={row} isCareer={false} columns={columns} league={league} />
          ))}
          <RowView row={careerRow} isCareer columns={columns} league={league} />
        </tbody>
      </table>
    </div>
  );
}
