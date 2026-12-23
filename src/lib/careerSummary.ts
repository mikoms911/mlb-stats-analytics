import type { BattingSeason, PitchingSeason } from "./types";
import {
  computeBattingTotals,
  computePitchingTotals,
  formatAvg,
  formatCustom,
  formatIP,
  formatRate2,
} from "./stats";
import { requireLeague, type LeagueId } from "./leagues";
import { computeManagerTotals } from "./lahman";
import { POSITION_LABEL } from "./positions";

// 선수 통산 요약 값. 화면의 통산 띠(components/CareerSummary)와 검색·답변용 요약 문장(메타 설명·JSON-LD)이
// 같은 값을 쓰도록 한 곳에서 만든다. 값은 기록표 통산 행과 같은 함수로 계산한다
// (WAR·OPS+·ERA+·FIP은 파이프라인 통산 값 — 시즌 값을 더하거나 평균 내지 않는다).

/** 타자 띠는 투수가 아닌 선수에게, 투수 띠는 투수이거나 100이닝 이상 던진 선수에게 */
const MIN_PITCHING_OUTS_FOR_NON_PITCHER = 300;

export interface CareerItem {
  label: string;
  value: string;
  title?: string;
}

const int = (v: number | null) => (v === null ? "—" : v.toLocaleString("en-US"));

export interface CareerStrip {
  heading: string;
  /** 띠 종류 (요약 문장에서 '타격'·'투구'로 부른다) */
  kind: "batting" | "pitching";
  items: CareerItem[];
}

export function buildCareerStrips({
  playerID,
  primaryPosition,
  batting,
  pitching,
  league = "mlb",
  headingSuffix = "",
}: {
  playerID: string;
  primaryPosition: string | null;
  batting: BattingSeason[];
  pitching: PitchingSeason[];
  league?: LeagueId;
  headingSuffix?: string;
}): CareerStrip[] {
  const { derived, features } = requireLeague(league);
  const isPitcher = primaryPosition === "P";
  const strips: CareerStrip[] = [];

  const pitchingTotals = pitching.length > 0 ? computePitchingTotals(pitching) : null;
  const showPitching =
    pitchingTotals !== null &&
    pitchingTotals.IPouts > 0 &&
    (isPitcher || pitchingTotals.IPouts >= MIN_PITCHING_OUTS_FOR_NON_PITCHER);
  const showBatting = batting.length > 0 && !isPitcher;

  if (showBatting) {
    const t = computeBattingTotals(batting);
    const d = derived.getCareerBattingDerived(playerID);
    const c = derived.getCareerCustomValues("batting", playerID);
    strips.push({
      heading: `통산 타격${headingSuffix}`,
      kind: "batting",
      // KBO·NPB는 WAR이 없다(수비 기록 없음) → 타율을 맨 앞에. OPS+는 모든 시즌이 리그 전체가 있는 선수만 값이 있다
      items: !features.war ? [
        { label: "타율", value: formatAvg(t.BA) },
        { label: "홈런", value: int(t.HR) },
        { label: "안타", value: int(t.H) },
        { label: "타점", value: int(t.RBI) },
        { label: "OPS", value: t.OPS === null ? "—" : formatAvg(t.OPS), title: "볼넷 기록이 없는 시즌이 섞이면 내지 않습니다" },
        { label: "OPS+", value: d.OPSplus === null ? "—" : String(d.OPSplus), title: "모든 시즌이 리그 전체 기록이 있는 시즌일 때만 냅니다" },
      ] : [
        { label: "WAR", value: formatCustom(c.warBat, "dec1"), title: "대체 선수 대비 승리 기여(이 사이트 계산)" },
        { label: "OPS+", value: d.OPSplus === null ? "—" : String(d.OPSplus) },
        { label: "홈런", value: int(t.HR) },
        { label: "타율", value: formatAvg(t.BA) },
        { label: "안타", value: int(t.H) },
        { label: "타점", value: int(t.RBI) },
      ],
    });
  }

  if (showPitching && pitchingTotals) {
    const d = derived.getCareerPitchingDerived(playerID);
    const c = derived.getCareerCustomValues("pitching", playerID);
    strips.push({
      heading: `통산 투구${headingSuffix}`,
      kind: "pitching",
      items: !features.war ? [
        { label: "평균자책점", value: formatRate2(pitchingTotals.ERA) },
        { label: "승–패", value: `${pitchingTotals.W}–${pitchingTotals.L}` },
        // 세이브·홀드가 없던 시대의 투수(NPB 1973년까지)는 빈 칸 둘 대신 리그 대비 지표를
        ...(pitchingTotals.SV === null && pitchingTotals.HLD === null ? [
          { label: "ERA+", value: d.ERAplus === null ? "—" : String(d.ERAplus) },
          { label: "FIP", value: d.FIP === null ? "—" : formatRate2(d.FIP) },
        ] : [
          { label: "세이브", value: int(pitchingTotals.SV) },
          { label: "홀드", value: int(pitchingTotals.HLD) },
        ]),
        { label: "이닝", value: formatIP(pitchingTotals.IPouts) },
        { label: "삼진", value: int(pitchingTotals.SO) },
      ] : [
        { label: "WAR", value: formatCustom(c.warPit, "dec1"), title: "대체 선수 대비 승리 기여(이 사이트 계산)" },
        { label: "ERA+", value: d.ERAplus === null ? "—" : String(d.ERAplus) },
        { label: "승–패", value: `${pitchingTotals.W}–${pitchingTotals.L}` },
        { label: "이닝", value: formatIP(pitchingTotals.IPouts) },
        { label: "삼진", value: int(pitchingTotals.SO) },
        { label: "FIP", value: d.FIP === null ? "—" : formatRate2(d.FIP) },
      ],
    });
  }

  return strips;
}

