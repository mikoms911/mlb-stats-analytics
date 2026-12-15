import fs from "node:fs";

const BOM = "﻿";

/**
 * Lahman 릴리스는 인코딩이 일정하지 않다. 2023판은 Latin-1(CP1252)이고
 * 2025판은 UTF-8(People.csv·Teams.csv는 BOM 포함)이다. 어느 쪽이든 중남미 선수
 * 이름의 악센트 문자(á é í ñ ó ú)가 깨지지 않도록 바이트를 보고 디코더를 고른다.
 */
function decodeCsv(buffer: Buffer): string {
  let text: string;
  try {
    // 순수 ASCII도 유효한 UTF-8이므로 대부분의 파일이 이 경로를 탄다.
    text = new TextDecoder("utf-8", { fatal: true }).decode(buffer);
  } catch {
    // UTF-8로 해석되지 않으면 구 릴리스의 Latin-1으로 본다.
    text = buffer.toString("latin1");
  }

  // BOM을 남겨두면 첫 컬럼 이름이 "<BOM>yearID"가 되어 컬럼 조회가 실패한다.
  return text.startsWith(BOM) ? text.slice(BOM.length) : text;
}

export interface CsvTable {
  /** 헤더를 제외한 데이터 행. 각 행은 컬럼 순서대로의 문자열 배열. */
  rows: string[][];
  /** 컬럼 이름으로 인덱스를 찾는다. 행 루프 밖에서 한 번만 호출할 것. */
  col(name: string): number;
  /** 컬럼이 있는지 — 리그마다 다른 선택 컬럼(KBO의 홀드 등)을 읽을 때 */
  has(name: string): boolean;
}

export function readCsv(filePath: string): CsvTable {
  const text = decodeCsv(fs.readFileSync(filePath));

  // 원본이 CRLF이므로 \r까지 함께 잘라낸다. 그냥 "\n"으로만 나누면
  // 매 행 마지막 필드에 \r가 남는다.
  const lines = text.split(/\r?\n/);
  const header = lines[0].split(",");

  const indexByName = new Map<string, number>();
  header.forEach((name, i) => indexByName.set(name, i));

  const rows: string[][] = [];
  for (let i = 1; i < lines.length; i++) {
    if (lines[i] === "") continue;
    rows.push(lines[i].split(","));
  }

  return {
    rows,
    col(name) {
      const index = indexByName.get(name);
      if (index === undefined) {
        throw new Error(`CSV 컬럼을 찾을 수 없음: "${name}" (${filePath})`);
      }
      return index;
    },
    has(name) {
      return indexByName.has(name);
    },
  };
}

export function toInt(value: string | undefined): number {
  return value === undefined || value === "" ? 0 : Number(value);
}

export function toIntOrNull(value: string | undefined): number | null {
  return value === undefined || value === "" ? null : Number(value);
}
