# 야구 바이오메카닉스·투수 부상 연구 동향 (2023–2026)과 공개 데이터로 할 수 있는 것

> 조사일 2026-12-01. 각 항목 끝의 데이터 태그는 그 결과를 재현·확장하는 데 필요한 데이터 등급이다.
> **[S]** 공개 시즌 단위(Lahman 시즌 합계·Appearances·생년월일, Savant 시즌 리더보드) · **[P]** 공개 투구 단위 Statcast(Savant 검색 CSV) ·
> **[I]** 공개 부상·트랜잭션 목록(MLB Stats API IL 기록, Roegele TJ 목록, FanGraphs/Spotrac 부상 기록) · **[L]** 랩·독점 모션캡처 또는 MLB 내부 HITS DB(일반 접근 불가).
> PubMed 링크의 초록은 NCBI E-utilities로 직접 받아 확인했다. "검색 스니펫 기반"이라고 적은 항목은 원문을 열람하지 못한 것이다.

## 1. 투구 바이오메카닉스와 UCL 부상: 구속·팔꿈치 내반 토크·팔 각도·구종·최대 노력 투구·워크로드·피치 클락 (MLB 2024년 12월 보고서 포함)

### Takeaway
2023–2026 연구는 "**팔꿈치 내반(varus) 토크**가 UCL 수술의 측정 가능한 위험 인자"라는 점에서 처음으로 전향적 근거(토크 10 N·m당 위험 +26%)를 얻었고, 공개 Statcast 연구들은 **구속·탈삼진·회전수가 높은 '고성능 표현형'과 오버핸드 팔 각도**가 누적 IL 일수와 연관됨을 보였다. 반면 MLB 2024 보고서의 "구속 추구·최대 노력 투구가 주원인"은 200여 명 인터뷰에 기반한 **정성적 합의**이며, 피치 클락의 영향은 연구마다 엇갈린다(대부분 UCL 발생률 변화 없음, 한 연구는 빠른 템포를 위험 인자로 보고). 거의 모든 공개 데이터 연구는 관찰 연구다.

### Cited Findings

