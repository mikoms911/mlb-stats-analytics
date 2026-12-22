# SABR·SABR Korea 연결 검토

2026-12-22 조사. sabr.org와 SABR 한국 챕터 사이트(sabrkorea.com)에서 이 기록실에 연결할 만한 자료와,
구조에서 참고할 점을 정리했다. 같은 날 **2-A(Lahman 안 쓰던 표·출생지·외부 링크)를 구현했다** — 맨 아래 '구현 기록'.
SABR·SABR Korea 링크(B·C·E)는 아직 없다.

조사 방법: 두 사이트의 공개 페이지 몇 쪽을 브라우저로 읽고, `robots.txt`·WordPress 사이트맵(주소 목록)만 받았다.
본문을 긁거나 저장하지 않았다(SABR 약관이 금지한다 — 아래).

## 한눈에

| 자료 | 이용 조건 | 로컬 열람판 | 공개판 |
|---|---|---|---|
| Lahman DB의 **아직 안 쓰는 표**(감독·구장·포스트시즌 시리즈 등) | CC BY-SA 3.0 (SABR 저작권, 배포 readme) | 바로 사용 | 바로 사용 (지금과 같은 출처 표시) |
| People.csv의 **출생지·bbrefID·retroID** (이미 받아 둔 칸) | 위와 같음 | 바로 사용 | 바로 사용 |
| **Wikidata** SABR 인물 ID(P2482)·한국어 이름 | CC0 | 바로 사용 | 바로 사용 (값 자체) |
| SABR **BioProject** 전기·구장 전기·구단 소유 역사로 가는 **링크** | SABR 약관: 다른 사이트에서의 사용은 링크도 사전 서면 허락 | 개인 열람 범위에서 링크 | **SABR 서면 허락 후** |
| SABR 페이지 **본문·사진**, 회원 전용 자료 | 수집·저장·전재 금지 | 쓰지 않음 | 쓰지 않음 |
| **SABR Korea** 번역·국내 필진 칼럼으로 가는 링크 | 약관 게시 없음, 글 저작권은 필자·SABR | 개인 열람 범위에서 링크 | 챕터에 문의 후 |

## 1. 이용 조건

### sabr.org — 이용약관(2026-04-24 개정)

- 허락하는 것은 **개인·비상업 열람**뿐이다. 내용을 다른 사이트에서 쓰는 것은 **링크·프레이밍·스크래핑을 포함해** SABR의 사전 서면 승인이 필요하다고 적혀 있다
- 수동·자동으로 사이트를 훑거나 긁는 것, 내용의 상당 부분을 전자적으로 저장하는 것을 금지한다
- 허락은 sabr.org의 'Contact SABR'로 서면 요청하고, 허락을 받으면 SABR이 정한 출처 문구를 단다
- `robots.txt`는 `/wp-admin/`만 막는다. 기술적으로 열려 있어도 **약관이 우선**이다 — 이 프로젝트의 MyKBO·Savant 판단과 같은 기준
- **Lahman DB는 별도 라이선스다**: 배포 readme(`data/lahman/readme2025.txt`)에 CC BY-SA 3.0, 저작권 SABR. 사이트 약관이 아니라 이 라이선스를 따른다(지금 공개판의 근거)
  - Lahman의 니그로리그 기록은 SABR이 Seamheads.com에서 사용 허락을 받은 것이라고 Lahman 페이지에 적혀 있다

정리하면: **ID 대응을 채우려고 전기 페이지를 긁지 않는다.** 링크 키는 Wikidata(CC0)에서만 얻는다.
링크를 다는 것도 공개판에서는 SABR 허락을 받은 뒤에 한다.

### sabrkorea.com — SABR 한국 챕터

