import path from "node:path";
import { readCsv, toInt, toIntOrNull } from "./csv";
import {
  computeRates,
  computePitchingRates,
  computeFieldingPct,
  computePlateAppearances,
} from "./stats";
import { BattingSeason, PitchingSeason, FieldingSeason, Stat } from "./types";
import { seasonAge } from "./age";
import { mlbDerived, type DerivedSource } from "./derived";

// Lahman Baseball Database (lahman_1871-2025_csv) 기반 — 실제 MLB 팀·선수 기록.
// 2025판부터 Seamheads 니그로리그 기록이 함께 들어 있다(MLB가 2024년 공식 편입).
//
// 리그와 무관한 원본 접근 계층이다: Lahman과 같은 모양의 CSV 폴더 하나를 createRecordSource()에 주면
// 같은 조회 함수 묶음이 나온다. KBO는 pipeline/kbo.py가 MyKBO 원본을 이 모양(data/kbo)으로 바꿔 둔다(lib/leagues.ts).
// 파일 아래쪽의 이름 붙은 함수들(getPlayerBio 등)은 MLB 한 벌을 그대로 내보낸 것이다.
// 리그마다 있을 수도 없을 수도 있는 컬럼·파일(KBO의 홀드·한글 이름, MLB의 수비·수상)은 있으면 읽는다.

/** 첫 호출에서 한 번만 만들고 이후에는 같은 값을 돌려준다. */
function lazy<T>(create: () => T): () => T {
  let value: T;
  let created = false;
  return () => {
    if (!created) {
      value = create();
      created = true;
    }
    return value;
  };
}

function groupBy<T, K>(items: T[], keyOf: (item: T) => K): Map<K, T[]> {
  const map = new Map<K, T[]>();
  for (const item of items) {
    const key = keyOf(item);
    const list = map.get(key);
    if (list) list.push(item);
    else map.set(key, [item]);
  }
  return map;
}

const teamYearKey = (teamID: string, year: number) => `${teamID}-${year}`;

/** 선수의 연도별 출전 기록 한 줄(같은 해에 팀을 옮기면 stint가 나뉜다). */
interface Stint {
  playerID: string;
  teamID: string;
  year: number;
}

/** 원본 행을 필요할 때 읽고, 조회 축(전체/선수별/팀·연도별)도 필요할 때만 만든다. */
function stintStore<T extends Stint>(load: () => T[]) {
  const all = lazy(load);
  return {
    all,
    byPlayer: lazy(() => groupBy(all(), (s) => s.playerID)),
    byTeamYear: lazy(() => groupBy(all(), (s) => teamYearKey(s.teamID, s.year))),
  };
}

// ---------------------------------------------------------------- 타입 (리그 공통)

export interface TeamSeason {
  year: number;
  lgID: string;
  teamID: string;
  franchID: string;
  divID: string;
  rank: number;
  G: number;
  W: number;
  L: number;
  /** 무승부 (KBO). Lahman에는 컬럼이 없어 null */
  T: number | null;
  /** 득점·실점 — KBO는 팀 성적을 믿을 수 없는 시즌에 비어 있다(null). Lahman은 늘 있다 */
  R: number | null;
  RA: number | null;
  attendance: number | null;
  name: string;
  divWin: boolean;
  wcWin: boolean;
  lgWin: boolean;
  wsWin: boolean;
  /**
   * 팀 성적(경기·승패·득실점)을 믿을 수 있는 시즌인지. Lahman은 항상 true.
   * KBO는 선수 기록에서 팀 성적을 만들므로 일부 선수만 있는 시즌(2009년 전)은 false → 화면에 '—'
   */
  complete: boolean;
}

export interface Franchise {
  franchID: string;
  franchName: string;
  active: boolean;
}

