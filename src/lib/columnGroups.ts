import type { ColumnGroup, CustomOutputDef } from "./derived";

// 기록표 컬럼 묶음 탭 정의 (서버 쪽).
// ColumnGroupTabs는 "use client" 파일이라 거기서 내보낸 일반 함수는 서버 컴포넌트에서 호출할 수 없다
// (클라이언트 참조가 된다). 그래서 탭 목록 계산은 여기 둔다.

const TAB_LABELS: Record<Exclude<ColumnGroup, "fixed">, string> = {
  standard: "기본",
  advanced: "세이버",
  statcast: "Statcast",
  era: "시대 보정",
  custom: "사용자 지표",
};

const TAB_ORDER: Exclude<ColumnGroup, "fixed">[] = ["standard", "advanced", "statcast", "era", "custom"];

export type TabId = Exclude<ColumnGroup, "fixed"> | "all";

/** 사용자 지표 컬럼을 탭 순서로 정렬한다(같은 탭 안에서는 정의 순서 유지) — '전체' 탭에서 묶음끼리 붙어 보이도록 */
export function sortByGroup<T extends { columnGroup: ColumnGroup }>(columns: T[]): T[] {
  const rank = (g: ColumnGroup) => (g === "fixed" ? -1 : TAB_ORDER.indexOf(g));
  return [...columns].sort((a, b) => rank(a.columnGroup) - rank(b.columnGroup));
}

/**
 * 표에 실제로 있는 묶음만 탭으로 만든다(예: Savant 데이터가 없으면 Statcast 탭도 없다).
 * 코어 컬럼이 있는 묶음(standard·advanced)은 항상 있다.
 */
export function buildTabs(customColumns: CustomOutputDef[]): { id: TabId; label: string }[] {
  const present = new Set<ColumnGroup>(["standard", "advanced", ...customColumns.map((c) => c.columnGroup)]);
  return [
    ...TAB_ORDER.filter((g) => present.has(g)).map((g) => ({ id: g as TabId, label: TAB_LABELS[g] })),
    { id: "all", label: "전체" },
  ];
}
