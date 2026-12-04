import { notFound } from "next/navigation";
import Link from "next/link";
import {
  getPlayerBio,
  getPlayerBattingSeasons,
  getPlayerPitchingSeasons,
  getPlayerFieldingSeasons,
  getPlayerPrimaryPosition,
  getLatestSeasonYear,
} from "@/lib/lahman";
import { PlayerHeader } from "@/components/PlayerHeader";
import { BattingStatsTable } from "@/components/BattingStatsTable";
import { PitchingStatsTable } from "@/components/PitchingStatsTable";
import { FieldingStatsTable } from "@/components/FieldingStatsTable";
import { RecordPlayerView } from "@/components/RecordPlayerView";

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

export default async function PlayerPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const bio = getPlayerBio(id);

  if (!bio) notFound();

  const battingSeasons = getPlayerBattingSeasons(id);
  const pitchingSeasons = getPlayerPitchingSeasons(id);
  const fieldingSeasons = getPlayerFieldingSeasons(id);
  const hasNoRecords =
    battingSeasons.length === 0 && pitchingSeasons.length === 0 && fieldingSeasons.length === 0;
  const lastSeason = hasNoRecords
    ? null
    : Math.max(...[...battingSeasons, ...pitchingSeasons, ...fieldingSeasons].map((s) => s.year));

  return (
    <main className="w-full max-w-5xl mx-auto px-4 py-8">
      <RecordPlayerView playerID={id} />
      <PlayerHeader
        bio={bio}
        primaryPosition={getPlayerPrimaryPosition(id)}
        lastSeason={lastSeason}
        latestSeason={getLatestSeasonYear()}
      />

      {battingSeasons.length > 0 && (
        <section className="mb-10">
          <SectionHeading
            title="시즌별 타격 기록 (Standard Batting)"
            glossaryHash="batting-composite"
          />
          <BattingStatsTable seasons={battingSeasons} />
        </section>
      )}

      {pitchingSeasons.length > 0 && (
        <section className="mb-10">
          <SectionHeading title="시즌별 투구 기록 (Standard Pitching)" glossaryHash="pitching" />
          <PitchingStatsTable seasons={pitchingSeasons} />
        </section>
      )}

      {fieldingSeasons.length > 0 && (
        <section>
          <SectionHeading title="시즌별 수비 기록 (Standard Fielding)" glossaryHash="fielding" />
          <FieldingStatsTable seasons={fieldingSeasons} />
        </section>
      )}

      {hasNoRecords && (
        <p className="text-gray-500 text-sm">타격·투구·수비 기록이 없습니다.</p>
      )}
    </main>
  );
}
