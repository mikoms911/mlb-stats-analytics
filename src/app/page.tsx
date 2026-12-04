import Link from "next/link";
import { PlayerSearch } from "@/components/PlayerSearch";
import { HomeDiscovery } from "@/components/HomeDiscovery";

export default function Home() {
  return (
    <main className="w-full max-w-3xl mx-auto px-4 py-12">
      <h1 className="text-2xl font-bold text-gray-900 mb-2">⚾ 야구 기록 목업</h1>
      <p className="text-gray-600 mb-6">
        Lahman Baseball Database (1871–2025) 기반 — 실제 MLB·니그로리그 선수·팀 기록으로 만든
        baseball-reference.com 스타일 목업
      </p>

      <div className="mb-8">
        <PlayerSearch />
      </div>

      <div className="grid sm:grid-cols-3 gap-3 mb-10">
        <Link
          href="/teams"
          className="block px-4 py-3 border border-gray-200 rounded hover:bg-gray-50 text-center"
        >
          <div className="font-semibold text-gray-900">팀</div>
          <div className="text-sm text-gray-500">프랜차이즈·로스터 보기</div>
        </Link>
        <Link
          href="/leaders"
          className="block px-4 py-3 border border-gray-200 rounded hover:bg-gray-50 text-center"
        >
          <div className="font-semibold text-gray-900">리더보드</div>
          <div className="text-sm text-gray-500">시즌·통산 부문별 순위</div>
        </Link>
        <Link
          href="/glossary"
          className="block px-4 py-3 border border-gray-200 rounded hover:bg-gray-50 text-center"
        >
          <div className="font-semibold text-gray-900">용어집</div>
          <div className="text-sm text-gray-500">약어·강조 표기 설명</div>
        </Link>
      </div>

      <HomeDiscovery />
    </main>
  );
}
