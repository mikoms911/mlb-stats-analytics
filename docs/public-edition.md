# 공개판 (Savant 없는 빌드)

로컬 열람판은 Baseball Savant(MLB 소유) 자료가 섞여 있어 공개 배포할 수 없다(MLB.com 이용약관: 개인·비상업 이용만,
자동 수집 금지). 공개판은 **재배포할 수 있는 자료만으로** 같은 화면을 만든다: MLB는 Lahman(과 Retrosheet), NPB는 일본어 위키백과. 2026-12-11 빌드까지 완료 — 호스팅은 Cloud Run을 추천안으로 두고 확정 전이다(아래 '호스팅 검토').

## 만들고 띄우기

```bash
pipeline/.venv/Scripts/python -I pipeline/run.py --public   # data/derived-public (data/raw에서는 Retrosheet·retrosplits만 읽는다)
pipeline/.venv/Scripts/python -I pipeline/run.py --league npb --public   # data/derived-public/npb (data/npb 가 있을 때 — docs/npb.md)
npm run build:public                                        # .next-public (로컬판 .next를 덮어쓰지 않는다)
npm run start:public -- -p 3457                             # 공개판 서버
pipeline/.venv/Scripts/python -I pipeline/smoke_pages.py --edition public
pipeline/.venv/Scripts/python -I pipeline/pack_public.py                 # 검사 → dist-public (올릴 자료 묶음, 아래)
```

호스팅 주소가 정해지면 빌드·실행에 `SITE_URL=https://…`을 함께 줄 것 — 정규 주소·`sitemap.xml`·`robots.txt`의 sitemap 줄·JSON-LD가
이 값으로 절대 주소가 된다(없으면 sitemap이 비고 정규 주소가 상대 경로). 색인 허용은 공개판에서만 켜진다 — `docs/seo.md`.

판은 환경 변수 `BASEBALL_EDITION=public`으로 정한다. `scripts/edition.mjs`가 운영체제와 상관없이 넣는다.
빌드와 실행 모두 같은 값이어야 한다 — 파생 데이터 폴더(`lib/edition.ts`)와 빌드 폴더(`next.config.ts`의 `distDir`)가 함께 바뀐다.
파이프라인은 출력 폴더에 `edition.json`(edition·savant·fielding)을 남기고, 화면 하단 출처 표시가 이걸 읽는다.

## 로컬판과 다른 점

| 항목 | 로컬 열람판 | 공개판 |
|---|---|---|
| Statcast 지표(xwOBA·배럴% 등)·Statcast 탭 | 있음 | 없음 (정의의 `requires`로 자동 제외, 탭도 자동으로 안 보임) |
| WAR 수비 2016년~ | Savant FRV(실측) | Total Zone 근사(Lahman 수비 기록) |
| WAR 수비 ~2015년 | Total Zone 근사 | 같음 (값 동일) |
| Chadwick ID 매핑 | 씀(Savant 연결용) | 안 씀 |
| 스플릿(1969~, Chadwick retrosplits·Retrosheet) | 있음 | 있음 (ODbL + Retrosheet 고지문 — 공개 가능) |
| 수상·올스타·명예의 전당 (Lahman) | 있음 | 있음 |
| NPB 기록실 `/npb` (일본어 위키백과) | 있음 | 있음 (CC BY-SA 4.0, 2026-12-23부터) |
| KBO 기록실 `/kbo` (MyKBO) | 있음 | 없음 (재배포 금지) |
| 상황 기록 RE24·WPA·gmLI, WAR 구원 레버리지 실측 (Retrosheet 타석 단위) | 있음 | 있음 (Retrosheet 고지문) |

수비 출처는 `fld_source.frv_from` 한 값으로 정한다(`run.py`가 만든다): Savant FRV가 있으면 2016, 없으면 9999(전 기간 TZ).
06단계 TZ 통산 배율 범위와 `war_batting.sql`의 FRV/TZ 선택이 이 값을 함께 쓴다.
→ 로컬에서 `fetch_external.py`를 안 돌린 경우도 이제 2016년 이후 수비가 0이 아니라 TZ다.

