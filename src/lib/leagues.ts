import fs from "node:fs";
import path from "node:path";
import { readCsv, toInt } from "./csv";
import { DERIVED_DIR, EDITION } from "./edition";
import { createDerivedSource, mlbDerived, type DerivedSource } from "./derived";
import { createRecordSource, mlbRecords, type RecordSource } from "./lahman";
import {
  createLeaderSource,
  mlbLeaders,
  HOLD_CATEGORY,
  QUALIFICATION_NOTE,
  type LeaderGroup,
  type LeaderSource,
} from "./leaders";

// 리그 목록: 같은 공장 함수(원본 lahman.ts · 파생 derived.ts · 리더 leaders.ts)로 만든 리그별 한 벌.
// 화면은 리그 id만 받아 여기서 한 벌을 꺼내 쓴다 → MLB·KBO가 같은 기록표·1위 강조·리더보드 규칙을 쓴다.
//
// KBO(docs/kbo.md)
//   원본 data/kbo  — pipeline/kbo.py 가 MyKBO 선수 페이지를 Lahman 모양으로 바꾼 것
//   파생 data/derived/kbo — pipeline/run.py --league kbo
//   MyKBO 약관(개인·비상업 이용만, 재배포 금지) 때문에 **로컬 열람판에서만** 켠다. 공개판에서는 /kbo 가 모두 404

export type LeagueId = "mlb" | "kbo";

export interface League {
  id: LeagueId;
  /** 짧은 이름 (내비·배지) */
  name: string;
  /** 경로 앞부분 — MLB "" / KBO "/kbo" */
  basePath: string;
  records: RecordSource;
  derived: DerivedSource;
  leaders: LeaderSource;
  /** 리더보드 비율 부문 자격 설명 */
  qualificationNote: Record<LeaderGroup, { season: string; career: string }>;
  /** 통산 순위 범위 설명 (KBO: 데이터에 있는 선수 범위) */
  careerScopeNote: string | null;
  /** 리그에 있는 기록 종류 */
  features: {
    fielding: boolean;
    honors: boolean;
    splits: boolean;
    /** 투구 홀드 컬럼 */
    holds: boolean;
    /** 팀 무승부 */
    ties: boolean;
    /** 리그 선택(AL·NL…) 칩 */
    leagueFilter: boolean;
  };
  /** 리그 전체 선수가 모든 칸까지 있는 시즌인지 (MLB는 항상 true) */
  isCompleteSeason: (year: number) => boolean;
  /**
   * 시즌 수준 (KBO, pipeline/kbo.py Seasons.csv):
   *   full    — 리그 전체 선수·모든 칸
   *   core    — 보강 시즌(2000–13): 리그 전체 선수지만 원본 수집본에 없는 칸이 있다 → 그 칸의 부문은 순위·1위 표시를 내지 않는다
   *   partial — 일부 선수만 (그 뒤에도 뛴 선수의 경력만)
   */
  seasonLevel: (year: number) => "full" | "core" | "partial";
  /** 리그 전체가 있는 첫 시즌 (MLB는 null) */
  firstCompleteSeason: number | null;
  /** 리그 전체 선수가 있는 첫 시즌(보강 시즌 포함, MLB는 null) */
  firstCoreSeason: number | null;
  /** 경력 일부만 있는 선수(KBO 보강 선수 중 2000년에 이미 뛰던 선수) — 통산 순위에서 빠진다 */
  isPartialCareer: (playerID: string) => boolean;
}

// ---------------------------------------------------------------- MLB

const mlb: League = {
  id: "mlb",
  name: "MLB",
  basePath: "",
  records: mlbRecords,
  derived: mlbDerived,
  leaders: mlbLeaders,
  qualificationNote: QUALIFICATION_NOTE,
  careerScopeNote: null,
  features: { fielding: true, honors: true, splits: true, holds: false, ties: false, leagueFilter: true },
  isCompleteSeason: () => true,
  seasonLevel: () => "full",
  firstCompleteSeason: null,
  firstCoreSeason: null,
  isPartialCareer: () => false,
};

// ---------------------------------------------------------------- KBO

const KBO_DATA_DIR = path.join(process.cwd(), "data", "kbo");

/** KBO 기록실을 켤지: 로컬 열람판 + 정규화 결과가 있을 때만 */
export function isKboEnabled(): boolean {
  return EDITION === "full" && fs.existsSync(path.join(KBO_DATA_DIR, "Batting.csv"));
}

let kbo: League | null = null;

/**
 * 부문 → 그 부문 순위에 필요한 원본 칸 (Seasons.csv batNull·pitNull 이름).
 * 보강 시즌은 이 칸이 모든 선수에게 있어야 순위·1위 표시를 낸다. 규정 판정에 쓰는 타석(PA)도 넣는다
 */
