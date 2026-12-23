/**
 * 시즌 중 팀을 옮긴 선수는 팀마다 행이 나뉜다. 같은 해·같은 리그에 두 팀 이상이 있으면
 * 그 그룹의 합계를 "TOTAL" 행으로 그 안에 덧붙인다(bbref의 2TM/3TM 행과 같은 역할).
 * 리그가 다르면 합치지 않고 리그별로 따로 합계를 낸다.
 */
export interface SeasonRow<T> {
  value: T;
  isTotal: boolean;
  /** TOTAL 행이면 합쳐진 팀 수. 개별 행이면 1. */
  teamCount: number;
  /**
   * 이 행이 해당 그룹(같은 해·리그)에서 그 선수의 전체 기록인지.
   * 팀이 나뉜 시즌의 개별 행은 부분 기록이므로 1위 강조 대상이 아니다.
   */
  isGroupTotal: boolean;
}

interface Groupable {
  year: number;
  stint: number;
}

export function withLeagueTotals<T extends Groupable>(
  items: T[],
  groupKeyOf: (item: T) => string,
  makeTotal: (group: T[]) => T
): SeasonRow<T>[] {
  const sorted = [...items].sort((a, b) => a.year - b.year || a.stint - b.stint);
  const rows: SeasonRow<T>[] = [];

  let i = 0;
  while (i < sorted.length) {
    const year = sorted[i].year;

    // 같은 연도 구간을 끊어낸 뒤, 그 안에서 그룹(리그 등)별로 나눈다.
    const groups = new Map<string, T[]>();
    while (i < sorted.length && sorted[i].year === year) {
      const item = sorted[i];
      const key = groupKeyOf(item);
      const group = groups.get(key);
      if (group) group.push(item);
      else groups.set(key, [item]);
      i++;
    }

    for (const group of groups.values()) {
      const splitAcrossTeams = group.length > 1;
      for (const item of group) {
        rows.push({
          value: item,
          isTotal: false,
          teamCount: 1,
          isGroupTotal: !splitAcrossTeams,
        });
      }
      if (splitAcrossTeams) {
        rows.push({
          value: makeTotal(group),
          isTotal: true,
          teamCount: group.length,
          isGroupTotal: true,
        });
      }
    }
  }

  return rows;
}

const HALF_LABEL: Record<string, string> = { 春: "봄", 夏: "여름", 秋: "가을" };

/** 연도 칸. 한 해에 시즌이 둘 이상이던 때(NPB 1936–38년)는 '1937 봄' */
export function yearLabel(s: { year: number; half?: string }): string {
  return s.half ? `${s.year} ${HALF_LABEL[s.half] ?? s.half}` : String(s.year);
}

/** 합계 행의 팀 칸: 합친 팀 수(2TM). 같은 팀의 봄·가을 시즌을 합친 것이면 '합계' */
export function totalRowLabel(group: { teamID: string; half?: string }[]): string {
  const teams = group.some((s) => s.half) ? new Set(group.map((s) => s.teamID)).size : group.length;
  return teams > 1 ? `${teams}TM` : "합계";
}
