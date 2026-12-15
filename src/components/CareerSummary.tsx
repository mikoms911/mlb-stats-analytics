import { BattingSeason, PitchingSeason } from "@/lib/types";
import {
  computeBattingTotals,
  computePitchingTotals,
  formatAvg,
  formatCustom,
  formatIP,
  formatRate2,
} from "@/lib/stats";
import { requireLeague, type LeagueId } from "@/lib/leagues";

// 선수 이름 아래 통산 요약 띠. 값은 기록표 통산 행과 같은 함수로 계산한다
// (WAR·OPS+·ERA+·FIP은 파이프라인 통산 값 — 시즌 값을 더하거나 평균 내지 않는다).

/** 타자 띠는 투수가 아닌 선수에게, 투수 띠는 투수이거나 100이닝 이상 던진 선수에게 */
const MIN_PITCHING_OUTS_FOR_NON_PITCHER = 300;

interface Item {
  label: string;
  value: string;
  title?: string;
}

const int = (v: number | null) => (v === null ? "—" : v.toLocaleString("en-US"));

function Strip({ heading, items }: { heading: string; items: Item[] }) {
  return (
    <div>
      <h2 className="text-xs font-semibold text-gray-500 mb-1">{heading}</h2>
      <dl className="grid grid-cols-3 sm:grid-cols-6 border border-gray-200 rounded overflow-hidden bg-white">
        {items.map((it, i) => (
          <div
            key={it.label}
            title={it.title}
            className={`px-3 py-2 border-gray-200 ${i % 3 !== 0 ? "border-l" : ""} ${
              i >= 3 ? "border-t sm:border-t-0" : ""
            } ${i === 3 ? "sm:border-l" : ""} ${i === 0 ? "bg-board text-white" : ""}`}
          >
            <dt className={`text-xs ${i === 0 ? "text-white/75" : "text-gray-500"}`}>{it.label}</dt>
            <dd className="font-num text-2xl font-bold leading-tight tabular-nums">{it.value}</dd>
          </div>
        ))}
      </dl>
    </div>
  );
}

export function CareerSummary({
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
  /** 통산이 경력 일부일 때(KBO 보강 선수) 제목 뒤에 붙인다 — 예: " (2000년 이후)" */
  headingSuffix?: string;
}) {
  const { derived } = requireLeague(league);
  const isPitcher = primaryPosition === "P";
  const strips: { heading: string; items: Item[] }[] = [];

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
      // KBO는 WAR이 없다(수비 기록 없음) → 타율을 맨 앞에. OPS+는 모든 시즌이 리그 전체가 있는 선수만 값이 있다
      items: league === "kbo" ? [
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
      items: league === "kbo" ? [
        { label: "평균자책점", value: formatRate2(pitchingTotals.ERA) },
        { label: "승–패", value: `${pitchingTotals.W}–${pitchingTotals.L}` },
        { label: "세이브", value: int(pitchingTotals.SV) },
        { label: "홀드", value: int(pitchingTotals.HLD) },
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

  if (strips.length === 0) return null;
  return <div className="space-y-3 mb-8">{strips.map((s) => <Strip key={s.heading} {...s} />)}</div>;
}
