# 자료 목록 (2026-12-28)

이 프로젝트가 가진 자료를 한 장에 모았다. 무엇이 있고, 어디까지 공개할 수 있고, 없어지면 어떻게 다시 만드는지를 본다.
자료를 고른 이유와 약관 원문 요지는 각 문서에 있다. **자료를 새로 받거나 빼면 이 표부터 고친다.**

## 한눈에

| 자료 | 범위와 양 | 이용 조건 | 로컬판 | 공개판 | 상세 |
|---|---|---|---|---|---|
| **Lahman** (SABR) | MLB·니그로리그 1871–2025. 선수 24,270명, 타격 128,598행, 투구 57,630행, 수비 174,332행 | CC BY-SA 3.0 | ○ | ○ | [`CLAUDE.md`](../CLAUDE.md) '데이터 다루기' |
| **Retrosheet** 타석 기록 | 1900–2025 가운데 123시즌, 플레이 약 1,650만 행(지표는 1908년부터 쓴다). 1969년 전은 경기 일부만 있다. 2026년은 예측 채점용으로 따로 둔다 | 고지문을 눈에 띄게 달면 된다 | ○ | ○ | [`pipeline/README.md`](../pipeline/README.md) '상황 기록' |
| **Chadwick retrosplits** | 1969–2025 좌우·주자 상황별 기록 | ODbL 1.0 + Retrosheet 고지문 | ○ | ○ | 〃 '스플릿' |
| **일본어 위키백과** | NPB 1936–2026. 선수 7,308명, 타격 25,653행, 투구 18,492행 | CC BY-SA 4.0 | ○ | ○ | [`npb.md`](npb.md) |
| **Wikidata** | MLB·KBO·NPB 선수 ID 연결 | CC0 | ○ | ○ | `npb.md`, [`kbo.md`](kbo.md) |
| **영어 위키백과** 목록 3개 | bbref 통산 WAR 315명, 언더핸드 투수 27명, 명예의 전당 2026년 투표 결과와 2027년 후보 | CC BY-SA 4.0 | ○ | ○ | [`pipeline/reference/README.md`](../pipeline/reference/README.md) |
| **Baseball Savant** | 2015–2025 타구·기대 지표, 2016– 수비, 2020– 팔 각도 | 개인·비상업 열람만, 자동 수집 금지 | ○ | ✕ | `pipeline/README.md` |
| **Chadwick register** | Savant 선수 ID ↔ Lahman 연결 | ODC-By 1.0 | ○ | 쓰지 않음 (Savant를 이을 때만 필요하다) | 〃 |
| **MyKBO Stats** | KBO 2014–2026 모든 선수, 그 전은 2009~10년 이후에도 뛴 선수만. 구단·구장별 합계 | 본인의 개인·비상업 이용만, 재배포 금지 | ○ | ✕ | `kbo.md`, [`kbo-data.md`](kbo-data.md) |
| **KBO 수집본** (`juhonov/KBOresearch`) | KBO 2000–2025. 2000–2013 시즌을 채우고 나머지는 대조에 쓴다 | 라이선스 없음 | ○ | ✕ | `kbo-data.md` |
| **손으로 적은 KBO 기록** (`kbo_manual`) | 투수 한 명의 2026년 한 줄 | KBO 공식 기록실을 보고 적음, 재배포 금지 | ○ | ✕ | `kbo.md` '2026 투수 기록 대조' |

공개판에는 **다시 나눠도 되는 자료만** 들어간다. 이 규칙은 `pipeline/pack_public.py`가 지킨다([`public-edition.md`](public-edition.md) '자료 묶음').
KBO는 원천의 이용 조건 때문에 공개판에 기록이 없고, MLB 선수 페이지에 공식 기록실로 가는 링크만 있다.

## 자료가 흐르는 길

