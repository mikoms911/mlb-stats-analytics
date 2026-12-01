# WAR 방법론과 역사적 보정: bWAR·fWAR·WARP 비교와 재구현 보정 후보

> 조사일: 2026-12-01. 대상: Lahman 시즌 합계(1871–2025)와 Savant FRV(2016+)로 WAR를 재구현한 뒤 bWAR 통산값(315명)과 대조한 결과의 편향 (a)~(f).
> 표기 규칙: **[1차]** 사이트 방법론 페이지나 공식 발표를 직접 읽음. **[2차]** 블로그·검색 요약·커뮤니티 글로 원문 확인이 덜 됨. **[추론]** 인용 사실을 바탕으로 한 필자 판단.
> 단위 주의: bbref 포지션 보정은 **1,350이닝(150경기)당**, FanGraphs는 **1,458이닝(162경기)당**이다. 비교할 때 bbref 값에 1458/1350 = 1.08을 곱해야 한다.

---

## 1. 수비 지표의 스케일·신뢰도와 사이트별 수비 입력 (DRS·UZR·Total Zone·OAA/FRV)

### Takeaway
bbref는 2003년 이후 DRS, 그 이전은 Total Zone(TZ)을 쓰며, 방법론 페이지에 **회귀(축소) 단계가 적혀 있지 않다**. FanGraphs는 2022년(range)과 2024년(나머지 성분)에 걸쳐 2016년 이후 수비를 Statcast로 바꿨다. 분포 폭은 대체로 **DRS > UZR ≈ 이론치 > OAA/FRV** 순서다. 따라서 "TZ 근사값을 FRV에 회귀 보정"하면 bbref(DRS/TZ) 스케일보다 체계적으로 좁아진다. 사용자 편향 (a)와 (b)가 모두 이 구조로 설명된다.

### Cited Findings

