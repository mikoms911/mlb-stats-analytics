import { PlayerBio } from "@/lib/lahman";
import { describeAge } from "@/lib/age";
import { POSITION_LABEL } from "@/lib/positions";
import { bbrefPlayerUrl, formatPlace, npbPlayerUrl, retrosheetPlayerUrl, wikipediaRevisionUrl } from "@/lib/places";
import type { LeagueId } from "@/lib/leagues";

const BATS_LABEL: Record<string, string> = { L: "좌타", R: "우타", B: "양타" };
const THROWS_LABEL: Record<string, string> = { L: "좌투", R: "우투" };


/**
 * 커리어 끝 표시.
 * Lahman은 현역 선수의 finalGame을 비워 두지만, 은퇴·방출된 선수도 갱신이 늦어 비어 있는 경우가 많다
 * (2025판: 빈 값 1,939명 중 516명은 2024년 이전이 마지막 출전).
 * 그래서 데이터 마지막 시즌에 출전 기록이 있을 때만 "현역"으로 본다.
 */
function describeCareerEnd(finalGame: string, lastSeason: number | null, latestSeason: number): string {
  if (finalGame) return finalGame;
  if (lastSeason === null) return "—";
  return lastSeason >= latestSeason ? "현역" : `${lastSeason} 시즌`;
}

export function PlayerHeader({
  bio,
  primaryPosition,
  lastSeason,
  latestSeason,
  league = "mlb",
  startUnknown = false,
  roleLabel,
}: {
  bio: PlayerBio;
  primaryPosition?: string | null;
  /** 이 선수의 마지막 출전 시즌 (타격·투구·수비 기록 기준) */
  lastSeason: number | null;
  /** 데이터셋의 마지막 시즌 */
  latestSeason: number;
  /** KBO·NPB는 데뷔가 날짜가 아니라 첫 시즌 연도다 */
  league?: LeagueId;
  /** 자료의 첫 시즌보다 앞서 뛰었을 수 있다(KBO 보강 선수) — 첫 시즌을 '○○ 이전'으로 */
  startUnknown?: boolean;
  /** 포지션 뒤에 붙는 역할 (감독 기록이 있으면 '감독' — 선수 기록 없이 감독만 한 사람은 이것만) */
  roleLabel?: string;
}) {
  // 단위 환산은 데이터 계층이 한다(Lahman in·lb → cm·kg, KBO는 원본이 cm·kg)
  const heightCm = bio.heightCm;
  const weightKg = bio.weightKg;
  // 생존 선수는 오늘 기준 만 나이, 사망 선수는 향년 (bbref의 "Age 34-75d" 방식)
  const age = describeAge(bio.birthDate, bio.deathDate, new Date());
  const birthPlace = formatPlace(bio.birthCity, bio.birthState, bio.birthCountry);
  const deathPlace = formatPlace(bio.deathCity, bio.deathState, bio.deathCountry);
  // 외부 기록 사이트 (Lahman People의 bbrefID·retroID). 링크만 — 그쪽 데이터는 가져오지 않는다(docs/sabr.md)
  const external = [
    { label: "Baseball-Reference", href: bbrefPlayerUrl(bio.bbrefID) },
    { label: "Retrosheet", href: retrosheetPlayerUrl(bio.retroID) },
    { label: "NPB 공식 기록", href: npbPlayerUrl(bio.npbID) },
    // 이 기록을 옮겨 온 문서의 그 판 — CC BY-SA 출처 표시를 겸한다
    { label: "일본어 위키백과(기록 출처)", href: wikipediaRevisionUrl(bio.wikiRev) },
  ].filter((l): l is { label: string; href: string } => l.href !== null);
  // 선수 겸 감독은 '포수 · 감독'처럼 둘 다
  const role = [primaryPosition ? (POSITION_LABEL[primaryPosition] ?? primaryPosition) : "", roleLabel ?? ""]
    .filter(Boolean)
    .join(" · ");

  return (
    <header className="border-b border-gray-300 pb-4 mb-6">
      <h1 className="text-3xl font-bold text-gray-900">
        {bio.fullName}
        {bio.altName && <span className="ml-2 text-lg font-medium text-gray-500">{bio.altName}</span>}
      </h1>
      {role && <p className="text-gray-600 mt-1">{role}</p>}

      <dl className="mt-4 grid grid-cols-2 sm:grid-cols-4 gap-3 text-sm text-gray-700">
        <div>
          <dt className="text-gray-500">타/투</dt>
          <dd>
            {BATS_LABEL[bio.bats] ?? (bio.bats || "—")} / {THROWS_LABEL[bio.throws] ?? (bio.throws || "—")}
          </dd>
        </div>
        <div>
          <dt className="text-gray-500">체격</dt>
          <dd>{heightCm !== null && weightKg !== null ? `${heightCm}cm, ${weightKg}kg` : "—"}</dd>
        </div>
        <div>
          <dt className="text-gray-500">생년월일</dt>
          <dd>
            {bio.birthDate ?? "—"}
            {!bio.deathDate && age && <span className="text-gray-500"> ({age})</span>}
          </dd>
        </div>
        {birthPlace && (
          <div>
            <dt className="text-gray-500">출생지</dt>
            <dd>{birthPlace}</dd>
          </div>
        )}
        {bio.deathDate && (
          <div>
            <dt className="text-gray-500">사망</dt>
            <dd>
              {bio.deathDate}
              {age && <span className="text-gray-500"> ({age})</span>}
              {deathPlace && <span className="block text-gray-500">{deathPlace}</span>}
            </dd>
          </div>
        )}
        <div>
          <dt className="text-gray-500">{league === "mlb" ? "데뷔 ~ 마지막 경기" : "첫 시즌 ~ 마지막 시즌"}</dt>
          <dd>
            {bio.debut
              ? `${bio.debut}${startUnknown ? " 이전" : ""} ~ ${describeCareerEnd(bio.finalGame, lastSeason, latestSeason)}`
              : "—"}
          </dd>
        </div>
      </dl>
      {external.length > 0 && (
        <p className="mt-3 text-sm text-gray-600" data-external-links>
          외부 기록:{" "}
          {external.map((l, i) => (
            <span key={l.label}>
              {i > 0 && " · "}
              <a href={l.href} rel="noopener noreferrer" className="text-blue-600 hover:underline">
                {l.label}
                <span aria-hidden> ↗</span>
              </a>
            </span>
          ))}
        </p>
      )}
    </header>
  );
}
