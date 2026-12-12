"use client";

import { useState, type ReactNode } from "react";
import type { TabId } from "@/lib/columnGroups";

// 기록표 컬럼 묶음 탭.
// 표는 서버에서 모든 컬럼을 다 그리고(data-col-group 속성), 이 컴포넌트는 감쌀 div의
// data-col-active 값만 바꾼다. 실제 숨김은 globals.css 규칙이 한다.
//   - 탭을 바꿔도 다시 불러오지 않는다
//   - HTML에는 모든 컬럼이 그대로 있어 스모크 검증(pipeline/smoke_pages.py)이 그대로 동작한다
//   - 서버가 기본 탭으로 data-col-active를 그려 두므로 hydration 불일치가 없다

export interface TabDef {
  id: TabId;
  label: string;
}

export function ColumnGroupTabs({
  tabs,
  defaultTab,
  label,
  aside,
  children,
}: {
  tabs: TabDef[];
  defaultTab: TabDef["id"];
  /** 탭 목록의 접근성 이름 (예: "타격 기록 보기") */
  label: string;
  /** 탭 줄 오른쪽에 둘 것 (표기 범례 등) */
  aside?: ReactNode;
  children: ReactNode;
}) {
  const [active, setActive] = useState<TabDef["id"]>(defaultTab);

  return (
    <div data-col-active={active}>
      <div className="flex flex-wrap items-center justify-between gap-2 mb-2">
      <div role="tablist" aria-label={label} className="flex flex-wrap gap-1">
        {tabs.map((tab) => {
          const selected = tab.id === active;
          return (
            <button
              key={tab.id}
              type="button"
              role="tab"
              aria-selected={selected}
              onClick={() => setActive(tab.id)}
              className={`px-3 py-1 text-sm rounded border transition-colors ${
                selected
                  ? "bg-gray-800 text-white border-gray-800"
                  : "bg-white text-gray-700 border-gray-300 hover:bg-gray-100"
              }`}
            >
              {tab.label}
            </button>
          );
        })}
      </div>
      {aside}
      </div>
      {children}
    </div>
  );
}
