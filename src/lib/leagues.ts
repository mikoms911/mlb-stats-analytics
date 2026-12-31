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
// 화면은 리그 id만 받아 여기서 한 벌을 꺼내 쓴다 → MLB·KBO·NPB가 같은 기록표·1위 강조·리더보드 규칙을 쓴다.
// 리그마다 다른 문구(제목·안내)는 화면이 id로 가르지 말고 League.text 에 둔다.
//
// KBO(docs/kbo.md)
//   원본 data/kbo  — pipeline/kbo.py 가 MyKBO 선수 페이지를 Lahman 모양으로 바꾼 것
//   파생 data/derived/kbo — pipeline/run.py --league kbo
//   MyKBO 약관(개인·비상업 이용만, 재배포 금지) 때문에 **로컬 열람판에서만** 켠다. 공개판에서는 /kbo 가 모두 404
//
// NPB(docs/npb.md)
//   원본 data/npb  — pipeline/npb.py 가 일본어 위키백과 선수 문서(CC BY-SA 4.0)를 Lahman 모양으로 바꾼 것
//   파생 data/derived/npb — pipeline/run.py --league npb (공개판은 --public → data/derived-public/npb)
//   재배포할 수 있는 자료라 두 판 모두에 싣는다(사용자 결정 2026-12-23)

export type LeagueId = "mlb" | "kbo" | "npb";
export const LEAGUE_IDS: readonly LeagueId[] = ["mlb", "kbo", "npb"];

/** 리그마다 다른 화면 문구 */
export interface LeagueText {
  /** 선수 페이지·요약의 제목에 붙는 이름 ('이대호 KBO 기록'). MLB는 빈 문자열 */
  titleName: string;
  leadersTitle: string;
  teamsTitle: string;
  teamsIntro: (count: number) => string;
  /** 구단 페이지의 '용어 설명 보기'가 여는 용어집 절 */
  glossaryHash: string;
  /** 리더보드 자격 안내 뒤: 어느 시즌에 순위를 내는지 */
  leadersSeasonNote: string | null;
  /** 리더보드에서 core 시즌을 골랐을 때 */
  leadersCoreNote: ((year: number) => { head: string; body: string }) | null;
  /** 선수 기록표 아래: partial·core 시즌이 섞였을 때 (span = '1994–1999') */
  playerPartialNote: (span: string) => string;
  playerCoreNote: (span: string) => string;
  /** 구단 통산 승패가 일부 시즌만의 합일 때 */
  teamTotalsNote: (firstYear: number | string) => string;
  /** 시즌별 팀 성적 표 아래 */
  teamNote: string | null;
  /** 로스터 제목 뒤 */
  rosterNote: string | null;
  /** 로스터 제목 뒤, core 시즌에만 */
  rosterCoreNote: string | null;
}