const REQUIRED_COLUMNS: Record<string, string[]> = {
  // 타격
  H: ["H"], doubles: ["2B"], triples: ["3B"], HR: ["HR"], RBI: ["RBI"], R: ["R"], BB: ["BB"], SB: ["SB"],
  BA: ["AB", "H", "PA"], SLG: ["AB", "H", "2B", "3B", "HR", "PA"],
  OBP: ["BB", "HBP", "SF", "PA"], OPS: ["BB", "HBP", "SF", "2B", "3B", "HR", "PA"],
  // 투구
  W: ["W"], SV: ["SV"], HLD: ["HLD"], SO: ["SO"], IPouts: ["IPouts"], SHO: ["SHO"],
  ERA: ["ER", "IPouts"], WHIP: ["BB", "H", "IPouts"],
};
/** 리그 타격 평균이 필요한 파생 부문 — 보강 시즌은 타격 볼넷이 비어 리그 평균이 없다(파이프라인이 내지 않음) */
const BATTING_DERIVED = new Set(["OPSplus", "wOBA", "wRCplus"]);
/** 리그 투구 평균만 필요한 파생 부문 — 보강 시즌에도 낸다 */
const PITCHING_DERIVED = new Set(["ERAplus", "FIP"]);
/** 투구 부문 키 — 같은 칸 이름(H·HR·BB·SO)이 타격·투구 어느 쪽 빈 칸 목록인지 가른다 */
const PITCHING_KEYS = new Set(["W", "SV", "HLD", "SO", "IPouts", "SHO", "ERA", "WHIP", "ERAplus", "FIP"]);

function createKbo(): League {
  const derived = createDerivedSource(path.join(DERIVED_DIR, "kbo"));
  const records = createRecordSource({ dataDir: KBO_DATA_DIR, derived, basePath: "/kbo" });

  // 시즌 수준 (pipeline/kbo.py Seasons.csv)
  const seasons = new Map<number, { level: "full" | "core" | "partial"; nulls: Set<string> }>();
  const t = readCsv(path.join(KBO_DATA_DIR, "Seasons.csv"));
  const [cY, cL, cB, cP] = [t.col("yearID"), t.col("level"), t.col("batNull"), t.col("pitNull")];
  for (const r of t.rows) {
    const level = r[cL] === "full" || r[cL] === "core" ? r[cL] : "partial";
    seasons.set(toInt(r[cY]), {
      level,
      nulls: new Set([
        ...r[cB].split(" ").filter(Boolean).map((c) => `b:${c}`),
        ...r[cP].split(" ").filter(Boolean).map((c) => `p:${c}`),
      ]),
    });
  }
  const seasonLevel = (year: number) => seasons.get(year)?.level ?? "partial";
  const isCompleteSeason = (year: number) => seasonLevel(year) === "full";
  const yearsAt = (levels: string[]) => [...seasons].filter(([, s]) => levels.includes(s.level)).map(([y]) => y);
  const firstComplete = yearsAt(["full"]).length > 0 ? Math.min(...yearsAt(["full"])) : null;
  const firstCore = yearsAt(["full", "core"]).length > 0 ? Math.min(...yearsAt(["full", "core"])) : null;

  const seasonRankable = (year: number, key?: string): boolean => {
    const s = seasons.get(year);
    if (!s || s.level === "partial") return false;
    if (key === undefined || s.level === "full") return true;
    if (BATTING_DERIVED.has(key)) return false;
    if (PITCHING_DERIVED.has(key)) return true;
    const need = REQUIRED_COLUMNS[key];
    if (!need) return false;
    const side = PITCHING_KEYS.has(key) ? "p" : "b";
    return need.every((c) => !s.nulls.has(`${side}:${c}`));
  };

  // 보강 선수(People.source = hf) 가운데 첫 보강 시즌에 이미 뛰던 선수는 그 전 기록이 없다 → 통산이 경력 일부
  const isPartialCareer = (playerID: string) => {
    const bio = records.getPlayerBio(playerID);
    return bio !== undefined && bio.source === "hf" && firstCore !== null && Number(bio.debut) <= firstCore;
  };

  const leaders = createLeaderSource(records, derived, {
    seasonRankable,
    careerEligible: (id) => !isPartialCareer(id),
    extraCategories: { pitching: [{ after: "SV", category: HOLD_CATEGORY }] },
    // 투수의 상대 희생번트·희생플라이 기록이 없어 피안타율 분모를 정확히 낼 수 없다(근사값만) → 내지 않는다
    excludeKeys: ["oppBA", "oppOBP"],
  });

  return {
    id: "kbo",
    name: "KBO",
    basePath: "/kbo",
    records,
    derived,
    leaders,
    qualificationNote: {
      batting: { season: "규정타석: 팀 경기 수 × 3.1 (144경기 기준 446타석)", career: "통산 3,000타석 이상" },
      pitching: { season: "규정이닝: 팀 경기 수 × 1 (144경기 기준 144이닝)", career: "통산 1,000이닝 이상" },
    },
    careerScopeNote:
      firstCore === null
        ? null
        : `${firstCore}년 이후에 뛴 선수 중 순위입니다. 그 전에 은퇴한 선수와, ${firstCore}년에 이미 뛰고 있어 그 전 기록이 없는 보강 선수는 빠집니다. 볼넷·도루 등은 원본에 없는 시즌이 섞인 선수도 빠집니다.`,
    features: { fielding: false, honors: false, splits: false, holds: true, ties: true, leagueFilter: false },
    isCompleteSeason,
    seasonLevel,
    firstCompleteSeason: firstComplete,
    firstCoreSeason: firstCore,
    isPartialCareer,
  };
}