export interface PlayerBio {
  playerID: string;
  /** 화면 이름. MLB는 'First Last', KBO는 한글 이름 */
  fullName: string;
  /** 다른 표기(KBO 선수의 로마자 이름). 없으면 빈 문자열 */
  altName: string;
  birthDate: string | null;
  deathDate: string | null;
  weightLb: number | null;
  heightIn: number | null;
  /** 원본 단위가 cm·kg인 리그(KBO)는 그대로, Lahman은 in·lb에서 환산 */
  heightCm: number | null;
  weightKg: number | null;
  bats: string;
  throws: string;
  /** MLB는 첫 경기 날짜(YYYY-MM-DD), KBO는 첫 시즌 연도 */
  debut: string;
  finalGame: string;
  /** 원본이 적어 둔 대표 포지션(KBO). 수비 기록이 없는 리그에서 주 포지션 판정에 쓴다 */
  position: string;
  /** KBO 공식 선수 ID (KBO 선수만) */
  kboID: string;
  /** 연결된 MLB(Lahman) 선수 ID (KBO 선수만, pipeline/kbo.py의 MLB 연결) */
  mlbID: string;
  /** 원본 (KBO: mykbo = 선수 페이지, hf = 2000–13 보강 수집본에만 있는 선수). Lahman은 빈 문자열 */
  source: string;
}

export interface PlayerSearchEntry {
  playerID: string;
  fullName: string;
  altName: string;
  debut: string;
  searchKey: string;
}

// RBI·SB·CS·SO·HBP·SH·SF는 공식 기록 이전 시즌이 비어 있어 Stat(null 허용)이다.
export interface BattingStint extends Stint {
  stint: number;
  lgID: string;
  G: number;
  AB: number;
  R: number;
  H: number;
  doubles: number;
  triples: number;
  HR: number;
  RBI: Stat;
  SB: Stat;
  CS: Stat;
  /** KBO 보강 행(2000–13 수집본)은 비어 있을 수 있다 — types.ts 설명 */
  BB: Stat;
  SO: Stat;
  HBP: Stat;
  SH: Stat;
  SF: Stat;
  /**
   * 원본이 적어 둔 공식 타석 수(KBO). Lahman에는 없어 null → 구성요소로 계산한다(computePlateAppearances).
   * 공식 타석에는 타격방해 출루 등이 들어 있어 계산값과 조금 다를 수 있다 — 규정타석 판정은 공식 값으로 한다
   */
  PAofficial: Stat;
}

export interface PitchingStint extends Stint {
  stint: number;
  lgID: string;
  W: number;
  L: number;
  G: number;
  /** 선발·완투·완봉 — KBO 보강 행은 비어 있을 수 있다 */
  GS: Stat;
  CG: Stat;
  SHO: Stat;
  SV: number;
  /** 홀드 (KBO). Lahman에는 컬럼이 없어 null */
  HLD: Stat;
  IPouts: number;
  H: number;
  R: number;
  ER: number;
  HR: Stat;
  BB: number;
  SO: number;
  // 피안타율·피출루율 계산용. BFP는 1922–25 일부, HBP는 1886년 이전, SH·SF는 1969년 이전이 비어 있다.
  // BFP가 아웃보다 작은 행(84행 — 1914–15 FL 선발들은 0, 1925 NNL·ECL은 8·11 같은 값)도 미기록(null)으로 읽는다.
  // 그대로 합산하면 통산 분모가 작아져 피안타율이 부푼다(드레이크 통산 .304 등). 파이프라인도 같은 규칙.
  BFP: Stat;
  HBP: Stat;
  SH: Stat;
  SF: Stat;
}

export interface FieldingStint extends Stint {
  stint: number;
  lgID: string;
  pos: string;
  G: number;
  GS: Stat;
  innOuts: Stat;
  PO: Stat;
  A: Stat;
  E: Stat;
  DP: Stat;
}

/** 선수 페이지에 보이는 주요 상. 키는 Lahman awardID, 값은 화면 이름 (순서 = 표시 순서) */
export const MAJOR_AWARDS: Record<string, string> = {
  "Most Valuable Player": "MVP",
  "Cy Young Award": "사이영상",
  "Rookie of the Year": "신인왕",
  "Triple Crown": "타격 3관왕",
  "Pitching Triple Crown": "투수 3관왕",
  "World Series MVP": "월드시리즈 MVP",
  "Gold Glove": "골드글러브",
  "Silver Slugger": "실버슬러거",
  "Hank Aaron Award": "행크 애런상",
  "Reliever of the Year Award": "올해의 구원투수",
  "Comeback Player of the Year": "재기상",
  "Roberto Clemente Award": "로베르토 클레멘테상",
};

