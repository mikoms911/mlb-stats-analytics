import Link from "next/link";
import type { Metadata } from "next";
import { getDraftBoard } from "@/lib/fantasy";
import { TEAMS } from "@/lib/draftEngine";
import { MockDraft } from "@/components/MockDraft";
import { pageMetadata } from "@/lib/seo";

// 파이프라인을 다시 돌리면 명단이 바뀐다 → 요청 때 그린다 (분석 화면과 같은 규칙)
export const dynamic = "force-dynamic";

export const metadata: Metadata = pageMetadata({
  title: "판타지 모의 드래프트",
  description: "12팀 로티세리 리그의 모의 드래프트. 컴퓨터 11팀과 번갈아 뽑고, 지금 안 뽑으면 다음 차례까지 남아 있을 확률과 끝난 뒤의 예상 순위를 본다.",
  path: "/fantasy",
});

const linkCls = "text-blue-600 hover:underline";

export default function FantasyPage() {
  const board = getDraftBoard();
  if (!board) {
    return (
      <main className="w-full max-w-6xl mx-auto px-4 py-8">
        <h1 className="text-2xl font-bold text-gray-900 mb-1">판타지 모의 드래프트</h1>
        <p className="text-gray-600">선수 명단이 아직 없습니다.</p>
      </main>
    );
  }
  const first = [...board.players].sort((a, b) => a.pick - b.pick).slice(0, TEAMS * 3);
  return (
    <main className="w-full max-w-6xl mx-auto px-4 py-8">
      <h1 className="text-2xl font-bold text-gray-900 mb-1">{board.year}년 판타지 모의 드래프트</h1>
      <p className="text-gray-600 mb-4">
        12팀이 23명씩 뽑는 로티세리 5x5 리그. 한 자리를 직접 뽑고 나머지 11팀은 컴퓨터가 뽑는다.
        순위는 <Link href="/analysis/fantasy_bat" className={linkCls}>타자</Link>·
        <Link href="/analysis/fantasy_pit" className={linkCls}>투수</Link> 예측,
        표시는 <Link href="/analysis/fantasy_risk" className={linkCls}>슬리퍼와 버스트</Link>에서 왔다.
      </p>

      <MockDraft players={board.players} />

      <section aria-labelledby="mock-title" className="mt-10">
        <h2 id="mock-title" className="text-lg font-bold text-gray-900 mb-1">예상 지명 — 1–3라운드</h2>
        <p className="text-sm text-gray-600 mb-3">
          컴퓨터끼리 드래프트를 500번 되풀이한 평균 순번과 80% 범위. 실제 드래프트의 순번 자료가 아니라 예측과 지난 성적으로 만든 어림이다.
        </p>
        <div className="border border-gray-300 rounded overflow-x-auto">
          <table className="min-w-full text-sm" data-fantasy-mock>
            <thead className="bg-gray-100 text-gray-700">
              <tr>
                <th scope="col" className="px-2 py-2 text-right font-semibold">차례</th>
                <th scope="col" className="px-2 py-2 text-left font-semibold">선수</th>
                <th scope="col" className="px-2 py-2 text-left font-semibold">포지션</th>
                <th scope="col" className="px-2 py-2 text-right font-semibold">평균 순번</th>
                <th scope="col" className="px-2 py-2 text-right font-semibold">80% 범위</th>
                <th scope="col" className="px-2 py-2 text-right font-semibold">우리 순위</th>
              </tr>
            </thead>
            <tbody>
              {first.map((p, i) => (
                <tr key={p.id} className="border-t border-gray-200">
                  <td className="px-2 py-1.5 text-right text-gray-500">{i + 1}</td>
                  <td className="px-2 py-1.5 whitespace-nowrap">
                    <Link href={`/players/${p.id}`} className={linkCls}>{p.name}</Link>
                  </td>
                  <td className="px-2 py-1.5">{p.pos}</td>
                  <td className="px-2 py-1.5 text-right">{p.pick.toFixed(1)}</td>
                  <td className="px-2 py-1.5 text-right">{p.lo}–{p.hi}</td>
                  <td className="px-2 py-1.5 text-right">{p.rank}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <section aria-labelledby="notes-title" className="mt-8 text-sm text-gray-700 max-w-3xl">
        <h2 id="notes-title" className="text-base font-bold text-gray-900 mb-1">알고 쓸 것</h2>
        <ul className="list-disc pl-5 space-y-1">
          <li>{board.year - 1}년까지의 기록만 본다. 그 뒤의 이적·부상·보직 변경, 신인과 해외에서 새로 온 선수는 들어 있지 않다.</li>
          <li>
            이 순위대로 뽑는다고 크게 유리하지는 않다. 다른 팀이 실제 순번에 가깝게 뽑을 때 2015–2025년 시험에서 1위는 12%였다(모두 같으면 8%).{" "}
            <Link href="/analysis/fantasy_draft?view=market" className={linkCls}>시험 결과</Link>
          </li>
          <li>끝난 뒤의 예상 순위는 예측 기록끼리 견준 값이라 이 사이트 순위대로 뽑은 팀이 높게 나온다.</li>
        </ul>
      </section>
    </main>
  );
}