- sabr.org 챕터 목록의 **Korea Chapter(2013년 창설)** 공식 사이트로 올라 있다(연락처는 그 챕터 페이지에)
- Notion으로 만든 사이트다. `robots.txt`는 전부 허용, 사이트맵은 주소 1개뿐. 이용약관·저작권 안내는 찾지 못했다
- 번역 글은 원문 sabr.org 주소와 원 필자를 밝힌다(예: 그렉 매덕스 전기 → 원문 BioProject 링크)

## 2. 연결할 만한 자료

### A. Lahman DB의 안 쓰는 표 — 가장 먼저 (공개판 포함)

SABR이 배포하는 Lahman 2025판에 있지만 지금 `data/lahman`에 복사하지 않은 표다. 라이선스 문제가 없고
연결 키도 이미 있는 ID(playerID·teamID·yearID)라 바로 붙는다.

| 표 | 내용 | 붙일 곳 |
|---|---|---|
| `Managers`·`ManagersHalf` | 감독 시즌 성적(승패·순위) | 감독 페이지(새 화면) 또는 구단 시즌의 감독 줄. 선수 겸 감독은 선수 페이지에 감독 표 |
| `AwardsManagers`·`AwardsShareManagers` | 감독 수상·투표 | 감독 페이지 |
| `SeriesPost` | 포스트시즌 시리즈 승자·패자·전적 | 구단 페이지 '포스트시즌'·우승 연도, 시즌 리더보드 머리 |
| `FieldingPost` | 포스트시즌 수비 | 선수 페이지 포스트시즌 표(타격·투구 포스트시즌은 이미 파이프라인이 읽는다) |
| `Parks`·`HomeGames` | 구장 목록(Retrosheet 구장 ID) · 팀-구장-시즌별 경기 수·관중 | 구장 페이지(새 화면), 구단 시즌의 홈구장·관중 |
| `TeamsHalf` | 1892·1981 분할 시즌 | 구단 시즌 순위 설명 |
| `Salaries` | 연봉 (**2016년에서 갱신 멈춤**, readme) | 보류 — 최근 시즌이 없다 |
| `CollegePlaying`·`Schools` | 출신 대학 (**2014년에서 갱신 멈춤**) | 보류 또는 '2014년까지' 명시 |

People.csv에는 이미 **출생국·도시**(`birthCountry`·`birthCity`)와 **`bbrefID`·`retroID`**가 있는데 앱이 읽지 않는다.

- 출생지: 선수 머리에 표시, 출생국별 목록. 예) 한국 출생 MLB 선수 29명(박찬호 1994 데뷔 ~ 김혜성 2025)
- 외부 링크: Baseball-Reference 선수 페이지(`bbrefID`), Retrosheet 선수 페이지(`retroID`). 링크만이고 그쪽 데이터는 가져오지 않는다

### B. SABR BioProject — 선수 전기

- 규모: 전기 7,000편 이상(SABR 소개). 사이트맵의 인물 항목은 약 2만 6,600개(전기 외 인물 포함)
- 주소: `https://sabr.org/bioproj/person/<이름 slug>/` — 이름에서 만든 slug라 우리 ID에서 계산할 수 없다
- 전기 페이지 쪽은 bbref를 **우리와 같은 선수 ID**(`ruthba01`)로, Retrosheet를 `retroID`로 링크한다 → 대응은 존재하지만 그걸 읽으려면 긁어야 해서 쓰지 않는다
- **연결 키 = Wikidata P2482(SABR person ID, CC0)**: 1,793명, 그중 bbref ID(P1825)도 있는 사람 1,650명.
  전기가 있는데 Wikidata에 ID가 없는 선수가 많다(예: 그렉 매덕스) → 커버리지는 전기의 4분의 1 안팎
- 주소 형식: `https://sabr.org/bioproj/person/$1` (Wikidata 속성의 형식 URL). 값의 대소문자가 섞여 있다(`Babe-Ruth`·`hank-aaron`)

### C. 구장 전기·구단 소유 역사