**bbref의 수비 입력 (시대별)**
- [1차] bbref 야수 WAR의 수비 입력은 2002년까지 Total Zone Rating, 2003년부터 BIS Defensive Runs Saved다(2012년 업데이트로 전환). 니그로리그 시즌은 Defensive Regression Analysis(DRA)를 쓰고, 수비 데이터가 없는 리그는 전원 0점이다. 방법론 페이지에 Statcast·OAA·FRV 언급은 없다 — [bbref Position Player WAR](https://www.baseball-reference.com/about/war_explained_position.shtml)
- [1차] DRA 값은 "다른 시스템과 맞추기 위해" **1.75로 나눈다**. DRS와 TZ에는 회귀나 축소가 적혀 있지 않다 — [bbref Position Player WAR](https://www.baseball-reference.com/about/war_explained_position.shtml)
- [1차] bbref가 말하는 DRS 구성: 외야 송구 runs saved(주자 진루·보살 실측과 타구 속도 기반), 내야 병살(기회와 타구 속도 기반), 포수 SB/CS(투수 영향 보정), "pitch framing and pitch calling" 같은 포수의 투수진 운용 — [bbref Position Player WAR](https://www.baseball-reference.com/about/war_explained_position.shtml)
- [2차] FanGraphs 2025년 기사(검색 요약): FanGraphs에 표시되는 DRS에는 프레이밍 성분(rSZ)이 들어 있지만 **bbref WAR 계산에는 쓰이지 않는다** — [FanGraphs, A Look at the Defenses of the 2025 Postseason Teams](https://blogs.fangraphs.com/a-look-at-the-defenses-of-the-2025-postseason-teams) (위 bbref 페이지의 "pitch framing" 서술과 충돌하므로 현행 상태는 미확인)
- [1차] bbref WAR 설명 페이지의 변경 이력은 v2.2(2013년 3월)에서 멈춰 있다. **2023–2026년 WAR 방법론 변경 공지는 없다** — [bbref WAR Explained](https://www.baseball-reference.com/about/war_explained.shtml)
- [1차] 비교적 최근의 bbref 변경은 2020년 3월 업데이트다. ① 1904–07 Retrosheet 게임로그 신규 반영 ② 1926–40 도루저지를 게임로그에서 산출 ③ 1931–47 주루·병살을 PBP로 산출 ④ 2013–19 DRS 개정 ⑤ 2018 구장 계수. 팀 DRS가 팀-시즌 단위로 최대 46점 바뀌었다(2019 다저스 비투수 DRS 75→121). Donaldson은 −3.8 WAR(DRS 개정), Lombardi는 −7.3 WAR(PBP 주루·도루저지) — [Jay Jaffe, FanGraphs, 2020-03-26](https://blogs.fangraphs.com/jaws-and-the-2020-bwar-update-part-3/)

**Total Zone 상세 (Sean Smith)**
- [1차] TZ는 Retrosheet 플레이바이플레이만으로 계산한다. 정보량에 따라 세 방식을 쓴다. ① **1989년 이전 전부와 2000–02년**은 "limited information" 방식: 안타는 관측이 아니라 추정한다. 각 타자의 통산 '포지션별 아웃 비율'로 수비수에게 안타를 분수 배분하고, 좌·우투수를 나눠 보며, 구장 보정 후 득점으로 환산한다. ② 1989–99년은 Project Scoresheet 존 데이터로 존별 리그 평균과 비교한다. ③ 2003–08년은 타구 유형·수비수 기반이다(예: 좌측 땅볼 내야안타는 3루수·유격수 60/40) — [bbref Total Zone](https://www.baseball-reference.com/about/total_zone.shtml)
- [1차] 득점 환산값은 "최근 시즌 기준의 고정 run value"다. bbref 스스로 "**저득점 시즌에서 안타 하나를 막은 가치를 과대평가할 수 있다**"고 적었다. 외야 송구 데이터는 "모든 시즌 동일" 방식이다. 결과는 대체 수준이 아니라 평균 대비다 — [bbref Total Zone](https://www.baseball-reference.com/about/total_zone.shtml)
- [2차] 검색 요약에 따르면 Smith의 플레이당 득점 환산은 키스톤(2루·유격) 0.75, 코너 내야 0.80, 외야 0.84점이며, 외야에는 구장 보정이 들어간다. Retrosheet 결손 구간(주로 1969–70 NL)이 있다 — [FanGraphs TZ 용어집](https://library.fangraphs.com/defense/tz-tzl), [THT, Measuring defense back to 1956](https://tht.fangraphs.com/measuring-defense-for-players-back-to-1956/)
- [1차] bbref는 1953년 이전에 PBP가 없어 TZR이 "다른 기록으로 기회와 아웃을 추정한다"고만 적었다 — [bbref Position Player WAR](https://www.baseball-reference.com/about/war_explained_position.shtml). [2차] SABR 글은 1956년 이전 값을 "Adjusted/Relative Range Factor와 비슷한 것"으로 설명한다 — [SABR, Measuring Defense: Entering the Zones](https://sabr.org/journal/article/measuring-defense-entering-the-zones-of-fielding-statistics/)

**FanGraphs의 수비 입력 변경 (날짜 포함)**
- [1차] **2022-04-21**(David Appelman): 2016년 이후 UZR의 Range 성분을 Statcast Fielding Runs Prevented(OAA의 득점 환산값)로 교체했다. UZR의 외야 송구와 병살 성분은 그대로 뒀다. 대부분 선수는 ±1 WAR 안에서 바뀌었다. 2016–21년 중 1승 넘게 바뀐 시즌은 49개, 3승 넘게 바뀐 선수는 14명이다. 4/23 보정: WAR용 RAA를 **포지션별·시즌별로 0에 맞춘다** — [A FanGraphs WAR Fielding Update](https://blogs.fangraphs.com/a-fangraphs-war-fielding-update)
- [1차] **2024-04-05**(Appelman): "UZR에서 Statcast 동등 지표 일체로의 이전을 완료"했다. 바뀐 내용: UZR ARM → FRV arm 성분, DRS 도루저지 → FRV 포수 송구 성분, 포수 블로킹(FRV) 추가, UBR+wGDP → Statcast 주루(XBR), UZR 병살 득점 제거. 2016년까지 소급하며, 대부분 선수는 2016–23 합계가 ±1 WAR 안이다(Molina +3.0, Betts −3.0). UZR 자체는 2025 시즌 말까지 계속 계산한다. 프레이밍은 Statcast가 아니라 Jared Cross 지표를 쓴다(댓글). 투수 WAR는 FIP 기반을 유지한다 — [2024 FanGraphs WAR Update](https://blogs.fangraphs.com/2024-fangraphs-war-update)
- [2차] FanGraphs는 2002–2015년에 UZR, 그 이전에 Total Zone을 쓴다(2012년 글 기준) — [FanGraphs, fWAR, rWAR, and WARP](https://library.fangraphs.com/war/differences-fwar-rwar)
- [2차] 2025·2026년 FanGraphs WAR 방법론 공지는 검색으로 찾지 못했다 — [검색 결과 요약; 최신 공지는 2024 업데이트](https://blogs.fangraphs.com/2024-fangraphs-war-update/)

**스케일(분포 폭) 비교**
- [2차] Phil Birnbaum(2021, 검색 요약, 원문은 503으로 확인 실패): 팀 수비 표준편차는 OAA 약 18점, UZR 약 25점, DRS 약 35점(같은 글에 2003–2019 DRS 41점이라는 수치도 있음)이다. 이론적 기대치는 약 23점이며, "DRS를 23점에 맞추려면 평균 쪽으로 약 1/3 회귀해야 한다"고 했다 — [Birnbaum, DRS team fielding seems overinflated](http://blog.philbirnbaum.com/2021/07/drs-team-fielding-seems-overinflated.html)
- [2차] 외야수 1,000이닝당 표준편차(2016/2017): UZR RngR 약 8/6, DRS(송구 제외) 11/12, OAA 9~10. OAA의 연도 간 신뢰도가 UZR Range보다 높았다(2016–17 공통 61명) — [FanGraphs, Statcast's OAA and UZR](https://blogs.fangraphs.com/statcasts-outs-above-average-and-uzr/)
- [1차] SIS(Alex Vigderman, **2026-06-04**): DRS와 FRV는 수렴하는 중이다. 2018–25 비투수 8개 포지션 중 5개(63%)가 RMSE와 상관 모두에서 수렴했지만, 성분별로는 29%만 수렴했다. 스케일 차이 사례: Matt Chapman 첫 풀시즌 DRS 22 / FRV 6, Bobby Witt Jr. 2025 DRS 3 / FRV 20. **FRV는 외야수를 한 풀로 비교**해 중견수가 코너보다 높게 나오고, **DRS는 포지션마다 따로 중심화**한다. DRS에만 있는 성분(GFP/DM, 도루 억지)이 있다 — [SIS, DRS & FRV Inching Closer](https://www.sportsinfosolutions.com/?p=9952)
- [2차] BP: 2016–22 수비수 순위 일관성(Spearman)은 OAA가 대체로 가장 높지만, 3B·SS는 DRS가 나았다 — [BP, All the Range: An Update to Infield RDA](https://www.baseballprospectus.com/news/article/99395/all-the-range-an-update-to-infield-rda/)

**신뢰도·회귀**
- [1차] John Dewan(2012-02-27): DRS 짝수·홀수 해 상관 .59(양쪽 667이닝 이상). 비교 대상은 타율 .56, ERA .51, OPS .69, 홈런 .83. 댓글에서 Tango는 하나만 고르지 말고 시스템을 약 2:1로 가중 평균하라고 했다 — [Bill James Online](https://www.billjamesonline.com/how_well_do_advanced_defensive_statistics_correlate/pg-5-F_All-y/)
- [2차] FanGraphs(검색 요약): UZR의 연도 간 상관은 포지션에 따라 약 .5, OPS는 약 .7이다. "OPS 1년 ≈ UZR 1.5~2년"이고, Lichtman은 3년치를 권했다 — [FanGraphs UZR Primer](https://blogs.fangraphs.com/the-fangraphs-uzr-primer), [THT, How reliable is UZR?](https://tht.fangraphs.com/tht-live/how-reliable-is-uzr/)

**참고: bbref 통산 dWAR (포지션 보정 포함)**
- [1차] Ozzie Smith 44.2, Belanger 39.5, B. Robinson 39.1, Ripken 35.7, Tinker 34.3, **Aparicio 31.8**, Maranville 30.8, **Beltré 27.3**, **Reese 25.6**, A. Jones 24.4, Mazeroski 24.0 — [bbref Career dWAR Leaders](https://www.baseball-reference.com/leaders/WAR_def_career.shtml)

### Inferences
- [추론] **(a)의 핵심 원인은 통계적 감쇠다.** TZ 근사값 x로 FRV y를 OLS 회귀해 ŷ = a + b·x를 쓰면 예측값 분산은 r²·Var(y)가 된다. r이 0.5~0.7이면 예측된 수비 점수의 폭은 FRV 폭의 50~70%로 줄어든다. 게다가 FRV 자체가 DRS보다 좁다(Chapman 22 vs 6, 팀 SD OAA 18 vs DRS 35). bbref 스케일과 비교하면 이중으로 축소되는 셈이다. 엘리트 수비수 15~27승 과소는 이 이중 축소와 크기가 맞는다.
- [추론] 보정 후보:
  - (i) 목표가 "bWAR 재현"이면 FRV가 아니라 **bbref Rfield 스케일**(TZ·DRS)에 맞춘다. 맞출 때는 OLS 예측 대신 **분산 일치(z-score 매칭, ŷ = μ_y + (σ_y/σ_x)(x−μ_x))**를 쓴다.
  - (ii) 목표가 "최선의 추정"이면 FRV 스케일을 유지하되, 이것이 bbref보다 보수적이라는 점을 문서화한다.
  - (iii) 다년 집계로 신뢰도를 올린 뒤 회귀량을 정한다. 통산에서 축소를 덜 하는 현재 `06_total_zone.sql`의 통산 배율 방식이 이 방향이다.
- [추론] FRV를 2016+에 그대로 쓸 때: FRV는 외야를 한 풀로 비교하므로, 포지션별로 0에 맞추지 않으면 CF는 (+FRV 풀 이점) + (+2.5 포지션 보정)으로 **이중 가산**되고 코너는 이중 감산된다. FanGraphs가 2022년에 "RAA를 포지션별·시즌별로 0에 맞춘다"고 보정한 이유가 이것이다. 재구현에도 같은 중심화가 들어갔는지 확인할 것.
- [추론] TZ는 고정 run value(최근 시즌 기준)를 쓴다. 그래서 데드볼 시대 bbref 수비 득점은 그 시대 득점 환경 대비 다소 클 수 있다. 저득점 시대에는 runs-per-win이 작아 같은 수비 득점이 더 많은 승으로 바뀐다. 따라서 데드볼 수비수의 bWAR는 상대적으로 큰 쪽으로 기운다.

### Gaps
- bbref가 DRS·TZ에 회귀·축소를 실제로 적용하는지: 방법론 페이지에 서술이 없어 "적용 안 함"으로 읽히지만 명시적 확인은 아니다.
- 1871–1952 TZ의 정확한 추정식(PO·A·E·투수 성향 등 어떤 합계를 어떻게 쓰는지): bbref와 THT 공개 문서에서 찾지 못했다.
- 선수 단위 시즌별 표준편차(포지션별 TZ vs DRS vs FRV)를 같은 표본으로 비교한 1차 연구는 찾지 못했다(OF 2016–17 비교만 있음).
- OAA·FRV의 공식 연도 간 상관값: Savant 문서에서 확인하지 못했다.
- Birnbaum 원문 수치: 서버 503으로 직접 확인하지 못했다(검색 요약 수치).

---

## 2. 시대별 포지션 보정 (bbref 연도별 표, FanGraphs 상수, 도출 방법)

### Takeaway
bbref는 **연도별로 달라지는 포지션 보정표**(1871–현재)를 쓴다. 데드볼 시대에는 CF가 −4(1,350이닝당), 1B가 −5, 3B가 +5, SS가 +10, 19세기에는 CF −8, 1B 0이다. 시대 상수인 FanGraphs 값(CF +2.5, 1B −12.5)과 가장 크게 어긋나는 것이 바로 **데드볼 외야수 과대 (c)** 와 맞는 방향이다.

### Cited Findings
- [1차] bbref 현행(1,350이닝당): C +9, SS +7, 2B +3, CF +2.5, 3B +2, RF −7, LF −7, 1B −9.5, DH −15. 리그 포지션 득점 합을 0으로 다시 맞추고, 남는 몫은 비DH 선수에게 **타석 비례**로 배분한다(2017년 5월 경기 수 → 타석 기준으로 변경). 투수 포지션 보정(runs_p)은 "투수 전체가 야수로서 합계 0 WAR가 되도록" 정한다 — [bbref Position Player WAR](https://www.baseball-reference.com/about/war_explained_position.shtml)
- [1차] bbref 연도별 표(발췌, 1,350이닝당, 열 순서 P/C/1B/2B/3B/SS/LF/CF/RF/DH) — [bbref Position Player WAR](https://www.baseball-reference.com/about/war_explained_position.shtml)

| 연도 | P | C | 1B | 2B | 3B | SS | LF | CF | RF | DH |
|---|---|---|---|---|---|---|---|---|---|---|
| 1871 | 12.9 | 10 | 0 | 3 | 5 | 10 | −10 | −8 | −10 | −15 |
| 1876 | 10.1 | 10 | 0 | 2.5 | 5 | 10 | −10 | −8 | −10 | −15 |
| 1890 | 44.8 | 10 | 0 | 3 | 5 | 10 | −9.5 | −8 | −9 | −15 |
| 1893 | 42.0 | 10 | 0 | 3 | 5 | 10 | −10 | −8 | −9 | −15 |
| 1900 | 45.0 | 10 | −2.5 | 1.5 | 5 | 10 | −8.5 | −6 | −8.5 | −15 |
| 1905–1915 | 42~45 | 10 | −5 | 0 | 5 | 10 | −8 | −4 | −8 | −15 |
| 1920 | 46.6 | 7 | −6 | 3 | 5 | 10 | −7.5 | −4 | −7.5 | −15 |
| 1925 | 62.1 | 5 | −7 | 5 | 5 | 10 | −7 | −4 | −7 | −15 |
| 1930 | 63.2 | 5 | −7 | 5 | 4 | 10 | −7 | −3 | −7 | −15 |
| 1940 | 66.2 | 5 | −7 | 6 | 1.5 | 10 | −7 | −1.5 | −7 | −15 |
| 1945–1950 | 53~69 | 5 | −7 | 7 | 0 | 10 | −7 | −1 | −7 | −15 |
| 1955 | 59.4 | 6.5 | −7.5 | 5.5 | 0.5 | 9 | −7 | −1 | −7 | −15 |
| 1960–1965 | 66~70 | 8.5 | −9 | 4.5→4 | 3 | 9 | −8 | −1 | −7 | −15 |
| 1970–1975 | 66~72 | 9 | −9 | 4 | 3 | 9 | −8→−7.5 | −1 | −7 | −15 |
| 1980 | 66.7 | 9 | −9.5 | 4 | 2 | 9 | −7 | −1 | −7 | −15 |
| 1985 | 67.7 | 8.5 | −9.5 | 4 | 1 | 8.5 | −7 | 0 | −7 | −15 |
| 1990 | 78.9 | 8.5 | −9.5 | 3 | 1 | 8.5 | −7 | 1.5 | −7 | −15 |
| 1995 | 79.1 | 8.5 | −9.5 | 3 | 1.5 | 8.5 | −7 | 2.5 | −7 | −15 |
| 2000 | 90.3 | 8.5 | −9.5 | 3 | 2 | 8 | −7 | 2.5 | −7 | −15 |
| 2005–2017 | 80~91 | 9 | −9.5 | 3 | 2 | 7 | −7 | 2.5 | −7 | −15 |

- [1차] bbref 설명: 포지션 가치는 시대에 따라 이동한다. 예로 "1900년대 초 1루수는 오늘날보다 수비를 더 잘해야 했다"고 든다 — [bbref Position Player WAR](https://www.baseball-reference.com/about/war_explained_position.shtml)
- [1차] FanGraphs(1,458이닝 = 162경기당): C +12.5, 1B −12.5, 2B +2.5, SS +7.5, 3B +2.5, LF −7.5, CF +2.5, RF −7.5, DH −17.5. "약 10년 전 **포지션을 옮긴 선수들의 성적**으로 계산한 값"이고, "경기가 바뀌면서 값도 바뀌었으니 확정 규칙이 아니라 가이드로 쓰라"고 한다. 선수가 포지션에 무작위로 배치되지 않는다는 편향(좌투수 유격수 부재 등)을 인정하며, DH는 "너무 음수일 수 있고" C는 "조금 클 수 있다"고 적었다 — [FanGraphs Library, Positional Adjustment](https://library.fangraphs.com/misc/war/positional-adjustment/)
- [1차] FanGraphs 공식: 포지션 보정 = ((수비이닝/9)/162) × 포지션 값 — [FanGraphs WAR for Position Players](https://library.fangraphs.com/war/war-position-players/)
- [2차] Wendy Thurm(2015): 포지션별 공격력 서열(1B·LF·RF가 상위)은 지난 한 세기 동안 거의 같았다 — [SABR 재게재](https://sabr.org/latest/thurm-an-unchanging-truth-positional-offense-throughout-history/)

### Inferences
- [추론] bbref 값을 162경기(1,458이닝) 기준으로 바꾼 뒤(×1.08) 사용자 상수(FanGraphs 값)를 빼면, 사용자 값이 bbref보다 **후한 정도**(162경기당 득점)는 아래와 같다.
  - **데드볼(1905–1915)**: CF +6.8, 2B +2.5, C +1.7, LF/RF +1.1, 3B −2.9, SS −3.3, **1B −7.1**
  - **19세기(1871–1893)**: **CF +11.1**, LF/RF +3.3, C +1.7, 2B −0.7, 3B −2.9, SS −3.3, **1B −12.5**
  - 예: 데드볼 CF 1,000경기 ≈ 42점. 데드볼 RPW(약 9 안팎)로 나누면 ≈ 4.5~5승. **CF 2,500경기면 약 11~12승**이다. Speaker·Cobb의 +26승 중 상당 부분이 시대 상수 포지션 보정으로 설명될 가능성이 크다.
  - 반대로 19세기·데드볼 1루수(Anson, Brouthers, Connor 등)와 유격수·3루수는 사용자 체계에서 과소 평가되고 있을 것이다.
- [추론] 단, bbref는 리그 합을 0으로 다시 맞춘다. 그래서 절대값보다 **포지션 간 차이**가 중요하고, bbref 표를 그대로 이식할 때도 리그-시즌 단위 재중심화(타석 비례 배분)를 함께 구현해야 일치한다.
- [추론] 보정 후보: bbref 연도별 표(1871–2017; 2018+는 2017 값 유지로 추정)를 시즌별 조회표로 넣고, 단위를 1,350이닝으로 맞춘다. 구현 자체는 단순하고(파이프라인에 표 하나 추가) 효과는 크다.

### Gaps
- bbref 연도별 값을 어떻게 도출했는지(Sean Smith/Tango의 시대별 포지션 이동 분석 등): 페이지에 근거가 없다. 2018년 이후 값이 표에 없다(2017이 마지막 행).
- Tango의 원래 도출 글(position-switch 방법, 원래 수치)을 tangotiger 사이트에서 찾지 못했다.
- 시대별 포지션 보정을 독립적으로 추정한 학술 연구(JQAS 등): 찾지 못했다.

---

## 3. 팀 수비의 투수·야수 배분 (bbref 수비 보정, FanGraphs FIP, BP DRA)

### Takeaway
bbref는 **팀 수비 runs saved 전체를 투수의 BIP 점유율대로 투수 실점에서 뺀다**. 팀 DRS 분포가 OAA의 약 2배로 넓다는 지적을 고려하면, bbref는 좋은 수비 팀 투수에게서 많은 몫을 덜어 간다. 사용자 체계의 팀 수비가 FRV 회귀로 좁아져 있으면 덜어 내는 몫이 작아지고, 투수가 과대 평가된다(편향 (b), r≈0.5와 일치). FanGraphs는 FIP로 이 문제를 피하고, BP DRA는 혼합모형으로 수비 기여를 사건 단위로 나눈다.

### Cited Findings
- [1차] bbref 공식: **xRA_def = (BIP_pitcher / BIP_team) × TeamDefensiveRunsSaved**. 팀 수비 데이터는 2003년 이후 BIS Runs Saved, 이전은 Total Zone이다. 최종식은 xRA_final = PPF_custom × (xRA − xRA_def + xRA_sprp_adj)이고, 입력은 비자책 포함 **전체 실점**이다 — [bbref Pitcher WAR](https://www.baseball-reference.com/about/war_explained_pitch.shtml)
- [1차] bbref 선발/불펜 보정(xRA_sprp): 최근 0.1125점/경기, 1960–1973 0.0583점/경기, 1960년 이전 없음 — [bbref Pitcher WAR](https://www.baseball-reference.com/about/war_explained_pitch.shtml)
- [1차] bbref는 상대 타선 강도를 반영한다(RA9opp). 2020 업데이트 사례: Mathewson 1907년 WAR가 7.7→8.6으로 올랐다(상대 평균 3.55 R/9 vs 리그 3.36). 개정 DRS가 투수에 미친 영향은 야수보다 훨씬 작다(Ryu 2019 실점 기대치 6.2점 조정, −0.3 WAR) — [Jaffe, FanGraphs 2020-03-26](https://blogs.fangraphs.com/jaws-and-the-2020-bwar-update-part-3/)
- [1차] FanGraphs 투수 WAR: ifFIP = (13·HR + 3·(BB+HBP) − 2·(K+IFFB))/IP + 상수. FIPR9 = ifFIP + (lgRA9 − lgERA)로 RA9 스케일로 옮기고, FIP 전용 구장 계수로 나눈다 — [FanGraphs, Calculating WAR for Pitchers](https://library.fangraphs.com/war/calculating-war-pitchers/)
- [2차] 비판 1 (커뮤니티, 2021-08-10): bbref 수비 보정은 "팀 투수 전원에게 수비가 균일하다"고 가정한다. 2018 Nola: 필리스 팀 DRS −93, ERA 2.37 → **bWAR 10.2**, FIP 3.01 → fWAR 5.5. 대안으로 OAA 기반 FRP로 RA9def를 대체하면 2019–21 Buehler +2.5, Wheeler −2.6이다. 다저스는 DRS 2위였지만 FRP는 15위였다. 이 글은 bbref 방식을 "팀 DRS/팀 이닝×9"로 묘사해 bbref 공식 페이지의 BIP 점유율 공식과 표현이 다르다 — [FanGraphs Community](https://community.fangraphs.com/fixing-baseball-references-defensive-adjustment-for-pitcher-war/)
- [2차] 비판 2: Posnanski는 좋은 성적과 나쁜 팀 수비 보정을 동시에 받아 이중 계산이 될 수 있다고 지적했다(Nola 사례) — [Joe Posnanski, Burnes Baby Burnes](https://www.joeposnanski.com/p/burnes-baby-burnes)
- [2차] 팀 DRS 표준편차(약 35)는 OAA(약 18)·UZR(약 25)·이론치(약 23)보다 크다 → 약 1/3 회귀 권고 — [Birnbaum 2021](http://blog.philbirnbaum.com/2021/07/drs-team-fielding-seems-overinflated.html)
- [1차] BP DRA(2015-04-29, Jonathan Judge 외): 선형 혼합모형(lme4)으로 투수·타자·포수·심판·구장을 랜덤 효과로 넣고, 수비는 **해당 시즌 FRAA를 수비수가 관여한 사건 수로 나눠 사건마다** 적용한다. 2단계에서 MARS로 RE24/PA를 예측한다. "어느 한 참여자, 특히 투수에게 잔차 전부를 지우지 않는다"는 것이 원칙이다. 투수 성과 분산 설명력은 DRA 약 72%, FIP 약 50%다. 이 DRA가 BP 투수 WARP의 기반이다(이전 FRA를 대체) — [BP, DRA: An In-Depth Discussion](https://www.baseballprospectus.com/news/article/26196/prospectus-feature-dra-an-in-depth-discussion/)
- [1차] Kahan(2025, *Journal of Sports Analytics* 11, DOI 10.1177/22150218251349133): MLB에서 **실점 분산 중 수비가 설명하는 몫이 최근 30년간 꾸준히 줄었고**, FIP가 설명하는 몫은 늘었다. 개인 WAR 평가에 함의가 있다(초록 기준. 본문은 403으로 확인하지 못함) — [Kahan 2025 초록 레코드](https://lida.sport-iat.de/twm/Record/4094965?lng=en)

### Inferences
- [추론] 편향 (b)의 메커니즘: 투수 실점 보정량 = BIP 점유율 × 팀 수비 득점이다. 그런데 사용자 팀 수비 득점(특히 2016년 이전 TZ 근사)은 bbref보다 좁다(1절). 그래서 좋은 수비 팀 투수는 bbref보다 **덜 차감**되고, 나쁜 수비 팀 투수는 **덜 가산**된다. 이 차이가 "bbref가 좋은 수비 팀 투수에서 3배 더 덜어 간다"는 관측과 맞는다. 팀 DRS SD 35 vs OAA 18 ≈ 2배이고, OLS 감쇠가 더해지면 3배 수준이 자연스럽다.
- [추론] 보정 후보:
  - (i) bWAR 재현이 목적이면, 투수 쪽 팀 수비 입력을 야수와 **같은 bbref 스케일**로 늘린다(1절 분산 일치). 야수 과소 (a)와 투수 과대 (b)가 동시에 줄어드는 하나의 수정이다.
  - (ii) 정확도가 목적이면, 팀 수비를 Birnbaum처럼 1/3 정도 회귀한 값으로 두고 **야수와 투수가 같은 값을 공유**하게 한다(리그 합이 보존됨).
  - (iii) 시대별로 수비 비중이 다르다는 점(Kahan)을 반영해, 수비 가중치를 시대 상수로 두지 않는 방안도 있다.
- [추론] 야수에게 준 수비 득점과 투수에게서 뺀 수비 득점이 **팀 단위로 같은 숫자**인지 확인할 것. 다르면 리그 합 WAR가 새고, 어느 한쪽이 체계적으로 과대해진다.

### Gaps
- bbref의 2016년 이후 팀 수비 입력이 여전히 DRS인지, 혹은 Statcast로 바뀌었는지: 공식 페이지는 DRS(2003+)만 언급한다.
- bWAR–fWAR 투수 차이를 팀 수비로 회귀한 정량 연구: 사례표 수준만 있고 통계 분석은 찾지 못했다.
- BP WARP의 투수 대체 수준과 PBP 이전 시즌 처리: DRA 글에 없다. 현행 BP 방법론 페이지는 확인하지 못했다.
- BP DRC+ 방법론: 이번 조사에서 1차 자료를 확보하지 못했다.

---

## 4. 불펜 레버리지 (gmLI·pLI, 체이닝, 불펜 대체 수준, 시즌 합계로 추정하기)

### Takeaway
bbref와 FanGraphs 모두 **(1 + 등판 시작 LI)/2** 배율을 불펜 투구에만 적용한다(체이닝 때문에 평균 쪽으로 절반 회귀). 다만 bbref는 **WAA에만**, FanGraphs는 **불펜 WAR 전체에** 곱한다. 세이브·GF로 gmLI를 추정하는 공개 회귀식은 찾지 못했다.

### Cited Findings
- [1차] bbref: **WAA_adj = WAA × (1.00 + LI_start)/2**, 불펜 이닝에만 적용한다. LI는 등판 시작 시점 값이다. 평균은 1.0, 마무리는 시즌 2.0에 근접하고, 패전 처리는 0.7 근처다. 1.00과 평균하는 이유는 bullpen chaining 반영이다. 최종식 WAR = WAR_rep + WAA + WAA_adj. 게임로그는 1918년 이후 모든 투수 등판을 포함한다 — [bbref Pitcher WAR](https://www.baseball-reference.com/about/war_explained_pitch.shtml)
- [1차] bbref v2.1(2012년 5월): 레버리지 보정을 불펜 투수에게만 적용하도록 변경 — [bbref WAR Explained](https://www.baseball-reference.com/about/war_explained.shtml)
- [1차] FanGraphs: **LI Multiplier = (1 + gmLI)/2**를 불펜의 "WAR"에 곱한다(선발 제외). "평균 레버리지를 평균 쪽으로 절반 회귀해 체이닝을 반영"한다는 설명이다. 대체 수준 = 0.03·(1 − GS/G) + 0.12·(GS/G)이고(순수 불펜 0.03, 순수 선발 0.12), 역할이 섞인 투수는 선발·불펜 WAR를 따로 계산해 더하라고 권한다 — [FanGraphs, Calculating WAR for Pitchers](https://library.fangraphs.com/war/calculating-war-pitchers/)
- [2차] gmLI = 등판 시점 평균 LI. 리그 불펜 평균은 약 1.12~1.13이고, gmLI는 감독 신뢰도의 대리 지표로 쓰인다 — [FanGraphs Fantasy, Looking at Leverage Index](https://fantasy.fangraphs.com/looking-at-leverage-index/), [FanGraphs, Do Managers Give Their Toughest Battles…](https://blogs.fangraphs.com/do-managers-give-their-toughest-battles-to-their-strongest-relievers)
- [2차] SV·GF·홀드로 gmLI를 예측하는 공개 회귀 모형은 검색에서 나오지 않았다 — [검색 결과 요약: Looking at Leverage Index 등](https://fantasy.fangraphs.com/looking-at-leverage-index/)

### Inferences
- [추론] FanGraphs 대체 수준 계수를 승률로 풀면, 9이닝(1경기)당 평균 대비 0.12승 아래인 **선발 대체 ≈ .380**, 0.03승 아래인 **불펜 대체 ≈ .470**이다. bbref는 이 차이를 대체 수준이 아니라 실점 기대치 보정(xRA_sprp 0.1125점/경기)으로 처리한다. 사용자 구현이 선발·불펜에 같은 대체 수준을 쓰면 불펜이 과대 평가된다.
- [추론] 적용 대상 차이: bbref는 WAA에만 배율을 곱하므로 대체 수준 몫은 레버리지로 늘지 않는다. FanGraphs는 대체 몫까지 곱한다. bWAR 재현이 목적이면 bbref 방식(WAA만)을 따라야 한다.
- [추론] 시즌 합계로 추정하는 방안: Retrosheet/bbref에서 실제 LI가 있는 시즌(1918+ 게임로그, 대략 1950년대 이후는 PBP가 충실함)으로 gmLI ≈ f(SV/구원등판, GF/구원등판, 구원 비율, 시대 더미)를 학습해, LI가 없는 시즌과 선수에 적용한다. 세이브는 1969년에 공식 기록이 됐고 그 이전 값은 소급 산출이라는 점(일반 지식, 이번에 출처 미확인)을 감안해 시대 더미를 넣는다. GF는 1871년부터 있어 SV보다 안정적인 대리 변수일 수 있다.
- [추론] 체이닝 절반 회귀 덕분에 LI 추정 오차의 영향도 절반으로 준다. 마무리(LI 약 1.8)를 1.5로 잘못 추정해도 배율은 1.4 vs 1.25다. 통산 불펜 WAA 20이면 약 3승 차이로, 리베라급 통산에는 의미 있는 크기다.

### Gaps
- bbref가 PBP 이전(1918년 이전 또는 PBP 결손) 불펜 레버리지를 어떻게 처리하는지: 페이지에 없다.
- FanGraphs gmLI의 시작 연도와 결손 시즌 처리: 확인하지 못했다.
- SV/GF → gmLI 공개 회귀 계수: 찾지 못했다. 직접 적합해야 한다.

---

## 5. 19세기·초기 시대 보정 (비자책점, 실책, 1893 투구거리, 짧은 시즌, 리그 수준, 니그로리그)

### Takeaway
bbref는 19세기에도 **전체 실점(RA9, 비자책 포함)을 상대 보정 평균(RA9opp)과 비교**하고, 팀 수비 보정(RA9def)은 1893년 기준 ±0.3 R/9 정도로 작다. 리그 수준은 **리그-시즌별로 다른 대체 수준 배수**로 반영한다(1884 UA는 0, FL·NA·AA는 낮음). 시대 흐름을 통째로 보정하는 timeline 조정은 하지 않는다. 니그로리그는 AL/NL과 같은 .294 대체 수준, 수비는 DRA÷1.75, 구장 보정은 없다.

### Cited Findings

**19세기 투수 (bbref 실례)**
- [1차] 1893 NL 투수 가치표(bbref): Nichols IP 425.0, RA9 4.70, RA9opp 6.47, RA9def 0.14, RAA 92, WAR 12.0. Young RA9 4.90 / RA9opp 6.48 / RA9def 0.06 → WAR 11.2. Rusie 482.0 IP, RA9def 0.22 → WAR 11.0. 상위 15명의 RA9def 범위는 −0.28~+0.34 R/9다. **RA9와 RA9opp 모두 비자책 포함 전체 실점 기준**이다 — [bbref 1893 NL Value Pitching](https://www.baseball-reference.com/leagues/NL/1893-value-pitching.shtml)
- [1차] bbref 투수 WAR 입력은 "자책·비자책 모두 포함한 전체 실점"이다. 별도의 비자책점 보정은 없고, 비자책점은 결국 팀 수비(TZ, 실책 포함) 보정으로만 간접 처리된다 — [bbref Pitcher WAR](https://www.baseball-reference.com/about/war_explained_pitch.shtml)
- [1차] bbref는 1960년 이전에 선발/불펜 보정이 없다. 1893 투구거리 변경에 대한 별도 보정은 방법론 페이지에 없다. 시즌별 리그 실점 환경과 구장 계수로 흡수된다 — [bbref Pitcher WAR](https://www.baseball-reference.com/about/war_explained_pitch.shtml)
- [1차] bbref는 사후 미세조정으로 리그 전체 WAA·WAR를 목표치와 비교해, 차이를 출전 시간 비례로 더하거나 빼 다시 계산한다 — [bbref Pitcher WAR](https://www.baseball-reference.com/about/war_explained_pitch.shtml)

**리그 수준 = 리그-시즌별 대체 수준 배수 (bbref)**
- [1차] 배수는 "162경기 시즌 20.5(154경기 시즌 19)를 중심으로 리그마다 약간 다르게" 정한다. 1884 UA는 "평균 선수 = 대체 수준"으로 보아 배수 0이다. 배수가 0에 가까운 경우는 "1차 대전 이전과 2차 대전 시즌"이 사실상 전부라고 한다. NL이 통합(integration)을 훨씬 빨리 해 1970년대까지 더 강한 리그였다고 본다 — [bbref Position Player WAR](https://www.baseball-reference.com/about/war_explained_position.shtml)
- [1차] bbref 리그-시즌별 대체 WAR 총량(발췌) — [bbref Position Player WAR](https://www.baseball-reference.com/about/war_explained_position.shtml)
  - NA: 1871 52, 1872 73, 1873 82, 1874 96, 1875 139
  - NL: 1876 105, 1877 73, 1880 137, 1884 185, 1890 219, 1891 224
  - AA: 1882 61, 1883 101, 1884 166, 1886 141, 1890 153, 1891 158 / UA 1884 **0** / PL 1890 152
  - 1901–03: NL 214~216 / AL 237~239
  - 1914–15: NL 227~228 / AL 277~279 / **FL 121~122**
  - 1946–48: NL 279~292 / AL 216~228 (통합 이후 NL 우위)
  - 1950: NL 279 / AL 228. 1961: 288/288. 1969: 400/400. 1977: 377/490. 1998: 487/513. 2013–2017: NL 475 / AL 525
  - 니그로리그: NNL 1920 106, 1921 138, 1927 133 / ECL 1923 55, 1928 38 / NN2 1933 58, 1946 69 / NAL 1937 52, 1941 20, 1944 21
- [1차] Tourtellotte(2017-04-27): FL에서 기존 메이저로 옮긴 선수는 잔류 선수 대비 타자 −1.47 WAR/600PA, 투수 −0.76 WAR/200IP였다. bbref 1915 리그 WAR는 NL 230.0 / FL 113.9(팀당 14.51 WAR 차). Davenport 척도(2016 NL = 1.0, IL = 0.802)로 FL ≈ 0.61(bbref 기준), 필자 방법 ≈ 0.3, 비선형을 감안하면 ≈ 0.65였다. "bWAR는 리그 수준에 따라 대체 수준을 조정한다", "1915 AL이 1915 NL보다 상당한 이점을 받는다" — [THT/FanGraphs, A Federal Case](https://tht.fangraphs.com/a-federal-case-measuring-the-federal-league-against-the-other-majors/)
- [1차] Gassko(2007-04-12): 연속 시즌 선수(26–29세로 제한해 노화를 통제)로 리그 난이도를 추정했다. UA(1884)와 FL(1914–15)이 역대 최약체지만 "그렇게 큰 차이는 아니다". AA는 1890–91에 하락했다. 1945 AL은 다소 약했다. 이 보정을 적용하면 Cobb RAR 1358 → 1104, Bonds 1109 → 1376, Anson −425점 이상 — [THT/FanGraphs, Measuring the Change in League Quality (Part Two)](https://tht.fangraphs.com/measuring-the-change-in-league-quality-part-two/)
- [2차] 과거 시도로 Dick Cramer(1980) 연구와 BP의 "for all time" 조정(WARP2·WARP3)이 있다(포럼 정리) — [BBTF Hall of Merit, Estimating League Quality](https://www.baseballthinkfactory.org/hall_of_merit/discussion/estimating_league_quality_part_1_the_concept/P133)

**니그로리그**
- [1차] bbref 니그로리그 데이터: 메이저로 인정한 리그는 NNL 1920–31, ECL 1923–28, ANL 1929, EWL 1932, NSL 1932, NN2 1933–48, NAL 1937–48이다. **"현재 OPS+, ERA+, WAR는 구장 계수를 포함하지 않는다"**(전 경기 중립 가정). 박스스코어가 있는 약 75% 경기만 선수 기록에 들어간다. 2021-06-15 확장 공개 후 2022-04-04, 2023-03-28, 2026-05-28에 갱신했다. 2024년 6월 SABR 위원회의 독립 흑인 구단 추가 권고는 "검토 중"이다 — [bbref Negro Leagues FAQ](https://www.baseball-reference.com/about/negro-leagues-data.shtml)
- [1차] 니그로리그 대체 수준은 같은 해 AL/NL과 같다(예: 1920 NNL = .294). 수비는 DRA÷1.75 — [bbref Position Player WAR](https://www.baseball-reference.com/about/war_explained_position.shtml)
- [2차] Seamheads는 독립 구단까지 포함하고 구장 보정을 한다는 2차 주장이 있다. 예: John Donaldson은 bbref 3.4 WAR(메이저 리그 경기만) vs Seamheads 12.7 WAR — [FanGraphs, Negro Leagues data on FanGraphs](https://blogs.fangraphs.com/negro-leagues-data-is-now-available-on-fangraphs), [블로그, weighted WAR Negro Leagues](https://saber-all-i-want.blogspot.com/2025/01/weighted-war-negro-leagues-and-catcher.html)

**득점-승리 환산의 시대 효과**
- [1차] bbref: "전형적인 Ruth 시즌은 1933년보다 1912년에 더 많은 승을 만든다"(저득점 시대에는 1점의 가치가 큼). v2.1은 선수 본인이 득점 환경을 바꾸는 효과까지 PythagenPat에 반영한다. 압도적인 타자는 추가 득점의 승리 환산이 체감하고, 압도적인 투수는 반대로 커진다 — [bbref Runs to Wins](https://www.baseball-reference.com/about/war_explained_runs_to_wins.shtml)

### Inferences
- [추론] 편향 (d)(19세기 투수 +14) 후보 원인:
  - ① 대체 수준의 투수 몫이 41%(bbref)가 아니라 43%(FanGraphs)인 경우(7절에서 계산 — 이닝이 많은 19세기 투수일수록 커진다).
  - ② 리그별 대체 배수를 bbref 표와 맞추지 않은 경우(NA·AA·UA·FL에서 대체 몫 과다).
  - ③ 상대 타선 보정(RA9opp)이 없는 경우.
  - ④ 팀 수비 보정 축소(3절). 19세기는 BIP가 많고 실책이 잦아 팀 수비 득점의 절대 크기가 크므로, 축소의 영향도 크다.
  - ⑤ 선수 본인 환경을 반영하는 RPW(v2.1)가 없는 경우. 이건 오히려 압도적 투수를 bbref보다 낮추는 쪽이라, 과대의 원인은 아니다.
  - bbref도 비자책을 따로 빼지 않으므로 "비자책점이 많은 시대" 자체는 RA9 기반에서 편향을 만들지 않는다. 편향은 그 비자책을 만든 팀 수비를 얼마나 덜어 내느냐에서 생긴다.
- [추론] **가장 직접적인 보정**: bbref 리그-시즌 대체 WAR 총량표를 목표값으로 삼아, 사용자 체계의 리그-시즌별 대체 몫 합계를 그 값에 맞춘다(bbref 자체가 "목표 총량에 맞춰 출전 시간 비례로 재배분"하는 방식이다). 1871–1948의 NA·AA·UA·PL·FL·니그로리그가 모두 이 표에 들어 있다.
- [추론] 니그로리그는 bbref와 맞추려면 구장 보정 없이(중립) 계산하는 것이 일치 조건이다. 현재 파이프라인이 "니그로리그 구장 계수 없음 → 중립"인 것은 bbref와 같은 선택이다.
- [추론] Cobb·Speaker 과대 (c)는 리그 수준으로는 설명되지 않는다. bbref는 1910년대 AL을 NL보다 강하게 봐 오히려 대체 몫을 더 준다. 주된 원인은 2절의 시대별 포지션 보정(CF −4)과 v2.1 개인 환경 RPW(압도적 타자의 득점→승 체감) 쪽일 가능성이 크다.

### Gaps
- bbref가 1893 투구거리 변경, 1870–80년대 규칙 변화(투구 방식, 볼 개수 등)를 따로 보정하는지: 문서에 없다(리그 평균에 흡수되는 것으로 추정).
- 짧은 시즌(NA 등)의 RPW·대체 수준 스케일링 공식: "154경기 = 19" 외의 명시가 없다.
- MLB가 2024년 공식 기록에 편입한 이후 니그로리그의 리그 수준(MLE) 추정치: MLB.com 동등성 기사는 확인하지 못했다. 공개된 정량 리그 수준 추정은 이번 조사에서 확보하지 못했다.
- Gassko 그래프의 리그별 수치: 이미지라 수치를 추출하지 못했다.

---

## 6. 구장 보정 (bbref 다년 계수, FanGraphs, Statcast, 구장 데이터 없는 시대)

### Takeaway
bbref는 **3년 평균** 득점 기반 계수(타자 BPF·투수 PPF 분리, TotalBaseball 방식, 1957년 이후 27아웃당)를 쓰고, 투수는 1918년 이후 게임로그로 **실제 등판 구장 맞춤 계수**를 쓴다. FanGraphs는 **5년 회귀** 계수(성분별·좌우별 제공, 보정에는 일반 계수, 투수는 FIP 계수)를 쓴다. Statcast는 3년 롤링·좌우 통제·타구 유형별이다. 니그로리그는 bbref도 중립이다.

### Cited Findings
- [1차] bbref: 모든 연도에 3년 평균을 기본으로 쓴다(당해 시즌은 사실상 2년). 구장을 옮긴 팀은 3년 → 2년 → 1년 규칙을 따른다. 초기값 = 홈 경기당 득실 / 원정 경기당 득실. IPC = (18.5 − 홈승/홈경기)/(18.5 − 원정패/원정경기). OPC = 팀수/(팀수 − 1 + 팀 Run Factor). BPF = (SF + SF1)/[2 × (1 + (TPR−1)/(NT−1))], PPF는 TBR로 같은 식을 쓰고 반복 계산한다. 인터리그 경기는 제외한다. **1900년 이전은 OPC 수정식**을 쓴다(1884 시카고 Lake Front Park 홈런 계수 약 5 같은 극단값 때문). 소표본 회귀는 언급이 없다 — [bbref Park Adjustments](https://www.baseball-reference.com/about/parkadjust.shtml)
- [1차] bbref 투수: PPF_custom은 게임로그로 투수가 실제 던진 구장을 반영한다. 게임로그 이전 시즌은 팀 구장 계수를 쓴다. 모두 3년 평균이며, 맞춤 계수는 보통 팀 계수와 1포인트 안쪽 차이다 — [bbref Pitcher WAR](https://www.baseball-reference.com/about/war_explained_pitch.shtml)
- [1차] FanGraphs: "5-year regressed park factors". 좌우별 계수가 있지만 보정에는 일반 계수를 쓴다. 표시값은 절반(홈 경기가 절반이라는 가정) 적용이다(105 ≈ 홈 득점 10% 증가). 가산 방식이다. 2010년 글 기준 — [FanGraphs Library, Park Factors](https://library.fangraphs.com/principles/park-factors/)
- [1차] FanGraphs 투수: pFIPR9 = FIPR9 / (PF/100), PF는 FIP 성분 전용 계수 — [FanGraphs, Calculating WAR for Pitchers](https://library.fangraphs.com/war/calculating-war-pitchers/)
- [2차] Statcast 구장 계수: 3년 롤링(예: "2019" = 2017–19). 타자·투수별로 **좌우를 통제**해 해당 구장 빈도를 다른 구장과 비교한다. 타구는 같은 범주끼리 비교한다. 단년 계수는 잡음이 커 3년 롤링을 권장한다 — [Baseball Savant Statcast Park Factors](https://baseballsavant.mlb.com/leaderboard/statcast-park-factors), [MLB.com, A new way to dissect park factors](https://www.mlb.com/news/park-factors-measured-by-statcast)
- [1차] bbref 니그로리그: WAR에 구장 계수 없음(중립 가정) — [bbref Negro Leagues FAQ](https://www.baseball-reference.com/about/negro-leagues-data.shtml)
- [2차] arXiv(2025): 선수 구성 차이를 보정한 홈런 구장 효과 연구가 있다(제목만 확인) — [arXiv 2506.22350](https://arxiv.org/pdf/2506.22350)

### Inferences
- [추론] Lahman Teams.csv에는 BPF·PPF(bbref/TotalBaseball 계열)가 이미 있다. bbref와 맞추려면 이 값을 쓰는 것이 가장 가깝다(다년 평균 규칙이 같은 계열). 다만 투수의 등판 구장 맞춤 계수(1918+)는 시즌 합계로 재현할 수 없다. bbref 설명대로 차이는 보통 1포인트 이내라 영향이 작다.
- [추론] 구장 데이터가 없는 리그·시대(니그로리그, 초기 단명 구단)는 중립(100)이 bbref와 일치하는 선택이다. 회귀를 원하면 FanGraphs처럼 다년 평균 후 평균 쪽으로 축소하는 방안이 있지만, bbref 재현과는 멀어진다.
- [추론] Statcast 좌우·타구 유형별 계수는 2015+ 전용이라 1871–2025 통일 체계에는 맞지 않는다. 쓴다면 Savant 기반 지표(xwOBA 등) 보정에만 한정하는 것이 일관적이다.

### Gaps
- FanGraphs 5년 계수의 회귀량과 단기 구장 처리: 연결된 세부 방법 페이지를 확인하지 못했다.
- Statcast 구장 계수의 정확한 공식과 좌우 보정 방식: 공개 문서를 찾지 못했다.
- 19세기 극단 구장(예: Lake Front Park 1884)에서 bbref 수정 OPC 공식의 정확한 형태: 페이지에 공식 전문이 없다.

---

## 7. 대체 수준·득점-승리 환산(RPW)·투수 타격 포함 여부

### Takeaway
두 사이트 모두 **.294 승률, 시즌 1,000 WAR**를 쓰지만 배분이 다르다. **bbref는 야수 59% / 투수 41%**, **FanGraphs는 야수 57% / 투수 43%**다. bbref RPW는 PythagenPat 기반이고 선수 본인 효과까지 넣은 정확 계산이며(v2.1), FanGraphs는 리그 공식 RPW와 투수별 dRPW를 쓴다. bbref 통산 WAR에는 투수 타격이 들어가며, 투수 포지션 보정이 "투수 전체의 타격 WAR 합 = 0"이 되도록 정해진다.

### Cited Findings
- [1차] bbref: 대체 수준 .294(2013년 3월 v2.2에서 .320 → .294, FanGraphs와 맞춤, 소급 적용). MLB 1,000 WAR = 30 × 162 × (.500 − .294). **투수 41%, 야수 59%**. 타격 대체 = 600타석당 20.5점(154경기 시즌은 19). 투수 대체: RpO_rep = 리그 아웃당 실점 × (20.5 − 1.8)/100, runs_above_rep = runs_above_avg + RpO_rep × 아웃 — [bbref Position Player WAR](https://www.baseball-reference.com/about/war_explained_position.shtml), [bbref WAR Explained](https://www.baseball-reference.com/about/war_explained.shtml)
- [1차] FanGraphs(**2013-03-28**, Appelman): "2,430경기 시즌당 정확히 1,000 WAR", **타자 57% / 투수 43%**. 리그별로 타자 RAA를 0에 맞춘다. 투수 FIP에 내야 뜬공 포함 — [FanGraphs, WAR Changes and Updates](https://blogs.fangraphs.com/war-changes-and-updates/)
- [1차] FanGraphs 야수: 대체 득점 = (570 × (MLB경기/2,430)) × (RPW/lgPA) × PA. **RPW = 9 × (MLB 득점/MLB 이닝) × 1.5 + 3**(보통 9~10). 리그 보정 = −(lgBatting + lgBsR + lgFielding + lgPos)/lgPA × PA(선수-시즌당 0~5점). wSB의 runSB = 0.2, runCS = 2 × RunsPerOut + 0.075 — [FanGraphs, WAR for Position Players](https://library.fangraphs.com/war/war-position-players/)
- [1차] FanGraphs 투수: dRPW = ((18 − IP/G) × 리그FIPR9 + (IP/G) × pFIPR9)/18 + 2) × 1.5(투수마다 계산). 리그 투수 WAR 합 = 430이 되도록 WARIP 보정을 한다(2016년 −0.000682902, 보통 −0.0007~−0.0012) — [FanGraphs, Calculating WAR for Pitchers](https://library.fangraphs.com/war/calculating-war-pitchers/)
- [1차] bbref RPW: 경험칙은 약 10점 = 1승. v1.0은 Runs/Win = 2 × (리그 경기당 득점)^.715. v2.1(현행)은 PythagenPat를 직접 쓰며, 지수 x = (양 팀 경기당 득점)^.285에 선수 본인 득실 효과를 넣는다(Halladay 2011: x ≈ 1.698, 승률 ≈ .735, 9.22 WAR). 야수는 공격 득점을 팀 득점에 더하고 수비 득점을 팀 실점에서 빼서 양쪽에 반영한다 — [bbref Runs to Wins](https://www.baseball-reference.com/about/war_explained_runs_to_wins.shtml)
- [1차] bbref 투수 타격: "투수 포지션 보정은 투수 전체가 야수로서 합계 0 WAR가 되도록 설정한다". runs_p(1,350이닝당)는 1871 12.9, 1893 42.0, 1925 62.1, 1950 69.4, 2000 90.3, 2017 91.2로 시대에 따라 크게 늘었다 — [bbref Position Player WAR](https://www.baseball-reference.com/about/war_explained_position.shtml)
- [1차] bbref 기타: 인터리그는 DH 유무에 따라 0.2점을 가감한다. 시즌 중 평균은 최근 365일 기준이다 — [bbref Pitcher WAR](https://www.baseball-reference.com/about/war_explained_pitch.shtml)
- [2차] BP WARP의 대체 수준 정의(과거판): "평균적인 AAA 콜업". 전원 대체 수준 팀은 162경기 중 약 20~25승 — [BR Bullpen, WARP](https://www.baseball-reference.com/bullpen/WARP) (현행 BP 정의는 미확인)
- [1차] Doane(arXiv, **2026-10-29**) "Comparing wins above replacement across baseball history": Retrosheet PBP 기반 iWAR를 제안했다. 1,471 팀-시즌(79년)에서 팀 승수 재구성 MAE(162경기당)는 iWAR-RA 3.695, bWAR 4.724, fWAR 4.744였다. 118년 bWAR 비교에서는 이점이 작아지고, 현대에는 역전되기도 했다. PythagenPat가 모든 WAR 합보다 팀 성적을 잘 재구성했다 — [arXiv 2610.39088](https://arxiv.org/abs/2610.39088)

### Inferences
- [추론] **배분 비율 영향 계산**: 투수 몫 43% vs 41%면 리그 투수 대체 WAR가 시즌당 430 vs 410, 20 WAR 차이다. 2,430경기 × 9이닝 × 2 ≈ 43,740이닝에 나누면 **이닝당 약 +0.00046 WAR**다.
  - 통산 3,000이닝 ≈ +1.4승, 5,000이닝 ≈ +2.3승, Cy Young급 7,356이닝 ≈ +3.4승
  - 야수 쪽은 같은 크기만큼 줄어든다
  - 사용자가 FanGraphs 57/43을 쓰고 있다면 투수 과대 (b)와 (d)의 일부(통산 1~3승)를 설명한다. bWAR 재현이 목적이면 **59/41로 바꾸는 것이 가장 쉬운 보정**이다.
- [추론] RPW 방식 차이: 리그 평균 RPW만 쓰면 압도적인 타자(Cobb, Ruth 등 저득점 시대 스타)가 bbref보다 높게 나온다. bbref v2.1은 본인 득점이 환경을 올려 1점당 승리가 줄어드는 효과를 넣기 때문이다. 압도적 투수는 반대다. 편향 (c)에 기여할 수 있다. 선수-시즌별 PythagenPat를 넣으면 시즌 합계만으로도 구현할 수 있다(필요한 값은 리그 아웃당 득점과 선수의 순득점).
- [추론] 투수 타격: bbref 재현이 목적이면 투수의 타격 WAR를 runs_p 보정 후 통산에 더한다(리그 투수 전체 합 0). runs_p가 시대별로 10~91점까지 변하므로 상수로 두면 안 된다. 투수 타격을 빼고 있다면 Ruth·Ferrell 같은 '잘 치는 투수'는 bbref보다 낮고, 타격이 아주 약한 현대 투수는 bbref보다 약간 높게 나온다.
- [추론] 2023–2026 방법론 변경 연표(이 문서 인용 기준):
  - **2024-04-05** FanGraphs: Statcast 수비·주루 일체로 전환(2016+ 소급)
  - **2025 시즌 말** FanGraphs: UZR 계산 종료 예정
  - **2026-05-28** bbref: 니그로리그 데이터 갱신(WAR 방법 변경 여부는 미기재)
  - **2026-06-04** SIS: DRS–FRV 수렴 연구
  - **2026-10-29** arXiv: iWAR 비교 연구
  - bbref WAR 방법론 자체의 2023–2026 공지는 확인되지 않음

### Gaps
- FanGraphs 통산 WAR에 투수 타격을 넣는지, 넣는다면 어떤 기준선으로 보는지: 1차 자료를 찾지 못했다.
- bbref의 시대별 실제 RPW 값(데드볼·1930·2000 대표값): 페이지에 2011 예시만 있다.
- BP WARP 현행 대체 수준과 야수/투수 배분: 확인하지 못했다.
- bbref 리그-시즌 대체 총량이 내부적으로 어떤 배수(20.5 기준 몇)에 해당하는지: 표의 총량만 있고 배수는 없다. 경기 수로 역산해야 한다.
