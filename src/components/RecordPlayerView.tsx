"use client";

import { useEffect } from "react";
import type { LeagueId } from "@/lib/leagues";
import { recordPlayerView } from "@/lib/viewHistory";

/** 최근 본 선수 기록. 다른 리그 선수는 "kbo:"·"npb:" 접두어로 구분한다(홈의 유사 선수 추천은 MLB 기록만 쓴다) */
export function RecordPlayerView({ playerID, league = "mlb" }: { playerID: string; league?: LeagueId }) {
  useEffect(() => {
    recordPlayerView(league === "mlb" ? playerID : `${league}:${playerID}`);
  }, [playerID, league]);

  return null;
}