- 구장 전기 134편(`/bioproj/park/<slug>/`) — 구장 페이지를 만들면 짝이 된다. 우리 구장 키는 Retrosheet 구장 ID(Parks.csv)라 수동 대응 필요
- 구단 소유 역사 — 주소에 ownership이 든 글 약 40편(`/bioproj/topic/<구단>-team-ownership-history/` 등) — 현존 30개 구단 페이지에 수동 대응표로 붙일 수 있다

### D. 그 밖의 SABR 자료

| 자료 | 판단 |
|---|---|
| Games Project(경기 글 4,000편 이상, 주소가 '날짜-사건' slug) | 보류 — 우리에게 경기 단위 화면이 없다. Retrosheet 경기 기록으로 경기 화면을 만들면 그때 |
| Guide to Sabermetric Research(`/sabermetrics/*`), 'Statistical databases and websites' 안내 | 용어집·분석의 '더 읽을거리' 링크 후보 (공개판은 허락 후) |
| Baseball Research Journal·The National Pastime 글 | 같은 주제 분석의 '관련 연구' 링크 후보 (예: 니그로리그 강타자 수준 연구 ↔ 니그로리그 분석) |
| SABR Defensive Index, Research Resources, Weiss 설문, Rucker 사진 | 회원 전용이거나 사진 저작권 — 연결 대상 아님 |

### E. SABR Korea

- 바이오·게임스 번역 13편(그 탭 기준)(그렉 매덕스·칼 야스트렘스키·톰 글래빈·존 스몰츠·제프 배그웰, 리글리 필드·오라클 파크 등)
- **국내 필진 칼럼**(아시아야구위원회) 17편(홈 화면 기준) — KBO 주제가 많다: 임수혁, 로이스터 감독, 키움 히어로즈, 광주일고, 동대문·숭의 야구장, 선수협 등
- 주소가 Notion UUID라 키가 없다 → 쓰려면 글-선수/구단 **수동 대응표**. 규모가 작아 가능하다
- KBO 화면은 로컬 열람판 전용이라, KBO 선수·구단 페이지의 '관련 글' 링크는 개인 열람 범위다

## 3. 구조에서 참고할 것

1. **분류로 둘러보기**: BioProject는 업적(300승·3000안타·500홈런·타격왕·홈런왕·타격 3관왕), 수상, 올스타, 출생지, 연대, 지역, 구장으로 전기를 묶는다.
   우리 데이터만으로 같은 묶음 페이지를 만들 수 있다 — '기록 클럽'(500홈런·3000안타·300승·3000삼진), 출생국별 선수.
   제목을 질문으로, 첫 줄을 답(인원·명단)으로 두면 `docs/seo.md`의 AEO 원칙과 그대로 맞는다
2. **인물 사실 상자**: 전기 머리에 본명·출생·사망과 bbref·Retrosheet 링크가 있다. 우리 선수 머리에는 출생지와 외부 링크가 없다(A 참고)
3. **질문 하나 = 글 하나**: Games Project는 '날짜: 사건' 제목 하나에 경기 하나다. 우리 분석 정의(질문 하나 = 결과 표 하나)와 같은 원칙이라 바꿀 것 없음
4. **연구 위원회 묶음**(니그로리그·통계 분석·아시아 야구 등 25개 이상): 우리 분석 `topic` 묶음과 같은 역할. 아시아 야구 위원회 ↔ 'KBO와 MLB' 주제가 짝이다
5. **검색 구조는 우리가 앞서 있다**: SABR 전기 페이지에는 JSON-LD와 Open Graph 태그가 없고(색인 허용만), SABR Korea는 Notion 기본 구조(UUID 주소, JSON-LD 없음)다. 가져올 것 없음
6. **한국어 이름**: SABR Korea는 MLB 인물을 한국어로 쓴다. 우리 화면은 MLB 선수 이름이 영문뿐이라 '류현진 통산 기록' 같은 한국어 검색에 약하다.
   Wikidata 한국어 레이블(CC0)이 bbref 선수 ID(P1825)가 있는 22,331명 중 4,280명(19%)에게 있다 — 유명 선수 위주(베이브 루스·행크 에런·류현진·추신수·오타니 쇼헤이).
   선수 머리·선수 검색·JSON-LD `alternateName`에 쓰면 된다. 표기가 출처마다 다르니(Wikidata '그레그 매덕스' / SABR Korea '그렉 매덕스') 검색은 여러 표기를 받게
