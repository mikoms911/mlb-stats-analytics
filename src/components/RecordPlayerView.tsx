"use client";

import { useEffect } from "react";
import { recordPlayerView } from "@/lib/viewHistory";

/** 최근 본 선수 기록. KBO 선수는 "kbo:" 접두어로 구분한다(홈의 유사 선수 추천은 MLB 기록만 쓴다) */
export function RecordPlayerView({ playerID, league = "mlb" }: { playerID: string; league?: "mlb" | "kbo" }) {
  useEffect(() => {
    recordPlayerView(league === "kbo" ? `kbo:${playerID}` : playerID);
  }, [playerID, league]);

  return null;
}
