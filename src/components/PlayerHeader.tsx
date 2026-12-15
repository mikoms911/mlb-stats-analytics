import { PlayerBio } from "@/lib/lahman";
import { describeAge } from "@/lib/age";

const BATS_LABEL: Record<string, string> = { L: "좌타", R: "우타", B: "양타" };
const THROWS_LABEL: Record<string, string> = { L: "좌투", R: "우투" };

const POSITION_LABEL: Record<string, string> = {
  P: "투수",
  C: "포수",
  "1B": "1루수",
  "2B": "2루수",
  "3B": "3루수",
  SS: "유격수",
  LF: "좌익수",
  CF: "중견수",
  RF: "우익수",
  OF: "외야수",
  DH: "지명타자",
  IF: "내야수",
};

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
}: {
  bio: PlayerBio;
  primaryPosition?: string | null;
  /** 이 선수의 마지막 출전 시즌 (타격·투구·수비 기록 기준) */
  lastSeason: number | null;
  /** 데이터셋의 마지막 시즌 */
  latestSeason: number;
  /** KBO는 데뷔가 날짜가 아니라 첫 시즌 연도다 */
  league?: "mlb" | "kbo";
  /** 자료의 첫 시즌보다 앞서 뛰었을 수 있다(KBO 보강 선수) — 첫 시즌을 '○○ 이전'으로 */
  startUnknown?: boolean;
}) {
  // 단위 환산은 데이터 계층이 한다(Lahman in·lb → cm·kg, KBO는 원본이 cm·kg)
  const heightCm = bio.heightCm;
  const weightKg = bio.weightKg;
  // 생존 선수는 오늘 기준 만 나이, 사망 선수는 향년 (bbref의 "Age 34-75d" 방식)
  const age = describeAge(bio.birthDate, bio.deathDate, new Date());

  return (
    <header className="border-b border-gray-300 pb-4 mb-6">
      <h1 className="text-3xl font-bold text-gray-900">
        {bio.fullName}
        {bio.altName && <span className="ml-2 text-lg font-medium text-gray-500">{bio.altName}</span>}
      </h1>
      {primaryPosition && (
        <p className="text-gray-600 mt-1">
          {POSITION_LABEL[primaryPosition] ?? primaryPosition}
        </p>
      )}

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
        {bio.deathDate && (
          <div>
            <dt className="text-gray-500">사망</dt>
            <dd>
              {bio.deathDate}
              {age && <span className="text-gray-500"> ({age})</span>}
            </dd>
          </div>
        )}
        <div>
          <dt className="text-gray-500">{league === "kbo" ? "첫 시즌 ~ 마지막 시즌" : "데뷔 ~ 마지막 경기"}</dt>
          <dd>
            {bio.debut
              ? `${bio.debut}${startUnknown ? " 이전" : ""} ~ ${describeCareerEnd(bio.finalGame, lastSeason, latestSeason)}`
              : "—"}
          </dd>
        </div>
      </dl>
    </header>
  );
}
