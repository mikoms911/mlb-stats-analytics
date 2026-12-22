import Link from "next/link";
import { requireLeague, type LeagueId } from "@/lib/leagues";
import type { PostseasonBatting, PostseasonFielding, PostseasonPitching } from "@/lib/lahman";
import type { Stat } from "@/lib/types";
import { computeFieldingPct, computeRates, formatAvg, formatIP, formatRate2 } from "@/lib/stats";
import { compareRounds, roundLabel, roundShort } from "@/lib/postseason";
import { TeamLink } from "./TeamLink";

// 선수 페이지 포스트시즌 기록 (Lahman BattingPost · PitchingPost · FieldingPost — 시리즈마다 한 줄).
// 정규시즌 기록표와 따로 둔다: 1위 강조·파생 지표가 없고, 합계 규칙은 Lahman 규칙(기록이 있는 값만 더한다)을 따른다.

/** 기록이 있는 값만 더한다. 전부 비면 null — 정규시즌 합계(lib/stats.ts sumStat)와 같은 규칙 */
function sumStat(values: Stat[]): Stat {
  let sum = 0;
  let any = false;
  for (const v of values) {
    if (v !== null) {
      sum += v;
      any = true;
    }
  }
  return any ? sum : null;
}
const sum = <T,>(rows: T[], pick: (r: T) => number) => rows.reduce((a, r) => a + pick(r), 0);
const show = (v: Stat) => (v === null ? "—" : String(v));

/** 연도·라운드·팀·리그 — 세 표가 같은 앞 칸을 쓴다. 팀 칸은 그 시즌 구단 페이지 링크(현존 구단만) */
function leadCells(r: { year: number; round: string; teamID: string; lgID: string }, leagueId: LeagueId) {
  return {
    year: String(r.year),
    round: (
      <abbr title={roundLabel(r.round, r.year)} className="no-underline">
        {roundShort(r.round)}
      </abbr>
    ),
    team: <TeamLink teamID={r.teamID} year={r.year} league={leagueId} />,
    lg: r.lgID,
  };
}

function battingRow(r: Pick<PostseasonBatting, "G" | "AB" | "R" | "H" | "doubles" | "triples" | "HR" | "RBI" | "SB" | "CS" | "BB" | "SO" | "HBP" | "SF">) {
  const rates = computeRates(r);
  return [
    String(r.G), String(r.AB), String(r.R), String(r.H), String(r.doubles), String(r.triples), String(r.HR),
    show(r.RBI), show(r.SB), show(r.CS), show(r.BB), show(r.SO),
    formatAvg(rates.BA), rates.OBP === null ? "—" : formatAvg(rates.OBP), formatAvg(rates.SLG), rates.OPS === null ? "—" : formatAvg(rates.OPS),
  ];
}

function pitchingRow(r: Pick<PostseasonPitching, "W" | "L" | "G" | "GS" | "SV" | "IPouts" | "H" | "ER" | "HR" | "BB" | "SO">) {
  const era = r.IPouts > 0 ? formatRate2((27 * r.ER) / r.IPouts) : "—";
  const whip = r.IPouts > 0 ? formatRate2((3 * (r.BB + r.H)) / r.IPouts) : "—";
  return [String(r.W), String(r.L), era, String(r.G), show(r.GS), String(r.SV), formatIP(r.IPouts), String(r.H), String(r.ER), show(r.HR), String(r.BB), String(r.SO), whip];
}

function fieldingRow(r: Pick<PostseasonFielding, "pos" | "G" | "GS" | "innOuts" | "PO" | "A" | "E" | "DP">) {
  const pct = computeFieldingPct(r);
  return [r.pos, String(r.G), show(r.GS), r.innOuts === null ? "—" : formatIP(r.innOuts), show(r.PO), show(r.A), show(r.E), show(r.DP), pct === null ? "—" : formatAvg(pct)];
}

