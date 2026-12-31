"use client";

import { useMemo, useState } from "react";
import {
  CATEGORIES, ROUNDS, SLOTS, SLOT_NAMES, TEAMS, TOTAL_PICKS,
  advance, applyOrder, bestFor, canPick, makeBoards, newDraft, slotsOf, standings, survival, teamAt,
  type DraftPlayer, type DraftState,
} from "@/lib/draftEngine";

// 판타지 모의 드래프트: 한 자리는 사용자가, 나머지 11자리는 '사람들이 뽑을 순서'에 팀마다 다른 잡음을 넣어 컴퓨터가 뽑는다.
// 모든 계산은 브라우저에서 한다 — 붙여넣은 순번 목록도 서버로 보내지 않는다.

const SPREADS = [
  { id: "0.5", label: "순번대로 뽑는 편" },
  { id: "1", label: "보통" },
  { id: "2", label: "제멋대로" },
];
const POSITIONS = ["전체", "C", "1B", "2B", "3B", "SS", "OF", "SP", "RP"];

const pct = (v: number | null | undefined) => (v === null || v === undefined ? "—" : `${Math.round(v * 100)}%`);
const avg = (h: number, ab: number) => (ab > 0 ? (h / ab).toFixed(3).replace(/^0/, "") : "—");

function statLine(p: DraftPlayer): string {
  const [r, hr, rbi, sb, h, ab, w, sv, k, er, wh, ip] = p.s;
  return p.pitcher
    ? `${Math.round(w)}승 ${Math.round(sv)}세 ${Math.round(k)}K ${((9 * er) / ip).toFixed(2)} / ${(wh / ip).toFixed(2)}`
    : `${Math.round(r)}득 ${Math.round(hr)}홈런 ${Math.round(rbi)}타점 ${Math.round(sb)}도 ${avg(h, ab)}`;
}

const formatValue = (v: number, c: number) => (c === 4 ? v.toFixed(3).replace(/^0/, "") : c >= 8 ? v.toFixed(c === 8 ? 2 : 3) : String(Math.round(v)));

