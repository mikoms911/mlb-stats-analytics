import { NextRequest, NextResponse } from "next/server";
import { getPlayerBio } from "@/lib/lahman";
import { getSimilarPlayers } from "@/lib/similarity";

export async function GET(request: NextRequest) {
  const playerID = request.nextUrl.searchParams.get("id") ?? "";
  const bio = getPlayerBio(playerID);

  if (!bio) {
    return NextResponse.json({ player: null, similar: [] });
  }

  const similar = getSimilarPlayers(playerID);

  return NextResponse.json({
    player: { playerID: bio.playerID, fullName: bio.fullName },
    similar,
  });
}