7. **JSON-LD `sameAs`**: 선수 `Person`에 Wikidata·bbref·Retrosheet 주소를 `sameAs`로 달면 검색엔진이 같은 인물로 묶는다(SABR 주소는 공개판 허락 후)

## 4. 추천 순서

1. **바로(두 판 모두)**: Lahman 안 쓰는 표(감독·포스트시즌 시리즈·구장) → 출생지·bbref/Retrosheet 링크 → 기록 클럽·출생국 묶음 페이지 → Wikidata 한국어 이름·`sameAs`
2. **로컬 열람판**: Wikidata P2482로 BioProject 링크(1,793명), 구단 소유 역사 30개 수동 대응, SABR Korea 칼럼-KBO 선수·구단 수동 대응
3. **공개판 링크 확대**: SABR에 서면 허락 요청(Contact SABR) 후. SABR Korea는 챕터에 문의

## 5. 하지 않을 것

- SABR 페이지 본문 수집·저장 — 약관 위반. ID 대응을 채우려고 전기 페이지를 긁지 않는다
- 번역문·전기 본문 전재(SABR Korea 포함) — 링크만
- 회원 전용 자료·Rucker 사진

## 구현 기록 (2026-12-22) — 2-A

범위는 추천 순서 1번의 앞 두 가지(Lahman 안 쓰던 표, 출생지·외부 링크). 두 판(로컬 열람판·공개판) 모두에 들어간다.
기록 클럽·출생국 묶음 페이지, Wikidata 한국어 이름, SABR 링크는 이번 범위가 아니다.

### 받은 표

`pipeline/fetch_lahman.py`의 `APP_FILES`에 6개를 더했다: `Managers`·`AwardsManagers`·`SeriesPost`·`FieldingPost`·`Parks`·`HomeGames`
(`BattingPost`·`PitchingPost`는 파이프라인용으로 이미 받고 있었다). 받을 때 점검한 것:

- 인코딩 UTF-8, CRLF. BOM은 `Parks.csv`에만(첫 컬럼이 `ID`라 조회에 지장 없음 — 그래도 `csv.ts`가 벗긴다). 값에 따옴표·쉼표 없음
- `Managers`: 4,410행, 1871–2025. 감독 931명 중 선수 기록이 없는 사람 165명(니그로리그 감독 다수, 조 매카시 등). 빈 칸은 `plyrMgr` 3개뿐
- `SeriesPost`: 440시리즈, 1884–2025. 라운드 코드 29종(니그로리그 NWS·NNC·NLC·ALC·NSC·NLP, 1981 지구 결정전, 2020 와일드카드 WC1~4)
- `HomeGames`의 관중은 **경기별 합**이라 `Teams.attendance`(시즌 공식 관중)와 거의 모든 시즌에서 조금씩 다르다(1890–2000년대 대부분, 2010년대 32건).
  1870–1910년대의 관중 0은 유료 경기 수도 0인 '기록 없음'이고, 2020년 0은 무관중 시즌의 실제 0이다
- 연봉(2016년까지)·출신 대학(2014년까지)은 조사 때 정한 대로 보류. `ManagersHalf`·`TeamsHalf`(분할 시즌)·`AwardsShareManagers`(감독상 투표)도 이번에는 쓰지 않았다

### 화면