/** 요약 문장의 한 띠: "WAR 183.9 · OPS+ 206 · 홈런 714" (값이 없는 칸은 뺀다) */
export function describeStrip(strip: CareerStrip): string {
  return strip.items
    .filter((it) => it.value !== "—" && it.value !== "")
    .map((it) => `${it.label} ${it.value}`)
    .join(" · ");
}

/**
 * 검색 결과·답변 엔진용 선수 한 줄 요약 (메타 설명·JSON-LD description).
 * 예: "1914–1935 MLB 외야수. 통산 타격 WAR 183.9 · OPS+ 206 · 홈런 714 · … 통산 투구 …"
 * 통산 띠와 같은 값(buildCareerStrips)을 쓴다 — 따로 계산하지 말 것.
 */
export function describePlayer(leagueId: LeagueId, playerID: string): { span: string; role: string; text: string } | null {
  const league = requireLeague(leagueId);
  const { records } = league;
  const bio = records.getPlayerBio(playerID);
  if (!bio) return null;
  const batting = records.getPlayerBattingSeasons(playerID);
  const pitching = records.getPlayerPitchingSeasons(playerID);
  const years = [...batting, ...pitching].map((s) => s.year);
  const span = years.length === 0 ? "" : Math.min(...years) === Math.max(...years) ? `${years[0]}` : `${Math.min(...years)}–${Math.max(...years)}`;
  const primaryPosition = records.getPlayerPrimaryPosition(playerID) ?? null;
  // 감독 기록 (Lahman Managers): 선수 기록이 없으면 역할이 '감독', 있으면 끝에 감독 통산을 덧붙인다 — 감독 표 통산 행과 같은 함수
  const managing = records.getManagerSeasons(playerID);
  const mgr = managing.length > 0 ? computeManagerTotals(managing) : null;
  const mgrSpan = mgr ? (mgr.first === mgr.last ? `${mgr.first}` : `${mgr.first}–${mgr.last}`) : "";
  const mgrText = mgr
    ? `감독 ${mgrSpan} 통산 ${mgr.W.toLocaleString("en-US")}승 ${mgr.L.toLocaleString("en-US")}패(승률 ${formatAvg(mgr.W + mgr.L > 0 ? mgr.W / (mgr.W + mgr.L) : 0)})`
    : "";
  const role = primaryPosition ? (POSITION_LABEL[primaryPosition] ?? primaryPosition) : mgr ? "감독" : "선수";
  const partial = league.isPartialCareer(playerID);
  const strips = buildCareerStrips({
    playerID,
    primaryPosition,
    batting,
    pitching,
    league: leagueId,
    headingSuffix: partial ? ` (${league.firstCoreSeason}년 이후)` : "",
  });
  const head = [span && `${span}${partial ? "(이전 기록 없음)" : ""}`, league.name, role].filter(Boolean).join(" ");
  const body = [...strips.map((s) => `${s.heading} ${describeStrip(s)}`), mgrText].filter(Boolean).join(". ");
  return { span: span || mgrSpan, role, text: body ? `${head}. ${body}.` : `${head}.` };
}
