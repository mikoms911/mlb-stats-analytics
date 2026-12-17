import { buildCareerStrips, type CareerItem } from "@/lib/careerSummary";
import type { BattingSeason, PitchingSeason } from "@/lib/types";
import type { LeagueId } from "@/lib/leagues";

// 선수 이름 아래 통산 요약 띠. 값은 lib/careerSummary.ts가 만든다(메타 설명·요약 문장과 같은 값).

function Strip({ heading, items }: { heading: string; items: CareerItem[] }) {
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

export function CareerSummary(props: {
  playerID: string;
  primaryPosition: string | null;
  batting: BattingSeason[];
  pitching: PitchingSeason[];
  league?: LeagueId;
  /** 통산이 경력 일부일 때(KBO 보강 선수) 제목 뒤에 붙인다 — 예: " (2000년 이후)" */
  headingSuffix?: string;
}) {
  const strips = buildCareerStrips(props);
  if (strips.length === 0) return null;
  return <div className="space-y-3 mb-8">{strips.map((s) => <Strip key={s.heading} heading={s.heading} items={s.items} />)}</div>;
}
