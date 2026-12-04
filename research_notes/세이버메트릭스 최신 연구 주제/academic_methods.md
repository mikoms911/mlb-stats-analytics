# 최신 학술·통계 야구 연구 (2023–2026): 2023 규칙 변경 평가와 시대 비교 방법론

> 조사일 2026-12-01. 각 항목 끝의 **[재현: …]** 표시는 사용자의 데이터
> (Lahman 1871–2025 시즌 합계: Batting·Pitching·Fielding·Teams·Appearances·People(생년월일·bats/throws)·HallOfFame·AwardsSharePlayers·포스트시즌,
> + Baseball Savant 시즌 리더보드 2015–2025: xwOBA·타구 속도·배럴·스프린트 스피드·OAA·FRV)로 재현할 수 있는지를 뜻한다.
> **[배경]**은 2023년 이전 연구로, 맥락 설명용으로만 넣었다.
> 동료심사 논문, 프리프린트, 학위논문·학생 논문, 블로그를 구분해 적었다. 학생 논문과 블로그는 근거가 약하다.

## 1. 2023 규칙 변경(피치 클록·시프트 제한·베이스 확대·견제 제한)의 효과 — 인과 설계를 쓴 연구

### Takeaway
2023 규칙 변경을 정식 인과 설계로 평가한 동료심사 논문은 **시프트 금지 한 편**(Kennedy-Shaffer, *The American Statistician* 2026)이 핵심이다. 이중차분(DiD) 추정으로 좌타자의 BABIP·OBP가 각각 **약 9포인트(.009)** 올랐고 이 효과는 2024년에도 유지됐다. 피치 클록이 투수 부상에 미친 영향은 정형외과 학술지 연구 세 편 모두 **팔꿈치 인대(UCL) 부상·수술의 전체 빈도가 늘지 않았다**고 보고했다. 다만 선발투수 비중이 늘었고 수술이 시즌 초반에 몰렸다. 도루와 경기 시간은 기술 통계로는 변화가 뚜렷하다. 하지만 베이스 확대·견제 제한·피치 클록 효과를 서로 분리한 엄밀한 인과 연구는 찾지 못했다.

### Cited Findings