/** 표 한 장의 행: 시리즈 행 + 통산 행. 앞 네 칸(연도·라운드·팀·리그)은 React 노드라 따로 그린다 */
function renderRows<T extends { year: number; round: string; teamID: string; lgID: string }>(
  items: T[],
  leagueId: LeagueId,
  body: (r: T) => string[],
  totals: { key: string; label: string; cells: string[] }[],
) {
  const sorted = [...items].sort(compareRounds);
  return (
    <>
      {sorted.map((r, i) => {
        const lead = leadCells(r, leagueId);
        return (
          <tr key={`${r.year}-${r.round}-${r.teamID}-${i}`} className={i % 2 === 0 ? "bg-white" : "bg-gray-50"}>
            <td className="px-2 py-1.5 text-right whitespace-nowrap">{lead.year}</td>
            <td className="px-2 py-1.5 text-left whitespace-nowrap">{lead.round}</td>
            <td className="px-2 py-1.5 text-left whitespace-nowrap">{lead.team}</td>
            <td className="px-2 py-1.5 text-left whitespace-nowrap">{lead.lg}</td>
            {body(r).map((text, j) => (
              <td key={j} className="px-2 py-1.5 text-right whitespace-nowrap">
                {text}
              </td>
            ))}
          </tr>
        );
      })}
      {totals.map((t) => (
        <tr key={t.key} className="bg-gray-100 font-semibold border-t-2 border-gray-800">
          <td className="px-2 py-1.5 text-right whitespace-nowrap">통산</td>
          <td className="px-2 py-1.5 text-left whitespace-nowrap">{t.label}</td>
          <td className="px-2 py-1.5" />
          <td className="px-2 py-1.5" />
          {t.cells.map((text, j) => (
            <td key={j} className="px-2 py-1.5 text-right whitespace-nowrap">
              {text}
            </td>
          ))}
        </tr>
      ))}
    </>
  );
}

