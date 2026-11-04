"use client";

import { useEffect } from "react";
import { recordPlayerView } from "@/lib/viewHistory";

export function RecordPlayerView({ playerID }: { playerID: string }) {
  useEffect(() => {
    recordPlayerView(playerID);
  }, [playerID]);

  return null;
}
