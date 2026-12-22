import { notFound } from "next/navigation";
import Link from "next/link";
import { PlayerHeader } from "@/components/PlayerHeader";
import { BattingStatsTable } from "@/components/BattingStatsTable";
import { PitchingStatsTable } from "@/components/PitchingStatsTable";
import { FieldingStatsTable } from "@/components/FieldingStatsTable";
import { RecordPlayerView } from "@/components/RecordPlayerView";
import { CareerSummary } from "@/components/CareerSummary";
import { PlayerHonors } from "@/components/PlayerHonors";
import { SplitsTable } from "@/components/SplitsTable";
import { ManagerRecordTable } from "@/components/ManagerRecordTable";
import { PostseasonTables } from "@/components/PostseasonTables";
import { JsonLd } from "@/components/JsonLd";
import { playerJsonLd } from "@/lib/seoPages";
import {
  getKboOfficialHref,
  getKboPlayerForMlb,
  getLeague,
  getMlbPlayerForKbo,
  playerHref,
  type LeagueId,
} from "@/lib/leagues";

// 선수 페이지 본문 — MLB(/players/[id])와 KBO(/kbo/players/[id])가 같이 쓴다.
// 리그에 없는 기록(KBO의 수비·수상·스플릿)은 리그 features로 빠진다.

function SectionHeading({ title, glossaryHash }: { title: string; glossaryHash: string }) {
  return (
    <div className="flex items-baseline justify-between mb-3">
      <h2 className="text-xl font-bold text-gray-900">{title}</h2>
      <Link href={`/glossary#${glossaryHash}`} className="text-sm text-blue-600 hover:underline">
        용어 설명 보기
      </Link>
    </div>
  );
}

/**
 * 다른 리그 기록으로 건너가는 줄 — 같은 사람이 MLB·KBO 모두에서 뛰었을 때.
 * KBO 기록실이 꺼진 판(공개판)의 MLB 선수는 KBO 공식 기록실 선수 페이지로 보낸다(Wikidata 연결표)
 */
function CrossLeagueLink({ league, playerID }: { league: LeagueId; playerID: string }) {
  const other = league === "mlb" ? getKboPlayerForMlb(playerID) : getMlbPlayerForKbo(playerID);
  if (!other) {
    const official = league === "mlb" ? getKboOfficialHref(playerID) : null;
    if (!official) return null;
    return (
      <p className="mb-6 -mt-2">
        <a
          href={official}
          rel="noopener noreferrer"
          className="inline-flex items-center gap-1.5 rounded border border-gray-300 px-3 py-1.5 text-sm font-medium text-gray-700 hover:bg-gray-50"
        >
          KBO 리그에서도 뛴 선수 — KBO 공식 기록실 <span aria-hidden>↗</span>
        </a>
      </p>
    );
  }
  const target: LeagueId = league === "mlb" ? "kbo" : "mlb";
  return (
    <p className="mb-6 -mt-2">
      <Link
        href={playerHref(target, other)}
        className="inline-flex items-center gap-1.5 rounded border border-board/30 bg-board/5 px-3 py-1.5 text-sm font-medium text-board hover:bg-board/10"
      >
        <span aria-hidden>⇄</span>
        {target === "kbo" ? "KBO 리그 기록 보기" : "MLB 기록 보기"}
      </Link>
    </p>
  );
}