| 판 | 재료 | 계산 | 결과 |
|---|---|---|---|
| **공개판** | `data/lahman`, `data/raw/retrosheet`·`retrosplits` | `run.py --public` | `data/derived-public` |
| 〃 NPB | `data/raw/jawiki`·`wikidata` → `npb.py` → `data/npb` | `run.py --league npb --public` | `data/derived-public/npb` |
| **로컬판** | 공개판 재료 + `data/raw/savant`·`chadwick` | `run.py` | `data/derived` |
| 〃 NPB | 공개판과 같은 `data/npb` | `run.py --league npb` | `data/derived/npb` |
| 〃 KBO | `data/raw/mykbo`·`hf_juhonov`·`kbo_manual` → `kbo.py` → `data/kbo` | `run.py --league kbo` | `data/derived/kbo` |

앱은 계산 결과와 함께 `data/lahman`·`data/npb`·`data/kbo`의 원 기록도 직접 읽는다.
공개판에서 앱이 읽는 것만 모으면 `dist-public`이 된다(`pack_public.py`).

공개판의 계산은 로컬판 결과에서 빼는 것이 아니라 **처음부터 공개 자료만으로 다시** 한다. 그래서 2016년 이후 WAR 수비처럼 두 판의 값이 다른 곳이 있다.

## 어디에 있고, 없어지면 어떻게 하나

`data/`와 `dist-public/`은 전부 git에 없다. 저장소에는 코드와 아래 '저장소 안의 자료'만 있다.

| 폴더 | 크기 | 마지막으로 받거나 만든 날 | 다시 만드는 법 | 걸리는 시간 |
|---|---|---|---|---|
| `data/lahman` | 39MB | 2025년판, 12-22 | `fetch_lahman.py` | 몇 분 |
| `data/raw/retrosheet` | 138MB | 12-11 (2026년분 12-26) | `fetch_retrosheet.py` | 약 25분 |
| `data/raw/retrosplits` | 30MB | 12-11 | `fetch_retrosplits.py` | 몇 분 |
| `data/raw/savant` · `chadwick` | 7MB · 66MB | 12-12 · 11-30 | `fetch_external.py` | 약 4분 |
| `data/raw/jawiki` · `wikidata` | 48MB · 8MB | 12-23 | `fetch_npb.py --links` → `--embedded` → `--seasons` → 옵션 없이 | 약 20분 |
| `data/raw/mykbo` | 43MB | 12-25 | `fetch_kbo.py`, `--teams`, `--splits` | **약 5시간** (5초 간격을 지켜야 한다) |
| `data/raw/hf_juhonov` | 6MB | 12-14 | Hugging Face에서 파일 2개를 손으로 | 몇 분 |
| `data/raw/kbo_manual` | 1KB | 12-22 | **다시 받을 곳이 없다.** 공식 화면을 보고 다시 적는다 | — |
| `data/kbo` · `data/npb` | 1.4MB · 5MB | 12-25 · 12-23 | `kbo.py`(+ `kbo_splits.py`) · `npb.py` | 1분 안 |
| `data/derived` · `derived-public` | 59MB · 57MB | 12-28 | `run.py`, `run.py --public`, `--league kbo\|npb` | 판마다 1분 안 (캐시가 없으면 약 3분) |
| `dist-public` | 89MB | 12-28 | `pack_public.py` | 몇 초 |
| `pipeline/build` | 약 2.5GB | 12-28 | `run.py`가 만든다. 살펴보기용 DB와 계산 캐시라 **지워도 된다** | — |

백업한다면 `data/raw/kbo_manual`과 `data/raw/mykbo` 순서다. 나머지는 명령으로 금방 돌아온다.

### 저장소 안의 자료

| 파일 | 무엇 | 고쳐도 되나 |
|---|---|---|
| `pipeline/reference/bwar_career.csv` · `submarine_pitchers.csv` · `hof_ballots.csv` | 위키백과에서 옮긴 대조·명단·투표 결과 | 새로 옮길 때만 |
| `pipeline/models/fantasy_2026.csv` · `hof_vote_2027.csv` | 봉인한 예측 | **안 된다** |
| `pipeline/reference/kbo_wikidata_links.csv` | KBO ↔ MLB 선수 ID | `fetch_kbo.py --links`가 다시 만든다 |
| `pipeline/reference/projection_params.json` | 예측 모형의 모수 | **안 된다** (채점이 무의미해진다) |
| `pipeline/reference/forecast_*.csv` | 예측 시험의 결과 | 시험을 새로 할 때만 |
| `pipeline/models/forecast_v1.*` · `forecast_v2.*` | 보관한 모형과 2026년 선수 예측 봉인본 | **안 된다** |