/** 리그 한 벌. KBO가 꺼져 있으면(공개판·데이터 없음) null */
export function getLeague(id: LeagueId): League | null {
  if (id === "mlb") return mlb;
  if (!isKboEnabled()) return null;
  return (kbo ??= createKbo());
}

/** 화면 컴포넌트용 — 리그가 꺼져 있으면 호출하지 않는 곳에서만 쓴다 */
export function requireLeague(id: LeagueId): League {
  const league = getLeague(id);
  if (!league) throw new Error(`리그 ${id}가 꺼져 있다 (KBO는 로컬 열람판 + data/kbo 필요)`);
  return league;
}

export const playerHref = (league: LeagueId, playerID: string) =>
  `${league === "kbo" ? "/kbo" : ""}/players/${playerID}`;

// ---------------------------------------------------------------- MLB ↔ KBO 연결
// pipeline/kbo.py 가 KBO 선수마다 연결된 Lahman playerID를 People.csv lahmanID 에 적는다
// (1순위 Wikidata 공식 ID 대응, 2순위 생년월일 + 성 일치 — docs/kbo.md)

let kboByMlb: Map<string, string> | null = null;

/** MLB 선수 → 같은 사람의 KBO 선수 ID (KBO가 꺼져 있으면 null) */
export function getKboPlayerForMlb(lahmanID: string): string | null {
  const k = getLeague("kbo");
  if (!k) return null;
  if (!kboByMlb) {
    kboByMlb = new Map();
    for (const p of k.records.getAllPlayers()) if (p.mlbID) kboByMlb.set(p.mlbID, p.playerID);
  }
  return kboByMlb.get(lahmanID) ?? null;
}

/** KBO 선수 → 같은 사람의 MLB(Lahman) 선수 ID. MLB 데이터에 없으면 null */
export function getMlbPlayerForKbo(kboPlayerID: string): string | null {
  const id = getLeague("kbo")?.records.getPlayerBio(kboPlayerID)?.mlbID;
  return id && mlbRecords.getPlayerBio(id) ? id : null;
}

// ---------------------------------------------------------------- KBO 공식 기록실 링크 (두 판 모두)
// MLB 파이프라인이 Wikidata 연결표(CC0, pipeline/reference/kbo_wikidata_links.csv)로 만든 data/derived*/kbo_links.csv.
// KBO 기록실이 꺼진 공개판에서도 MLB 선수 페이지에 KBO 공식 기록실 링크를 단다(KBO 기록은 싣지 않고 링크만)

let officialLinks: Map<string, { kboID: string; role: string }> | null = null;

/** MLB 선수 → KBO 공식 기록실 선수 페이지 주소. 연결표에 없으면 null */
export function getKboOfficialHref(lahmanID: string): string | null {
  if (!officialLinks) {
    officialLinks = new Map();
    const file = path.join(DERIVED_DIR, "kbo_links.csv");
    if (fs.existsSync(file)) {
      const t = readCsv(file);
      const [cP, cK, cR] = [t.col("playerID"), t.col("kboID"), t.col("kboRole")];
      for (const r of t.rows) officialLinks.set(r[cP], { kboID: r[cK], role: r[cR] });
    }
  }
  const link = officialLinks.get(lahmanID);
  if (!link) return null;
  const page = link.role === "pitcher" ? "PitcherDetail" : "HitterDetail";
  return `https://www.koreabaseball.com/Record/Player/${page}/Basic.aspx?playerId=${link.kboID}`;
}
