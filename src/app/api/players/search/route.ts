import { NextRequest, NextResponse } from "next/server";
import { getPlayerSearchIndex, normalizeForSearch } from "@/lib/lahman";

const MAX_RESULTS = 20;

export async function GET(request: NextRequest) {
  const raw = request.nextUrl.searchParams.get("q")?.trim() ?? "";
  const q = normalizeForSearch(raw);

  if (q.length < 2) {
    return NextResponse.json({ results: [] });
  }

  const matches = getPlayerSearchIndex().filter((p) => p.searchKey.includes(q));

  // 이름이 검색어로 시작하는 선수를 앞에 둔다.
  matches.sort((a, b) => {
    const byPrefix =
      Number(!a.searchKey.startsWith(q)) - Number(!b.searchKey.startsWith(q));
    return byPrefix !== 0 ? byPrefix : a.fullName.localeCompare(b.fullName);
  });

  const results = matches.slice(0, MAX_RESULTS).map((p) => ({
    playerID: p.playerID,
    fullName: p.fullName,
    debut: p.debut,
  }));

  return NextResponse.json({ results });
}