## 새 시즌이 되면

앞 단계가 뒤 단계의 재료다. 순서대로 한다.

1. **NPB·KBO 새 기록**: `fetch_npb.py --refresh` → `npb.py` / `fetch_kbo.py --refresh-year <연도>` → `kbo.py`
2. **Retrosheet·retrosplits·Savant 새 시즌**: 각 `fetch_*.py --refresh`
3. **Lahman 새 판**: [`CLAUDE.md`](../CLAUDE.md) '데이터셋 교체 절차'. 봉인한 예측의 채점도 이때 한다([`status.md`](status.md) '기다리는 것')
4. **로컬판 계산**: `run.py --league kbo` → `run.py --league npb` → `run.py`
5. **공개판 계산**: `run.py --league npb --public` → `run.py --public`
6. **공개판 묶음**: `npm run build:public` → `pack_public.py`. 5번을 빠뜨리면 여기서 멈춘다

## 이 자료로 할 수 없는 것

| 알고 싶은 것 | 왜 안 되나 |
|---|---|
| MLB 홀드, 투수의 피장타율 | Lahman에 칸이 없다 |
| 1969년 전의 완전한 상황 기록 | Retrosheet에 경기 일부만 있다 |
| 2015년 전의 타구 속도·기대 지표, 2016년 전의 실측 수비 | Savant에 없다. 수비는 근사(Total Zone)로 대신한다 |
| 공개판의 타구 자료와 실측 수비 | Savant를 다시 나눌 수 없다 |
| KBO 구속·구종·타구 자료 | 권리가 분명한 공개 자료를 찾지 못했다 |
| KBO 1982–1999 리그 평균과 순위 | 2000년 이후에도 뛴 선수만 있어 그 시절 선수 대부분이 빠져 있다 |
| KBO 2000–2013 타격 OPS+ | 볼넷·삼진이 일부 비어 타격 리그 평균을 만들지 않는다 |
| NPB 구장 보정, 투수의 타격, 수비 | 위키백과 성적표에 재료가 없거나 옮기지 않았다 |
| NPB 2026년 순위 | 원천이 아직 덜 채워졌다 |
| KBO 2013년 이전의 구장 보정과 팀 득점·실점 | 구장별·구단별 경기 합계가 2014년부터 있다 |
| 부상·계약·재계약 여부 | 어느 자료에도 없다. 출전 예측이 가장 크게 틀리는 이유다 |

## 검토하고 쓰지 않기로 한 것

| 자료 | 이유 | 상세 |
|---|---|---|
| KBO 공식 기록실, STATIZ | 자동 수집과 재배포를 모두 금지한다 | `kbo-data.md` |
| `slothman3878/kbo_playbyplay` (투구 88만 행) | 원천인 문자 중계의 권리가 분명하지 않다. 로컬에 쓸지는 정하지 않았다 | 〃 |
| Baseball-Reference, FanGraphs | 자동 요청을 막는다. 사람이 화면에서 본 값만 대조에 쓴다 | `pipeline/README.md`, [`model-roles.md`](model-roles.md) |
| npb.jp, SPAIA 계열 | 2차 이용이나 전재를 금지한다. npb.jp는 링크만 단다 | `npb.md` |
| Brooks Baseball | 소유자가 Savant와 같고 재사용 허가가 없다 | `public-edition.md` |
| SABR 전기 (링크 포함) | 사전 서면 허락이 필요하다 | [`sabr.md`](sabr.md) |

## 지킬 것

- **섞지 않는다**: NPB 표(CC BY-SA 4.0)와 KBO 자료를 한 표에 넣지 않는다. 로컬 전용 자료로 만든 값은 공개판·저장소·문서의 표에 옮기지 않는다
- **고지를 지우지 않는다**: 화면 하단의 Lahman·Retrosheet·위키백과 표시, NPB 선수 페이지의 문서 판 링크는 공개의 조건이다
- **모델에 넘길 때의 등급**(Claude·외부 모델·로컬 모델)은 `model-roles.md` '자료 경계'에 따로 있다