export interface PlayerHonors {
  /** 주요 상: 화면 이름 → 수상 연도(오름차순). MAJOR_AWARDS 순서 */
  awards: { label: string; years: number[] }[];
  /** 올스타 선정 횟수 (경기 단위 — 1959–62년은 한 해 두 경기라 2번으로 센다. bbref·MLB 공식 집계와 같다) */
  allStarCount: number;
  allStarYears: number[];
  /** 명예의 전당 입성 연도 (선수 부문). 없으면 null */
  hallOfFameYear: number | null;
}

/** "Rodriguez"로 "Rodríguez"를 찾을 수 있도록 악센트를 벗기고 소문자로 맞춘다.
 *  한글은 NFD에서 자모로 풀리지만 검색어도 같이 풀리므로 부분 일치('이대' → '이대호')가 그대로 된다. */
export function normalizeForSearch(text: string): string {
  return text
    .normalize("NFD")
    .replace(/\p{Diacritic}/gu, "")
    .toLowerCase();
}

/**
 * 상대 타자 수(BFP)를 믿을 수 있을 때만 돌려준다.
 * 아웃 하나에는 타자 한 명 이상이 필요하므로 BFP < 아웃이면 불가능한 값이다(견제사·도루저지 아웃을 감안해도).
 * Lahman 원본에 미기록이 빈 칸 대신 0으로, 또는 엉뚱하게 작은 값으로 들어간 행이 있다.
 */
function validBfp(bfp: Stat, ipOuts: number): Stat {
  return bfp !== null && bfp < ipOuts ? null : bfp;
}

/** 수비 기록이 없는 리그(KBO)의 대표 포지션 표기 → 기록표가 쓰는 포지션 코드 */
const POSITION_ALIASES: Record<string, string> = {
  RHP: "P", LHP: "P", P: "P", SP: "P", RP: "P",
  C: "C", "1B": "1B", "2B": "2B", "3B": "3B", SS: "SS", LF: "LF", CF: "CF", RF: "RF",
  IF: "IF", OF: "OF", DH: "DH",
};

// ================================================================ 한 리그(데이터 폴더 하나)의 조회 함수 묶음

export interface RecordSourceConfig {
  /** Lahman 모양 CSV 폴더 */
  dataDir: string;
  /** 같은 리그의 파생 지표(파이프라인 출력) */
  derived: DerivedSource;
  /** 화면 경로 앞부분 — MLB "" / KBO "/kbo". 팀 칸 링크에 쓴다 */
  basePath: string;
}