### 값 비교 (2026-12-11)

- 2015년 이전 선수는 그대로: 루스 통산 WAR 183.9, 메이스 150.4, 본즈 157.9, 오지 스미스 54.1
- 현역(2016년 이후 수비) 변화: 트라웃 87.8 → 84.5, 저지 62.3 → 60.0, 키어마이어 25.8 → 18.6, 시몬스 24.5 → 20.8, 베츠 58.4 → 59.5
  — 명수비수일수록 낮아진다(TZ는 잡음이 커서 0 쪽으로 줄여 둔 값)
- 전체 정합성은 거의 같다: 팀 WAR ↔ 피타고라스 상관 .979 → .979(오차 2.23 → 2.22승),
  bbref 통산 WAR 상관 전체 .923 → .923 · 야수 .935 → .936 · 투수 .960 → .961 (12-11 값. 12-28 다시 계산한 값은 전체 .924 → .924 · 야수 .935 → .936 · 투수 .958 → .959)
- 로컬판 파이프라인 출력은 이 변경 전후 바이트 단위로 같다

## 자료 묶음 — `pack_public.py` (2026-12-28)

어디에 올리든 필요한 자료만 `dist-public/`에 담는다(git 제외). `data/`에는 공개하면 안 되는 자료가 같이 있어 폴더째 올리면 섞여 나간다.

| 담는 것 | 파일 | 크기 |
|---|---|---|
| `data/lahman` | 18개 (앱이 읽는 17개 + SABR 고지가 든 readme) | 28.7MB |
| `data/derived-public` | 141개 (NPB 파생값 포함) | 55.8MB |
| `data/npb` | 6개 | 4.5MB |
| `DATA-LICENSES.md` · `MANIFEST.json` | 출처·라이선스·바꾼 점 / 파일마다 크기·sha256·라이선스 | |

**빼는 목록이 아니라 싣는 목록으로 담는다.** 하나라도 걸리면 묶음을 만들지 않는다.

1. 앱 코드(`lib/lahman.ts`)가 읽는 Lahman 파일이 빠짐없이 있다. 파일이 없으면 앱은 멈추지 않고 그 칸만 조용히 숨긴다
2. 판 정보가 공개판이고 Savant·실측 수비를 쓰지 않았다
3. `data/derived-public`에 모르는 파일이 없다
4. 정의의 `requires`가 `savant_*`·`kbo`인 지표·분석·칸이 없다
5. 화면에 나갈 글에 '로컬'·'공개판'·`pipeline/`·PC 경로가 없다
6. 계산 결과가 원본보다 새것이다(NPB만 갱신하고 공개판을 다시 돌리지 않은 경우를 잡는다)

**확인한 것**: 묶음과 `.next-public`만 둔 폴더에서 서버를 띄워 `smoke_pages.py --edition public`이 통과했다.
첫 시험에서는 6건이 실패했다. `fetch_lahman.py`의 앱용 목록에 `HallOfFame`·`BattingPost`·`PitchingPost`가 빠져 있어
명예의 전당과 포스트시즌 표가 조용히 사라졌다. 목록을 고치고 1번 검사를 넣었다.
2–6번은 고치기 전 출력이나 일부러 틀리게 만든 자료로 걸리는 것을 봤다.

되풀이하는 법: 저장소 안에 `dist-public.stage` 폴더(git 제외)를 만들어 `.next-public`·`package.json`·`next.config.ts`·`public`과 `dist-public/data`를 복사하고,
그 폴더에서 `BASEBALL_EDITION=public node ../node_modules/next/dist/bin/next start -p 3457`.

## 라이선스·출처 (화면 하단 `components/SiteFooter.tsx`)

- **Lahman Baseball Database**(SABR) — CC BY-SA 3.0. 출처 표시 + 같은 조건 공유. 파생 지표·분석도 같은 조건으로 공개한다고 적었다
- **일본어 위키백과**(NPB 기록실) — CC BY-SA 4.0. 출처·바꾼 점 표시 + 같은 조건 공유. Lahman 표(CC BY-SA 3.0)와 섞지 않고 `/npb` 안에서만 쓴다.
  선수 페이지마다 옮겨 온 문서의 판으로 가는 링크가 출처 표시를 겸한다