export interface League {
  id: LeagueId;
  /** 짧은 이름 (내비·배지) */
  name: string;
  /** 경로 앞부분 — MLB "" / KBO "/kbo" / NPB "/npb" */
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
    /** WAR (수비 기록이 있는 MLB만) — 없으면 통산 띠를 타율·평균자책점부터 */
    war: boolean;
    /** 투구 홀드 컬럼 */
    holds: boolean;
    /** 팀 무승부 */
    ties: boolean;
    /** 구단 페이지 표의 지구·관중·포스트시즌·감독 칸 */
    teamDetails: boolean;
    /** 구단 페이지 표의 득실마진·피타고리안 승률 칸 */
    teamRuns: boolean;
    /** 구단 로스터에 투수 표를 따로 (투수의 타격 행이 없어 타격 표에 투수가 안 보이는 NPB) */
    pitchingRoster: boolean;
    /** 리그 선택(AL·NL…) 칩 */
    leagueFilter: boolean;
  };
  /** 리그 코드 → 화면 이름 (NPB: CL → 센트럴). 없으면 코드 그대로 */
  leagueLabels: Record<string, string>;
  text: LeagueText;
  /** 리그 전체 선수가 모든 칸까지 있는 시즌인지 (MLB는 항상 true) */
  isCompleteSeason: (year: number) => boolean;
  /**
   * 시즌 수준 (KBO, pipeline/kbo.py Seasons.csv):
   *   full    — 리그 전체 선수·모든 칸
   *   core    — 보강 시즌(2000–13): 리그 전체 선수지만 원본 수집본에 없는 칸이 있다 → 그 칸의 부문은 순위·1위 표시를 내지 않는다
   *   partial — 일부 선수만 (그 뒤에도 뛴 선수의 경력만)
   * NPB(pipeline/npb.py): full — 투수 승패가 팀 순위표와 1% 안에서 맞고 타자가 다 있음 · core — 자료 없는 선수가 조금 있음 · partial — 덜 모인 시즌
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
  features: {
    fielding: true, honors: true, splits: true, war: true, holds: false, ties: false, teamDetails: true, teamRuns: true, pitchingRoster: false,
    leagueFilter: true,
  },
  leagueLabels: {},
  text: {
    titleName: "",
    leadersTitle: "리더보드",
    teamsTitle: "팀",
    teamsIntro: () => "Lahman Baseball Database 기반 — 현존하는 MLB 30개 구단의 프랜차이즈 역사",
    glossaryHash: "team",
    leadersSeasonNote: null,
    leadersCoreNote: null,
    playerPartialNote: () => "",
    playerCoreNote: () => "",
    teamTotalsNote: () => "",
    teamNote: null,
    rosterNote: null,
    rosterCoreNote: null,
  },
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
    features: {
      fielding: false, honors: false, splits: false, war: false, holds: true, ties: true, teamDetails: false, teamRuns: true, pitchingRoster: false,
      leagueFilter: false,
    },
    leagueLabels: {},
    text: {
      titleName: "KBO",
      leadersTitle: "KBO 리더보드",
      teamsTitle: "KBO 구단",
      teamsIntro: (n) => `현존 KBO ${n}개 구단의 연혁 — 옛 이름(OB·MBC·해태·빙그레·SK 등)은 같은 구단으로 묶었다`,
      glossaryHash: "kbo",
      leadersSeasonNote: firstCore === null ? null : `시즌 순위는 리그 전체 선수가 있는 ${firstCore}년 이후 시즌만 냅니다`,
      leadersCoreNote: (year) => ({
        head: `${year}년은 보강 시즌`,
        body: "원본 수집본에 없는 칸(볼넷·도루 등)이 필요한 부문과 OPS+·wOBA·wRC+는 순위를 내지 않습니다",
      }),
      playerPartialNote: (span) =>
        `${span} 사이 시즌은 리그 전체 선수가 없어(${firstCore ?? "?"}년 이후에도 뛴 선수의 기록만 있다) OPS+·wRC+·ERA+·FIP와 리그 1위 표시를 하지 않습니다.`,
      playerCoreNote: (span) =>
        `${span} 시즌은 보강 시즌입니다(KBO 기록실 수집본으로 리그 전체를 채웠다). 타율·홈런·평균자책점·ERA+·FIP 등은 리그 전체 기준이지만, ` +
        "원본에 없는 칸(타격 볼넷·삼진·도루, 투구 선발·완투 등)은 ‘—’이고 그 부문 1위 표시와 OPS+·wOBA·wRC+는 내지 않습니다.",
      teamTotalsNote: (year) => `리그 전체 기록이 있는 ${year}년 이후 시즌 기준`,
      teamNote:
        "승·패·무·순위는 MyKBO 구단 시즌 기록(2014년~)이다. 그 전 시즌은 ‘—’(보강 시즌은 경기 수만 공식 기록). " +
        "득점·실점은 MyKBO의 구단별 경기 합계에서 읽는다. 원본에 한두 경기가 빠진 시즌은 ‘—’로 두고, 그런 시즌이 있는 팀은 통산도 비운다.",
      // KBO 원본은 이적 시즌을 마지막 팀 한 행으로 싣는다(pipeline/kbo.py)
      rosterNote: "시즌 중 이적한 선수는 그해 마지막 팀에만 보입니다",
      rosterCoreNote: null,
    },
    isCompleteSeason,
    seasonLevel,
    firstCompleteSeason: firstComplete,
    firstCoreSeason: firstCore,
    isPartialCareer,
  };
}

// ---------------------------------------------------------------- NPB

const NPB_DATA_DIR = path.join(process.cwd(), "data", "npb");

/** NPB 기록실을 켤지: 정규화 결과가 있으면 두 판 모두 (원천이 CC BY-SA 4.0 — 출처 표시를 빼면 안 된다, docs/npb.md) */
export function isNpbEnabled(): boolean {
  return fs.existsSync(path.join(NPB_DATA_DIR, "Batting.csv"));
}

let npb: League | null = null;

