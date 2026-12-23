"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { getViewHistory } from "@/lib/viewHistory";

interface SimilarPlayer {
  playerID: string;
  fullName: string;
  distance: number;
}

const FEATURED_PLAYERS = [
  { id: "ruthba01", name: "Babe Ruth" },
  { id: "bondsba01", name: "Barry Bonds" },
  { id: "troutmi01", name: "Mike Trout" },
];

export function HomeDiscovery() {
  const [recentID, setRecentID] = useState<string | null>(null);
  const [recentName, setRecentName] = useState<string | null>(null);
  const [similar, setSimilar] = useState<SimilarPlayer[]>([]);
  const [loaded, setLoaded] = useState(false);

  useEffect(() => {
    // 유사 선수 추천은 MLB 통산 기록으로만 한다 → 다른 리그 선수("kbo:"·"npb:" 접두어)는 건너뛴다
    const mostRecent = getViewHistory().find((id) => !id.includes(":"));
    if (!mostRecent) {
      setLoaded(true);
      return;
    }

    setRecentID(mostRecent);

    fetch(`/api/players/similar?id=${mostRecent}`)
      .then((res) => res.json())
      .then((data) => {
        setRecentName(data.player?.fullName ?? null);
        setSimilar(data.similar ?? []);
      })
      .finally(() => setLoaded(true));
  }, []);

  if (!loaded) return null;

  if (!recentID) {
    return (
      <div>
        <h2 className="text-sm font-semibold text-gray-500 mb-2">바로가기</h2>
        <ul className="space-y-2">
          {FEATURED_PLAYERS.map((p) => (
            <li key={p.id}>
              <Link href={`/players/${p.id}`} className="text-blue-600 hover:underline">
                {p.name}
              </Link>
            </li>
          ))}
        </ul>
      </div>
    );
  }

  return (
    <div>
      <h2 className="text-sm font-semibold text-gray-500 mb-2">
        최근 본 선수:{" "}
        <Link href={`/players/${recentID}`} className="text-blue-600 hover:underline">
          {recentName ?? recentID}
        </Link>
      </h2>
      {similar.length > 0 ? (
        <>
          <p className="text-xs text-gray-500 mb-2">통산 기록이 비슷한 선수</p>
          <ul className="grid sm:grid-cols-2 gap-2">
            {similar.map((s) => (
              <li key={s.playerID}>
                <Link
                  href={`/players/${s.playerID}`}
                  className="block px-3 py-2 border border-gray-200 rounded hover:bg-gray-50 text-blue-600 hover:underline"
                >
                  {s.fullName}
                </Link>
              </li>
            ))}
          </ul>
        </>
      ) : (
        <p className="text-xs text-gray-500">비슷한 선수를 찾을 만큼 기록이 충분하지 않습니다.</p>
      )}
    </div>
  );
}
