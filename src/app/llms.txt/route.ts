import { getAnalysisTopics } from "@/lib/analysis";
import { analysisAnswer, postseasonAnswer } from "@/lib/seoPages";
import { SITE_DESCRIPTION, absoluteUrl } from "@/lib/seo";
import { SITE_NAME } from "@/lib/site";
import { getLeague } from "@/lib/leagues";

// /llms.txt — 답변 엔진(LLM 검색)이 사이트를 한 번에 파악하도록 주요 화면과 분석의 '질문 → 답'을 마크다운으로 적는다.
// llmstxt.org 제안 형식(제목 · 인용 요약 · 절별 링크 목록). 분석 결과를 읽으므로 실행 중에 만든다. docs/seo.md
export const dynamic = "force-dynamic";

export function GET() {
  const lines: string[] = [
    `# ${SITE_NAME}`,
    "",
    `> ${SITE_DESCRIPTION}`,
    "",
    "원 자료는 Lahman Baseball Database(SABR, CC BY-SA 3.0)다. OPS+·wRC+·ERA+·FIP·WAR은 이 사이트가 같은 자료로 직접 계산한 값이라",
    "Baseball-Reference·FanGraphs 값과 조금 다를 수 있다(계산 방식은 용어집). 기록이 남지 않은 칸은 0이 아니라 '—'로 적는다.",
    "",
    "## 주요 화면",
    "",
    `- [리더보드](${absoluteUrl("/leaders")}): 시즌·통산 부문별 상위 10명 (규정타석·규정이닝 적용)`,
    `- [구단](${absoluteUrl("/teams")}): 현존 30개 구단의 시즌별 승패·순위·감독·포스트시즌 결과·홈구장 관중·로스터`,
    `- [포스트시즌](${absoluteUrl("/postseason")}): ${postseasonAnswer()} 1884년부터 시리즈 결과 전체`,
    `- [용어집](${absoluteUrl("/glossary")}): 약어와 지표의 뜻·계산, 표기 규칙`,
    `- [분석](${absoluteUrl("/analysis")}): 질문 하나에 결과 표 하나, 기준값 대조를 통과한 것만`,
    `- 선수 기록: ${absoluteUrl("/players/")}{Lahman playerID} (예: ${absoluteUrl("/players/ruthba01")}) — 정규시즌·포스트시즌·감독 기록, 출생지, Baseball-Reference·Retrosheet 링크`,
    ...(getLeague("npb")
      ? [
          `- [NPB 기록실](${absoluteUrl("/npb")}): 일본프로야구 1936년부터의 선수·구단 기록과 리더보드. 선수 기록은 ${absoluteUrl("/npb/players/")}{NPB 선수 ID} (예: ${absoluteUrl("/npb/players/81383808")} 오 사다하루). 원 자료는 일본어 위키백과(CC BY-SA 4.0)이고 이 기록실의 표와 계산값도 같은 조건이다`,
        ]
      : []),
    "",
  ];
  for (const { topic, analyses } of getAnalysisTopics()) {
    lines.push(`## 분석 — ${topic}`, "");
    for (const a of analyses) lines.push(`- [${a.title}](${absoluteUrl(`/analysis/${a.id}`)}): ${analysisAnswer(a)}`);
    lines.push("");
  }
  return new Response(lines.join("\n"), { headers: { "Content-Type": "text/markdown; charset=utf-8" } });
}