**MLB Report on Pitcher Injuries (2024-12-17) — 정성적 전문가 조사**
- MLB가 2023년 가을 의뢰, 1년간 **200명 이상**(전 MLB 투수, 정형외과·스포츠의학 의사, 바이오메카닉스 연구자, MLB 투수코치, 트레이너, 구단 임원, 에이전트, 사설 투수 개발 코치, 아마추어 관계자) 인터뷰 — [MLB.com, David Adler](https://www.mlb.com/news/mlb-releases-report-on-pitcher-injuries-2024)
- 보고서 분량 62쪽·표 26개 (AP 보도) — [Fox Sports/AP](https://www.foxsports.com/articles/mlb/mlb-study-velocity-max-efforts-likely-causing-pitching-injuries-rule-changes-should-be-considered)
- 핵심 합의: 투수들이 **최대 노력의 구속과 "stuff"(구속·회전·무브먼트)를 추구**하는 것이 부상 증가의 주원인. 2008년 투구 추적 도입 이후 리그 구속 상승이 부상 증가와 **상관**(인과 아님). 개별 투수가 더 세게 던지면 팔꿈치 토크·스트레스 증가 — [MLB.com](https://www.mlb.com/news/mlb-releases-report-on-pitcher-injuries-2024)
- Glenn Fleisig(ASMI, MLB 부상연구 고문): "**The survey does not prove what the issues are, but it shows us what people [in baseball] think the issues are**" — 보고서 스스로 인과를 주장하지 않음 — [MLB.com](https://www.mlb.com/news/mlb-releases-report-on-pitcher-injuries-2024)
- 수치: MLB 투수 IL 등재 **2005년 212건 → 2024년 485건**, 투수 IL 일수 **13,666일 → 32,257일** — [Fox Sports/AP](https://www.foxsports.com/articles/mlb/mlb-study-velocity-max-efforts-likely-causing-pitching-injuries-rule-changes-should-be-considered)
- 시기 변화: 최근 몇 년 부상 정점이 **스프링 트레이닝~개막(3–4월)**으로 이동. 시즌 중 IL 등재는 2021년 이후 4시즌 연속 감소 추세, 개막 후 안정 또는 감소. 원인 가설은 오프시즌 구속 증가·구종 설계·메카닉 변경 집중 — [MLB.com](https://www.mlb.com/news/mlb-releases-report-on-pitcher-injuries-2024)
- 새로 보고된 부상 양상: 광배근·대원근 파열, 늑골 골절, 복사근 염좌. 기여 가능 요인: 웨이티드볼 훈련, 고강도 불펜, 지구력 훈련 감소, 짧은 등판에 강한 노력을 보상하는 워크로드 관리 — [Fox Sports/AP](https://www.foxsports.com/articles/mlb/mlb-study-velocity-max-efforts-likely-causing-pitching-injuries-rule-changes-should-be-considered)
- **피치 클락**: 부상과 연결할 "충분한 합의나 증거 없음". 코로나 단축 시즌의 잔존 효과, 공 표면 그립 불일치도 합의 없는 추정으로 분류 — [Fox Sports/AP](https://www.foxsports.com/articles/mlb/mlb-study-velocity-max-efforts-likely-causing-pitching-injuries-rule-changes-should-be-considered)
- 아마추어로의 "낙수 효과": 쇼케이스·스카우팅이 구속 중심이라 아마추어도 최대 구속을 추구. 퍼펙트게임 내셔널 쇼케이스의 95마일+ 투수 수 급증, UCL 수술 이력을 가진 채 지명되는 투수 증가 — [MLB.com](https://www.mlb.com/news/mlb-releases-report-on-pitcher-injuries-2024)
- 권고: "투수 건강과 내구성의 가치를 높이고 **짧은 최대 노력 투구의 가치를 낮추는**" 규칙 변경(선발이 더 길게 던지게 하는 규칙, 경기·불펜 내 투수 가용 규칙, 투수 교체용 로스터 이동 횟수 제한), Pitch Smart 개정·아마추어 휴식 확대. 과거 사례: 애틀랜틱리그 "double-hook" DH 실험, 2022-06-20 투수 정원 14→13명, 2022년 투수 IL 최소 기간 10일→15일 복원(직전 5년은 10일) — [Fox Sports/AP](https://www.foxsports.com/articles/mlb/mlb-study-velocity-max-efforts-likely-causing-pitching-injuries-rule-changes-should-be-considered); [MLB.com](https://www.mlb.com/news/mlb-releases-report-on-pitcher-injuries-2024)
- 추가 연구 권고 영역: 오프시즌 훈련·시즌 초 워크로드, 비경기 활동, 피로의 정의·측정, 바이오메카닉스·투구 스타일, 해외 리그 데이터, 국내/해외 계약 선수 차이 — [Fox Sports/AP](https://www.foxsports.com/articles/mlb/mlb-study-velocity-max-efforts-likely-causing-pitching-injuries-rule-changes-should-be-considered)

**보고서 전후의 반론·논쟁**
- 2024년 4월 MLBPA(Tony Clark)는 단축된 피치 클락(주자 있을 때 20→18초)이 회복 시간을 줄여 부상을 늘린다고 주장. MLB는 **Johns Hopkins 분석**을 근거로 피치 클락이 부상을 늘렸거나 빠르게 던지는 투수가 더 다친다는 증거가 없다고 반박하고, 구속·회전수 증가를 원인으로 지목. 경쟁위원회는 선수 측 4명 반대 속에 18초 단축 통과 (검색 스니펫 기반) — [ESPN](https://www.espn.com/mlb/story/_/id/39890102/mlbpa-says-shorter-pitch-clock-blame-pitcher-injuries); [MLB.com 반박문](https://mlb.com/amp/news/mlb-response-pitcher-injuries-2024.html); [MLB Trade Rumors](https://mlbtraderumors.com/2024/04/mlb-mlbpa-in-dispute-over-pitch-clocks-impact-on-injuries.html)

**팔꿈치 내반 토크(랩 모션캡처) — 인과에 가장 가까운 근거**
- **Fleisig et al. 2025 (OJSM), 전향적 코호트(Level 2)**: 2015–17년 신인 지명 건강한 프로 투수 **305명**에게 설문·신체검사·MRI·모션캡처 후 2019년까지 추적. 31명 UCL 수술. 수술군 토크 **100.8±18.1 N·m vs 94.3±16.1 N·m**; **토크 10 N·m 증가마다 UCL 수술 위험 26% 증가**. 구속·체격·수술 이력·선발 비중·MRI 이상은 유의하지 않음 — [PubMed 40620726](https://pubmed.ncbi.nlm.nih.gov/40620726/) [L]
- **McCutcheon, Slowik, Fleisig 2025 (OJSM)**: ASMI DB 523명(프로 425·대학 98). 21개 운동학 변수 중 11개가 정규화 토크 분산의 **40%** 설명. 고토크군은 구속↑, 풋컨택 시 어깨 외전·팔꿈치 굴곡↑, 무릎 신전 속도↑, 릴리스 시 반대쪽 몸통 기울기↑, 풋컨택 시 어깨 외회전↓·최대 외회전↓ — [PubMed 39906602](https://pubmed.ncbi.nlm.nih.gov/39906602/) [L]
- **Dowling et al. 2023 (OJSM)**: 프로 182명, 480 Hz. 투수 내에서 초기 팔 경로 30 cm 증가 → 토크 **+1.29 N·m**, 구속 **+0.79 mph**. "짧은 팔 경로"는 토크를 줄이지만 구속도 줄이는 트레이드오프 — [PubMed 38045766](https://pubmed.ncbi.nlm.nih.gov/38045766/) [L]
- **Escamilla et al. 2023 (AJSM)**: 프로 215명. 반대쪽 몸통 기울기 '중간'(쓰리쿼터 팔 각도)군에서 어깨 전방력·팔꿈치 근위력 최대(403 N vs 369/364 N). 오버핸드·사이드암 극단은 상대적으로 낮음 — [PubMed 36811553](https://pubmed.ncbi.nlm.nih.gov/36811553/) [L]
- **Matsui et al. 2026 (JSES)**: 고교 17명. "전완 채찍 각도(FWA)"가 구속과 독립적으로 토크를 강하게 음의 방향으로 예측(표준화 β=−0.844, R²=0.69, LOOCV R²=0.53) — 소표본·횡단면 — [PubMed 41397514](https://pubmed.ncbi.nlm.nih.gov/41397514/) [L]
- **Fleisig et al. 2025 (OJSM)**: 프로·대학 20명. 공 무게 5→6 oz 또는 둘레 5% 증가 시 팔꿈치 내반 토크 감소(구속·브레이크도 감소). 규칙 변경 후보로 제시 — [PubMed 40917602](https://pubmed.ncbi.nlm.nih.gov/40917602/) [L]
- (배경, 2017) 프로 투수 82,000구 투수 내 변동 분석: 토크 증가가 팔 각도 감소·팔 속도 증가와 연관 (검색 스니펫 기반, 원문 미열람) — [Weill Cornell VIVO](https://vivo.weill.cornell.edu/display/pubid28806094) [L]

**구속과 UCL — 공개 데이터 연구**
- (배경) **Chalmers et al. 2016 (AJSM)**: PITCHf/x 2007–2015, 1,327명 중 309명 UCLR. 부상 전 최고 구속 93.3 vs 92.1 mph로 유의, 용량-반응 관계. 다변량에서 최고 구속이 주 예측 인자이나 **모델 설명력은 UCLR 분산의 7%**에 불과, 투구 수는 비유의 — [PubMed 26983459](https://pubmed.ncbi.nlm.nih.gov/26983459/) [P][I]
- **Dillon et al. 2026 (OJSM)**: 2015–2025, 1,000구 이상 1,445명, IL 일수 147,765일(어깨 47,022·팔꿈치 100,743). 음이항 모델(로그 투구 수 offset, 선발 비중 보정)에서 **탈삼진율 IRR 1.24, 포심 구속 IRR 1.18, 포심 회전수 IRR 1.13**(모두 P<.001)이 어깨+팔꿈치 누적 IL 일수와 독립 연관. 관절별로는 **익스텐션이 길수록 어깨 부담↓(IRR 0.87)**, **투구 간 구속 변동(delta)↑이면 팔꿈치 부담↑(IRR 1.08)**. (IRR 단위가 1 SD당인지 초록에 명시 안 됨) — [PubMed 42256893](https://pubmed.ncbi.nlm.nih.gov/42256893/) [P][I]

**팔 각도(Arm angle, Hawk-Eye 기반 Statcast 공개 지표)**
- **Dillon et al. 2026 (OJSM)**: 2020–2025 Hawk-Eye 팔 각도 데이터가 있는 1,000구 이상 927명(평균 39.0°±10.9°). 사이드암(<33.5°, n=255)·쓰리쿼터(n=373)·오버핸드(>44.4°, n=299). IL 86,412일. **1 SD(10.9°) 오버핸드 쪽일수록 IRR 1.09(합산)·1.11(어깨)·1.08(팔꿈치)**; Stuff+·포심 구속 보정 후에도 **IRR 1.12–1.14**. 어깨 부담은 선형 증가, 팔꿈치 부담은 오버핸드 구간(45–57°)에서 정점인 비선형. 성적도 사이드암 쪽이 Stuff+↑·하드히트↓ — [PubMed 42662095](https://pubmed.ncbi.nlm.nih.gov/42662095/) [S][P][I]
- Statcast 팔 각도는 2024년 9월경 공개, 투수 투구 쪽 어깨 위치와 릴리스 시 공 위치를 잇는 선의 수평선 대비 각도 — [FanGraphs](https://blogs.fangraphs.com/more-stats-abs-strike-zone-arm-angles-spin-rate); [MLB.com](https://www.mlb.com/news/how-arm-slot-and-arm-angle-affect-pitches)

**구종(스위퍼·스플리터 등)**
- **Hodakowski et al. 2025 (AJSM)**: 프로 31명, 480 Hz + TrackMan. 투수 내 비교에서 **포심이 구속·최대 토크·누적 토크·부하율 모두 최대**(90.1 N·m) vs 커브 87.5, 슬라이더 87.7, 체인지업 81.3 N·m. 체인지업은 최대 토크는 낮지만 누적 토크 2위. **회전수와 토크는 무관** — [PubMed 39836440](https://pubmed.ncbi.nlm.nih.gov/39836440/) [L]
- **Hodakowski et al. 2025 (AJSM)** 고교 31명: 포심 67.8 N·m > 브레이킹 62.3 > 체인지업 59.0 N·m, 회전수-토크 무관. "구종·회전수보다 워크로드·신체 발달에 집중하라" — [PubMed 41137446](https://pubmed.ncbi.nlm.nih.gov/41137446/) [L]
- **Rahaman et al. 2026 (Clin J Sport Med)**: 2016–2024 어깨 관절와순 수술 27명 vs 리그 평균 6,444명(Savant). **고속 체인지업 OR 1.263**, **스위퍼 사용률 OR 1.071**(사용률 단위당) 위험↑; 저속 체인지업(OR 0.942)·기타 오프스피드(OR 0.929) 위험↓ — 표본 27명 — [PubMed 42723098](https://pubmed.ncbi.nlm.nih.gov/42723098/) [S][I]
- 스위퍼만 따로 측정한 동료심사 토크 연구는 찾지 못함(실무 블로그 수준만 존재) — [Rockland Peak Performance(비동료심사)](https://rocklandpeakperformance.com/?p=29619)

**투구 추적 기반 '부상 전조' 연구 (투구 단위 Statcast)**
- **Mastroianni et al. 2026 (AJSM)**: 2021–2025 UCL 수술 78명 vs 매칭 대조 156명. 부상 전 시즌 **경기 내 구속 변동(P=.012)·수평 릴리스 위치 변동(P=.005)이 큼**; 시즌 후반 릴리스 포인트 내측 이동 → 오프시즌 외측 이동; 부상 시즌 회전수 상승; **IL 등재 전 마지막 5경기 동안 구속 점진적 하락**(대조군은 안정) — [PubMed 41588808](https://pubmed.ncbi.nlm.nih.gov/41588808/) [P][I]
- **Dillon et al. 2025 (OJSM)**: 한 구에 급성 UCL 손상된 7명(2020–25). 부상 투구는 모두 마할라노비스 거리 95백분위 초과 이상치, **구속 −2.1 SD·팔 각도 −1.5 SD**; 직전 5구 누적 이탈이 사례 6/7(86%) vs 대조 1/14(7%) — 표본 7명 — [PubMed 41426271](https://pubmed.ncbi.nlm.nih.gov/41426271/) [P]
- **Dillon et al. 2026 (OJSM)**: 어깨 관절낭-와순 수술 27명 vs 대조 54명, 161,979구. 부상 전 시즌 포심 **+1.46 mph**, 싱커 +1.57 mph, 회전 +0.32 SD, **팔 각도 변동 −0.58 SD(더 일관)**; 수술 전 마지막 5경기 포심 −0.20 mph/경기, 브레이킹 −0.30 mph/경기 — UCL과 반대로 '변동이 적음'이 위험 프로필 — [PubMed 42719368](https://pubmed.ncbi.nlm.nih.gov/42719368/) [P][I]
- **Dillon et al. 2026 (AJSM)**: 비수술 전완 굴곡근 염좌 123명 vs 매칭 246명(2015–2024). 복귀 1년 내 UCL 수술 **9.8% vs 4.1%(HR 3.0, 95% CI 1.17–7.68)**, 2년에는 비유의(HR 1.86). 복귀까지 오래 걸린 경우 위험↓(8–26일 복귀 18.8% → 171–347일 0%). 구속·워크로드는 비유의 — [PubMed 42802907](https://pubmed.ncbi.nlm.nih.gov/42802907/) [I][S]

**워크로드·휴식**
- **Waldrop et al. 2024 (Clin J Sport Med)**: 2022–23 선발투수, 팀 평균 휴식 >5일 그룹이 1,000구당 근골격 IL 일수 10.7 vs 13.6일(**IRR 0.78**, 95% CI 0.72–0.85). IL 등재 건수는 비유의(IRR 0.70, P=.17). 팀 단위 집계·관찰 연구 — [PubMed 39292010](https://pubmed.ncbi.nlm.nih.gov/39292010/) [I] (+경기 로그 필요)
- **Dillon et al. 2026 (OJSM)** 2015–2025 어깨·팔꿈치 IL: **구원 1,000구당 IL 27.4일 vs 선발 15.3일**(투구당 부담 약 80% 높음) — [PubMed 42404926](https://pubmed.ncbi.nlm.nih.gov/42404926/) [S][I]
- **Kholodovsky et al. 2024 (OJSM)**: 유니버설 DH 도입(2022) 후 투수 부상률 6.58→5.60/1,000 AGE(P=.02), NL 7.62→6.26; 허벅지·손/손목 부상 감소 — [PubMed 39555322](https://pubmed.ncbi.nlm.nih.gov/39555322/) [S][I]

**피치 클락 (2023 도입) — 결과가 엇갈림**
- **Card et al. 2025 (OJSM)**: UCL 파열/1,000이닝 **도입 전(2021–22) 0.63 vs 후(2023–24) 0.67(P=.73)**. 다만 도입 후 부상 투수는 부상 전 투구 수 721 vs 442, 이닝 45.7 vs 26.5로 더 많이 던진 뒤 다침; 더 젊음(28.4 vs 31.0세) — [PubMed 40933948](https://pubmed.ncbi.nlm.nih.gov/40933948/) [S][I]
- **Mastroianni et al. 2025 (OJSM)**: 2018–2024 UCL 수술 시즌별 수 차이 없음(P=.64), 단 **시즌 초반 수술 경향↑(P=.04)**, 선발 비중↑. 사례 52 vs 대조 104에서 피치 타이머 사용 시간·빠른 투구 비율·구속·회전·Stuff+ 차이 없음 — [PubMed 41170295](https://pubmed.ncbi.nlm.nih.gov/41170295/) [P][I]
- **Lavi et al. 2026 (OJSM)**: 시즌별 최다 투구 200명(800 투수-시즌, 290명). 부상 비율 **50.4%→39.3%(P=.003)**, 첫 부상까지 142.8→160.9일; 상대 타자 525→575 — [PubMed 41625507](https://pubmed.ncbi.nlm.nih.gov/41625507/) [S][I]
- **반대 결과 — Ashy et al. 2026 (Arthroscopy)**: 2022·2023 모두 Statcast 70구+ 537명. 투구 간격 20.5→17.1초. **간격 1초 단축마다 부상 오즈 +19%(aOR 1.19, 95% CI 1.05–1.34)**, 나이 1세당 aOR 1.11, **선발 aOR 2.20** — [PubMed 41988849](https://pubmed.ncbi.nlm.nih.gov/41988849/) [P][I]; 동반 사설 "Time Between Pitches Matters" — [PubMed 42001115](https://pubmed.ncbi.nlm.nih.gov/42001115/)

### Inferences
- **구속 vs 토크의 불일치**: 공개 데이터 연구(Chalmers, Dillon)는 구속을 위험 표지로 잡지만, 토크를 직접 잰 유일한 전향 연구(Fleisig 2025)에서는 토크 보정 시 구속이 비유의였다. 구속은 토크의 대리 변수일 뿐이고 같은 구속에서도 메카닉에 따라 토크가 크게 다르다(분산 40%만 설명). 공개 데이터로는 "구속이 위험을 일으킨다"가 아니라 "고구속 투수 집단에서 IL이 많다"까지만 말할 수 있다.
- **IL 건수 장기 비교의 측정 함정**: 2005→2024 IL 비교는 2017–2021 10일 IL(투수 포함) 시기와 2022년 15일 복원, 로스터 규칙 변화가 섞여 있다. IL '건수'보다 '일수'나 수술(TJ) 같은 경성 결과가 시대 비교에 덜 민감하다.
- **피치 클락 연구의 분모 차이**: Card(1,000이닝당), Lavi(상위 200명 부상 비율), Ashy(2023 단일 시즌, 템포 변화량) — 결과 정의·표본이 달라 서로 모순이라 단정하기 어렵다. Ashy의 '선발 aOR 2.20'과 Dillon의 '구원 투구당 부담 80%↑'도 분모(선수 vs 투구 수)가 달라 양립 가능하다.
- **사용자 파이프라인에서 재현 가능한 설계**:
  1. Dillon 2026 팔 각도 연구의 시즌 단위 재현: Savant 팔 각도(2020+) × Lahman BFP/IPouts(노출 offset) × MLB Stats API IL 일수 → 음이항 회귀. DuckDB에서 집계 후 Python statsmodels로 적합. [S][I]
  2. Card 2025식 "UCL 수술/1,000이닝" 시계열: Roegele TJ 목록(연도·선수) ÷ Lahman 리그 IPouts 합. 1974년 이후 장기 추세와 피치 클락 전후 비교 가능. [S][I]
  3. Chalmers 2016 갱신: Savant 시즌 포심 구속 + TJ 목록으로 시즌 단위 이산시간 생존모형(나이·BMI·선발 비중 보정). [S][I]
  4. 투구 단위 경고 신호(Mastroianni·Dillon)는 시즌 리더보드로는 불가 — Savant 검색 CSV(투구 단위)를 받아야 한다. [P]

### Gaps
- MLB 보고서 PDF 원문(62쪽)은 직접 열람하지 못했다(DocumentCloud 링크가 HTML 반환). 보고서 내 구속 추세 수치, 표 26개의 내용은 언론 요약에만 의존했다.
- 2024년 12월 보고서 발표 직후 MLBPA의 공식 반응은 확인하지 못했다(찾은 MLBPA 비판은 2024년 4월 것).
- Johns Hopkins 피치 클락 분석의 원문·방법론은 찾지 못했다(MLB 반박문 언급만).
- 스위퍼·스플리터의 팔꿈치 토크를 직접 측정한 동료심사 연구, 스플리터 사용과 UCL 위험을 다룬 연구는 찾지 못했다.
- '최대 노력(max effort)'을 정량화한 연구(예: 투수 개인 최고 구속 대비 비율과 부상)는 찾지 못했다.
- 2024 Hawk-Eye 팔 각도와 랩에서 측정한 팔 각도(arm slot) 정의가 달라 값이 다르다(KinaTrax 대학 투수 평균 59.4° vs Statcast MLB 평균 39.0°) — 두 정의의 환산 근거는 찾지 못했다.

## 2. 동료심사 문헌: TJ 수술 발생 추세, 복귀 후 성적(구속·ERA), 재수술률, internal brace vs 재건술

### Takeaway
프로 UCL 수술은 꾸준히 증가 중이며(MLB·MiLB 2010–2023 2,281건, 연도별 증가 R²=0.82), **internal brace(봉합 테이프) 보강술**이 빠르게 늘고 있다. 일차 재건술 후 MLB 투수의 약 76–93%가 복귀하고 구속은 대체로 2시즌째 회복되지만 "완전한 성적 회복"은 구종별 44% 이하다. **재수술(revision)** 결과는 뚜렷이 나빠 같은 레벨 복귀 58%, 3년 내 MLB 복귀 63% 수준이다. Internal brace 단독 복구는 복귀가 빠르나(투수 약 13.5개월) 표본이 작고 선택 편향이 크다.

### Cited Findings

**발생 추세**
- **Meta et al. 2025 (OJSM)**: MLB 내부 **HITS DB**, 2010–2023 프로 투수 MUCL 수술 **2,281건**. 수술 수 연도별 증가(R²=0.821), **internal brace 보강 재건술 증가(R²=0.896)**. MLB 투수 RTP 93% vs 같은 레벨 복귀(RTSL) 71%; MiLB 76% vs 74%. 재수술 후 RTP 71% vs 일차 80%. RTP 평균 470±135일, RTSL 499±153일 — [PubMed 40630505](https://pubmed.ncbi.nlm.nih.gov/40630505/) [L](HITS)
- **Almonroeder et al. 2024 (Clin J Sport Med)**: **오픈소스 DB**(1974–2024 MLB·MiLB의 알려진 모든 UCLR; Roegele 목록으로 추정) 투수 1,801명(수술 당시 24.5±3.9세). 변화점 분석: MLB **1989·2000·2012년**, MiLB 2001·2009·2013년에 증가 단계 변화. MiLB 수술 수가 MLB보다 많음 — [PubMed 39718384](https://pubmed.ncbi.nlm.nih.gov/39718384/) [I]
- Roegele TJ 목록은 2026년 기준 **2,700명 이상**의 프로 선수 수록 — [FanGraphs, Tommy John 부고(2026)](https://blogs.fangraphs.com/tommy-john-1943-2026-crafty-lefty-and-first-recipient-of-a-game-changing-surgery/)
- 2025년 MLB 투수의 **39.1%**가 경력 중 언젠가(유소년 포함) TJ 수술을 받았다는 Roegele 집계 (검색 스니펫 기반, 원문 미열람) — [SI/On SI](https://www.si.com/mlb/tigers/onsi/news/tigers-top-startling-list-pitchers-tommy-john-surgery)
- **HITS 스코핑 리뷰(Lezak et al. 2026, OJSM)**: 2011–2016 HITS 기록 49,955건 부상·722,176일 결장. UCL 부상은 빈도 6위지만 **수술의 46%, 시즌 아웃의 60%**. UCLR 후 RTP 73–84%; 회전근개 수술은 14–42%로 매우 나쁨 — [PubMed 41798093](https://pubmed.ncbi.nlm.nih.gov/41798093/) [L]

**일차 재건술 후 복귀·성적**
- **Hones et al. 2024 (Arthroscopy), 체계적 문헌고찰**: 25편·2,100 팔꿈치. 일차 UCLR 후 RTP 336–615일(57–100%), RTSP 330–513일(61–95%); 재수술 후 RTSP 42–78%. 연구 간 이질성 큼 — [PubMed 38340970](https://pubmed.ncbi.nlm.nih.gov/38340970/)
- **Quinn et al. 2025 (AJSM)**: 2017–2021 UCLR 43명 vs 나이 매칭 86명. **복귀 첫 시즌 종합 성적 유의 하락(P=.032), 두 번째 시즌 회복(P=.287)**. 오프스피드 회전수 첫 시즌만 감소. 포심 구속·회전수 증가가 우수한 성적과 연관 — [PubMed 40123126](https://pubmed.ncbi.nlm.nih.gov/40123126/) [P]
- **Mastroianni et al. 2026 (OJSM)**: 2017–2023 일차 UCL 재건·복구 129명(구종 분석 54명). **모든 구종이 복귀 2시즌째 수술 전 평균 구속 회복**, 익스텐션은 유의하게 길어짐, 3시즌째 구속·회전 회복 약 70%. 그러나 **어떤 구종도 '완전 성적 회복' 비율 44% 초과 못 함**(체인지업이 최선); 포심·슬라이더는 Stuff+/Location+/Pitching+ 대부분 회복, 싱커·커브·체인지업·커터·**스플리터**는 덜 회복 — [PubMed 41982310](https://pubmed.ncbi.nlm.nih.gov/41982310/) [P]
- **Chang et al. 2026 (OJSM)**: 2015–2021 일차 UCLR 174명 중 **75.9%가 이전 레벨 복귀**(3시즌 내 MLB 복귀·100구+). 실패군은 구원 비중↑·이닝↓·FIP/ERA/WAR 나쁨; **부상 전 WAR <0.15가 위험 컷오프(AUC 0.771)**. 포심 지표 차이는 없음 — [PubMed 42117063](https://pubmed.ncbi.nlm.nih.gov/42117063/) [S][I]
- **Kriz et al. 2026 (JSES Int)**: 2011–2020 상위 5라운드 지명 투수 851명 중 **281명(33.0%)이 UCLR**. 이른 시기(≤19.5세) 수술군은 복귀 19.8개월 vs 늦은 시기(≥25.7세) 15.4개월, MLB 통산 수입도 낮음 — [PubMed 41459024](https://pubmed.ncbi.nlm.nih.gov/41459024/) [S][I]

**재수술(revision)**
- **Erickson et al. 2025 (AJSM)**: HITS, 2010–2023 재수술 **191명**(26.0세, 68% MiLB). 일차-재수술 간격 평균 **45개월(1,381일)**. RTP **72%**(556일), **RTSL 58%**(604일). 이식건은 햄스트링 47%·장장근 35% — [PubMed 40035615](https://pubmed.ncbi.nlm.nih.gov/40035615/) [L]
- **Mastroianni et al. 2026 (OJSM)**: 2014–2024 MLB 재수술 61명. RTP 1년 1.6%·2년 44.1%·**3년 63.2%**(일차는 2년 71.9%·3년 82%). 수술 전 fWAR 회복 **14.3%**, 3시즌째 완전 성적 회복 16.7%. Stuff+ 하락이 가장 뚜렷 — [PubMed 42311343](https://pubmed.ncbi.nlm.nih.gov/42311343/) [P][I]

**Internal brace(봉합 테이프 보강 복구) vs 재건술**
- **Wardell et al. 2026/2027 (JSES Int)**: 2016–2024 UCL 복구+봉합 테이프 MLB 선수 22명. MLB 복귀 **81.8%**, 투수 평균 **13.5개월**(야수 7.5개월). 수술 전후 ERA 3.66→3.95, 포심 93.0→92.7 mph, 회전 2,241→2,235 rpm 모두 비유의 — 표본 22명 — [PubMed 43065380](https://pubmed.ncbi.nlm.nih.gov/43065380/) [P][I]
- **Malige et al. 2024 (Clin Shoulder Elb)**: 2016–2021 internal brace 복구 투수 11명. MLB 투수 4/5(80%) 9.55개월 만에 복귀, MiLB 17.5개월 — [PubMed 39138948](https://pubmed.ncbi.nlm.nih.gov/39138948/) [I]
- 2024 Arthroscopy 체계적 고찰은 "봉합 보강 복구가 재건술과 생체역학적으로 동등하고 임상 결과 우수"라고 결론(제목 기준, 초록 미확인); 동반 사설은 "**근위·원위 파열이며 조직 상태가 좋은 경우**" 복구가 나을 수 있다고 한정 — [PubMed 37832744](https://pubmed.ncbi.nlm.nih.gov/37832744/); [PubMed 38219110](https://pubmed.ncbi.nlm.nih.gov/38219110/)
- 2025 AJSM: 재건술 + 봉합 테이프 보강(hybrid)으로 복귀 단축을 목표로 한 술기 보고 — [PubMed 41234158](https://pubmed.ncbi.nlm.nih.gov/41234158/) (제목 기준)

### Inferences
- 복구(repair)와 재건(reconstruction)의 결과 비교는 **적응증 선택 편향**(부분·끝단 파열, 조직 양호 → 복구)이 커서 공개 데이터로 인과 비교가 불가능하다. 공개 목록이 술식(재건/복구/보강)을 일관되게 기록하지 않는 점도 문제다(아래 6절).
- 사용자 파이프라인 연구 후보: (a) Lahman으로 "TJ 이후 커리어 생존 분석" — 수술 연도 이후 시즌별 출장 여부·IPouts·ERA/FIP를 대조군(나이·이닝 매칭)과 비교 [S][I]; (b) Chang 2026의 "부상 전 WAR <0.15" 기준을 프로젝트 자체 WAR(이미 파이프라인에 있음)로 재검증 [S][I]; (c) Savant 시즌 구속으로 "복귀 1·2·3시즌 구속 회복 곡선" 재현(Quinn·Mastroianni 대조) [S]; (d) 재수술 간격(평균 45개월) 분포를 Roegele 목록으로 검증 [I].
- 복귀율은 정의(any level vs same level vs MLB 100구+)에 따라 58–93%로 크게 달라지므로, 재현 시 정의를 명시해야 한다.

### Gaps
- 공개 데이터로 internal brace vs 재건술의 **재파열률**을 비교한 연구는 찾지 못했다.
- HITS 기반 연구(Meta, Erickson)의 수치는 공개 목록 기반 수치와 직접 대조한 연구를 찾지 못했다(공개 목록의 MiLB 누락 정도 미정량).
- 아마추어(고교·대학) TJ 발생률의 2023–2026 수치는 이번 조사에서 확보하지 못했다.

## 3. 공개 바이오메카닉스 데이터: Driveline OpenBiomechanics, 마커리스 모션캡처(Hawk-Eye·KinaTrax), MLB/Statcast 공개분

### Takeaway
Driveline OBP는 **투수 100명·411구(포심만), 타자 98명·677스윙**의 마커 기반 3D 데이터(360 Hz)를 공개하지만 대부분 대학 선수이고 **비상업 라이선스 + 프로 구단·금융분석 종사자 사용 금지** 조항이 있다. 경기 중 마커리스(Hawk-Eye, KinaTrax)는 랩 마커 기반 대비 관절 위치 오차 약 5–6 cm로 회전 변수 정확도가 낮다. MLB가 Hawk-Eye 포즈 추적에서 공개한 투수 지표는 사실상 **팔 각도(2020년~ 데이터, 2024년 공개)**와 기존 **익스텐션**이며, 관절 토크·전신 골격 데이터는 공개되지 않았다.

### Cited Findings

**Driveline OpenBiomechanics Project (OBP)**
- 구성: **Baseball Pitching 100명·411 포심 시도**(포심만), **Baseball Hitting 98명·677 스윙**(HitTrax 짝 604행), **High Performance 1,162명·1,934건 평가**(포스플레이트·체력 평가), Computer Vision(OpenCV 예제·다중 카메라 보정). 정제된 C3D, 전체 시계열, 주요 지점(POI) 지표 제공 — [GitHub drivelineresearch/openbiomechanics](https://github.com/drivelineresearch/openbiomechanics) [L→공개]
- 측정: 마커 기반 모션캡처, 마커 데이터 **360 Hz**, 포스플레이트 1,080 Hz. POI 예: `pitch_speed_mph`, `elbow_varus_moment`. "대부분 대학 수준" 선수. IRB: WCG IRB #WB-DLR-115 — [GitHub](https://github.com/drivelineresearch/openbiomechanics)
- 라이선스: 코드 MIT, 데이터 **CC BY-NC-SA 4.0 + 추가 제외 조항**(프로 스포츠 조직·금융분석 회사의 직원·계약자·주요 주주는 어떤 목적이든 사용 금지, 상업 이용은 별도 서면 라이선스) — [GitHub](https://github.com/drivelineresearch/openbiomechanics)
- OBP 활용 논문: **Perrett et al. 2024 (J Appl Biomech)** — 뒷다리 회전·앞무릎 신전이 투수 구속·타자 배트 속도 모두와 연관 — [PubMed 37939700](https://pubmed.ncbi.nlm.nih.gov/37939700/); **Zhang et al. 2026 (Sports)** — 411구·100명으로 구속 보정 팔꿈치·어깨 부하 프로필 구성, 고구속-저부하군은 앞무릎 신전 변화가 작음(6.6° vs 19.9°) — 군 간 비교가 거의 전적으로 투수 간 차이라고 저자 스스로 한계 명시 — [PubMed 42646876](https://pubmed.ncbi.nlm.nih.gov/42646876/)

**마커리스 모션캡처의 정확도·특성**
- **Aguinaldo et al. 2026 (J Sports Sci)**: 대학 투수 18명을 마커 기반·**Hawk-Eye(구장 설치)**·Theia3D(휴대용)로 동시 촬영. 관절 위치 평균 오차(MPJPE) **Hawk-Eye 56.6±9.4 mm**, Theia3D 52.0±12.3 mm. 보폭은 일치도 높음(CCC>0.85), **어깨 회전 변수는 변동 큼** — [PubMed 41294254](https://pubmed.ncbi.nlm.nih.gov/41294254/)
- **Lerch et al. 2025 (J Biomech)**: 랩 마커 기반 30명 vs 경기 중 마커리스 30명(NCAA D1). 10구 내 변동성은 10개 변수 중 2개(최대 어깨 외회전, 그 순간 팔꿈치 굴곡)만 마커리스가 더 큼; **평균값은 시스템 간 큰 차이** — [PubMed 40418881](https://pubmed.ncbi.nlm.nih.gov/40418881/)
- **Giordano et al. 2025 (Int J Sports Med)**: 경기 중 대학 투수 183명. **경기 중에는 투수 내 구속-팔 부하(kinetics) 관계가 약하고 등판마다 일정하지 않음** — 랩 연구(구속↑=토크↑)와 다른 결과 — [PubMed 40541236](https://pubmed.ncbi.nlm.nih.gov/40541236/)
- **Giordano et al. 2024 (OJSM)**: SEC 구장 2곳 **KinaTrax 300 Hz 카메라 8대**, 2023 시즌 51명·509 포심. 평균 91.5 mph, 보폭 1.41 m, **팔 각도 59.4°±9.3°**, 상완 각도 72.9° — 경기 중 마커리스 규준값 — [PubMed 39524323](https://pubmed.ncbi.nlm.nih.gov/39524323/)
- 2026 Sports Med Health Sci: 마커리스 상지 운동학으로 팔꿈치 외반 토크 예측 시도(제목 기준) — [PubMed 42282452](https://pubmed.ncbi.nlm.nih.gov/42282452/)

**MLB/Statcast가 공개한 Hawk-Eye 유래 지표**
- Hawk-Eye는 2020년 기존 카메라+레이더 시스템을 대체, 선수 생체역학 추적 개선 — [MLB.com Statcast glossary](https://mlb.com/glossary/statcast)
- **팔 각도**: Savant 리더보드 CSV에서 컬럼 `ball_angle`, `relative_release_ball_x`, `release_ball_z`, `relative_shoulder_x`, `shoulder_z`, `n_pitches` 확인(2025 시즌, 2026-12-01 직접 호출) — [Baseball Savant Arm Angle 리더보드](https://baseballsavant.mlb.com/leaderboard/pitcher-arm-angles) [S]. 2020–2025 데이터 존재(Dillon 2026이 이 기간 사용) — [PubMed 42662095](https://pubmed.ncbi.nlm.nih.gov/42662095/)
- 2026 Savant 신규 공개는 ABS 챌린지 대시보드, 스트라이크존 기준 변경(2026부터 홈플레이트 중간 지점·타자 키 기준), 선수 비교 도구, 스윙 타이밍·미스 거리 리더보드 등이며 **투수 바이오메카닉스(관절 각·부하) 지표는 찾지 못함** — [Savant changelog](https://baseballsavant.mlb.com/changelog); [Savant 2026-02-19](https://baseballsavant.mlb.com/changelog/2026-02-19-new-strike-zone-images)

### Inferences
- OBP 라이선스의 "금융분석 회사" 제외 조항은 사용자의 소속에 따라 사용 자체가 금지될 수 있다. 개인·비상업 연구라면 사용 가능하지만, 결과물(파생 데이터)도 CC BY-NC-SA로 공유해야 한다(동일조건변경허락).
- OBP는 **선수-시즌 ID가 없어** Lahman·Savant와 결합할 수 없다. 대신 "구속 대비 팔꿈치 토크" 같은 랩 관계식을 OBP로 추정하고, 그 관계를 Savant 시즌 구속에 적용하는 **2단계 대리 지표**는 가능하나, 경기 중에는 그 관계가 약하다는 Giordano 2025 결과 때문에 타당성이 의문이다.
- Statcast에서 바이오메카닉스 대리로 쓸 수 있는 시즌 지표: 팔 각도·릴리스 높이/측면(어깨 위치 포함)·익스텐션·구속·회전수. Dillon 2026 결과(익스텐션↑ → 어깨 부담↓, 오버핸드 → 부담↑)를 사용자 파이프라인에서 재현하기 좋다.
- Hawk-Eye 관절 위치 오차(약 5.7 cm)를 감안하면, MLB가 골격 데이터를 공개하더라도 어깨 회전 기반 지표는 노이즈가 크고 보폭 같은 큰 분절 지표가 더 신뢰할 만하다.

### Gaps
- MLB가 2025–2026에 Hawk-Eye 골격 추적 기반 투수 지표(관절 각, 몸통 회전, 토크 추정)를 공개했다는 근거는 찾지 못했다. 2025년 Savant의 타자 스탠스 관련 리더보드가 Hawk-Eye 포즈 데이터를 쓰는지는 확인하지 못했다.
- KinaTrax의 MLB 구장 설치 현황과 데이터 접근 정책은 확인하지 못했다(팀 독점으로 추정되나 근거 미확보).
- OBP의 전체 POI 변수 목록·메타데이터(나이·키·몸무게 컬럼)는 GitHub 첫 페이지에 없어 미확인(Zhang 2026이 체중·키·나이·레벨로 보정한 것으로 보아 존재하는 것으로 추정).

## 4. 타격 바이오메카닉스: 배트 속도, 스윙 운동학, 키네매틱 시퀀스, Statcast 배트 트래킹

### Takeaway
2024–2026 연구는 배트 속도의 하체 기여(앞발 지면반력 r≈0.6–0.66)와 엉덩이-어깨 분리각(1°당 +0.05 m/s, 경기 중 3,958스윙)을 정량화했고, **접촉 깊이(contact depth)**가 최대 배트 속도·어택 앵글을 강하게 좌우하는 교란 변수임을 보였다. Statcast는 2024년 배트 트래킹(배트 속도·스윙 길이 등), 2025년 5월 스윙 경로·어택 앵글을 공개해 시즌 단위로 받을 수 있지만, 배트 속도 노화 곡선은 아직 정량 연구가 없다.

### Cited Findings
- **Orishimo et al. 2024 (Sports Biomech)**: 대학 20명 티배팅, 500 Hz 모션캡처 + 포스플레이트. 평균 배트 속도 30±2 m/s. **앞발 수직 GRF(r=0.622)·후방 GRF(r=−0.574)·합성 GRF(r=0.662)**가 배트 속도와 상관; 변수 조합으로 설명력 추가 향상 없음 — [PubMed 37853750](https://pubmed.ncbi.nlm.nih.gov/37853750/) [L]
- **Hoechstetter et al. 2026 (J Biomech)**: NCAA D1 경기 중 마커리스 + 볼 트래킹, **247명·3,958스윙**. 다층모형에서 엉덩이-어깨 분리각(HSSA) **1° 증가 → 배트 속도 +0.05 m/s**(타자 내·타자 간 모두); 접촉 깊이 1 cm → +0.036–0.040 m/s. 효과 크기는 작고 개인차 있음 — [PubMed 42710169](https://pubmed.ncbi.nlm.nih.gov/42710169/) [L]
- **Giordano et al. 2026 (Sports)**: D1 경기 239명·2,779 타구. 평균 접촉 깊이 무게중심 앞 20.1±7.2인치. 접촉 깊이가 **최대 스윙 속도의 20%(r²=0.20)** 설명, 접촉 순간 스윙 속도와는 무관(r²=0.01), 타구속도는 약하게(r²=0.04). 수직·수평 어택 앵글 구조가 접촉 깊이 분산의 80% 설명 — [PubMed 42646868](https://pubmed.ncbi.nlm.nih.gov/42646868/) [L]
- **Perrett et al. 2024 (J Appl Biomech)**: OBP 데이터로 뒷다리 회전·앞무릎 신전이 배트 속도와 연관 — [PubMed 37939700](https://pubmed.ncbi.nlm.nih.gov/37939700/) [공개 랩 데이터]
- (배경) 배트 속도와 접촉점은 공선성이 있어 함께 해석해야 한다는 실무 분석 — [Pitcher List](https://pitcherlist.com/bat-speed-and-contact-point-are-inextricable-from-each-other/)
- **Statcast 배트 트래킹**: 2024년 공개(2023 후반기 데이터 추가). 시즌 리더보드 CSV 컬럼 `avg_bat_speed`, `hard_swing_rate`, `squared_up_per_bat_contact`, `squared_up_per_swing`, `blast_per_bat_contact`, `blast_per_swing`, `swing_length`, `swords`, `swings_competitive` 등 확인(2026-12-01 직접 호출) — [Baseball Savant Bat Tracking](https://baseballsavant.mlb.com/leaderboard/bat-tracking); [FanGraphs, Early Notes on the New Bat Speed Data Release](https://blogs.fangraphs.com/early-notes-on-the-new-bat-speed-data-release) [S]
- **2025-05 스윙 경로·어택 앵글 공개**: 스윙 경로(접촉 전 40 ms 동안 배트 경로의 수직 기울기), 어택 앵글(접촉 순간 스윗스팟의 수직 진행 각, **5–20°를 "이상적"**으로 정의), 어택 방향, 이상적 어택 앵글 비율 — [Savant changelog 2025-05-20](https://baseballsavant.mlb.com/changelog/2025-05-20-swing-path-attack-angle); [MLB.com, 4 new swing metrics](https://www.mlb.com/news/new-statcast-swing-metrics-2025) [S][P]
- 2026 Savant에 스윙 타이밍·미스 거리 리더보드 추가 — [Savant changelog](https://baseballsavant.mlb.com/changelog)
- 배트 속도 노화: MLB.com은 "배트 속도 노화 감소가 보통 30세 무렵 시작"이라 언급하나 곡선·연구 제시 없음; FanGraphs도 연도가 쌓여야 노화 곡선을 만들 수 있다고 명시 — [MLB.com](https://www.mlb.com/news/orioles-outfielders-among-top-bat-speed-gainers); [FanGraphs](https://blogs.fangraphs.com/early-notes-on-the-new-bat-speed-data-release)
- 부상 후 배트 속도 하락 사례(손 부상 후 첫 달 약 2 mph 하락) — [FanGraphs](https://blogs.fangraphs.com/early-notes-on-the-new-bat-speed-data-release)

### Inferences
- 2023H2–2026 배트 트래킹이 3시즌 이상 쌓였으므로, **배트 속도 노화 곡선(delta method)**은 공개 시즌 데이터 + Lahman 생년월일(6월 30일 기준 나이, 프로젝트 `lib/age.ts`와 동일 규칙)로 지금 만들 수 있는 미개척 주제다. 생존 편향 보정(하락한 선수의 이탈)이 핵심.
- 접촉 깊이 교란(Giordano 2026) 때문에 시즌 평균 배트 속도의 연도 변화는 메카닉 변화가 아니라 접촉점 변화일 수 있다. Savant 투구 단위 데이터의 접촉점 관련 필드가 있다면 보정 변수로 써야 한다.
- 키네매틱 시퀀스(골반→몸통→팔→배트 순서·시점) 자체는 공개 MLB 데이터로 측정 불가 — 랩([L]) 또는 OBP 타격 모듈(98명)로만 가능.

### Gaps
- 2023–2026 PubMed에서 "kinematic sequence hitting baseball"로 동료심사 논문을 찾지 못했다(검색 결과 0건). 키네매틱 시퀀스와 배트 속도의 최신 정량 근거는 미확보.
- Statcast 배트 트래킹 지표를 동료심사 논문에서 검증·활용한 연구는 이번 조사에서 확인하지 못했다(2025 arXiv 프리프린트만 존재 — [arXiv 2507.01238](https://www.arxiv.org/pdf/2507.01238), 내용 미확인).
- 타격 관련 부상(복사근·손목 유구골)과 배트 속도의 관계 연구는 찾지 못했다.

## 5. 노화와 워크로드: 구속·성적 노화 곡선, 나이·사용량에 따른 부상 위험 (Lahman 시즌 이닝 + Savant 구속으로 재현 가능한 것)

### Takeaway
구속 노화 곡선의 표준 참조는 여전히 2010년대 FanGraphs 분석(20대 초반 정점, 26세까지 약 1 mph, 21→38세 약 4 mph 감소)이고, 최근 투수들이 구속을 더 오래 유지한다는 관찰은 있으나 2023–2026 정량 갱신 연구는 찾지 못했다. 나이와 부상의 관계는 방향이 엇갈린다(피치 클락 첫해 나이 1세당 부상 오즈 +11% vs 피치 클락 후 UCL 부상 투수가 더 젊음; Chalmers는 젊은 나이가 UCLR 예측 인자). 이 영역은 **Lahman(나이·IPouts·BFP·GS) + Savant(구속) + 공개 IL/TJ 목록**으로 상당 부분 재현 가능하다.

### Cited Findings
- (배경, 2010년대) Petti(FanGraphs): 평균 투수 포심은 20대 초반 정점, **26세까지 꾸준히 약 1 mph 하락**, 이후 30대까지 가파르게 하락 — [FanGraphs, Maintaining Velocity](https://blogs.fangraphs.com/pitcher-aging-curves-maintaining-velocity); 21→38세 약 **4 mph** 하락 — [FanGraphs, Introduction](https://blogs.fangraphs.com/?p=84093)
- (배경) 같은 데이터의 다른 해석: 28세까지 정점 대비 0.5 mph 이내, 29세부터 약 1 mph 손실 후 가속 — 방법론에 따라 정점 나이 추정이 다름 — [FanGraphs, Introduction](https://blogs.fangraphs.com/?p=84093)
- (배경) 구원은 구속 손실에 더 민감: 구원은 34세에 K/9가 정점 대비 2개 이상 감소, 선발은 39세에야 그 정도 감소 — [FanGraphs, Starters and Relievers](https://blogs.fangraphs.com/pitcher-aging-curves-starters-and-relievers/)
- (배경) 생존 편향: 비효율적인 노장 선발은 선발로 남지 않아 곡선 기울기가 인위적으로 완만해질 수 있음; Tango 재검토는 최근 투수들이 나이 들어도 구속을 더 유지한다고 관찰 — [FanGraphs](https://blogs.fangraphs.com/pitcher-aging-curves-starters-and-relievers/); [THT/FanGraphs, Aging Curves Revisited](https://tht.fangraphs.com/aging-curves-revisited-damn-strikeouts/)
- "Stuff"(구위 모델)와 노화를 다룬 커뮤니티 분석 존재(날짜·내용 미열람) — [FanGraphs Community, "Stuff" and Father Time](https://community.fangraphs.com/stuff-and-father-time/)
- 나이와 부상: **Ashy 2026** 2023 시즌 나이 1세당 부상 aOR **1.11**(95% CI 1.05–1.17) — [PubMed 41988849](https://pubmed.ncbi.nlm.nih.gov/41988849/) [S][P][I]; **Card 2025** 피치 클락 후 UCL 부상 투수 평균 28.4세 vs 이전 31.0세 — [PubMed 40933948](https://pubmed.ncbi.nlm.nih.gov/40933948/); **Chalmers 2016** 젊은 나이가 UCLR의 2차 예측 인자 — [PubMed 26983459](https://pubmed.ncbi.nlm.nih.gov/26983459/)
- 첫 UCLR 시기: 상위 지명 투수의 33%가 UCLR, 이른 수술(≤19.5세)일수록 복귀 기간↑·수입↓ — [PubMed 41459024](https://pubmed.ncbi.nlm.nih.gov/41459024/)
- 워크로드: Chalmers 2016에서 시즌 투구 수는 UCLR 비예측(부상 전 투수의 연간 투구 수가 오히려 적음) — [PubMed 26983459](https://pubmed.ncbi.nlm.nih.gov/26983459/); Card 2025 피치 클락 후 부상 전 워크로드 증가 — [PubMed 40933948](https://pubmed.ncbi.nlm.nih.gov/40933948/); 휴식일 >5일 팀 IL 일수 IRR 0.78 — [PubMed 39292010](https://pubmed.ncbi.nlm.nih.gov/39292010/); 구원 투구당 IL 부담 약 80%↑ — [PubMed 42404926](https://pubmed.ncbi.nlm.nih.gov/42404926/)
- 장기 IL 추세: **Kang et al. 2026 (Arthroscopy)** 2010–2024 MLB 전체 IL 8,078명·478,085일, 연평균 634건, **매년 +27건(P<.001)**; 투수가 IL의 55%; 팔꿈치는 등재당 평균 93일(중앙값 74일)로 최장; 15시즌 급여 손실 약 96억 달러 — [PubMed 41856490](https://pubmed.ncbi.nlm.nih.gov/41856490/) [I]
- 어깨·팔꿈치 IL 발생률 증가: 2015–2025 1,122명·2,365건, 팔꿈치 발생률이 어깨보다 2.9배 빠르게 증가(기울기 0.140 vs 0.047/1,000 AE/년), UCL이 단일 최고 비용(12.9억 달러, 539건) — [PubMed 42404926](https://pubmed.ncbi.nlm.nih.gov/42404926/) [I]

### Inferences
- **재현 가능한 연구 설계 (사용자 데이터 기준)**:
  1. **구속 노화 곡선 갱신(2008–2025)**: Savant 시즌 포심 구속(Statcast 2015+, PITCHf/x 2008+ 별도 확보 시) × Lahman 생년월일(6/30 기준 나이). 동일 선수 연속 시즌 쌍의 delta method, 최소 투구 수 가중(조화평균), 생존 편향 보정. 2010년대 곡선 대비 "구속 유지가 늘었는가"를 직접 검증. [S]
  2. **나이 × 워크로드 × 부상**: Lahman Pitching(IPouts, BFP, G, GS) + Appearances(G_p) → 선발 비중, 경기당 BFP. Stats API IL 등재(연-선수)와 결합해 다음 시즌 IL·TJ 여부를 결과로 하는 로지스틱/이산시간 생존. 이전 시즌 IL은 강한 교란(“과거 부상이 최고의 예측 인자” — MLB 보고서). [S][I]
  3. **"Verducci 효과"류(급증한 이닝 → 부상)** 재검증: Lahman 시즌 IPouts 증감과 다음 시즌 IL/TJ. (이 효과에 대한 2023–2026 문헌은 이번 조사에서 찾지 못했으므로 새 기여 가능성.) [S][I]
  4. **TJ 후 노화 곡선 변화**: 수술 이력 유무에 따른 구속·IP 노화 곡선 비교(Roegele 목록 필요). [S][I]
- 주의: 투수 IL 일수는 IL 최소 기간 규칙(2017–2021 10일, 2022 15일 복원)과 2020 단축 시즌 영향을 받으므로 연도 고정효과·2020 제외가 필요하다(Meta 2025도 2020을 이상치로 제외 — [PubMed 40630505](https://pubmed.ncbi.nlm.nih.gov/40630505/)).
- Lahman에는 투구 수가 없다(BFP만 있음, 1922–25 일부 결측·이상치 존재 — 프로젝트 CLAUDE.md의 `validBfp` 규칙). 투구 수 기반 분모가 필요하면 Savant/Retrosheet가 필요하다. 휴식일 연구(Waldrop)는 경기 로그(Retrosheet)가 있어야 재현 가능하다.

### Gaps
- 2023–2026에 발표된 구속 노화 곡선의 정량 갱신(동료심사 또는 주요 분석 사이트)을 찾지 못했다.
- 나이·누적 이닝과 UCL 위험을 다룬 2023–2026 생존분석 연구를 찾지 못했다(검색 "workload innings UCL injury risk"에서 직접 관련 논문 없음).
- 배트 속도 노화 곡선 연구는 없음(4절).

## 6. 공개 부상 데이터 소스: MLB 트랜잭션 API, Pro Sports Transactions, Spotrac, Roegele TJ 목록 — 접근성과 라이선스

### Takeaway
가장 체계적인 공개 소스는 **MLB Stats API `/api/v1/transactions`**로, IL 등재·이동(15일→60일 등)과 진단 문구("Recovery from Tommy John surgery" 등)가 날짜·선수 ID와 함께 나온다. 다만 MLBAM 약관은 **"개인적·비상업적·비대량(non-bulk) 사용만 허용"**이다. Roegele의 TJ 목록은 2026년에도 유지되며 2,700명 이상을 수록하지만 정확한 배포 위치·라이선스·포함 기준은 확인하지 못했고, MiLB 누락과 술식 미구분이 알려진 한계다. 2025–2026 논문 다수가 FanGraphs·Spotrac·Baseball Savant의 공개 부상 기록을 사용했다.

### Cited Findings
- **MLB Stats API 트랜잭션** (2026-12-01 직접 호출): `https://statsapi.mlb.com/api/v1/transactions?startDate=2025-04-01&endDate=2025-04-03&sportId=1` → 71건 중 IL 관련 6건. 필드: `person.id`(MLBAM ID), `typeCode`(예: SC=Status Change), `date`, `effectiveDate`, `description`(예: "Houston Astros transferred RHP Cristian Javier from the 15-day injured list to the 60-day injured list. Recovery from Tommy John surgery.") — [MLB Stats API](https://statsapi.mlb.com/api/v1/transactions?startDate=2025-04-01&endDate=2025-04-03&sportId=1) [I]
- MLB Stats API 응답의 저작권 문구: "Use of any content on this page acknowledges agreement to the terms posted here" → 약관 본문: "**Only individual, non-commercial, non-bulk use of the Materials is permitted** and any other use of the Materials is prohibited without prior written authorization from MLBAM" — [gdx.mlb.com copyright.txt](http://gdx.mlb.com/components/copyright.txt)
- **Roegele TJ 목록**: 2026년 FanGraphs가 "Tommy John Surgery List" 관리자로 Roegele를 인용, **2,700명 이상의 프로 선수** — [FanGraphs](https://blogs.fangraphs.com/tommy-john-1943-2026-crafty-lefty-and-first-recipient-of-a-game-changing-surgery/); 2012년부터 편찬된 가장 포괄적인 팔 부상 목록으로 소개 — [Pitcher List 2026 마이너리그 부상 프리뷰](https://pitcherlist.com/2026-minor-league-injury-preview/) (검색 스니펫 기반)
- 목록 구축 방식: 커뮤니티 제보 목록과 Roegele 자체 목록을 결합해 시작, 알게 될 때마다 추가 — [THT/FanGraphs, A Primer on Tommy John Surgery](https://tht.fangraphs.com/a-primer-on-tommy-john-surgery-part-one)
- 한계: Roegele 스스로 마이너리그 수술 정보는 수집이 훨씬 어렵고 매 시즌 누락이 많을 것이라고 밝힘 — [SABR, Roegele: An analysis of available Tommy John surgery data](https://sabr.org/latest/roegele-an-analysis-of-available-tommy-john-surgery-data); 술식 유형이 자세히 기록되지 않는 경우가 많다는 지적 (검색 스니펫 기반) — [Under The Knife](https://undertheknife.substack.com/p/under-the-knife-2724)
- 학술 사용 예: Almonroeder 2024는 1974–2024 MLB·MiLB UCLR 1,801명을 담은 "오픈소스 DB"를 사용 — [PubMed 39718384](https://pubmed.ncbi.nlm.nih.gov/39718384/); Dillon 2026은 **FanGraphs·Spotrac**에서 2015–2025 IL 등재를 수집 — [PubMed 42404926](https://pubmed.ncbi.nlm.nih.gov/42404926/); Kang 2026은 2010–2024 IL 데이터를 "공개 출처"에서 수집 — [PubMed 41856490](https://pubmed.ncbi.nlm.nih.gov/41856490/); Dillon 2026 AJSM은 공개 IL 데이터를 공식·구단 출처로 교차 확인 — [PubMed 42802907](https://pubmed.ncbi.nlm.nih.gov/42802907/)
- **HITS**(MLB Health and Injury Tracking System): 2010년부터의 MLB·MiLB 부상 DB로 40편 이상 논문의 기반이나 MLB 승인 연구자만 접근 — [PubMed 41798093](https://pubmed.ncbi.nlm.nih.gov/41798093/) [L]
- 공개 부상 현황 페이지: ESPN MLB Injuries, Pitcher List 부상 트래커 등(현재 상태 위주, 이력 아카이브 아님) — [ESPN](https://www.espn.com/mlb/injuries); [Pitcher List MLB Injury Tracker](https://pitcherlist.com/mlb-injury-tracker/)

### Inferences
- **추천 결합 경로**: Stats API `person.id`(MLBAM) ↔ Chadwick 레지스터 `key_mlbam` ↔ `key_bbref`/Lahman `playerID`. 사용자 파이프라인이 이미 Chadwick으로 Savant를 Lahman에 붙이므로 IL 데이터도 같은 키로 붙일 수 있다.
- `description`은 자유 텍스트이므로 신체 부위·진단(팔꿈치/UCL/Tommy John/flexor/shoulder 등)은 정규식 분류가 필요하다. 15일→60일 이동, 활성화(reinstated) 이벤트를 짝지어 IL 구간(일수)을 계산해야 한다 — Kang 2026·Dillon 2026이 했던 작업.
- 라이선스상 **Stats API 데이터·Savant 데이터를 원본 그대로 git에 커밋하거나 공개 배포하는 것은 피해야 한다**(프로젝트 CLAUDE.md의 "Savant 데이터는 MLB 소유 — 커밋 금지" 원칙과 일치). `data/raw`(git 제외)에 수집하고 파생 집계만 쓰는 현재 구조가 적합하다. 대량 수집은 "non-bulk" 조항과 충돌할 소지가 있으므로 요청 속도·범위를 제한하는 것이 안전하다.
- Roegele 목록은 TJ(UCLR) 결과변수의 유일한 장기(1974~) 공개 출처지만, 술식(재건/복구/internal brace) 구분과 MiLB 완전성이 약하므로 결과를 "MLB 경험 투수의 알려진 UCL 수술"로 한정해 해석하는 것이 안전하다.

### Gaps
- Roegele TJ 목록의 현재 배포 위치(구글 시트 URL), 갱신 주기, 포함 기준, 라이선스를 1차 출처로 확인하지 못했다(검색 결과는 X 계정 @MLBPlayerAnalys·Substack 언급뿐).
- Pro Sports Transactions의 이용 약관과 데이터 접근(자동 수집 허용 여부)은 확인하지 못했다(검색 페이지 직접 호출 시 결과 표가 반환되지 않음).
- Spotrac 부상 데이터의 이용 약관·이력 범위는 확인하지 못했다.
- FanGraphs 부상 보고서(Injury Report) 이력 데이터의 접근 방식·약관은 확인하지 못했다.