| 어디 | 무엇 | 원 자료 |
|---|---|---|
| 선수 머리 | 출생지·사망지(국가 한국어 이름), 외부 기록 링크(Baseball-Reference·Retrosheet), 감독이면 역할에 '감독' | People `birth*`·`death*`·`bbrefID`·`retroID` |
| 선수 페이지 | 포스트시즌 기록 — 타격·투구·수비, 시리즈마다 한 줄 + 통산(수비는 포지션별) | BattingPost·PitchingPost·FieldingPost |
| 선수 페이지 | 감독 기록 — 시즌별 승패·팀 최종 순위·포스트시즌 결과·비고(선수 겸 감독, 시즌 중 부임·교체) + 통산, 올해의 감독 수상 | Managers·AwardsManagers·SeriesPost |
| 구단 시즌별 표 | 포스트시즌 결과('WS 우승'·'ALCS 패')·감독 칸 | SeriesPost·Managers |
| 구단 로스터 위 | 그 시즌 감독(승패), 홈구장(위치·홈경기·관중, 해외 개막전 포함), 포스트시즌 시리즈 | Managers·HomeGames·Parks·SeriesPost |
| `/postseason` (새 최상위 화면) | 첫 줄 답(최근 월드시리즈 우승 팀·최다 우승 팀), 구단별 월드시리즈 우승, 연도별 시리즈 전체 | SeriesPost |

결정과 이유:

- **포스트시즌 표에 타격·투구도 넣었다**: 범위는 '포스트시즌 수비'였지만 수비만 있으면 포스트시즌 절이 반쪽이다. 타격·투구는 파이프라인이 이미 받는 파일이라 같이 붙였다
- **월드시리즈 우승 횟수는 1903년~**: 1884–1890년 NL·AA 대결도 원본은 `WS`다. 횟수에 넣으면 자이언츠가 10회가 되는데 MLB 공식 집계는 8회 → 표에는 '19세기 NL·AA'로 싣고 횟수에서 뺀다.
  결과: 양키스 27·카디널스 11·다저스 9(2025 포함)·레드삭스 9·애슬레틱스 9·자이언츠 8 — 공식 집계와 같다
- **감독 표의 포스트시즌 결과는 그해 마지막 감독 행에만**: 포스트시즌은 마지막 감독이 이끈다. 순위는 원본 정의대로 팀 최종 순위
- **구단 시즌 표의 관중은 지금처럼 Teams 값**, 구장별 줄(HomeGames)은 따로 적고 차이를 화면에 알린다
- **선수 기록 없이 감독만 한 사람**도 선수 페이지(같은 주소)가 열리고 감독 표가 본문이다. `sitemap.xml`에도 넣는다
- 감독 통산 값은 원본 합이다: 토레 2,322승 1,995패(bbref 2,326–1,997 — 데이터셋 차이), 맥 3,731–3,948·매카시 2,125–1,333은 bbref와 같다

### 외부 링크 조건 (2026-12-22 확인)

- **Baseball-Reference**(Sports Reference 이용약관): 링크를 막는 조항이 없다. 오히려 글에 선수 페이지 링크를 자동으로 달아 주는 'Linker' 서비스를 직접 운영한다.
  막는 것은 데이터의 자동 수집·재배포이고 우리는 링크만 단다 → 두 판 모두에 단다. 주소 형식은 Wikidata P1825의 형식 URL(`/players/{첫 글자}/{bbrefID}.shtml`)과 같고,
  점·아포스트로피가 든 ID(`baldwo.01`·`d'acqjo01`, 140명)도 Wikidata 값과 같은 형태다. bbref 페이지는 봇 확인 화면이 떠 열어 보지 않았다
- **Retrosheet**(`notice.txt`): 상업 이용까지 허용하고 조건은 고지문 하나 — 이미 `SiteFooter`·스플릿 표 아래에 있다 → 두 판 모두에 단다.
  주소 `https://www.retrosheet.org/boxesetc/{첫 글자 대문자}/P{retroID}.htm`은 루스 페이지로 확인했다
- JSON-LD `Person.sameAs`에도 같은 두 주소를 넣었다(`docs/seo.md`). SABR 주소는 넣지 않는다(약관 — 위 1절)