export function MockDraft({ players }: { players: DraftPlayer[] }) {
  const [seat, setSeat] = useState(5);
  const [spread, setSpread] = useState("1");
  const [order, setOrder] = useState("");
  const [seed, setSeed] = useState(1);
  const [draft, setDraft] = useState<DraftState | null>(null);
  const [position, setPosition] = useState("전체");
  const [query, setQuery] = useState("");

  const fits = useMemo(() => players.map(slotsOf), [players]);
  const value = useMemo(() => players.map((p) => p.value), [players]);
  const parsed = useMemo(() => (order.trim() ? applyOrder(players, order) : null), [players, order]);
  const market = useMemo(() => (parsed && parsed.matched > 0 ? parsed.market : players.map((p) => p.market)), [parsed, players]);
  const boards = useMemo(() => makeBoards(market, Number(spread), seed), [market, spread, seed]);

  const over = draft !== null && draft.picks.length >= TOTAL_PICKS;
  const myTurn = draft !== null && !over && teamAt(draft.picks.length) === seat;
  const stays = useMemo(
    () => (draft && myTurn ? survival(draft, seat, market, Number(spread), fits, value) : null),
    [draft, myTurn, seat, market, spread, fits, value],
  );
  const table = useMemo(() => (draft && over ? standings(draft, players) : null), [draft, over, players]);

  const start = () => {
    const next = seed + 1;
    setSeed(next);
    setDraft(advance(newDraft(players.length), makeBoards(market, Number(spread), next), fits, seat));
  };
  const pick = (i: number) => draft && setDraft(advance(draft, boards, fits, seat, i));
  const finish = () => {
    if (!draft) return;
    const mine = boards.map((b, k) => (k === seat ? value : b));
    setDraft(advance(draft, mine, fits, -1));
  };

  const setup = (
    <section aria-labelledby="setup-title" className="border border-gray-300 rounded p-4 mb-6">
      <h2 id="setup-title" className="text-base font-bold text-gray-900 mb-3">드래프트 준비</h2>
      <div className="flex flex-wrap items-end gap-4 text-sm">
        <label className="block">
          <span className="block text-gray-700 mb-1">내 순번</span>
          <select value={seat} onChange={(e) => setSeat(Number(e.target.value))} className="border border-gray-300 rounded px-2 py-1.5 bg-white">
            {Array.from({ length: TEAMS }, (_, k) => <option key={k} value={k}>{k + 1}번</option>)}
          </select>
        </label>
        <label className="block">
          <span className="block text-gray-700 mb-1">다른 팀의 성향</span>
          <select value={spread} onChange={(e) => setSpread(e.target.value)} className="border border-gray-300 rounded px-2 py-1.5 bg-white">
            {SPREADS.map((s) => <option key={s.id} value={s.id}>{s.label}</option>)}
          </select>
        </label>
        <button type="button" onClick={start} className="px-4 py-2 rounded bg-board text-white font-semibold hover:opacity-90">
          드래프트 시작
        </button>
      </div>
      <details className="mt-4 text-sm">
        <summary className="cursor-pointer text-blue-600">내 리그의 드래프트 순번으로 바꾸기 (선택)</summary>
        <p className="text-gray-600 mt-2 mb-2">
          쓰는 서비스의 평균 순번(ADP) 목록을 한 줄에 한 명씩 붙여넣으면 다른 팀이 그 순서대로 뽑는다. 예: <code>12.4 Gunnar Henderson</code>.
          이 목록은 서버로 보내지 않는다.
        </p>
        <textarea
          value={order}
          onChange={(e) => setOrder(e.target.value)}
          rows={5}
          aria-label="평균 순번 목록"
          placeholder={"1 Shohei Ohtani\n2 Aaron Judge\n3 Bobby Witt Jr."}
          className="w-full max-w-xl border border-gray-300 rounded px-2 py-1.5 font-mono text-xs"
        />
        {parsed && (
          <p role="status" className="text-gray-700 mt-1">
            {parsed.matched}명을 찾았다.
            {parsed.missed.length > 0 && ` 찾지 못한 줄 ${parsed.missed.length}개: ${parsed.missed.slice(0, 5).join(" · ")}${parsed.missed.length > 5 ? " …" : ""}`}
          </p>
        )}
      </details>
    </section>
  );

  if (!draft) return setup;

  const n = draft.picks.length;
  const mine = draft.picks.filter((p) => p.team === seat);
  const recommended = myTurn ? bestFor(draft, seat, value, fits) : -1;
  const word = query.trim().toLowerCase();
  const choices = myTurn
    ? players
        .map((p, i) => ({ p, i }))
        .filter(({ p, i }) =>
          canPick(draft, seat, i, fits) &&
          (position === "전체" || p.pos.split("/").includes(position)) &&
          (word === "" || p.name.toLowerCase().includes(word)))
        .sort((a, b) => b.p.value - a.p.value)
        .slice(0, 15)
    : [];

  return (
    <div>
      <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
        <p role="status" className="text-lg font-bold text-gray-900">
          {over ? "드래프트가 끝났다" : `${Math.floor(n / TEAMS) + 1}라운드 ${(n % TEAMS) + 1}번째 — 전체 ${n + 1}번, 내 차례`}
        </p>
        <div className="flex flex-wrap gap-2 text-sm">
          {myTurn && recommended >= 0 && (
            <button type="button" onClick={() => pick(recommended)} className="px-3 py-1.5 rounded bg-board text-white font-semibold hover:opacity-90">
              {players[recommended].name} 뽑기
            </button>
          )}
          {!over && (
            <button type="button" onClick={finish} className="px-3 py-1.5 rounded border border-gray-300 hover:bg-gray-100">
              남은 차례는 순위대로
            </button>
          )}
          <button type="button" onClick={() => setDraft(null)} className="px-3 py-1.5 rounded border border-gray-300 hover:bg-gray-100">
            처음부터
          </button>
        </div>
      </div>

      {table && (
        <section aria-labelledby="result-title" className="mb-6">
          <h2 id="result-title" className="text-base font-bold text-gray-900 mb-1">
            예상 순위 {table.findIndex((t) => t.team === seat) + 1}위 · {table.find((t) => t.team === seat)!.total.toFixed(1)}점
          </h2>
          <p className="text-sm text-gray-600 mb-2">
            예측 기록으로 매긴 로티세리 점수다. 실제 시즌은 이보다 훨씬 흔들린다. 괄호 안은 그 부문의 점수(1등 12점).
          </p>
          <div className="border border-gray-300 rounded overflow-x-auto">
            <table className="stat-table min-w-full text-sm">
              <thead className="bg-gray-100 text-gray-700">
                <tr>
                  <th scope="col" className="px-2 py-2 text-left font-semibold">팀</th>
                  <th scope="col" className="px-2 py-2 text-right font-semibold">점수</th>
                  {CATEGORIES.map((c) => <th key={c} scope="col" className="px-2 py-2 text-right font-semibold whitespace-nowrap">{c}</th>)}
                </tr>
              </thead>
              <tbody>
                {table.map((t) => (
                  <tr key={t.team} className={`border-t border-gray-200 ${t.team === seat ? "bg-amber-50 font-semibold" : "bg-white"}`}>
                    <th scope="row" className="px-2 py-1.5 text-left font-[inherit] whitespace-nowrap">{t.team === seat ? "내 팀" : `${t.team + 1}번 팀`}</th>
                    <td className="px-2 py-1.5 text-right">{t.total.toFixed(1)}</td>
                    {t.values.map((v, c) => (
                      <td key={c} className="px-2 py-1.5 text-right whitespace-nowrap">
                        {formatValue(v, c)} <span className="text-gray-500 font-normal">({t.points[c]})</span>
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}

      <div className="grid lg:grid-cols-[minmax(0,1fr)_18rem] gap-6">
        <div>
          {myTurn && (
            <section aria-labelledby="choices-title">
              <h2 id="choices-title" className="sr-only">뽑을 수 있는 선수</h2>
              <div className="flex flex-wrap items-center gap-1 mb-2">
                {POSITIONS.map((q) => (
                  <button
                    key={q}
                    type="button"
                    aria-pressed={q === position}
                    onClick={() => setPosition(q)}
                    className={`px-2.5 py-1 text-sm rounded border ${q === position ? "bg-gray-800 text-white border-gray-800" : "bg-white text-gray-700 border-gray-300 hover:bg-gray-100"}`}
                  >
                    {q}
                  </button>
                ))}
                <input
                  type="search"
                  value={query}
                  onChange={(e) => setQuery(e.target.value)}
                  aria-label="남은 선수 이름 찾기"
                  placeholder="이름 찾기"
                  className="ml-auto border border-gray-300 rounded px-2 py-1 text-sm w-36"
                />
              </div>
              <div className="border border-gray-300 rounded overflow-x-auto">
                <table className="min-w-full text-sm">
                  <thead className="bg-gray-100 text-gray-700">
                    <tr>
                      <th scope="col" className="px-2 py-2"><span className="sr-only">뽑기</span></th>
                      {["선수", "포지션"].map((h) => <th key={h} scope="col" className="px-2 py-2 text-left font-semibold whitespace-nowrap">{h}</th>)}
                      {["우리 순위", "예상 순번", "다음 차례까지", "100위 안", "망할 확률"].map((h) => (
                        <th key={h} scope="col" className="px-2 py-2 text-right font-semibold whitespace-nowrap">{h}</th>
                      ))}
                      <th scope="col" className="px-2 py-2 text-left font-semibold">예상 기록</th>
                    </tr>
                  </thead>
                  <tbody>
                    {choices.map(({ p, i }) => (
                      <tr key={p.id} className={`border-t border-gray-200 ${i === recommended ? "bg-amber-50" : ""}`}>
                        <td className="px-2 py-1.5">
                          <button type="button" onClick={() => pick(i)} aria-label={`${p.name} 뽑기`} className="px-2 py-0.5 rounded border border-board text-board hover:bg-board hover:text-white">
                            뽑기
                          </button>
                        </td>
                        <td className="px-2 py-1.5 whitespace-nowrap font-medium text-gray-900">
                          {p.name}
                          {p.kind && (
                            <span className={`ml-1.5 text-[11px] px-1 rounded border ${p.kind === "S" ? "border-green-700 text-green-800" : "border-red-700 text-red-800"}`}>
                              {p.kind === "S" ? "슬리퍼" : "버스트"}
                            </span>
                          )}
                        </td>
                        <td className="px-2 py-1.5 whitespace-nowrap">{p.pos}</td>
                        <td className="px-2 py-1.5 text-right">{p.rank}</td>
                        <td className="px-2 py-1.5 text-right">{p.pick > TOTAL_PICKS ? "—" : Math.round(p.pick)}</td>
                        <td className="px-2 py-1.5 text-right">{pct(stays?.[i])}</td>
                        <td className="px-2 py-1.5 text-right">{pct(p.star)}</td>
                        <td className="px-2 py-1.5 text-right">{pct(p.flop)}</td>
                        <td className="px-2 py-1.5 whitespace-nowrap text-gray-700">{statLine(p)}</td>
                      </tr>
                    ))}
                    {choices.length === 0 && (
                      <tr><td colSpan={9} className="px-2 py-4 text-gray-600">조건에 맞고 내 팀에 빈자리가 있는 선수가 없다.</td></tr>
                    )}
                  </tbody>
                </table>
              </div>
              <p className="text-xs text-gray-600 mt-2">
                우리 순위가 높은 순서로 15명. &lsquo;다음 차례까지&rsquo;는 지금 뽑지 않아도 내 다음 차례에 남아 있을 확률이다. 높으면 다른 선수를 먼저 뽑아도 된다.
                &lsquo;100위 안&rsquo;과 &lsquo;망할 확률&rsquo;(대체 선수만 못할 확률)은 시즌이 끝난 뒤의 가치로 본다.
              </p>
            </section>
          )}

          <section aria-labelledby="log-title" className="mt-6">
            <h2 id="log-title" className="text-base font-bold text-gray-900 mb-2">{over ? "전체 지명" : "최근 지명"}</h2>
            <ol className="text-sm grid sm:grid-cols-2 gap-x-6 gap-y-0.5">
              {(over ? draft.picks.map((p, k) => ({ p, k })) : draft.picks.map((p, k) => ({ p, k })).slice(-TEAMS * 2).reverse()).map(({ p, k }) => (
                <li key={k} className={p.team === seat ? "font-semibold text-gray-900" : "text-gray-700"}>
                  {Math.floor(k / TEAMS) + 1}.{String((k % TEAMS) + 1).padStart(2, "0")} {players[p.player].name}{" "}
                  <span className="text-gray-500 font-normal">{players[p.player].pos} · {p.team === seat ? "내 팀" : `${p.team + 1}번 팀`}</span>
                </li>
              ))}
            </ol>
          </section>
        </div>

        <aside aria-labelledby="roster-title">
          <h2 id="roster-title" className="text-base font-bold text-gray-900 mb-2">내 팀 ({mine.length}/{ROUNDS})</h2>
          <dl className="text-sm border border-gray-300 rounded divide-y divide-gray-200">
            {SLOTS.map(([slot, size], s) => {
              const filled = mine.filter((p) => p.slot === s);
              return (
                <div key={slot} className="flex gap-2 px-2 py-1.5">
                  <dt className="w-20 shrink-0 text-gray-500">{SLOT_NAMES[slot]}</dt>
                  <dd className="min-w-0 text-gray-900">
                    {filled.map((p) => <span key={p.player} className="block">{players[p.player].name}</span>)}
                    {filled.length < size && <span className="block text-gray-400">빈자리 {size - filled.length}</span>}
                  </dd>
                </div>
              );
            })}
          </dl>
        </aside>
      </div>
    </div>
  );
}