export function createRecordSource({ dataDir, derived, basePath }: RecordSourceConfig) {
  const csvPath = (name: string) => path.join(dataDir, name);

  function readOptionalCsv(name: string) {
    try {
      return readCsv(csvPath(name));
    } catch (e) {
      if ((e as NodeJS.ErrnoException).code === "ENOENT") return null;
      throw e;
    }
  }

  // ---------------------------------------------------------------- 팀

  const teamSeasons = lazy((): TeamSeason[] => {
    const t = readCsv(csvPath("Teams.csv"));
    const c = {
      year: t.col("yearID"),
      lgID: t.col("lgID"),
      teamID: t.col("teamID"),
      franchID: t.col("franchID"),
      divID: t.col("divID"),
      rank: t.col("Rank"),
      G: t.col("G"),
      W: t.col("W"),
      L: t.col("L"),
      R: t.col("R"),
      RA: t.col("RA"),
      attendance: t.col("attendance"),
      name: t.col("name"),
      divWin: t.col("DivWin"),
      wcWin: t.col("WCWin"),
      lgWin: t.col("LgWin"),
      wsWin: t.col("WSWin"),
    };
    // 선택 컬럼 (KBO): 무승부, 팀 성적을 믿을 수 있는 시즌인지
    const cT = t.has("T") ? t.col("T") : -1;
    const cComplete = t.has("complete") ? t.col("complete") : -1;

    return t.rows.map((r) => ({
      year: toInt(r[c.year]),
      lgID: r[c.lgID],
      teamID: r[c.teamID],
      franchID: r[c.franchID],
      divID: r[c.divID],
      rank: toInt(r[c.rank]),
      G: toInt(r[c.G]),
      W: toInt(r[c.W]),
      L: toInt(r[c.L]),
      T: cT < 0 ? null : toIntOrNull(r[cT]),
      R: toIntOrNull(r[c.R]),
      RA: toIntOrNull(r[c.RA]),
      attendance: toIntOrNull(r[c.attendance]),
      name: r[c.name],
      divWin: r[c.divWin] === "Y",
      wcWin: r[c.wcWin] === "Y",
      lgWin: r[c.lgWin] === "Y",
      wsWin: r[c.wsWin] === "Y",
      complete: cComplete < 0 ? true : r[cComplete] === "1",
    }));
  });

  /** 데이터셋의 마지막 시즌 (2025판이면 2025). "현역" 판정 기준. */
  const getLatestSeasonYear = lazy(() =>
    teamSeasons().reduce((max, s) => Math.max(max, s.year), 0)
  );

  /** 프랜차이즈별 시즌을 연도 오름차순으로 미리 묶어둔다. */
  const seasonsByFranchise = lazy(() => {
    const map = groupBy(teamSeasons(), (s) => s.franchID);
    for (const list of map.values()) list.sort((a, b) => a.year - b.year);
    return map;
  });

  function getFranchiseSeasons(franchID: string): TeamSeason[] {
    return seasonsByFranchise().get(franchID) ?? [];
  }

  // 각 프랜차이즈의 가장 최근 시즌 이름을 "현재 팀명"으로 사용
  function getFranchiseCurrentName(franchID: string): string {
    const seasons = getFranchiseSeasons(franchID);
    return seasons[seasons.length - 1]?.name ?? franchID;
  }

  const franchises = lazy((): Franchise[] => {
    const t = readCsv(csvPath("TeamsFranchises.csv"));
    const cID = t.col("franchID");
    const cName = t.col("franchName");
    const cActive = t.col("active");

    return t.rows.map((r) => ({
      franchID: r[cID],
      franchName: r[cName],
      active: r[cActive] === "Y",
    }));
  });

  const activeFranchises = lazy(() => franchises().filter((f) => f.active));

  const activeFranchiseByID = lazy(
    () => new Map(activeFranchises().map((f) => [f.franchID, f]))
  );

  function getActiveFranchise(franchID: string): Franchise | undefined {
    return activeFranchiseByID().get(franchID);
  }

  const teamGamesByTeamYear = lazy(
    () => new Map(teamSeasons().map((s) => [teamYearKey(s.teamID, s.year), s.G]))
  );

  /** 그 시즌 팀의 경기 수 — 규정타석·규정이닝의 기준. (KBO 일부 시즌은 0 — 리더보드 대상이 아니다) */
  function getTeamGames(teamID: string, year: number): number {
    return teamGamesByTeamYear().get(teamYearKey(teamID, year)) ?? 0;
  }

  const franchIDByTeamYear = lazy(
    () => new Map(teamSeasons().map((s) => [teamYearKey(s.teamID, s.year), s.franchID]))
  );

  const teamNameByTeamYear = lazy(
    () => new Map(teamSeasons().map((s) => [teamYearKey(s.teamID, s.year), s.name]))
  );

  /** 그 시즌의 팀 이름 (예: 2016 TEX → "Texas Rangers"). 없으면 teamID. */
  function getTeamSeasonName(teamID: string, year: number): string {
    return teamNameByTeamYear().get(teamYearKey(teamID, year)) ?? teamID;
  }

  /**
   * 선수 기록의 팀 칸 → 그 시즌 구단 페이지(해당 연도 로스터) 링크.
   * 구단 페이지는 현존 프랜차이즈만 있으므로(해체 구단은 404) 그 외에는 null.
   */
  function getTeamSeasonHref(teamID: string, year: number): string | null {
    const franchID = franchIDByTeamYear().get(teamYearKey(teamID, year));
    if (!franchID || !getActiveFranchise(franchID)) return null;
    return `${basePath}/teams/${franchID}?rosterYear=${year}#roster`;
  }

  // ---------------------------------------------------------------- 선수 인물 정보

  const peopleByID = lazy((): Map<string, PlayerBio> => {
    const t = readCsv(csvPath("People.csv"));
    const opt = (name: string) => (t.has(name) ? t.col(name) : -1);
    const c = {
      playerID: t.col("playerID"),
      birthYear: t.col("birthYear"),
      birthMonth: t.col("birthMonth"),
      birthDay: t.col("birthDay"),
      deathYear: opt("deathYear"),
      deathMonth: opt("deathMonth"),
      deathDay: opt("deathDay"),
      // MLB: nameFirst + nameLast / KBO: nameFull(한글) + nameEng(로마자)
      nameFirst: opt("nameFirst"),
      nameLast: opt("nameLast"),
      nameFull: opt("nameFull"),
      nameEng: opt("nameEng"),
      weight: t.col("weight"),
      height: t.col("height"),
      bats: t.col("bats"),
      throws: t.col("throws"),
      debut: t.col("debut"),
      finalGame: t.col("finalGame"),
      position: opt("position"),
      kboID: opt("kboID"),
      mlbID: opt("lahmanID"),
      source: opt("source"),
    };
    // 키·몸무게 단위: Lahman은 in·lb, KBO(정규화 출력)는 cm·kg
    const metric = c.nameFull >= 0;
    const get = (r: string[], i: number) => (i < 0 ? "" : (r[i] ?? ""));

    // 월/일이 비어 있는 옛 기록은 연도만 남긴다 ("YYYY" 또는 "YYYY-MM-DD").
    const joinDate = (year: string, month: string, day: string): string | null =>
      year === ""
        ? null
        : month === "" || day === ""
          ? year
          : `${year}-${month.padStart(2, "0")}-${day.padStart(2, "0")}`;

    const index = new Map<string, PlayerBio>();
    for (const r of t.rows) {
      const height = toIntOrNull(r[c.height]);
      const weight = toIntOrNull(r[c.weight]);
      index.set(r[c.playerID], {
        playerID: r[c.playerID],
        fullName: c.nameFull >= 0 ? get(r, c.nameFull) : `${get(r, c.nameFirst)} ${get(r, c.nameLast)}`.trim(),
        altName: get(r, c.nameEng),
        birthDate: joinDate(r[c.birthYear], r[c.birthMonth], r[c.birthDay]),
        deathDate: joinDate(get(r, c.deathYear), get(r, c.deathMonth), get(r, c.deathDay)),
        weightLb: metric ? null : weight,
        heightIn: metric ? null : height,
        heightCm: metric ? height : height === null ? null : Math.round(height * 2.54),
        weightKg: metric ? weight : weight === null ? null : Math.round(weight * 0.453592),
        bats: r[c.bats],
        throws: r[c.throws],
        debut: r[c.debut],
        finalGame: r[c.finalGame],
        position: get(r, c.position),
        kboID: get(r, c.kboID),
        mlbID: get(r, c.mlbID),
        source: get(r, c.source),
      });
    }
    return index;
  });

  const allPlayers = lazy(() => [...peopleByID().values()]);

  function getPlayerBio(playerID: string): PlayerBio | undefined {
    return peopleByID().get(playerID);
  }

  /** 이름 검색용 인덱스. 정규화를 요청마다 반복하지 않도록 한 번만 만든다. 다른 표기(로마자)도 찾는다 */
  const playerSearchIndex = lazy((): PlayerSearchEntry[] =>
    allPlayers().map((p) => ({
      playerID: p.playerID,
      fullName: p.fullName,
      altName: p.altName,
      debut: p.debut,
      searchKey: normalizeForSearch(p.altName ? `${p.fullName} ${p.altName}` : p.fullName),
    }))
  );

  // ---------------------------------------------------------------- 타격

  const batting = stintStore((): BattingStint[] => {
    const t = readCsv(csvPath("Batting.csv"));
    const c = {
      playerID: t.col("playerID"),
      year: t.col("yearID"),
      stint: t.col("stint"),
      teamID: t.col("teamID"),
      lgID: t.col("lgID"),
      G: t.col("G"),
      AB: t.col("AB"),
      R: t.col("R"),
      H: t.col("H"),
      doubles: t.col("2B"),
      triples: t.col("3B"),
      HR: t.col("HR"),
      RBI: t.col("RBI"),
      SB: t.col("SB"),
      CS: t.col("CS"),
      BB: t.col("BB"),
      SO: t.col("SO"),
      HBP: t.col("HBP"),
      SH: t.col("SH"),
      SF: t.col("SF"),
      PA: t.has("PA") ? t.col("PA") : -1,
    };

    return t.rows.map((r) => ({
      playerID: r[c.playerID],
      year: toInt(r[c.year]),
      stint: toInt(r[c.stint]),
      teamID: r[c.teamID],
      lgID: r[c.lgID],
      G: toInt(r[c.G]),
      AB: toInt(r[c.AB]),
      R: toInt(r[c.R]),
      H: toInt(r[c.H]),
      doubles: toInt(r[c.doubles]),
      triples: toInt(r[c.triples]),
      HR: toInt(r[c.HR]),
      RBI: toIntOrNull(r[c.RBI]),
      SB: toIntOrNull(r[c.SB]),
      CS: toIntOrNull(r[c.CS]),
      BB: toIntOrNull(r[c.BB]),
      SO: toIntOrNull(r[c.SO]),
      HBP: toIntOrNull(r[c.HBP]),
      SH: toIntOrNull(r[c.SH]),
      SF: toIntOrNull(r[c.SF]),
      PAofficial: c.PA < 0 ? null : toIntOrNull(r[c.PA]),
    }));
  });

  function toBattingSeason(stint: BattingStint, age: number | null): BattingSeason {
    return {
      ...stint,
      age,
      PA: plateAppearances(stint),
      ...computeRates(stint),
      ...derived.getBattingDerived(stint.playerID, stint.year, stint.lgID, stint.stint),
      custom: derived.getCustomValues("batting", stint.playerID, stint.year, stint.lgID, stint.stint),
    };
  }

  // 시즌 나이는 bbref 기준(그해 6월 30일 현재 만 나이) — lib/age.ts
  function getPlayerBattingSeasons(playerID: string): BattingSeason[] {
    const birthDate = getPlayerBio(playerID)?.birthDate ?? null;
    const stints = batting.byPlayer().get(playerID) ?? [];
    return stints.map((s) => toBattingSeason(s, seasonAge(birthDate, s.year)));
  }

  function getTeamYearBattingSeasons(teamID: string, year: number): BattingSeason[] {
    const stints = batting.byTeamYear().get(teamYearKey(teamID, year)) ?? [];
    return stints.map((s) => toBattingSeason(s, null));
  }

  // ---------------------------------------------------------------- 투구

  const pitching = stintStore((): PitchingStint[] => {
    const t = readCsv(csvPath("Pitching.csv"));
    const c = {
      playerID: t.col("playerID"),
      year: t.col("yearID"),
      stint: t.col("stint"),
      teamID: t.col("teamID"),
      lgID: t.col("lgID"),
      W: t.col("W"),
      L: t.col("L"),
      G: t.col("G"),
      GS: t.col("GS"),
      CG: t.col("CG"),
      SHO: t.col("SHO"),
      SV: t.col("SV"),
      HLD: t.has("HLD") ? t.col("HLD") : -1,
      IPouts: t.col("IPouts"),
      H: t.col("H"),
      R: t.col("R"),
      ER: t.col("ER"),
      HR: t.col("HR"),
      BB: t.col("BB"),
      SO: t.col("SO"),
      BFP: t.col("BFP"),
      HBP: t.col("HBP"),
      SH: t.col("SH"),
      SF: t.col("SF"),
    };

    return t.rows.map((r) => ({
      playerID: r[c.playerID],
      year: toInt(r[c.year]),
      stint: toInt(r[c.stint]),
      teamID: r[c.teamID],
      lgID: r[c.lgID],
      BFP: validBfp(toIntOrNull(r[c.BFP]), toInt(r[c.IPouts])),
      HBP: toIntOrNull(r[c.HBP]),
      SH: toIntOrNull(r[c.SH]),
      SF: toIntOrNull(r[c.SF]),
      W: toInt(r[c.W]),
      L: toInt(r[c.L]),
      G: toInt(r[c.G]),
      GS: toIntOrNull(r[c.GS]),
      CG: toIntOrNull(r[c.CG]),
      SHO: toIntOrNull(r[c.SHO]),
      SV: toInt(r[c.SV]),
      HLD: c.HLD < 0 ? null : toIntOrNull(r[c.HLD]),
      IPouts: toInt(r[c.IPouts]),
      H: toInt(r[c.H]),
      R: toInt(r[c.R]),
      ER: toInt(r[c.ER]),
      HR: toIntOrNull(r[c.HR]),
      BB: toInt(r[c.BB]),
      SO: toInt(r[c.SO]),
    }));
  });

  function getPlayerPitchingSeasons(playerID: string): PitchingSeason[] {
    const stints = pitching.byPlayer().get(playerID) ?? [];
    return stints.map((s) => ({
      ...s,
      ...computePitchingRates(s),
      ...derived.getPitchingDerived(s.playerID, s.year, s.lgID, s.stint),
      custom: derived.getCustomValues("pitching", s.playerID, s.year, s.lgID, s.stint),
    }));
  }

  // ---------------------------------------------------------------- 수비 (파일이 없는 리그는 빈 목록)

  const fielding = stintStore((): FieldingStint[] => {
    const t = readOptionalCsv("Fielding.csv");
    if (!t) return [];
    const c = {
      playerID: t.col("playerID"),
      year: t.col("yearID"),
      stint: t.col("stint"),
      teamID: t.col("teamID"),
      lgID: t.col("lgID"),
      pos: t.col("POS"),
      G: t.col("G"),
      GS: t.col("GS"),
      innOuts: t.col("InnOuts"),
      PO: t.col("PO"),
      A: t.col("A"),
      E: t.col("E"),
      DP: t.col("DP"),
    };

    return t.rows.map((r) => ({
      playerID: r[c.playerID],
      year: toInt(r[c.year]),
      stint: toInt(r[c.stint]),
      teamID: r[c.teamID],
      lgID: r[c.lgID],
      pos: r[c.pos],
      G: toInt(r[c.G]),
      GS: toIntOrNull(r[c.GS]),
      innOuts: toIntOrNull(r[c.innOuts]),
      PO: toIntOrNull(r[c.PO]),
      A: toIntOrNull(r[c.A]),
      E: toIntOrNull(r[c.E]),
      DP: toIntOrNull(r[c.DP]),
    }));
  });

  function getPlayerFieldingSeasons(playerID: string): FieldingSeason[] {
    const stints = fielding.byPlayer().get(playerID) ?? [];
    return stints.map((s) => ({ ...s, fldPct: computeFieldingPct(s) }));
  }

  // 커리어 통산 최다 출전 포지션을 주 포지션으로 사용.
  // 수비 기록이 없는 리그(KBO)는 원본이 적어 둔 대표 포지션을 쓴다
  function getPlayerPrimaryPosition(playerID: string): string | null {
    const stints = fielding.byPlayer().get(playerID) ?? [];
    if (stints.length === 0) {
      const raw = getPlayerBio(playerID)?.position ?? "";
      return POSITION_ALIASES[raw] ?? null;
    }

    const gamesByPos = new Map<string, number>();
    for (const s of stints) {
      gamesByPos.set(s.pos, (gamesByPos.get(s.pos) ?? 0) + s.G);
    }

    let bestPos: string | null = null;
    let bestG = -1;
    for (const [pos, g] of gamesByPos) {
      if (g > bestG) {
        bestG = g;
        bestPos = pos;
      }
    }
    return bestPos;
  }

  // ---------------------------------------------------------------- 수상·올스타·명예의 전당
  // AwardsPlayers.csv · AllstarFull.csv(배포 파일 이름 대소문자 주의) · HallOfFame.csv
  // 파일이 없으면 빈 값 — 선수 페이지의 수상 칸만 안 보인다(파이프라인 fetch_lahman.py가 받는다. KBO에는 없다)

  const awardsByPlayer = lazy(() => {
    const t = readOptionalCsv("AwardsPlayers.csv");
    const out = new Map<string, Map<string, number[]>>();
    if (!t) return out;
    const [iP, iA, iY] = [t.col("playerID"), t.col("awardID"), t.col("yearID")];
    for (const r of t.rows) {
      if (!(r[iA] in MAJOR_AWARDS)) continue;
      let m = out.get(r[iP]);
      if (!m) out.set(r[iP], (m = new Map()));
      const years = m.get(r[iA]) ?? [];
      years.push(toInt(r[iY]));
      m.set(r[iA], years);
    }
    return out;
  });

  const allStarsByPlayer = lazy(() => {
    const t = readOptionalCsv("AllstarFull.csv");
    const out = new Map<string, number[]>();
    if (!t) return out;
    const [iP, iY] = [t.col("playerID"), t.col("yearID")];
    for (const r of t.rows) {
      const years = out.get(r[iP]) ?? [];
      years.push(toInt(r[iY]));
      out.set(r[iP], years);
    }
    return out;
  });

  const hallOfFameByPlayer = lazy(() => {
    const t = readOptionalCsv("HallOfFame.csv");
    const out = new Map<string, number>();
    if (!t) return out;
    // 이 파일만 연도 컬럼이 소문자(yearid)다
    const [iP, iY, iI, iC] = [t.col("playerID"), t.col("yearid"), t.col("inducted"), t.col("category")];
    for (const r of t.rows) {
      if (r[iI] === "Y" && r[iC] === "Player") out.set(r[iP], toInt(r[iY]));
    }
    return out;
  });

  function getPlayerHonors(playerID: string): PlayerHonors {
    const byAward = awardsByPlayer().get(playerID);
    const awards = Object.entries(MAJOR_AWARDS).flatMap(([id, label]) => {
      const years = byAward?.get(id);
      return years ? [{ label, years: [...years].sort((a, b) => a - b) }] : [];
    });
    const allStar = allStarsByPlayer().get(playerID) ?? [];
    return {
      awards,
      allStarCount: allStar.length,
      allStarYears: [...new Set(allStar)].sort((a, b) => a - b),
      hallOfFameYear: hallOfFameByPlayer().get(playerID) ?? null,
    };
  }

  return {
    // 팀
    getTeamSeasons: () => teamSeasons(),
    getLatestSeasonYear,
    getFranchiseSeasons,
    getFranchiseCurrentName,
    getActiveFranchises: () => activeFranchises(),
    getActiveFranchise,
    getTeamGames,
    getTeamSeasonName,
    getTeamSeasonHref,
    // 선수
    getPlayerBio,
    getAllPlayers: () => allPlayers(),
    getPlayerSearchIndex: () => playerSearchIndex(),
    getAllBattingStints: () => batting.all(),
    getPlayerBattingSeasons,
    getTeamYearBattingSeasons,
    getAllPitchingStints: () => pitching.all(),
    getPlayerPitchingSeasons,
    getPlayerFieldingSeasons,
    getPlayerPrimaryPosition,
    getPlayerHonors,
  };
}

export type RecordSource = ReturnType<typeof createRecordSource>;

/** 공식 타석 수가 있으면 그것(KBO), 없으면 구성요소로 계산(Lahman) */
export function plateAppearances(s: BattingStint): number {
  return s.PAofficial ?? computePlateAppearances(s);
}

// ================================================================ MLB 한 벌 (기존 이름 그대로)

export const mlbRecords = createRecordSource({
  dataDir: path.join(process.cwd(), "data", "lahman"),
  derived: mlbDerived,
  basePath: "",
});

export const {
  getLatestSeasonYear,
  getFranchiseSeasons,
  getFranchiseCurrentName,
  getActiveFranchises,
  getActiveFranchise,
  getTeamGames,
  getTeamSeasonName,
  getTeamSeasonHref,
  getPlayerBio,
  getPlayerSearchIndex,
  getAllBattingStints,
  getPlayerBattingSeasons,
  getTeamYearBattingSeasons,
  getAllPitchingStints,
  getPlayerPitchingSeasons,
  getPlayerFieldingSeasons,
  getPlayerPrimaryPosition,
  getPlayerHonors,
} = mlbRecords;