- **bbref 통산 WAR 대조 목록**(`pipeline/reference/bwar_career.csv`) — Wikipedia 목록(CC BY-SA)에서 대조용으로만
- **Total Zone 계수 7개**(`06_total_zone.sql`의 `tz_slope`)는 2016–25 Savant FRV에 맞춰 정한 상수다.
  Savant 자료 자체는 싣지 않지만, 정한 근거로 문서에 출처를 남겨 둔다
- **Chadwick retrosplits**(스플릿) — ODbL 1.0. 원 자료 Retrosheet의 고지문("obtained free of charge from and is copyrighted by Retrosheet")을
  눈에 띄게 다는 것이 조건 → 스플릿 표 아래와 화면 하단 두 곳에 원문 그대로
- **분석 표**: Lahman(CC BY-SA 3.0)과 위키백과(4.0)를 합친 것이 있어 묶음에서는 CC BY-SA 4.0으로 적었다
  (3.0은 같은 조건의 이후 판으로 나누는 것을 허용한다 — 우리 판단이고 법률 검토를 받은 것은 아니다)
- 공개판에는 "Baseball Savant 자료는 싣지 않는다", 로컬판에는 "개인·비상업 열람 전용, 공개 배포 금지" 문구가 붙는다

## 검증

`smoke_pages.py --edition public`은 공통 검사(상태 코드·기록표·리더보드·분석) 외에
- 파생 데이터에 Savant 지표가 있으면 즉시 실패
- 노출 금지 문구(xwOBA·Barrel%·Statcast 탭·xERA·"로컬 열람판"·"공개판" 등)가 HTML에 없는지
- 공개판 기대값(저지 2022 WAR 11.0·수비 WAR 0.1 — 로컬판은 11.3·0.5)

## Brooks Baseball 검토 (2026-12-11)

대안으로 검토했으나 쓰지 않는다. 투구 자료가 MLBAM PITCHf/x에서 출발해 소유자가 Savant와 같고(구종 분류는 Pitch Info LLC),
재사용 허가·공개 라이선스를 찾지 못했다. 사이트가 봇 차단(Anubis)을 걸어 약관 원문은 자동으로 읽지 못했다.

## 호스팅 검토 (2026-12-24)

**추천: Google Cloud Run, 도쿄(`asia-northeast1`), 1 vCPU·2GB, 최대 인스턴스 1.** 아직 확정 전이고 만든 계정·올린 것은 없다.
요금은 모두 그날 공식 문서에서 읽은 값이다 — 실제로 올리기 전에 다시 볼 것.

### 앱이 필요로 하는 것 (로컬 PC 실측)

| 항목 | 값 | 뜻 |
|---|---|---|
| 메모리 | 힙 640MB 이하에서는 메모리 부족으로 죽는다. 768MB면 돌지만 최대 959MB, 1,024MB면 최대 1.25GB | **2GB짜리가 필요하다**(1GB는 빠듯하다) |
| 데이터 | 앱이 읽는 Lahman 30MB + 공개판 계산 결과 58MB + NPB 5MB = 94MB (gzip 25MB) | git에 없으므로 이미지에 함께 담아 올린다 |
| 서버를 켠 직후 첫 요청 (코어 1개) | MLB 선수 4.3초 · MLB 리더보드 2.9초 · NPB 선수 0.4초 · 홈 0.1초 (기동 CPU 0.6초 별도) | 쉬다가 깨어나는 방식이면 첫 방문자가 기다린다. 클라우드 CPU는 더 느릴 수 있다 |
| 준비된 뒤 | 선수 화면 1건 CPU 11ms, 동시 8에서 초당 100–200건 | 평소 부하는 문제가 아니다 |

### 후보 비교

