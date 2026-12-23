import { NextRequest, NextResponse } from "next/server";
import { normalizeForSearch, type PlayerSearchEntry } from "@/lib/lahman";
import { getLeague, LEAGUE_IDS, playerHref, type LeagueId } from "@/lib/leagues";

const MAX_RESULTS = 20;

// 선수 이름 검색 — MLB와 KBO·NPB(켜져 있으면)를 함께 찾는다. 결과마다 리그와 주소를 준다.
// KBO 선수는 한글·로마자 이름으로('이대호', 'Lee Dae-ho'), NPB 선수는 한글·일본어·영문 이름으로 찾는다('오 사다하루', '王貞治')
export async function GET(request: NextRequest) {
  const raw = request.nextUrl.searchParams.get("q")?.trim() ?? "";
  const q = normalizeForSearch(raw);

  if (q.length < 2) {
    return NextResponse.json({ results: [] });
  }

  const matches: { league: LeagueId; p: PlayerSearchEntry }[] = [];
  for (const id of LEAGUE_IDS) {
    const league = getLeague(id);
    if (!league) continue;
    for (const p of league.records.getPlayerSearchIndex()) {
      if (p.searchKey.includes(q)) matches.push({ league: id, p });
    }
  }

  // 이름이 검색어로 시작하는 선수를 앞에 둔다(리그 구분 없이).
  matches.sort((a, b) => {
    const byPrefix =
      Number(!a.p.searchKey.startsWith(q)) - Number(!b.p.searchKey.startsWith(q));
    return byPrefix !== 0 ? byPrefix : a.p.fullName.localeCompare(b.p.fullName);
  });

  const results = matches.slice(0, MAX_RESULTS).map(({ league, p }) => ({
    playerID: p.playerID,
    fullName: p.fullName,
    altName: p.altName,
    debut: p.debut,
    league,
    href: playerHref(league, p.playerID),
  }));

  return NextResponse.json({ results });
}