function createNpb(): League {
  const derived = createDerivedSource(path.join(DERIVED_DIR, "npb"));
  const records = createRecordSource({ dataDir: NPB_DATA_DIR, derived, basePath: "/npb" });

  const levels = new Map<number, "full" | "core" | "partial">();
  const t = readCsv(path.join(NPB_DATA_DIR, "Seasons.csv"));
  const [cY, cL] = [t.col("yearID"), t.col("level")];
  for (const r of t.rows) levels.set(toInt(r[cY]), r[cL] === "full" || r[cL] === "core" ? r[cL] : "partial");
  const seasonLevel = (year: number) => levels.get(year) ?? "partial";
  const yearsAt = (level: string) => [...levels].filter(([, l]) => l === level).map(([y]) => y);
  const partial = yearsAt("partial");
  const rankedYears = [...levels].filter(([, l]) => l !== "partial").map(([y]) => y);

  const leaders = createLeaderSource(records, derived, {
    // 선수가 거의 다 있는 시즌(full·core)은 모든 부문을 낸다. 그 시대에 기록하지 않은 부문(1973년까지의 세이브)은 값이 비어 절로 빠진다
    seasonRankable: (year) => seasonLevel(year) !== "partial",
    extraCategories: { pitching: [{ after: "SV", category: HOLD_CATEGORY }] },
    // 투수의 상대 희생번트·희생플라이 기록이 없다 (KBO와 같다)
    excludeKeys: ["oppBA", "oppOBP"],
  });

  return {
    id: "npb",
    name: "NPB",
    basePath: "/npb",
    records,
    derived,
    leaders,
    qualificationNote: {
      batting: { season: "규정타석: 팀 경기 수 × 3.1 (143경기 기준 443타석)", career: "통산 3,000타석 이상" },
      pitching: { season: "규정이닝: 팀 경기 수 × 1 (143경기 기준 143이닝)", career: "통산 1,000이닝 이상" },
    },
    careerScopeNote: null,
    features: {
      fielding: false, honors: false, splits: false, war: false, holds: true, ties: true, teamDetails: false, teamRuns: false, pitchingRoster: true,
      leagueFilter: true,
    },
    leagueLabels: { CL: "센트럴", PL: "퍼시픽", JBL: "1리그" },
    text: {
      titleName: "NPB",
      leadersTitle: "NPB 리더보드",
      teamsTitle: "NPB 구단",
      teamsIntro: (n) => `현존 NPB ${n}개 구단의 연혁 — 옛 이름(난카이·한큐·니시테쓰·다이요·고쿠테쓰 등)은 같은 구단으로 묶었다`,
      glossaryHash: "npb",
      leadersSeasonNote:
        partial.length > 0
          ? `${partial.join("·")}년은 올해 기록이 아직 추가되지 않은 선수가 있어 순위를 내지 않습니다`
          : null,
      leadersCoreNote: (year) => ({
        head: `${year}년은 기록이 조금 빠진 시즌`,
        body: "자료가 없는 선수가 있어 투수 승패는 최대 5%, 타석은 최대 9%쯤 모자랍니다",
      }),
      playerPartialNote: (span) =>
        `${span} 시즌은 아직 기록이 추가되지 않은 선수가 있어 리그 평균과 순위를 낼 수 없습니다. 그 시즌의 OPS+·wRC+·ERA+·FIP와 1위 표시, 통산 OPS+·ERA+ 등을 비워 둡니다.`,
      playerCoreNote: (span) =>
        `${span} 사이에는 자료가 없는 선수가 조금 있는 시즌이 있습니다. OPS+·ERA+와 1위 표시는 있는 기록으로 내므로 조금 어긋날 수 있습니다.`,
      teamTotalsNote: (year) => `팀 순위표가 있는 ${year}년 이후 시즌 기준`,
      teamNote:
        "🏆는 일본시리즈 우승, 파란 줄은 리그 우승이다. 1936–38년은 봄·가을 시즌을 더한 성적이라 순위를 비웠고, 1936년은 순위표가 없어 경기 수만 있다. " +
        "투수의 타격 기록이 없어 팀 득점을 더할 수 없으므로 득점·실점은 내지 않는다.",
      rosterNote: null,
      rosterCoreNote: "자료가 없는 선수가 있어 로스터가 다 채워지지 않은 시즌입니다",
    },
    isCompleteSeason: (year) => seasonLevel(year) === "full",
    seasonLevel,
    firstCompleteSeason: yearsAt("full").length > 0 ? Math.min(...yearsAt("full")) : null,
    firstCoreSeason: rankedYears.length > 0 ? Math.min(...rankedYears) : null,
    isPartialCareer: () => false,
  };
}

