import { getEditionInfo } from "@/lib/edition";
import { isKboEnabled, isNpbEnabled } from "@/lib/leagues";

// 출처·라이선스 표시. Lahman(CC BY-SA 3.0)은 출처 표시와 같은 조건 공유가 조건이다.
// 로컬 열람판은 Savant(MLB 소유) 지표가 섞여 있어 공개 배포 금지 문구를 함께 단다.
export function SiteFooter() {
  const info = getEditionInfo();
  return (
    <footer className="mt-auto border-t border-gray-200 bg-gray-50 text-xs text-gray-600">
      <div className="max-w-6xl mx-auto px-4 py-5 space-y-1.5">
        <p>
          <a className="underline font-medium text-gray-700" href="/sitemap">
            사이트맵
          </a>{" "}
          — 모든 화면 한눈에
        </p>
        <p>
          기록: <a className="underline" href="https://sabr.org/lahman-database/">Lahman Baseball Database</a>{" "}
          (SABR, 1871–2025) ·{" "}
          <a className="underline" href="https://creativecommons.org/licenses/by-sa/3.0/">CC BY-SA 3.0</a>.
          OPS+·wRC+·ERA+·FIP·WAR 등 파생 지표와 분석은 이 사이트가 Lahman 기록으로 계산한 값이며 같은 조건(CC BY-SA
          3.0)을 따른다.
        </p>
        <p>
          WAR 검증의 Baseball-Reference 통산 WAR은{" "}
          <a className="underline" href="https://en.wikipedia.org/wiki/List_of_Major_League_Baseball_career_WAR_leaders">
            Wikipedia 목록
          </a>
          (CC BY-SA)에서 대조용으로만 가져왔다.
        </p>
        {info.retrosheet && (
          <p>
            스플릿·상황 기록(RE24·WPA·gmLI):{" "}
            <a className="underline" href="https://www.retrosheet.org">Retrosheet</a> 타석 단위 기록,{" "}
            <a className="underline" href="https://github.com/chadwickbureau/retrosplits">Chadwick retrosplits</a> (
            <a className="underline" href="https://opendatacommons.org/licenses/odbl/1-0/">ODbL 1.0</a>).{" "}
            <span lang="en" className="font-medium text-gray-700">
              The information used here was obtained free of charge from and is copyrighted by Retrosheet. Interested
              parties may contact Retrosheet at{" "}
              <a className="underline" href="https://www.retrosheet.org">www.retrosheet.org</a>.
            </span>
          </p>
        )}
        {isKboEnabled() && (
          <p className="text-amber-800">
            KBO 기록실: <a className="underline" href="https://mykbostats.com">MyKBO Stats</a> 선수 기록과 2000–2013 보강용 KBO
            기록실 수집본(<a className="underline" href="https://huggingface.co/datasets/juhonov/KBOresearch">juhonov/KBOresearch</a>
            , 라이선스 없음) — 개인·비상업 열람 전용, 재배포 금지(로컬 열람판에만 있다). MLB↔KBO 선수 연결은{" "}
            <a className="underline" href="https://www.wikidata.org">Wikidata</a>(CC0).
          </p>
        )}
        {isNpbEnabled() && (
          <p>
            NPB 기록실: <a className="underline" href="https://ja.wikipedia.org/">일본어 위키백과</a> 선수 문서의 연도별 성적표와
            연도별 순위표(<a className="underline" href="https://creativecommons.org/licenses/by-sa/4.0/deed.ko">CC BY-SA 4.0</a>
            )를 표로 옮기고 OPS+·ERA+ 등을 계산했다. NPB 기록실의 표와 계산값은 같은 조건(CC BY-SA 4.0)을 따른다. 선수마다 옮겨 온
            문서는 선수 페이지에 있다. 리그 사이 선수 연결은 <a className="underline" href="https://www.wikidata.org">Wikidata</a>(CC0).
          </p>
        )}
        {info.savant ? (
          <p className="text-amber-800">
            로컬 열람판: Statcast 지표와 2016년 이후 WAR 수비는 Baseball Savant(MLB Advanced Media) 자료다 — 개인·비상업
            열람 전용, 공개 배포 금지.
          </p>
        ) : (
          <p>
            공개판: Baseball Savant 자료를 쓰지 않는다. WAR 수비는 전 기간 Lahman 수비 기록으로 만든 Total Zone 근사다.
          </p>
        )}
      </div>
    </footer>
  );
}