export function PlayerView({
  league: leagueId,
  playerID: id,
  splitYear,
}: {
  league: LeagueId;
  playerID: string;
  splitYear: number | null;
}) {
  const league = getLeague(leagueId);
  if (!league) notFound();
  const { records, features } = league;
  const bio = records.getPlayerBio(id);

  if (!bio) notFound();

  const battingSeasons = records.getPlayerBattingSeasons(id);
  const pitchingSeasons = records.getPlayerPitchingSeasons(id);
  const fieldingSeasons = features.fielding ? records.getPlayerFieldingSeasons(id) : [];
  const primaryPosition = records.getPlayerPrimaryPosition(id);
  const hasNoRecords =
    battingSeasons.length === 0 && pitchingSeasons.length === 0 && fieldingSeasons.length === 0;
  // 감독 기록 (Lahman Managers) — 선수 기록 없이 감독만 한 사람(165명)은 이 표가 본문이다
  const managed = records.getManagerSeasons(id).length > 0;
  const lastSeason = hasNoRecords
    ? null
    : Math.max(...[...battingSeasons, ...pitchingSeasons, ...fieldingSeasons].map((s) => s.year));

  // KBO: 시즌 수준(full·core·partial)이 섞이면 표 아래에 알린다 — 파생 지표·1위 표시가 빈 이유
  const years = [...battingSeasons, ...pitchingSeasons].map((s) => s.year);
  const partialYears = years.filter((y) => league.seasonLevel(y) === "partial");
  const coreYears = years.filter((y) => league.seasonLevel(y) === "core");
  const span = (ys: number[]) => (Math.min(...ys) === Math.max(...ys) ? `${ys[0]}` : `${Math.min(...ys)}–${Math.max(...ys)}`);
  const seasonNote = (partialYears.length > 0 || coreYears.length > 0) && (
    <div className="text-xs text-gray-500 -mt-6 mb-10 space-y-1">
      {partialYears.length > 0 && (
        <p>
          {span(partialYears)} 사이 시즌은 리그 전체 선수가 없어({league.firstCoreSeason ?? "?"}년 이후에도 뛴 선수의 기록만 있다)
          OPS+·wRC+·ERA+·FIP와 리그 1위 표시를 하지 않습니다.
        </p>
      )}
      {coreYears.length > 0 && (
        <p>
          {span(coreYears)} 시즌은 보강 시즌입니다(KBO 기록실 수집본으로 리그 전체를 채웠다). 타율·홈런·평균자책점·ERA+·FIP 등은
          리그 전체 기준이지만, 원본에 없는 칸(타격 볼넷·삼진·도루, 투구 선발·완투 등)은 &lsquo;—&rsquo;이고 그 부문 1위 표시와
          OPS+·wOBA·wRC+는 내지 않습니다.
        </p>
      )}
    </div>
  );
  // 보강 수집본에만 있는 선수: 인물 정보가 없고, 첫 보강 시즌에 이미 뛰던 선수는 그 전 기록이 없다
  const supplementNote = bio.source === "hf" && (
    <p className="mb-6 -mt-2 rounded border border-amber-300 bg-amber-50 px-3 py-2 text-sm text-amber-900">
      이 선수는 {league.firstCoreSeason ?? "2000"}–2013 보강 자료(KBO 기록실 수집본)에만 있습니다. 생년월일·투타 같은 인물 정보와 일부
      칸(2002년 이후 타격 볼넷·삼진·도루, 투구 선발·완투 등)이 없습니다.
      {league.isPartialCareer(id) && ` ${league.firstCoreSeason}년 이전 기록이 없어 통산은 ${league.firstCoreSeason}년 이후 합계이고 통산 순위에서 빠집니다.`}
    </p>
  );

  const battingSection = battingSeasons.length > 0 && (
    <section className="mb-10">
      <SectionHeading title="시즌별 타격 기록 (Standard Batting)" glossaryHash="batting-composite" />
      <BattingStatsTable seasons={battingSeasons} league={leagueId} />
    </section>
  );
  const battingSplits = features.splits && battingSeasons.length > 0 && (
    <SplitsTable group="batting" playerID={id} year={splitYear} />
  );
  const pitchingSection = pitchingSeasons.length > 0 && (
    <section className="mb-10">
      <SectionHeading title="시즌별 투구 기록 (Standard Pitching)" glossaryHash="pitching" />
      <PitchingStatsTable seasons={pitchingSeasons} league={leagueId} />
    </section>
  );
  const pitchingSplits = features.splits && pitchingSeasons.length > 0 && (
    <SplitsTable group="pitching" playerID={id} year={splitYear} />
  );

  return (
    <main className="w-full max-w-5xl mx-auto px-4 py-8">
      <JsonLd data={playerJsonLd(leagueId, id)} />
      <RecordPlayerView playerID={id} league={leagueId} />
      <PlayerHeader
        bio={bio}
        primaryPosition={primaryPosition}
        lastSeason={lastSeason}
        latestSeason={records.getLatestSeasonYear()}
        league={leagueId}
        startUnknown={league.isPartialCareer(id)}
        roleLabel={managed ? "감독" : undefined}
      />
      <CrossLeagueLink league={leagueId} playerID={id} />
      {supplementNote}
      {features.honors && <PlayerHonors playerID={id} />}
      <CareerSummary
        playerID={id}
        primaryPosition={primaryPosition ?? null}
        batting={battingSeasons}
        pitching={pitchingSeasons}
        league={leagueId}
        headingSuffix={league.isPartialCareer(id) ? ` (${league.firstCoreSeason}년 이후)` : ""}
      />

      {/* 주 포지션이 투수면 투구 기록표를 먼저 (요약 띠와 같은 순서) */}
      {primaryPosition === "P" ? (
        <>
          {pitchingSection}
          {pitchingSplits}
          {battingSection}
        </>
      ) : (
        <>
          {battingSection}
          {battingSplits}
          {pitchingSection}
          {pitchingSplits}
        </>
      )}
      {seasonNote}

      {fieldingSeasons.length > 0 && (
        <section>
          <SectionHeading title="시즌별 수비 기록 (Standard Fielding)" glossaryHash="fielding" />
          <FieldingStatsTable seasons={fieldingSeasons} />
        </section>
      )}

      <PostseasonTables league={leagueId} playerID={id} pitcherFirst={primaryPosition === "P"} />
      <ManagerRecordTable league={leagueId} playerID={id} />

      {hasNoRecords && !managed && (
        <p className="text-gray-500 text-sm">타격·투구·수비 기록이 없습니다.</p>
      )}
    </main>
  );
}
