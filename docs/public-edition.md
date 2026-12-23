# 공개판 (Savant 없는 빌드)

로컬 열람판은 Baseball Savant(MLB 소유) 자료가 섞여 있어 공개 배포할 수 없다(MLB.com 이용약관: 개인·비상업 이용만,
자동 수집 금지). 공개판은 **재배포할 수 있는 자료만으로** 같은 화면을 만든다: MLB는 Lahman(과 Retrosheet), NPB는 일본어 위키백과. 2026-12-11 빌드까지 완료 — 호스팅 방식은 미정.

## 만들고 띄우기

```bash
pipeline/.venv/Scripts/python -I pipeline/run.py --public   # data/derived-public (data/raw를 읽지 않는다)
pipeline/.venv/Scripts/python -I pipeline/run.py --league npb --public   # data/derived-public/npb (data/npb 가 있을 때 — docs/npb.md)
npm run build:public                                        # .next-public (로컬판 .next를 덮어쓰지 않는다)
npm run start:public -- -p 3457                             # 공개판 서버
pipeline/.venv/Scripts/python -I pipeline/smoke_pages.py --edition public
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
  bbref 통산 WAR 상관 전체 .923 → .923 · 야수 .935 → .936 · 투수 .960 → .961
- 로컬판 파이프라인 출력은 이 변경 전후 바이트 단위로 같다

## 라이선스·출처 (화면 하단 `components/SiteFooter.tsx`)

- **Lahman Baseball Database**(SABR) — CC BY-SA 3.0. 출처 표시 + 같은 조건 공유. 파생 지표·분석도 같은 조건으로 공개한다고 적었다
- **일본어 위키백과**(NPB 기록실) — CC BY-SA 4.0. 출처·바꾼 점 표시 + 같은 조건 공유. Lahman 표(CC BY-SA 3.0)와 섞지 않고 `/npb` 안에서만 쓴다.
  선수 페이지마다 옮겨 온 문서의 판으로 가는 링크가 출처 표시를 겸한다
- **bbref 통산 WAR 대조 목록**(`pipeline/reference/bwar_career.csv`) — Wikipedia 목록(CC BY-SA)에서 대조용으로만
- **Total Zone 계수 7개**(`06_total_zone.sql`의 `tz_slope`)는 2016–25 Savant FRV에 맞춰 정한 상수다.
  Savant 자료 자체는 싣지 않지만, 정한 근거로 문서에 출처를 남겨 둔다
- **Chadwick retrosplits**(스플릿) — ODbL 1.0. 원 자료 Retrosheet의 고지문("obtained free of charge from and is copyrighted by Retrosheet")을
  눈에 띄게 다는 것이 조건 → 스플릿 표 아래와 화면 하단 두 곳에 원문 그대로
- 공개판에는 "Savant 자료를 쓰지 않는다", 로컬판에는 "개인·비상업 열람 전용, 공개 배포 금지" 문구가 붙는다

## 검증

`smoke_pages.py --edition public`은 공통 검사(상태 코드·기록표·리더보드·분석) 외에
- 파생 데이터에 Savant 지표가 있으면 즉시 실패
- 노출 금지 문구(xwOBA·Barrel%·Statcast 탭·xERA·"로컬 열람판") 7건이 HTML에 없는지
- 공개판 기대값(저지 2022 WAR 11.0·수비 WAR 0.1 — 로컬판은 11.3·0.5)

## Brooks Baseball 검토 (2026-12-11)

대안으로 검토했으나 쓰지 않는다. 투구 자료가 MLBAM PITCHf/x에서 출발해 소유자가 Savant와 같고(구종 분류는 Pitch Info LLC),
재사용 허가·공개 라이선스를 찾지 못했다. 사이트가 봇 차단(Anubis)을 걸어 약관 원문은 자동으로 읽지 못했다.

## 남은 일

- 호스팅 방식 결정: 원본·파생 데이터가 git에 없다 → 빌드 때 Lahman 받기 + `run.py --public`(NPB는 수집에 약 20분이 걸려 `data/npb`를 옮기는 쪽이 낫다), 또는 공개판 파생 결과 커밋
- 공개 전 화면에서 "로컬", "Savant" 언급이 남은 설명문이 없는지 한 번 더 훑기(분석 설명문 등)