| 후보 | 월 비용 | 판단 |
|---|---|---|
| **Cloud Run 도쿄** | 0–1달러 예상. 무료 월 180,000 vCPU초·360,000 GiB초(2GB면 약 50시간 처리), 넘으면 vCPU초당 $0.000024 + GiB초당 $0.0000025 | **추천.** 쉬는 인스턴스는 최대 15분 유지되고 무과금 → 콜드 스타트가 하루 96번 남짓을 넘기 어려워 한도 안에 든다. 넘어도 멈추지 않고 과금된다 |
| Vercel Hobby | 0 | 비상업 전용. 활성 CPU가 **월 4시간**뿐이라 콜드 스타트(약 5초)가 하루 100번이면 다 쓴다. 넘으면 30일 이상 정지되고 자동으로 풀리지 않는다. 선수 페이지 약 2만 9천 개를 검색 봇이 드문드문 훑으면 닿을 수 있다 |
| AWS Lightsail 2GB | 12달러 고정 | 늘 켜져 있어 첫 화면도 빠르다. 운영체제 업데이트·HTTPS를 직접 관리. 서울 값은 요금 페이지에 따로 적혀 있지 않다 |
| Fly.io 도쿄 2GB | 계속 켜면 약 18–23달러 | 월 5달러 무료지만 넘으면 첫 1센트부터 전액 청구. 공식 문서끼리 2GB 값이 다르다 |
| Oracle Always Free | 0 | 2 OCPU·12GB. 자리가 없으면 못 만들고, 한가하면 회수하며, 2026년에 무료량이 절반으로 줄었다 |
| Render 2GB / Hetzner 4GB | 25달러 / €5.99~ | Render는 비싸고, Hetzner 저가형은 유럽뿐인데 조회 시점에 품절 |
| Cloudflare Workers | 0–5달러 | 메모리 128MB라 불가. 정적 파일로 바꿔도 무료는 2만 개까지라 선수 페이지가 넘친다 |

### Cloud Run으로 갈 때 정할 것

- **도쿄를 쓰는 이유**: 서울(`asia-northeast3`)은 비싼 Tier 2이고 도메인 직접 연결도 안 된다. 도쿄는 Tier 1이고 도메인 매핑이 된다(단, 미리보기 기능)
- **비용 상한**: 예산 알림은 알리기만 하고 막지 않는다 → 최대 인스턴스 1로 묶는다(잠깐 넘을 수 있다). 한 대가 한 달 내내 쉬지 않고 일해도 계산비는 약 76달러
- **콜드 스타트 줄이기**: Cloud Scheduler(3개까지 무료)로 10분마다 MLB 선수 화면을 한 번 부른다. 인스턴스가 항상 남는다는 보장은 없다
- **전송료**: 한국으로 나가는 양은 GiB당 $0.19. 선수 화면은 gzip 약 18KB라 전체를 한 번 훑어도 0.5GiB 안팎
- **이미지**: 데이터는 `dist-public/data`만 담는다(위 '자료 묶음'). 저장소의 `data/`를 통째로 복사하지 말 것 — `.dockerignore`에 `data`를 넣어 막는다.
  Artifact Registry는 0.5GiB까지 무료라 옛 이미지는 지운다
- 계정 만들기·결제 카드 등록·로그인은 사용자가 직접 한다

## 남은 일

- 호스팅 확정 후: Dockerfile과 배포 스크립트, 2GB·1코어로 제한한 컨테이너에서 스모크, `SITE_URL` 정하기, README의 "공개 배포는 하지 않습니다" 문구 고치기
- ~~공개 전 화면에서 "로컬", "Savant" 언급 훑기~~ — 2026-12-28에 공개판 147쪽(분석 28개의 모든 탭 포함)을 훑어 고쳤다.
  정의에 `description_public`(공개판에서 쓸 설명)과 칸의 `requires`를 두었다. "Savant"는 두 곳에만 남겼다:
  화면 하단의 "싣지 않는다"와 용어집 WAR 설명의 계수 출처(Total Zone 계수를 Savant 값에 맞춰 정했으므로 밝힌다)
