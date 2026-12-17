import type { Metadata } from "next";
import { getGlossarySections } from "@/lib/glossary";
import { pageMetadata } from "@/lib/seo";
import { glossaryJsonLd, glossaryTermIds } from "@/lib/seoPages";
import { JsonLd } from "@/components/JsonLd";

export const metadata: Metadata = pageMetadata({
  title: "용어집 — OPS+·wRC+·ERA+·FIP·WAR 뜻과 계산",
  description: "기록표·리더보드에 나오는 약어와 지표의 뜻: 타율·출루율·OPS, OPS+·wOBA·wRC+, ERA+·FIP, WAR, 기록 표기 규칙(—·굵은 글씨·2TM).",
  path: "/glossary",
});

export default function GlossaryPage() {
  const sections = getGlossarySections();
  return (
    <main className="w-full max-w-3xl mx-auto px-4 py-8">
      <JsonLd data={glossaryJsonLd(sections)} />
      <h1 className="text-2xl font-bold text-gray-900 mb-1">용어집</h1>
      <p className="text-gray-600 mb-6">선수·팀 기록 페이지에서 쓰이는 약어와 스탯 설명</p>

      <div className="space-y-8">
        {sections.map((section) => {
          const ids = glossaryTermIds(section);
          return (
          <section key={section.id} id={section.id}>
            <h2 className="text-lg font-bold text-gray-900 mb-2">{section.title}</h2>
            <div className="border border-gray-300 rounded overflow-x-auto">
              <table className="min-w-full text-sm">
                <tbody className="divide-y divide-gray-200">
                  {section.terms.map((term, i) => (
                    <tr key={ids[i]} id={ids[i]} className="align-top scroll-mt-4">
                      <td className="px-3 py-2 font-semibold text-gray-900 w-36">
                        <dfn className="not-italic">{term.abbr}</dfn>
                      </td>
                      <td className="px-3 py-2 whitespace-nowrap text-gray-700 w-32">{term.name}</td>
                      <td className="px-3 py-2 text-gray-600">{term.description}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
          );
        })}
      </div>
    </main>
  );
}