**시프트 금지 — 이중차분 + 합성통제 (핵심 논문)**
- Kennedy-Shaffer, L. (2026). "The Effects of Major League Baseball's Ban on Infield Shifts: A Quasi-Experimental Analysis." *The American Statistician* 80, 193–203. DOI 10.1080/00031305.2025.2552283. 프리프린트는 arXiv:2411.15075(2024-11). — [arXiv](https://arxiv.org/abs/2411.15075) · [T&F](https://doi.org/10.1080/00031305.2025.2552283)
  - **설계 ①: 리그 전체 2×2 DiD.** 처치군은 좌타자, 대조군은 우타자다. 시프트가 많던 **주자 없는 타석**만 쓰며, 데이터는 FanGraphs Splits Leaderboard의 타석 손잡이별 집계다. 2022→2023 BABIP는 좌타 .275→.287(+.012), 우타 .291→.294(+.003)로 DiD **+.009**다. OBP는 좌타 .299→.315(+.015), 우타 .303→.309(+.006)로 DiD **+.009**다. 볼넷률은 +0.5%p, 삼진율은 +0.1%p로 추정됐다. — [arXiv PDF](https://arxiv.org/pdf/2411.15075)
  - **사전 추세 점검.** 규칙 변경이 없던 해의 DiD는 0 근처였다. 다만 2021·2022년 DiD가 음수여서 평행추세 가정에 경고가 붙는다. 저자는 좌타자가 계속 나빠지던 추세였다면 2023년 효과는 오히려 **과소추정**이라고 해석한다. 2024년 대 2023년 DiD는 −.001로, 효과가 되돌려지지 않고 **유지**됐다. 2024년에는 좌타자의 볼넷률·삼진율이 소폭 하락했는데, 저자는 투수들의 접근법이 바뀐 신호로 본다. — [arXiv PDF](https://arxiv.org/pdf/2411.15075)
  - **설계 ②: 선수별 합성통제(SCM).** 2015–2024년(2020 제외) 시즌 중 250타석 이상인 선수를 대상으로 했다. Baseball Savant의 Custom Leaderboard(OBP·OPS·wOBA)와 Batter Positioning Leaderboard(시프트 비율)를 썼다. 2022년 시프트 비율 75% 이상이 처치군, 15% 이하가 공여(대조) 풀이다. 콜리 시거(2022년 시프트 비율 92.8%)의 2023년 추정 효과는 OBP **+85포인트**(합성 .305 대 실제 .390), OPS **+271**(.742 대 1.013), wOBA **+115**다(플라시보 p=0.017). 시거·올슨·알바레스·오타니 네 명은 wOBA +80 이상, OPS +200 이상이었다. — [arXiv PDF](https://arxiv.org/pdf/2411.15075)
  - **용량-반응.** 2022년 시프트 비율이 10%p 높을수록 추정 효과가 OBP +11, OPS +31, wOBA +17포인트 커졌다. 관계는 완만하고 선수 간 편차가 크다. 2024년 재추정(처치 27명, 대조 42명)에서는 효과가 이어진 선수(예: 세미엔의 OBP)와 0으로 돌아간 선수(시거·올슨)가 갈렸다. — [arXiv PDF](https://arxiv.org/pdf/2411.15075)
  - **방법론상 의의.** 저자는 시프트 금지가 우타보다 좌타에 훨씬 크게 작용한다는 점을 이용한다. 같은 해에 시행된 피치 클록·베이스 확대는 양쪽에 비슷하게 작용한다고 가정하고, 이렇게 해서 다른 규칙의 영향을 상쇄하려 한다. 손잡이에 따라 효과가 다른 규칙에만 쓸 수 있는 식별 전략이다. — [arXiv PDF](https://arxiv.org/pdf/2411.15075)
- Markes, S., Wang, L., Gronsbell, J., Evans, K. (2024). "Causal effect of the infield shift in the MLB." arXiv:2409.03940 (stat.AP). 2015–2022년 공개 데이터만 써서, 금지 이전에 시프트가 실점을 얼마나 막았는지 추정했다. 방법은 최근접 매칭·역확률가중(IPTW)·도구변수 세 가지이고, 결과변수는 기대득점이다. 세 방법 모두 시프트가 실점을 막았는데 **주로 좌타자 상대**였다. 초록에는 효과 크기가 없다. — [arXiv](https://arxiv.org/abs/2409.03940)
- 그 밖에 Kennedy-Shaffer가 인용한 문헌: Pavitt, C. (2024), "Plummeting batting averages are due to far more than infield shifting, Part One," *SABR Baseball Research Journal*. Mains, R. (2024), "The 2023 rules changes: It's not that simple," *Baseball Prospectus 2024*. — [arXiv PDF 참고문헌](https://arxiv.org/pdf/2411.15075)

**피치 클록과 투수 부상 (동료심사, 모두 후향적 관찰연구)**
- Card, R.K. 외 (2025). "Pitch Clock Increases Tolerated Workload Before Ulnar Collateral Ligament Injury: A Retrospective Cohort Study of MLB." *Orthopaedic Journal of Sports Medicine* 13(9). DOI 10.1177/23259671251366422.
  - 2021–22(클록 이전)와 2023–24(클록 이후)를 비교했다. 수술을 받은 UCL 파열 발생률은 1,000이닝당 0.630 대 0.673으로 차이가 없었다(P=.73).
  - 부상 전 투구 수는 442→721구(P=.009), 부상 전 이닝은 26.5→45.7(P=.003)로 늘었다. 부상 투수 중 선발 비중은 38.9%→63.8%(P=.007)로 올랐다. 클록 이후 부상 투수가 더 젊었다(28.4세 대 31.0세).
  - 본문 Discussion의 수치(21.9 대 37.8)는 Results·Table 3과 모순된다. 오기로 보인다.
  - [PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC12417641)
- Mastroianni, M.A. 외 (2025). "The Impact of the Pitch Clock on UCL Surgery Rates and Performance in MLB Pitchers." *Orthop J Sports Med* 13(10). DOI 10.1177/23259671251374312.
  - 2018–2024년(2020 제외)을 봤다. 시즌별 UCL 수술은 28·26·31·26·26·32건으로, 클록 도입 전후에 차이가 없다(P=.64).
  - 4~5월 수술은 2023년 12건, 2024년 13건이다. 이전 시즌은 2~9건이었고, 이 시즌 초 집중은 유의했다(P=.04). 수술 투수 중 선발 비중은 28.9%→56.4%(P=.01)로 올랐다.
  - 개별 투수의 클록 사용 시간(주자 없을 때 9.36초)은 수술과 연관이 없었다.
  - [PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC12569362/) · [SAGE](https://journals.sagepub.com/doi/10.1177/23259671251374312)
- "The Major League Baseball pitch clock: First year analysis of pitcher injuries," *Journal of Orthopaedics*. 2023년을 2021·2022년과 비교했을 때 토미존 수술(2021–23년 20·30·27건), 굴곡건 손상, 기타 팔꿈치 부상 모두 유의한 차이가 없었다(P>0.05). — [J Orthop](https://jortho.org/the-major-league-baseball-pitch-clock-first-year-analysis-of-pitcher-injuries/)
- Clemson 석사논문: MLB와 AAA의 2015–2024년 자료로 DiD를 돌려 투구 기록과 팔꿈치 부상 모두 유의한 영향이 없다고 보고했다(검색 요약 기준, 전문 미확인). Claremont 학부논문: 피치 클록 경험 여부(콜업 시점 전후)로 DiD를 했다(전문 미확인). — [Clemson](https://open.clemson.edu/cgi/viewcontent.cgi?article=5627&context=all_theses) · [Claremont](https://scholarship.claremont.edu/cgi/viewcontent.cgi?article=4619&context=cmc_theses)

**경기 시간·관중**
- 2023년 9이닝 경기 평균 시간은 **2시간 40분**으로, 2022년보다 24분 줄었다(언론 보도, MLB 공식 집계 인용). — [NBC New York](https://www.nbcnewyork.com/news/sports/mlb/mlb-game-time-drops-24-minutes-in-first-year-with-pitch-clock/4734697/)
- 관중 효과는 근거가 약하다. *Journal of Student Research*의 2023 시즌 분석은 경기 시간이 줄고 관중이 늘었다고 했지만 인과 귀속은 어렵다고 스스로 밝혔다. Akron 학부 프로젝트는 2023 규칙이 MLB 평균 관중을 8.4% 늘렸다고 했으나 10% 유의수준이다. 같은 프로젝트에서 마이너리그 피치 클록은 관중에 유의하지 않았다. — [JSR](https://www.jsr.org/index.php/path/article/download/2664/1526/12676) · [Akron](https://www.uakron.edu/economics/docs/academics/senior-projects/carsonkeenanseniorprojectspring2024.pdf)

**도루·견제 제한·베이스 확대**
- Melville, W., Greathouse, R., Mott, T., Archibald, C., Grimsman, D. "The Pitcher's Dilemma: A Game-Theoretical Model of Pickoffs and Stolen Bases," MIT Sloan Sports Analytics Conference 연구 논문(연도 미확인). 견제와 도루를 투수와 주자 사이의 게임으로 모형화했다. 18인치 베이스와 견제 2회 제한이 시도를 늘리고 도루 실패율을 낮춘다는 균형 분석이다. 인과 추정은 아니다. — [Sloan](https://www.sloansportsconference.com/research-papers/the-pitchers-dilemma-a-game-theoretical-model-of-pickoffs-and-stolen-bases)
- Harvard 학위논문 "Running the Numbers: Modeling Stolen-Base Decisions in MLB After the 2023 Rule Changes." 2021–2025년 플레이별 데이터에 계층 로지스틱 회귀를 썼다. 도루 성과 차이는 **실행 능력보다 언제 뛸지에 대한 전략적 결정**에서 더 많이 나온다는 결론이다. — [Harvard DASH](https://dash.harvard.edu/entities/publication/69bbabbc-7b57-4fd4-b179-39b2cd164fa7)
- 2023년 경기당 도루 시도는 2.01회로 2022년보다 50% 넘게 늘었다. 성공률은 2021–22년 73%에서 2023년 80% 이상으로 올랐다(Tangotiger 블로그, 기술 통계). — [Tangotiger](https://tangotiger.com/index.php/site/article/get-ready-for-stolen-bases-in-2023)
- 같은 해에 여러 규칙이 한꺼번에 바뀌어 개별 효과를 분리하기 어렵다는 지적이 있다(Joe Sheehan, 2023-02). — [Sheehan](http://www.joesheehan.com/2023/02/)

### Inferences
- **[재현: 부분]** Kennedy-Shaffer의 DiD를 사용자 데이터로 근사할 수 있다. Lahman `People.bats`로 좌·우타를 나누고 `Batting`에서 시즌별 BABIP와 OBP를 합산하면 된다. 다만 원 논문의 '주자 없는 타석' 조건은 시즌 합계로는 재현할 수 없다. 전 타석 기준이므로 효과가 희석될 것이다. 스위치 타자(`bats='B'`)는 제외하거나 따로 처리해야 한다. 2015–2025년 연도별 DiD로 사전 추세를 그리는 이벤트 스터디형 그림은 그대로 만들 수 있다.
- **[재현: 가능, 데이터 추가 필요]** 선수별 합성통제에는 Savant Custom Leaderboard의 시즌 OBP·OPS·wOBA와 시프트 비율이 필요하다. 시프트 비율은 Batter Positioning Leaderboard에서 나온다. 사용자의 현재 Savant 목록에는 시프트 비율이 없으니 `fetch_external.py`에 그 리더보드를 추가해야 한다. DuckDB에서는 공여 가중치 최적화가 어려워 Python 쪽 구현이 맞다.
- **[재현: 부분]** 도루는 Lahman `Batting`·`Teams`의 SB·CS로 리그 전체 시도율의 단절 시계열을 그릴 수 있다. 분모는 1루 출루 근사치(1루타+볼넷+사구)를 쓴다. Savant 스프린트 스피드(2015–)와 결합하면 **빠른 주자가 더 많이 이득을 봤는지**도 시즌 단위로 확인할 수 있다. 이는 위 Harvard 논문의 '결정 대 실행' 구분을 시즌 단위로 확장하는 셈이다.
- **[재현: 불가]** 부상은 Lahman에 없다. 다만 위 연구들이 쓴 작업량 변수(투구 수 대신 BFP, IPouts, GS)는 Lahman `Pitching`으로 만들 수 있다. 외부 부상 목록과 결합하면 재현 여지가 있다.
- 득점 환경 변화(경기당 득점)는 Lahman `Teams`의 R·G로 직접 계산할 수 있다. 다만 이를 규칙별로 분해한 엄밀한 연구는 찾지 못했다.

### Gaps
- 피치 클록·베이스 확대·견제 제한의 **개별** 효과를 합성통제·회귀불연속으로 분리한 동료심사 논문은 찾지 못했다. 마이너리그 단계적 도입(2022)을 이용한 스태거드 DiD가 자연스러운 설계이지만 해당 논문은 확인하지 못했다.
- 2023–2025년 리그 전체 득점 환경과 BABIP 변화를 규칙별로 귀속한 학술 연구는 찾지 못했다.
- Sloan 'Pitcher's Dilemma' 논문의 발표 연도와 정량 결과는 확인하지 못했다.

---

## 2. 노화 곡선 — 생존 편향 보정, 베이지안·혼합모형, 시대별 정점 나이

### Takeaway
최근 방법론의 중심은 **생존(탈락) 편향을 결측 자료 문제로 다루는 접근**이다. Nguyen & Matthews의 다중대체법을 적용하면 OPS 정점이 30세에서 26세로 앞당겨진다. 고전적 추정은 타자 정점 약 27.5세, 투수 약 26.5세다(Fair). 문헌 전반으로는 27–29세가 일반적이다. 편향의 **방향**(과대 대 과소 추정)에 대해서는 연구자마다 결론이 엇갈린다. 2023–2026년에 '시대에 따라 정점 나이가 바뀌었는가'를 정면으로 다룬 야구 동료심사 논문은 찾지 못했다.

### Cited Findings
- Nguyen, Q., Matthews, G.J. "Filling the Gaps: A Multiple Imputation Approach to Estimating Aging Curves in Baseball." arXiv:2210.02383 (stat.AP), v3 2024-03-11. 학술지 게재 정보는 arXiv에 없다(Loyola eCommons에 교수 출판물로 등록돼 있음).
  - 다층 자료용 다중대체로 관측되지 않은 시즌의 성적을 채운 뒤 노화 곡선을 추정했다. 탈락 메커니즘별 시뮬레이션도 했다.
  - 결과: 관측되지 않은 시즌을 무시하면 노화 곡선이 **과대추정**된다.
  - [arXiv](https://arxiv.org/abs/2210.02383) · [Loyola](https://ecommons.luc.edu/cgi/viewcontent.cgi?article=1049&context=math_facpubs)
  - 대체 후 OPS 정점은 **26세**로, 탈락을 무시했을 때의 **30세**보다 훨씬 이르다(PDF 본문, 검색 발췌 기준). — [arXiv PDF](https://arxiv.org/pdf/2210.02383)
  - 같은 논문의 선행연구 정리: Lichtman(2009)은 생존 편향을 보정한 뒤 시대·집단별로 곡선이 다르다는 것을 보였고, 생존 편향이 나이 효과를 과대추정하게 만든다고 했다. 반면 Judge(Baseball Prospectus)는 생존 편향이 노화 곡선을 **과소추정**하게 만든다고 결론지었다. **방향에 대한 문헌 간 불일치**다. — [arXiv PDF](https://arxiv.org/pdf/2210.02383)
- **[배경]** Fair, R.C. "Estimated Age Effects in Baseball." *JQAS* 2008, 2025-04 개정판. 정점은 타자 약 **27.5세**, 투수 약 **26.5세**이고, 정점 이후 하락은 완만하다. — [Fair PDF](https://fairmodel.econ.yale.edu/rayfair/pdf/2005d.PDF)
- McGee, M., Turner, J., Luedeker, B. (2025). "Layered Dirichlet Modeling to Assess the Changing Contributions of MLB Players as they Age." arXiv:2501.09153 (stat.ME). 타석 결과 구성비(단타·장타·볼넷·삼진 등)를 구성자료로 보고 Layered Dirichlet 모형을 적용했다. 세 개 이상 연령 집단의 평균 구성비를 비교하는 가설검정 틀을 제시한다. 선행연구 정리상 타격 지표 정점은 대체로 **27–29세**다. — [arXiv](https://arxiv.org/abs/2501.09153) · [PDF](https://arxiv.org/pdf/2501.09153)
- 다른 종목의 방법론: "Concave Processes for Multi-Task Career Trajectories: Evaluating Aging Across Multiple Measures of NBA Performance," arXiv:2609.33752(2026-09). 여러 지표를 공유 오목 과정으로 묶는 베이지안 모형이다. 우측 절단된 경력은 생존모형으로 처리해 생존 편향을 보정한다. 야구에 이식할 만한 설계다. — [arXiv](https://arxiv.org/html/2609.33752)
- **[배경]** 기능적 자료분석(arXiv:1403.7548): 주성분 1의 점수가 높은 선수는 정점이 늦고 하락이 완만하다. 이른바 '조기 파워형'은 일찍 정점에 오르고 가파르게 떨어진다. 같은 범주로 "What does not get observed can be used to make age curves stronger: estimating player age curves using regression and imputation"(arXiv:2110.14017)과 Jensen·McShane·Wyner(2009) 계층 베이지안 궤적 모형이 있다. — [1403.7548](https://arxiv.org/pdf/1403.7548) · [2110.14017](https://arxiv.org/pdf/2110.14017) · [0902.1360](https://arxiv.org/pdf/0902.1360)

### Inferences
- **[재현: 가능]** Lahman `People`의 생년월일로 bbref식 시즌 나이(6월 30일 기준)를 만들 수 있다. 앱의 `lib/age.ts`에 이미 이 규칙이 있다. 여기에 `Batting`·`Pitching` 합계를 붙이면 다음 비교가 모두 가능하다.
  - 델타법(연속 시즌 쌍, 조화평균 타석 가중)
  - 혼합모형(선수 무작위 절편 + 나이 다항식)
  - 다중대체로 탈락 시즌을 채운 버전
  - 결측 시즌(부상·마이너 강등·은퇴)을 구분할 정보는 Lahman에 없어 모두 '미관측'으로 다뤄야 한다.
- **[재현: 가능]** 시대별 정점 이동을 직접 검정할 수 있다. 데뷔 연대(예: 1900–45, 1946–72, 1973–92, 1993–2005, 2006–) × 나이 상호작용을 넣으면 된다. 니그로리그(짧은 시즌 36–80경기)는 표본 크기가 달라 가중치를 따로 다뤄야 한다.
- **[재현: 가능]** Savant 2015–2025 시즌 지표(타구 속도·스프린트 스피드)의 노화 곡선은 결과 지표보다 소음이 적다. 근육·스피드 지표가 결과 지표보다 먼저 꺾이는지 볼 수 있지만, 기간이 11년뿐이라 델타법이 현실적이다.

### Gaps
- 2023–2026년 야구 노화 곡선을 다룬 **동료심사** 논문(JQAS·JSA 등)은 확인하지 못했다. Nguyen & Matthews의 게재 학술지도 확인하지 못했다.
- 투수 노화(구속 저하 등)를 다룬 최근 학술 논문은 찾지 못했다.
- '정점 나이가 젊어졌다'는 주장을 시대 비교로 검증한 2023–2026년 연구는 찾지 못했다.

---

## 3. 시대 비교·리그 수준·니그로리그 통합

### Takeaway
2023–2026년 학술 연구 중 시대 비교에 가장 중요한 것은 **Yan·Burgos·Kinson·Eck의 'Full House Model'**(*Annals of Applied Statistics* 2025)이다. 이 모형은 시즌 내 상대 순위와 **재능 풀(20–29세 남성 인구)의 크기**를 함께 보정한다. 그 결과 본즈·메이스가 애런·루스보다, 클레멘스·매덕스·R. 존슨이 역대 최고 투수로 올라선다. 니그로리그는 2024년 MLB 공식 통합(1920–48)과 SABR 위원회 판정(1949–50 NAL, 독립 구단 43개)으로 '메이저리그' 지위는 정리됐다. 그러나 **리그 수준을 수치로 환산한 학술 추정치**는 찾지 못했다. 근거는 백인 팀과의 맞대결 승률(약 53%)과 통합 이후 성적 같은 간접 증거에 머문다.

### Cited Findings
**재능 풀·분포 기반 시대 보정**
- Yan, S., Burgos, A. Jr., Kinson, C., Eck, D.J. (2025). "Comparing Baseball Players Across Eras via Novel Full House Modeling." *Annals of Applied Statistics* 19(2). DOI 10.1214/24-AOAS1992. arXiv:2207.11332.
  - 방법: 한 시즌 안에서의 상대 성과를 그 선수가 나온 MLB 재능 풀의 크기와 맞춰 보정한다.
  - 결과: 본즈·메이스가 애런·루스보다 위이고, 투수는 클레멘스·매덕스·R. 존슨이 최상위다. 저자들은 현대 선수가 더 크고 경쟁적인 재능 풀에서 나왔기 때문이라고 설명한다.
  - [Illinois 보도자료](https://stat.illinois.edu/news/2025-06-02/illinois-researchers-publish-interdisciplinary-era-adjusting-baseball-study) · [arXiv](https://arxiv.org/pdf/2207.11332)
  - 재능 풀은 각 연대 야구 국가의 20–29세 남성 인구로 정의한다. 역사적 재능 풀 전체 중 1950년 이전에 연령 자격이 있던 비율은 **26.6%**다. — [Era adjustment 사이트](https://eckeraadjustment.web.illinois.edu/era-adjusted-war.html)
  - Eck의 앞선 *Chance* 논문은 WAR 같은 '동시대 대비' 통계가 시대 간 비교에 원리적으로 맞지 않는다고 주장했다. Full House v2.1(era-adjusted WAR) 순위표가 공개돼 있다. — [Era adjustment 사이트](https://eckeraadjustment.web.illinois.edu/era-adjusted-war.html) · [v2.1](https://eckeraadjustment.web.illinois.edu/era_adjusted_V2.1.html)
  - Eck의 Substack(2026-08)은 유효 재능 풀을 만들 때 1965년 인구에 약 0.48의 가중치를 주는 설정을 명예의 전당 분포로 점검했다. 그 결과 상향 조정을 뒷받침할 근거는 없다고 보고했다(블로그). — [Era Curveball](https://eracurveball.substack.com/p/talent-pool-notes-when-was-baseball)
  - 교육용 자료로 이항분포를 이용한 era-adjusted WAR 설명이 있다. — [ecklab](https://ecklab.github.io/binomial-distribution-example.html)

**니그로리그 통합과 리그 수준**
- MLB는 2024년 5월 니그로리그 기록(1920–48)을 공식 통합했다. 니그로리그 전문가와 통계학자가 포함된 17인 위원회가 검토했다. 조시 깁슨이 통산 타율 **.372**로 타이 콥(.367)을 제치고 1위가 됐다. 1920–48년 기록의 약 **72%**가 확보됐다고 추정하며, 독립 구단 기록 발굴은 진행 중이다. — [ESPN](https://www.espn.com/mlb/story/_/id/40236327/mlb-incorporates-negro-league-statistics-shakes-record-books) · [ESPN 리더보드](https://www.espn.com/mlb/story/_/id/40276419/negro-leagues-stats-mlb-leaderboards-legends-history)
- 니그로리그 팀의 공식 경기 수는 대체로 시즌당 60–80경기였다(MLB는 1961년 이후 162경기). — [Yahoo Sports](https://sports.yahoo.com/negro-leagues-statistics-to-be-officially-integrated-into-mlb-historical-record-212207260.html)
- SABR Negro Leagues Task Force는 높은 경기 수준, 최고 선수의 상당 비율, 확정된 팀·로스터를 기준으로 메이저 지위를 판정했다. 이후 SABR 특별위원회가 **1949–50년 Negro American League**와 19세기 말~20세기 초 **독립 흑인 구단 43개**를 추가로 메이저급으로 인정했다. — [SABR Task Force](https://sabr.org/latest/sabr-negro-leagues-task-force-issues-recommendations-on-major-league-status/) · [SABR 특별위원회](https://sabr.org/latest/sabr-special-committee-acknowledges-1949-50-negro-american-league-independent-black-baseball-teams-as-major-league-caliber/)
- Todd Peterson(Baseball-Reference 기고, McFarland 단행본 *The Negro Leagues Were Major Leagues*): 니그로리그는 당대 백인 메이저와 경기 수준이 **같았다**고 주장한다. 1900–48년 백인 팀과의 600경기 이상에서 니그로리그 팀이 약 **53%**를 이겼다(검색 요약 기준).
  - 같은 글에 따르면 통합 이후 니그로리그는 급격히 쇠퇴해 1948년 NNL이 해체됐고, 1951년 NAL은 C급 마이너 수준으로 평가됐다.
  - 통합 이후 30년간 니그로리그 출신 선수는 AAA와 MLB 모두에서 경쟁자보다 상당히 잘 쳤다.
  - [B-Ref](https://www.baseball-reference.com/articles/negro-leagues-major-leagues-todd-peterson.shtml) · [McFarland](https://mcfarlandbooks.com/product/the-negro-leagues-were-major-leagues/)
- Seamheads의 MLE(메이저리그 환산) 방법 노트는 한계를 이렇게 정리한다. 1940년대는 리그 간 이동 선수 쌍이 적고 1920년대는 거의 없어 리그 강도에 '추정(educated guess)'이 필요하다. 분포 차이가 클수록 환산이 비현실적이 된다. — [Seamheads MLE](https://seamheads.com/blog/2020/02/09/major-league-equivalencies-for-the-negro-leagues/) · [Seamheads DB 소개](https://seamheads.com/blog/2020/12/28/the-seamheads-negro-leagues-db-a-brief-introduction/)

### Inferences
- **[재현: 가능]** Full House 접근의 핵심 두 가지는 Lahman으로 만들 수 있다.
  - (a) 시즌 내 분포에서 선수의 백분위나 극단값 통계(예: 시즌 최고 대비 거리)
  - (b) 리그 표준편차의 시대별 축소. 굴드의 'Full House' 가설, 즉 실력 분산이 줄어 4할 타자가 사라졌다는 주장이 모형 이름의 유래다. 연도별 규정타석 타자의 타율·OPS+ 표준편차 시계열이 굴드 가설의 가장 직접적인 검정이다.
  - 재능 풀 인구는 외부 인구 자료(국가별 연령 인구)가 필요하다. `People.birthCountry`로 출생국 구성 변화는 만들 수 있다.
- **[재현: 가능, 주의]** 니그로리그 리그 강도 추정에는 같은 선수가 니그로리그와 MLB에 모두 기록을 남긴 쌍(1947년 이후 이동 선수)이 필요하다. 이 쌍으로 MLE식 환산계수를 추정할 수 있다. 다만 위 Seamheads 지적대로 1920–30년대에는 쌍이 거의 없어 외삽이 된다.
- **[재현: 확인 필요]** Lahman 2025에 SABR이 추가로 인정한 1949–50 NAL이 들어 있는지는 데이터에서 `lgID`·`yearID`로 확인해야 한다. MLB 공식 통합 범위는 1920–48이다.
- 앱의 니그로리그 처리(구장 계수 없이 중립 계산, 1~3팀 리그는 `—`)는 위 연구들의 '불확실성이 크다'는 결론과 맞는다. 규정타석을 팀 경기 수 기준으로 잡는 것도 짧은 시즌 문제에 대한 합리적 대응이다.

### Gaps
- 니그로리그와 MLB의 리그 수준 차이를 숫자(예: 니그로리그 OPS의 MLB 환산계수)로 제시한 동료심사 논문은 찾지 못했다. 2025–2026년 자료는 주로 해설과 서평이었다.
- Full House 논문이 니그로리그 선수를 포함·처리하는 방식(통합 이후 개정 여부)은 확인하지 못했다.
- 굴드의 표준편차 축소 가설을 2023–2026년에 새로 검정한 학술 논문은 찾지 못했다.
- Peterson의 53% 맞대결 승률은 원문을 직접 확인하지 못하고 검색 요약으로만 확인했다.

---

## 4. 안정화·신뢰도·경험적 베이즈 수축

### Takeaway
'안정화 지점'은 하나의 숫자가 아니라 **표본 크기에 따라 연속적으로 오르는 신뢰도 곡선**이라는 것이 현재의 합의다(FanGraphs의 Cronbach's alpha 연구). 실무 표준은 베타-이항 경험적 베이즈(Robinson의 `ebbr`)와 로짓 혼합모형(`lme4::glmer`)에 의한 부분 합동(partial pooling)이다. 경력 길이와 실력의 상관을 반영하려면 **사전분포가 타석 수에 의존하는 베타-이항 회귀**가 필요하다. 2023–2026년 학술 논문은 드물고, 대부분 분석가 문헌이다.

### Cited Findings
- Pemstein, J., Dolinar, S. (2015-06-22). "A New Way to Look at Sample Size," FanGraphs.
  - Retrosheet 2009–2014(고의4구·번트 제외)를 썼다. 표본을 반으로 나누지 않고 전체 표본의 신뢰도를 재기 위해 Cronbach's alpha를 택했다.
  - 신뢰도는 '진짜 실력 분산 / 관측 분산'이고, **"stat이 안정되는 단일 지점은 없다"**고 결론지었다.
  - 2루타는 선수 간 실력 차가 작아 alpha가 낮았다. 결과 CSV는 GitHub(seandolinar/FanGraphs--Reliability-Code)에 있다.
  - [FanGraphs](https://blogs.fangraphs.com/a-new-way-to-look-at-sample-size/)
- Russell Carleton(Baseball Prospectus)의 반분 상관 + Spearman-Brown 외삽. BP의 한 연구는 0.70 기준을 썼는데, 이 지점에서 R²가 50%에 조금 못 미치기 때문이다. — [BP "Reliably Stable"](https://www.baseballprospectus.com/news/article/31626/baseball-therapy-reliably-stable-you-keep-using-that-word/) · [BP "Should I Worry…"](https://www.baseballprospectus.com/news/article/20516/baseball-therapy-should-i-worry-about-my-favorite-pitcher/)
- 흔히 인용되는 안정화 표본은 삼진률 약 60–70 상대 타자, 볼넷률 120–170, BABIP 800타석 이상이다. 출처와 방법마다 값이 달라 대략치로만 봐야 한다(2차 정리). — [Scrollchart](https://scrollchart.com/diagram/sample-size-stats) · [FanGraphs Library](https://library.fangraphs.com/principles/sample-size/)
- 비판: 한 표본 안의 운:실력 비율이 다음 같은 크기 표본의 예측력을 보장하지 않는다(Carleton 발언 인용). — [Rotowire](https://www.rotowire.com/baseball/article/the-z-files-the-fallacy-of-stabilization-and-an-early-look-at-home-runs-56442)
- **[배경]** David Robinson, *Introduction to Empirical Bayes: Examples from Baseball Statistics*와 `ebbr` R 패키지.
  - 베타 사전분포 × 이항 가능도의 켤레성을 이용한다. 사전분포는 충분한 타수를 가진 선수들로 적합한다. 예시 적합값은 α≈96.9, β≈275로, 사전 평균은 약 .261이다.
  - 정보가 적은 선수일수록 평균 쪽으로 많이 당겨진다.
  - 약점: 기본 모형은 타수와 실력이 무관하다고 가정한다. 좋은 타자일수록 오래 뛰므로 이 가정이 깨지고, 해결책은 타수에 의존하는 **베타-이항 회귀**다.
  - 같은 수축을 로짓 링크 GLMM(`glmer`)으로도 얻을 수 있다.
  - [R-bloggers: ebbr](https://www.r-bloggers.com/2017/01/introducing-the-ebbr-package-for-empirical-bayes-estimation-using-baseball-statistics/) · [R-bloggers: EB 이해](https://www.r-bloggers.com/2015/09/understanding-empirical-bayes-estimation-using-baseball-statistics/) · [EMBL partial pooling 튜토리얼](https://www.huber.embl.de/users/kaspar/teaching/bayes-r/tutorial-partial-pooling.html)
- **[배경]** 시즌 중반 자료로 타율을 예측할 때 경험적 베이즈와 계층 베이즈를 비교한 *Annals of Applied Statistics*(2008) 논문이 있다(arXiv:0803.3697, 2005년 자료). — [arXiv](https://arxiv.org/pdf/0803.3697.pdf)
- 최근 프리프린트: "Tractable Algorithms for Changepoint Detection in Player Performance Metrics," arXiv:2510.25961(2025-10). Efron–Morris(1977) James-Stein 수축을 배경으로, 선수 성적의 변화점을 탐지한다(세부 내용 미확인). — [arXiv](https://arxiv.org/pdf/2510.25961)

### Inferences
- **[재현: 가능]** Lahman 시즌 합계만으로 '선수-시즌 간 신뢰도'를 추정할 수 있다. 같은 선수의 연속 시즌 상관을 타석 구간별로 보고, 그로부터 베타-이항 사전분포의 강도(α+β, 즉 '회귀 상수')를 역산하면 된다. Cronbach's alpha는 타석 단위 자료가 필요해 시즌 합계로는 정확히 재현할 수 없다.
  - 대안: 베타-이항 최대우도로 리그·시즌별 (α, β)를 적합한다. 이때 α+β가 '이만큼의 타석을 평균으로 더하라'는 회귀 상수이고, 신뢰도 0.5 지점과 같다.
  - DuckDB에서 적률법(분산 분해: 관측 분산 − 이항 분산)으로 바로 계산할 수 있다.
- **[재현: 가능]** Savant 시즌 지표(xwOBA·배럴%·타구 속도)의 시즌 간 상관을 결과 지표(wOBA·HR%)와 비교할 수 있다. 같은 표본 크기에서 어느 쪽이 더 빨리 안정되는지 보는 것이다. 문헌상 공정 지표가 결과 지표보다 빨리 안정된다는 것이 일반적 기대다.
- 앱에 적용한다면, 리더보드·기록표의 비율 지표 옆에 '수축 추정치'(베타-이항 사후평균)를 붙이는 것이 가장 직접적인 활용이다. 니그로리그처럼 짧은 시즌일수록 효과가 크다.

### Gaps
- 2023–2026년 동료심사 학술지에서 야구 비율 지표의 안정화를 다룬 논문은 찾지 못했다.
- FanGraphs 2015 연구의 지표별 신뢰도 0.5·0.7 도달 표본 수치는 본문에 없고 인터랙티브 차트와 GitHub CSV에만 있어 직접 확인하지 못했다.

---

## 5. 시상 투표와 명예의 전당 연구

### Takeaway
MVP와 신인왕 투표는 **2010년경 이후 bWAR와 거의 일치**한다(Alter, SABR BRJ 2023). 사이영상은 2010년 펠릭스 에르난데스(13승)를 기점으로 다승과 멀어졌다. 명예의 전당은 2014년 투표 기간 단축(15→10년)과 2015년 투표권자 정비가 투표 역학을 바꿨다. 다만 2023–2026년 **동료심사** 명예의 전당 선출 모형 논문은 찾지 못했다. 기존 문헌은 로지스틱·랜덤포레스트·신경망을 쓴 2008–2021년 연구들이다.

### Cited Findings
**시상 투표**
- Alter, B. (2023). "The Relationship Between WAR and the Selection of Annual Performance-Based Awards." *SABR Baseball Research Journal* 52(1), Spring 2023.
  - 대상: MVP(1931–, 구원투수 제외), 사이영상(1956–), 신인왕(1947–). 지표는 bWAR, 투수 pWAR, 공격 oWAR다.
  - MVP: 1970년 이후 bWAR 10위 밖 수상자는 12명이고, 그중 9명이 지구 우승팀 소속이었다. 2008년경 이후로는 이런 사례가 사라졌다. 최근 28명 중 16명이 리그 bWAR 1위였다. 1960·80·2000년대에는 투표자가 oWAR를 선호했지만 2011년 이후 그 차이가 거의 사라졌다.
  - 사이영상: 1980년대 중반부터 pWAR와 정렬됐고 2010년부터 다승과 분리됐다. 최근 5년 수상자 10명 중 5명은 다승 5위 밖이었다.
  - 신인왕: bWAR 1위 득표자의 수상 비율은 1949–81년과 1992–2001년에 약 절반이었고 2010년 이후 급증했다.
  - 저자는 2010년경 bWAR의 공개 보급이 "아마도 인과적"이라고 해석한다(입증된 결과가 아닌 해석).
  - [SABR](https://sabr.org/journal/article/the-relationship-between-war-and-the-selection-of-annual-performance-based-awards/)
  - **주의:** 추출 요약에 "2010년 이후 수상자 26명 전원 bWAR 3위 이내"와 "최근 15시즌 중 하퍼(2021)만 5위 밖"이 함께 나온다. 두 서술은 서로 모순이므로 원문 표로 확인해야 한다.
- fWAR가 MVP 득표율 분산의 약 63%, bWAR가 약 57%를 설명한다는 분석이 있다(베팅 매체, 근거 약함). — [Action Network](https://www.actionnetwork.com/mlb/mlb-award-predictions-picks-mvp-cy-young)
- Tom Tango의 MLB.com 사이영 예측 도구는 2010년 이후 투표 행태로 적합했고, 이닝·삼진·ERA·다승에 가중치를 둔다. — [MLB.com](https://www.mlb.com/news/cy-young-prediction-tool-shows-small-favorites-c201515804)
- MVP는 '리그 대비'가 아니라 '팀 동료 대비' 가치로 해석될 수 있다는 논의가 있다. — [FanGraphs](https://blogs.fangraphs.com/did-war-ruin-the-mvp-conversation/)

**명예의 전당**
- 2014년 7월 BBWAA 투표 기간이 15년에서 **10년**으로 줄었다. 당시 11–15년차였던 매팅리·트래멀·리 스미스는 유예됐다(위키 일부 서술의 '2명'은 명예의 전당 공식 설명과 충돌). 탈락 후보는 시대위원회로 넘어간다. — [ESPN](https://www.espn.com/mlb/story/_/id/11267278/baseball-hall-fame-cuts-election-eligibility-10-years) · [HOF 규칙](https://admin.baseballhall.org/hall-of-famers/rules/bbwaa-rules-for-election)
- FiveThirtyEight는 첫해 득표율을 로지스틱 회귀로 분석했다. 같은 첫해 득표율의 선수가 10년 안에 선출될 확률은 약 10%, 15년 창이면 약 23%라는 비교를 제시했고, 규칙 변경이 명예의 전당을 더 배타적으로 만든다고 결론지었다. — [FiveThirtyEight](https://fivethirtyeight.com/features/which-players-will-be-most-affected-by-the-hall-of-fames-new-rules)
- 직전 30회 선거에서 11년차 이후 선출된 선수는 3명뿐이었다(Sheehan 2014). — [Sheehan](https://www.joesheehan.com/2014/07/the-bbwaahall-of-fame-changes.html)
- 2015년에 10년 이상 활동하지 않은 기자의 투표권을 정비했다. 그 결과 2016년 투표 수가 전년보다 109표 줄어 440표가 됐다. 2014년 공개 투표지 기준 본즈 지지율은 명예회원 25.3%(25/99), 현역회원 52.3%(69/132)였다. — [Wikipedia 2016 balloting](https://en.wikipedia.org/wiki/2016_Baseball_Hall_of_Fame_balloting)
- **[배경]** 선출 예측 모형:
  - JQAS(2008) 인공신경망. 로지스틱 회귀를 벤치마크로 썼다.
  - 랜덤포레스트 + 로지스틱 보정. 노드 투표 확률은 '너무 온건'해서 로지스틱으로 보정했다.
  - *Journal of Statistics Education*(2019) "Punching a Ticket to Cooperstown". 주성분 + 로지스틱.
  - USCLAP(2021). 벌점 로지스틱의 AUC가 0.9716, 일반 로지스틱은 0.8316이었다.
  - 버클리 학생 블로그(2024-12). JAWS + OPS+/ERA+ 로지스틱으로 정확도 약 94%, 재현율 약 73%.
  - [JQAS 2008](https://www.researchgate.net/profile/William-Young-10/publication/24015631_Determining_Hall_of_Fame_Status_for_Major_League_Baseball_Using_an_Artificial_Neural_Network/links/02e7e525851104647a000000/Determining-Hall-of-Fame-Status-for-Major-League-Baseball-Using-an-Artificial-Neural-Network.pdf) · [RF](https://www.researchgate.net/publication/46554906_Using_Random_Forests_and_Simulated_Annealing_to_Predict_Probabilities_of_Election_to_the_Baseball_Hall_of_Fame) · [JSE 2019](https://www.tandfonline.com/doi/full/10.1080/10691898.2019.1565934) · [USCLAP 2021](https://www.causeweb.org/usproc/sites/default/files/usclap/2021-2/A%20Predictive%20Model%20of%20Whether%20a%20Major%20League%20Baseball%20Player%20Will%20be%20Inducted%20into%20the%20Hall%20of%20Fame.pdf) · [Berkeley](https://sportsanalytics.studentorg.berkeley.edu/articles/secrets-cooperstown.html)

### Inferences
- **[재현: 가능]** Alter 연구는 `AwardsSharePlayers`(pointsWon/pointsMax)와 파이프라인의 WAR로 그대로 재현하고 확장할 수 있다. 사용자의 기존 'MVP vs WAR' 분석이 이미 출발점이다. 확장 방향은 다음과 같다.
  - (a) 득표율 ~ WAR 순위 + 팀 승률/포스트시즌 진출 + 전통 지표(타점·홈런·다승)를 연도 상호작용으로 회귀한다. 계수가 언제 바뀌었는지 변화점을 추정하는 방식이다.
  - (b) 조건부 로짓(같은 해 후보 간 선택 모형)으로 '투표자가 무엇을 중시하는가'의 시계열을 만든다.
- **[재현: 가능]** 명예의 전당 투표 역학은 `HallOfFame`(yearid·votes·ballots·needed·inducted·votedBy)로 만들 수 있다. 후보별 연차 득표율 궤적을 그리고, 2014년 이전과 이후 '10년차 이전 상승 속도'를 비교한다. 2015년 투표권자 감소 시점을 통제한 이벤트 스터디도 가능하다. JAWS와 첫해 득표율을 넣은 로지스틱/생존모형(선출까지의 시간)이 자연스럽다.
- 약물 연루 후보(본즈·클레멘스) 같은 특수 사례는 데이터에 표지가 없으므로 수동 지시변수가 필요하다.

### Gaps
- 2023–2026년 동료심사 학술지의 명예의 전당 선출 모형 또는 시상 투표 행태 논문은 찾지 못했다.
- 2014년 10년 규칙 이후 실제 선출 결과(2015–2026 클래스)를 사후 평가한 분석은 찾지 못했다.
- Alter 논문의 연대별 정확한 비율은 그림·표에만 있어 텍스트로 확인하지 못했다.

---

## 6. 승리 기대값·운·팀 성과 (피타고라스, 1점차 경기, 불펜)

### Takeaway
2023–2026년에 피타고라스 기대승률 지수를 다룬 **동료심사 논문은 찾지 못했다.** 실무 표준은 Baseball-Reference의 지수 1.83과 득점 환경 의존형 Pythagenpat(지수 = ((RS+RA)/G)^0.287)이다. 기대승률과 실제 승률의 차이('운')는 시즌 간 자기상관이 거의 없다는 것이 통념이다. 하지만 이를 뒷받침하는 최근 근거는 블로그 수준이다.

### Cited Findings
- Baseball-Reference는 pythWL 계산에 지수 **1.83**을 쓴다. 한 계산기 페이지는 2025년 30개 팀 모두 1.83으로 B-Ref 값과 일치하고, 지수 2로는 8개 팀만 일치한다고 확인했다. — [Pythagorean expectation (Wikipedia)](https://en.wikipedia.org/wiki/Pythagorean_expectation) · [roberin 계산기](https://roberin.com/en/pythagorean-win-calculator/)
- Pythagenpat 지수 = ((RS+RA)/G)^0.287로 득점 환경에 따라 지수가 변한다. — [Wikipedia](https://en.wikipedia.org/wiki/Pythagorean_expectation) · [metricgate](https://metricgate.com/docs/pythagorean-wins-mlb/)
- 2021–2024년 90개 연속 시즌 쌍에서 피타고라스 승률의 다음 시즌 승률 상관은 0.57로, 실제 승률(0.54)보다 약간 높았다(블로그). — [MLBAnalytic](https://mlbanalytic.com/articles/run-differential-predicts-next-year.html)
- 피타고라스 '운'은 시즌 간 자기상관이 작고, 표준편차는 시즌당 약 4승이라는 서술이 있다(2차 자료, 근거 약함). — [The Data Jocks](https://thedatajocks.com/pythagorean-wins-pythagorean-expectation/) · [metricgate run differential](https://metricgate.com/docs/run-differential-analysis/)

### Inferences
- **[재현: 가능, 완전]** Lahman `Teams`(W·L·R·RA·G, 1871–2025)만으로 할 수 있는 작업들:
  - (a) 연도·리그별 최적 지수를 최소제곱 또는 로그 손실로 추정해 시대별 지수 곡선을 그리고 Pythagenpat 예측과 비교한다. 니그로리그는 경기 수가 적어 잡음이 크다.
  - (b) '운'(실제 승 − 기대 승)의 시즌 간 자기상관을 전 시대로 추정한다. 인접 시즌 쌍 회귀로 '운'의 회귀 계수를 구한다.
  - (c) '운'과 구원 투수 지표(Lahman `Pitching`의 SV, 구원 ERA = GS=0인 행)의 관계를 본다. 불펜이 강한 팀이 지속적으로 기대 이상을 내는지 검증한다.
  - 1점차 경기 승패는 Lahman에 없어 Retrosheet 경기 단위 자료가 필요하다.
  - 사용자의 기존 '팀 WAR·피타고라스' 분석을 바로 확장할 수 있다.
- 시대에 따라 최적 지수가 바뀌는 이유는 득점 환경의 차이라는 것이 Pythagenpat의 전제다. 이 전제 자체를 Lahman 전 기간으로 검정할 수 있다. 지수가 득점 환경 하나로 설명되는지, 잔차에 시대 효과가 남는지를 보면 된다.

### Gaps
- 2023–2026년 피타고라스 지수, 운의 지속성, 1점차 경기 실력, 불펜 효과를 다룬 동료심사 논문은 찾지 못했다(SABR BRJ 개별 기사까지는 검색이 닿지 않았다).
- **[배경, 미확인]** 피타고라스 공식의 확률론적 유도(Miller의 Weibull 유도 등)는 이번 조사에서 원문을 확인하지 못했다.

---

## 7. Statcast 기반 기타 학술 주제 (기대 지표·핫핸드·심판/ABS·투구 배합·예측 시스템)

### Takeaway
xwOBA의 다음 시즌 예측력은 wOBA와 **비슷하거나 약간 낫다**(RMSE .0385 대 .0403; r² .218 대 .191). 투수에게는 우위가 거의 없다는 반론도 있다. 근거는 모두 분석가 문헌이다. 심판·ABS 분야에서는 KBO의 ABS 도입을 다룬 *Scientific Reports*(2025) 논문이 가장 엄밀하다. ABS 존이 좁고 각지며 심판 간 편차가 사라졌다. 핫핸드, 그리고 ZiPS·Steamer·THE BAT 방법론을 다룬 2023–2026년 학술 논문은 찾지 못했다.

### Cited Findings
**기대 지표(xwOBA) 타당성**
- 한 시즌 xwOBA가 같은 시즌 wOBA보다 다음 시즌 wOBA와 약간 더 강하게 연관됐다. RMSE는 xwOBA→다음 해 wOBA가 0.0385, wOBA→다음 해 wOBA가 0.0403이었다. — [FanGraphs "Yes, Hitter xStats Are Useful"](https://blogs.fangraphs.com/yes-hitter-xstats-are-useful/)
- 9년치 자료에서 전년 xwOBA→wOBA r²는 .218, 전년 wOBA→wOBA r²는 .191이었다(블로그). — [Sabermiketrics](https://sabermiketrics.blogspot.com/2021/10/how-predictive-are-statcast-metrics.html)
- 반론: 투수의 xwOBA는 미래 wOBA 예측력(.35 대 .32)이 xBA의 미래 타율 예측력(.36 대 .32)보다 나을 게 없다. — [Baseball Prospectus "Siren Song"](https://www.baseballprospectus.com/news/article/40026/prospectus-feature-siren-song-statcasts-expected-metrics/)
- xwOBA의 정의와 구성: 타구 속도·발사각, 일부 유형에는 스프린트 스피드를 쓴다(MLB 기술 블로그). — [MLB Technology](https://technology.mlblogs.com/an-introduction-to-expected-weighted-on-base-average-xwoba-29d6070ba52b?gi=5bf36a110962)

**심판·ABS**
- Lee, K., Han, K., Ko, J. (2025). "Analyzing the impact of the automatic ball strike system in professional baseball through a case study on KBO league data." *Scientific Reports* 15, 44459. DOI 10.1038/s41598-025-28142-y. arXiv:2407.15779.
  - 자료: KBO 2021–2024년 약 2,515경기. 2021–23년은 인간 심판, 2024년은 ABS(올스타전까지)이고 투구 약 74만 개다.
  - 방법: Flannagan 외의 모수적 로지스틱 존 모형.
  - 존 형태: ABS 존은 수평으로 좁고 더 각지며 약간 높다.
  - 존 내부 스트라이크 판정률: 높은 공 57.28%→79.77%, 낮은 공 54.43%→68.83%. 존 밖 높은 공의 스트라이크 오심은 10.49%→0.58%로 줄었다.
  - 반응: 타자의 스윙 비율은 유의하게 변하지 않았다. 투수는 포심을 높게, 슬라이더를 좌우로 더 던졌다.
  - 득점·볼넷·삼진 효과는 분석하지 않았다.
  - [PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC12738780/) · [arXiv](https://arxiv.org/pdf/2407.15779)
- 미시간대 연구(*European Sport Management Quarterly*): KBO에 ABS가 도입된 뒤 유명(고지위) 타자가 덜 알려진 타자보다 볼넷이 줄고 삼진이 늘며 출루가 줄었다. 인간 심판의 스타 편애가 사라졌다는 해석이다(보도 기준). — [Futurity](https://www.futurity.org/robot-umpires-baseball-3340542/) · [TechXplore 2026-07](https://techxplore.com/news/2026-07-batter-bias-robot-umpires-curb.html)
- AI 기반 심판 평가(*Proc. IMechE Part P*, 2025-11): 정확도는 오르지만 편향은 남는다. 불일치는 무작위가 아니라 초반 이닝과 초구 상황에 몰렸다. — [ResearchGate](https://www.researchgate.net/publication/397635522_AI-assisted_umpire_evaluation_in_baseball_A_data-driven_approach_to_assessing_ball-strike_decisions)
- 고교생 학술지(NHSJS 2025, 근거 약함): MLB 심판 정확도는 2015년 90.39%에서 2024년 93.85%로 올랐다. — [NHSJS](https://nhsjs.com/2025/umpire-accuracy-variability-and-the-automated-ball-strike-system-an-exploratory-mixed-methods-study-of-major-league-baseball/)

**투구 배합·예측**
- "Evaluation of an RE288-Based Policy for Pitch Type and Realized Location in Major League Baseball," *Applied Sciences*(MDPI) 16(23), 11878. RE288(볼카운트 × 아웃 × 주자 상태별 기대득점)을 기준으로 구종·로케이션 정책을 평가한다(세부 내용 미확인). — [MDPI](https://mdpi.com/2076-3417/16/23/11878)
- **[배경]** Jensen, McShane, Wyner (2009). "Hierarchical Bayesian Modeling of Hitting Performance in Baseball," *Bayesian Analysis*. 1990–2005년 10,280 선수-시즌으로 적합해 2006년을 보류 표본으로 검증했다. 당시 세이버 방법들과 비교했다. — [arXiv](https://arxiv.org/pdf/0902.1360) · [Wharton](https://faculty.wharton.upenn.edu/wp-content/uploads/2009/11/Shanejensen.traj09.pdf)
- 비공식 GitHub 프로젝트: 다음 시즌을 직접 예측하도록 학습한 모델이 Statcast xwOBAcon을 이월하는 방식보다 RMSE가 12% 낮았다(R² 0.399 대 0.225, 학습 511·검증 288 전이). 표본이 작은 예비 결과다. — [GitHub NumberNolan/xwOBA](https://github.com/NumberNolan/xwOBA)

**핫핸드**
- 2020년 블로그 'Statcast Streakiness': 발사각·타구 속도로 타구별 안타 확률을 추정하고 그 주간 변동으로 기복(streakiness)을 쟀다. 안타/아웃만으로는 진짜 기복형 타자를 찾기 어렵지만 타구 조건 자료가 더 유망하다고 했다. 핵심 검증은 과거 기복이 미래 기복을 예측하는지라고 짚었다. — [Baseball with R](https://baseballwithr.wordpress.com/2020/10/12/statcast-streakiness-part-ii/)

### Inferences
- **[재현: 가능]** xwOBA 예측 타당성은 Savant 시즌 리더보드(2015–2025)와 파이프라인의 wOBA로 정확히 재현할 수 있다.
  - 연속 시즌 쌍에서 (xwOBA_t, wOBA_t) → wOBA_{t+1} 회귀를 돌리고, 타석 가중 RMSE와 r²를 계산한다.
  - 두 지표를 함께 넣어 증분 설명력을 본다.
  - 타자와 투수를 분리하고, 스프린트 스피드 상호작용(빠른 타자의 xwOBA 과소평가)을 넣는다. 배럴%·평균 타구 속도도 같은 틀로 비교할 수 있다.
  - 2023년 시프트 금지 이후 xwOBA–wOBA 격차(특히 좌타 당겨치기 타자)가 줄었는지 보면, 위 1절 연구와 연결할 수 있다.
- **[재현: 불가]** 심판·ABS·투구 배합·핫핸드는 투구 단위 자료가 필요하다. 시즌 합계로는 재현할 수 없다.
- **[재현: 부분]** 예측 시스템은 Marcel식 기준선(3년 가중 5/4/3 + 평균 회귀 + 나이 보정)을 Lahman으로 만들 수 있다. 여기에 Savant 공정 지표를 더했을 때 개선되는지 검증할 수 있다. 4절의 베타-이항 회귀 상수와 2절의 노화 곡선이 그대로 입력이 된다.

### Gaps
- ZiPS·Steamer·THE BAT의 방법론을 다룬 동료심사·프리프린트 논문은 찾지 못했다. 공개 문서는 주로 블로그 설명이다.
- 2023–2026년 핫핸드(야구) 학술 논문은 찾지 못했다. **[배경, 미확인]** Green & Zwiebel(MLB 핫핸드, *Management Science*)은 이번 조사에서 원문을 확인하지 못했다.
- xwOBA의 예측 타당성을 다룬 동료심사 학술 논문은 찾지 못했다. 근거는 모두 분석가 블로그다.
- MLB 2026 ABS 챌린지 시스템을 평가한 학술 연구는 찾지 못했다.