/** 리그 한 벌. 꺼져 있으면(KBO: 공개판이거나 데이터 없음, NPB: 데이터 없음) null */
export function getLeague(id: LeagueId): League | null {
  if (id === "mlb") return mlb;
  if (id === "npb") return isNpbEnabled() ? (npb ??= createNpb()) : null;
  return isKboEnabled() ? (kbo ??= createKbo()) : null;
}

/** 화면 컴포넌트용 — 리그가 꺼져 있으면 호출하지 않는 곳에서만 쓴다 */
export function requireLeague(id: LeagueId): League {
  const league = getLeague(id);
  if (!league) throw new Error(`리그 ${id}가 꺼져 있다 (data/${id} 가 있는 판에서만 켜진다)`);
  return league;
}

const BASE_PATH: Record<LeagueId, string> = { mlb: "", kbo: "/kbo", npb: "/npb" };

export const playerHref = (league: LeagueId, playerID: string) => `${BASE_PATH[league]}/players/${playerID}`;

/** NPB 화면 문구에서 부르는 다른 리그: 'MLB·KBO', KBO가 꺼진 판(공개판)은 'MLB' */
export const npbPeerNames = (): string => (isKboEnabled() ? "MLB·KBO" : "MLB");

/** 켜져 있는 다른 리그 기록실 (내비·홈·사이트맵) */
export const enabledRecordRooms = (): { id: LeagueId; href: string }[] =>
  LEAGUE_IDS.filter((id) => id !== "mlb" && getLeague(id) !== null).map((id) => ({ id, href: BASE_PATH[id] }));

// ---------------------------------------------------------------- 리그 사이 같은 사람
// pipeline/kbo.py 가 KBO 선수마다 연결된 Lahman playerID를 People.csv lahmanID 에 적는다
// (1순위 Wikidata 공식 ID 대응, 2순위 생년월일 + 성 일치 — docs/kbo.md).
// pipeline/npb.py 는 NPB 선수마다 lahmanID·kboID 를 적는다 (모두 Wikidata 공식 ID 대응 — docs/npb.md)

/** 한 사람의 리그별 선수 ID */
type PersonLinks = Partial<Record<LeagueId, string>>;

let personIndex: Map<string, PersonLinks> | null = null;

function linksOf(league: LeagueId, playerID: string): PersonLinks {
  if (!personIndex) {
    const index = new Map<string, PersonLinks>();
    // 있는 ID로 이미 만든 사람을 찾아 합친다: NPB 선수가 KBO에서도 뛰었으면 KBO 쪽이 아는 MLB 기록까지 이어진다
    const join = (ids: PersonLinks) => {
      const entries = Object.entries(ids) as [LeagueId, string][];
      const person = entries.map(([l, id]) => index.get(`${l}:${id}`)).find((p) => p !== undefined) ?? {};
      for (const [l, id] of entries) {
        person[l] ??= id;
        index.set(`${l}:${id}`, person);
      }
    };
    const known = (l: LeagueId, id: string) => (id && getLeague(l)?.records.getPlayerBio(id) ? { [l]: id } : {});
    for (const l of ["kbo", "npb"] as const) {
      for (const p of getLeague(l)?.records.getAllPlayers() ?? []) {
        const ids: PersonLinks = { [l]: p.playerID, ...known("mlb", p.mlbID), ...(l === "npb" ? known("kbo", p.kboID) : {}) };
        if (Object.keys(ids).length > 1) join(ids);
      }
    }
    personIndex = index;
  }
  return personIndex.get(`${league}:${playerID}`) ?? {};
}

/** 같은 사람의 다른 리그 기록 (켜져 있는 리그만, MLB·KBO·NPB 순) */
export function getOtherLeagueRecords(league: LeagueId, playerID: string): { league: LeagueId; playerID: string }[] {
  const links = linksOf(league, playerID);
  return LEAGUE_IDS.flatMap((l) => {
    const id = links[l];
    return l !== league && id ? [{ league: l, playerID: id }] : [];
  });
}

/** KBO 선수 → 같은 사람의 MLB(Lahman) 선수 ID. MLB 데이터에 없으면 null */
export function getMlbPlayerForKbo(kboPlayerID: string): string | null {
  return linksOf("kbo", kboPlayerID).mlb ?? null;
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
