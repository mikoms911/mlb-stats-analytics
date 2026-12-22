import Link from "next/link";
import { requireLeague, playerHref, type LeagueId } from "@/lib/leagues";
import { compareRounds, roundLabel, seriesScore } from "@/lib/postseason";
import { formatParkPlace } from "@/lib/places";

// 구단 페이지 로스터 위의 시즌 정보: 감독(Managers) · 홈구장과 관중(HomeGames + Parks) · 포스트시즌 시리즈(SeriesPost).
// 원본 파일이 없는 리그(KBO)는 세 줄 모두 비어 상자째 안 보인다.

const n = (v: number) => v.toLocaleString("en-US");
/** 'YYYY-MM-DD' → 'M월 D일' */
const monthDay = (d: string) => {
  const m = /^\d{4}-(\d{2})-(\d{2})$/.exec(d);
  return m ? `${Number(m[1])}월 ${Number(m[2])}일` : d;
};

export function TeamSeasonInfo({ league: leagueId, teamID, year }: { league: LeagueId; teamID: string; year: number }) {
  const { records } = requireLeague(leagueId);
  const managers = records.getTeamYearManagers(teamID, year);
  const parks = records.getTeamYearHomeParks(teamID, year);
  const series = [...records.getTeamYearPostseason(teamID, year)].sort(compareRounds);
  if (managers.length === 0 && parks.length === 0 && series.length === 0) return null;

  return (
    <dl data-team-season-info className="mb-4 rounded border border-gray-200 bg-gray-50 px-4 py-3 text-sm grid gap-2 sm:grid-cols-[6rem_1fr]">
      {managers.length > 0 && (
        <>
          <dt className="text-gray-500">감독</dt>
          <dd>
            {managers.map((m, i) => (
              <span key={`${m.playerID}-${m.inseason}`}>
                {i > 0 && " → "}
                <Link href={playerHref(leagueId, m.playerID)} className="text-blue-600 hover:underline">
                  {records.getPlayerBio(m.playerID)?.fullName ?? m.playerID}
                </Link>{" "}
                <span className="text-gray-600">{`${m.W}–${m.L}`}</span>
              </span>
            ))}
          </dd>
        </>
      )}
      {parks.length > 0 && (
        <>
          <dt className="text-gray-500">홈구장</dt>
          <dd>
            <ul className="space-y-0.5">
              {parks.map((p) => (
                <li key={p.parkkey}>
                  <span className="font-medium">{p.parkName}</span>
                  {formatParkPlace(p.city, p.state, p.country) && (
                    <span className="text-gray-500">{` (${formatParkPlace(p.city, p.state, p.country)})`}</span>
                  )}
                  {/* 한 문자열로 — 글자 사이에 렌더 구분 주석이 끼지 않게 (검색·스모크가 문구 그대로 읽는다) */}
                  {` · 홈경기 ${p.games}${p.attendance !== null ? ` · 관중 ${n(p.attendance)}` : ""}`}
                  {/* 홈구장이 여럿이면(해외 개막전·임시 구장) 언제 썼는지 */}
                  {parks.length > 1 && (
                    <span className="text-gray-500">
                      {` · ${p.spanFirst === p.spanLast ? monthDay(p.spanFirst) : `${monthDay(p.spanFirst)}–${monthDay(p.spanLast)}`}`}
                    </span>
                  )}
                </li>
              ))}
            </ul>
            <p className="text-xs text-gray-500 mt-1">
              구장별 관중은 경기별 관중을 더한 값(Lahman HomeGames)이라 위 표의 시즌 관중과 조금 다를 수 있습니다.
            </p>
          </dd>
        </>
      )}
      {series.length > 0 && (
        <>
          <dt className="text-gray-500">포스트시즌</dt>
          <dd>
            <ul className="space-y-0.5">
              {series.map((s) => {
                const won = s.winner === teamID;
                const opponent = won ? s.loser : s.winner;
                // 이 팀 기준 전적 (진 시리즈는 승패를 뒤집는다)
                const score = won ? seriesScore(s) : `${s.losses}–${s.wins}${s.ties > 0 ? `–${s.ties}` : ""}`;
                return (
                  <li key={s.round}>
                    {roundLabel(s.round, s.year)}{" "}
                    <span className={won ? "font-semibold text-board" : "text-gray-700"}>{won ? "승" : "패"}</span> {score}{" "}
                    <span className="text-gray-600">vs {records.getTeamSeasonName(opponent, s.year)}</span>
                  </li>
                );
              })}
            </ul>
            <Link href={`/postseason#y${year}`} className="text-xs text-blue-600 hover:underline">
              {year}년 포스트시즌 전체 결과
            </Link>
          </dd>
        </>
      )}
    </dl>
  );
}
