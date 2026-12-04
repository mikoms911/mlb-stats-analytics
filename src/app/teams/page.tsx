import Link from "next/link";
import { getActiveFranchises, getFranchiseCurrentName } from "@/lib/lahman";

export default function TeamsPage() {
  const franchises = getActiveFranchises()
    .map((f) => ({ ...f, currentName: getFranchiseCurrentName(f.franchID) }))
    .sort((a, b) => a.currentName.localeCompare(b.currentName));

  return (
    <main className="w-full max-w-3xl mx-auto px-4 py-8">
      <h1 className="text-2xl font-bold text-gray-900 mb-1">팀</h1>
      <p className="text-gray-600 mb-6">
        Lahman Baseball Database 기반 — 현존하는 MLB 30개 구단의 프랜차이즈 역사
      </p>
      <ul className="grid grid-cols-1 sm:grid-cols-2 gap-2">
        {franchises.map((f) => (
          <li key={f.franchID}>
            <Link
              href={`/teams/${f.franchID}`}
              className="block px-3 py-2 border border-gray-200 rounded hover:bg-gray-50 text-blue-600 hover:underline"
            >
              {f.currentName}
            </Link>
          </li>
        ))}
      </ul>
    </main>
  );
}
