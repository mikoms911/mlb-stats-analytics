import fs from "node:fs";
import path from "node:path";

// 판(edition): 로컬 열람판(full) / 공개판(public).
//   full   — data/derived        Savant(MLB 소유) 지표 포함. 개인·비상업 로컬 열람 전용, 공개 배포 금지
//   public — data/derived-public Lahman만. pipeline/run.py --public 이 만든다
// 판은 환경 변수 BASEBALL_EDITION으로 정한다(npm run build:public / start:public 이 넣는다).
// 빌드와 실행에 같은 값이 들어가야 한다 — 빌드 폴더도 판마다 따로(next.config.ts의 distDir).
export const EDITION: "full" | "public" = process.env.BASEBALL_EDITION === "public" ? "public" : "full";

export const DERIVED_DIR = path.join(
  process.cwd(),
  "data",
  EDITION === "public" ? "derived-public" : "derived",
);

export interface EditionInfo {
  edition: "full" | "public";
  /** 파생 데이터에 Savant 지표가 들어 있나 (파이프라인이 기록) */
  savant: boolean;
  /** WAR 수비 출처: 2016~ FRV / 전 기간 Total Zone */
  fielding: "frv_2016" | "total_zone";
  /** 스플릿(Chadwick retrosplits, Retrosheet 기반)이 들어 있나 */
  retrosheet?: boolean;
}

let cached: EditionInfo | null = null;

/** 파이프라인이 남긴 판 정보. 파일이 없으면(옛 출력) 판 설정만으로 추정 */
export function getEditionInfo(): EditionInfo {
  if (cached) return cached;
  try {
    cached = JSON.parse(fs.readFileSync(path.join(DERIVED_DIR, "edition.json"), "utf-8")) as EditionInfo;
  } catch {
    cached = { edition: EDITION, savant: EDITION === "full", fielding: EDITION === "full" ? "frv_2016" : "total_zone" };
  }
  return cached;
}