function StatTable({ kind, head, children }: { kind: string; head: string[]; children: React.ReactNode }) {
  return (
    <div className="overflow-x-auto border border-gray-300 rounded">
      <table data-stat-table={kind} className="stat-table min-w-full text-sm">
        <thead className="bg-gray-100 text-gray-700">
          <tr>
            {head.map((h, i) => (
              <th key={h} className={`px-2 py-2 font-semibold whitespace-nowrap ${i >= 1 && i <= 3 ? "text-left" : "text-right"}`}>
                {h}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>{children}</tbody>
      </table>
    </div>
  );
}

const LEAD_HEAD = ["연도", "라운드", "Tm", "Lg"];

export function PostseasonTables({ league: leagueId, playerID, pitcherFirst }: { league: LeagueId; playerID: string; pitcherFirst: boolean }) {
  const { records } = requireLeague(leagueId);
  const batting = records.getPlayerPostseasonBatting(playerID);
  const pitching = records.getPlayerPostseasonPitching(playerID);
  const fielding = records.getPlayerPostseasonFielding(playerID);
  if (batting.length === 0 && pitching.length === 0 && fielding.length === 0) return null;

  // 타격 통산
  const bTotal = {
    G: sum(batting, (r) => r.G), AB: sum(batting, (r) => r.AB), R: sum(batting, (r) => r.R), H: sum(batting, (r) => r.H),
    doubles: sum(batting, (r) => r.doubles), triples: sum(batting, (r) => r.triples), HR: sum(batting, (r) => r.HR),
    RBI: sumStat(batting.map((r) => r.RBI)), SB: sumStat(batting.map((r) => r.SB)), CS: sumStat(batting.map((r) => r.CS)),
    BB: sumStat(batting.map((r) => r.BB)), SO: sumStat(batting.map((r) => r.SO)), HBP: sumStat(batting.map((r) => r.HBP)),
    SF: sumStat(batting.map((r) => r.SF)),
  };
  const pTotal = {
    W: sum(pitching, (r) => r.W), L: sum(pitching, (r) => r.L), G: sum(pitching, (r) => r.G), GS: sumStat(pitching.map((r) => r.GS)),
    SV: sum(pitching, (r) => r.SV), IPouts: sum(pitching, (r) => r.IPouts), H: sum(pitching, (r) => r.H), ER: sum(pitching, (r) => r.ER),
    HR: sumStat(pitching.map((r) => r.HR)), BB: sum(pitching, (r) => r.BB), SO: sum(pitching, (r) => r.SO),
  };
  // 수비 통산은 포지션별 (정규시즌 수비표와 같은 원칙 — 포지션이 다르면 합치지 않는다)
  const positions = [...new Set(fielding.map((r) => r.pos))].sort(
    (a, b) => sum(fielding.filter((r) => r.pos === b), (r) => r.G) - sum(fielding.filter((r) => r.pos === a), (r) => r.G),
  );
  const fTotals = positions.map((pos) => {
    const rows = fielding.filter((r) => r.pos === pos);
    return fieldingRow({
      pos,
      G: sum(rows, (r) => r.G),
      GS: sumStat(rows.map((r) => r.GS)),
      innOuts: sumStat(rows.map((r) => r.innOuts)),
      PO: sumStat(rows.map((r) => r.PO)),
      A: sumStat(rows.map((r) => r.A)),
      E: sumStat(rows.map((r) => r.E)),
      DP: sumStat(rows.map((r) => r.DP)),
    });
  });

  const series = new Set([...batting, ...pitching, ...fielding].map((r) => `${r.year}-${r.round}`)).size;
  const years = new Set([...batting, ...pitching, ...fielding].map((r) => r.year)).size;

  const battingTable = batting.length > 0 && (
    <div>
      <h3 className="font-semibold text-gray-800 mb-2">타격</h3>
      <StatTable kind="post-batting" head={[...LEAD_HEAD, "G", "AB", "R", "H", "2B", "3B", "HR", "RBI", "SB", "CS", "BB", "SO", "BA", "OBP", "SLG", "OPS"]}>
        {renderRows(batting, leagueId, battingRow, [{ key: "total", label: `${years}시즌`, cells: battingRow(bTotal) }])}
      </StatTable>
    </div>
  );
  const pitchingTable = pitching.length > 0 && (
    <div>
      <h3 className="font-semibold text-gray-800 mb-2">투구</h3>
      <StatTable kind="post-pitching" head={[...LEAD_HEAD, "W", "L", "ERA", "G", "GS", "SV", "IP", "H", "ER", "HR", "BB", "SO", "WHIP"]}>
        {renderRows(pitching, leagueId, pitchingRow, [{ key: "total", label: `${years}시즌`, cells: pitchingRow(pTotal) }])}
      </StatTable>
    </div>
  );
  const fieldingTable = fielding.length > 0 && (
    <div>
      <h3 className="font-semibold text-gray-800 mb-2">수비</h3>
      <StatTable kind="post-fielding" head={[...LEAD_HEAD, "Pos", "G", "GS", "Inn", "PO", "A", "E", "DP", "Fld%"]}>
        {renderRows(fielding, leagueId, fieldingRow, fTotals.map((cells) => ({ key: `total-${cells[0]}`, label: "", cells })))}
      </StatTable>
    </div>
  );

  return (
    <section className="mt-10" id="postseason">
      <div className="flex items-baseline justify-between mb-1">
        <h2 className="text-xl font-bold text-gray-900">포스트시즌 기록 (Postseason)</h2>
        <Link href="/glossary#postseason" className="text-sm text-blue-600 hover:underline">
          용어 설명 보기
        </Link>
      </div>
      <p className="text-sm text-gray-600 mb-3">
        {years}시즌 · 시리즈 {series}번. 시리즈마다 한 줄이고, 라운드 약어에 마우스를 올리면 이름이 보입니다.{" "}
        <Link href="/postseason" className="text-blue-600 hover:underline">
          역대 포스트시즌 결과
        </Link>
      </p>
      <div className="space-y-6">
        {pitcherFirst ? (
          <>
            {pitchingTable}
            {battingTable}
          </>
        ) : (
          <>
            {battingTable}
            {pitchingTable}
          </>
        )}
        {fieldingTable}
      </div>
    </section>
  );
}
