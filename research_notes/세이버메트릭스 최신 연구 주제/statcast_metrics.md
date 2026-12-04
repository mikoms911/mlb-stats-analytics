# Statcast·Hawk-Eye 시대의 새 지표와 공개 연구 (2023–2026)

> 작성일: 2026-12-01. 2026 시즌 자료는 **[2026]**으로 표시했다.
>
> **데이터 등급 표기**: 연구 주제마다 아래 중 무엇이 필요한지 붙였다.
> - **[S]** Baseball Savant **시즌 단위 리더보드 CSV** (`&csv=true`)로 충분. 2026-12-01에 직접 받아 컬럼을 확인한 보드는 "CSV 확인"으로 표시
> - **[F]** FanGraphs 시즌 리더보드(비 Savant). Chadwick 레지스터의 FanGraphs ID로 조인 가능
> - **[P]** 투구 단위 Statcast Search(pybaseball 등) 필요
> - **[X]** 독점(구단·MLBAM 내부, 원시 Hawk-Eye 골격 추적 등) — 공개 불가
> - **[L]** Lahman 시즌 합계로 가능
>
> 이 프로젝트의 파이프라인(`pipeline/fetch_external.py`)은 이미 xstats·EV/배럴·스프린트·OAA·FRV 5종을 받는다.
> 아래 "CSV 확인" 보드는 같은 `leaderboard/...&csv=true` 패턴으로 추가할 수 있다.

---

## 1. 배트 트래킹 (2024 공개, 2025 확장, 2026 추가)

### Takeaway
평균 배트 스피드는 공개 타격 지표 중 **가장 빨리 안정되는 지표**(회귀량 약 2–3스윙)다. 해마다 r≈0.91–0.92로 유지되지만, 그 자체로는 wRC+와 거의 상관이 없다(r=0.11). 예측력은 배럴률과 비슷하거나 약간 낮고, xwOBA와 **함께 쓸 때** 정보가 조금 더해진다. 스윙 경로·공격각·공격 방향(2025)은 "좋고 나쁨"보다 **스타일·타이밍을 묘사하는 지표**라는 것이 MLB와 분석가들의 공통된 해석이다. 시즌 단위 CSV는 2023년 후반기부터 공개돼 있어 **[S]만으로 연구할 수 있다**.

### Cited Findings

**공개 일정·정의 (1차 출처)**
- 2024년 5월 Baseball Savant에 bat speed·squared-up rate·blasts·swing length·swords가 공개됐다. 2025년 5월에는 swing path(tilt)·attack angle·ideal attack angle rate·attack direction 4종이 추가됐다. 그사이 같은 해 봄에 batting stance 데이터도 나왔다 — [MLB.com, 2025-05-20](https://www.mlb.com/news/new-statcast-swing-metrics-2025)
- 2023년 데이터는 **올스타 브레이크 이후분만** 2025년 2월에 공개됐다. 배트 트래킹 인프라가 그때 가동됐기 때문에 이것이 "가장 이른" 데이터다 — [FanGraphs, 2025-02-13](https://blogs.fangraphs.com/early-notes-on-the-new-bat-speed-data-release/)
- Savant 용어 정의(2026-12 기준):
  - **bat speed**: 배트 스위트스폿에서 측정. 평균 배트 스피드 = **상위 90% 스윙의 평균**
  - **fast swing**: 배트 스피드 **75mph 이상**
  - **swing length**: 추적 시작부터 임팩트까지 배트 헤드가 X/Y/Z 공간에서 이동한 총거리(ft)
  - **attack angle**: 임팩트 순간 스위트스폿의 수직 진행각. **ideal attack angle** = 5–20°
  - **attack direction**: 임팩트 순간 수평 진행각(PULL/OPPO)
  - **swing path tilt**: 접촉 전 40ms 동안 스윙 궤적 호의 수직각. 클수록 가파른 스윙
  - **swords**: 투수가 타자에게 비경쟁적·어설픈 스윙을 강요한 경우

  — [Savant Changelog 용어 패널](https://baseballsavant.mlb.com/changelog)
- **squared-up**: 스윙 속도와 투구 속도로 계산한 이론상 최대 타구속도 대비 실제 타구속도 비율이 **80% 이상**인 스윙. 2024년 첫 달 기준:
  - 스윙의 25%, 접촉의 33%가 squared-up
  - squared-up 타구: .371 BA / .656 SLG / .438 wOBA / 100구당 RV +11.4
  - 비 squared-up 타구: .126 BA / .142 SLG / .119 wOBA

  — [MLB Glossary: Squared-up](https://www.mlb.com/glossary/statcast/squared-up)
- **blast**: 엄밀한 정의는 `squared-up% × 100 + bat speed ≥ 164`(두 값의 평균 ≥ 82)이다. 2024년에는 경쟁 스윙의 10%, 타구의 27%가 blast였다.
  - blast 타구: .563 BA / 1.182 SLG / .727 wOBA, 평균 EV 103.5mph, 배럴률 28%
  - 비 blast 타구: .231 BA / .295 SLG / .225 wOBA

  — [MLB Glossary: Blasts](https://www.mlb.com/glossary/statcast/bat-tracking-blasts)
  - 주의: Savant 툴팁은 blast를 "squared-up이면서 fast swing"이라고 줄여 적는다. 엄밀한 기준은 MLB Glossary의 164 합산식이다 — [Savant 용어 패널](https://baseballsavant.mlb.com/changelog)
- 스윙 경로·공격각 분포(MLB.com 해설):
  - swing path tilt: MLB 평균 32°. 시즌 평균 범위는 약 20°(가장 평평)–50°(가장 가파름). 투구 높이별로 낮은 공 37° / 가운데 32° / 높은 공 25°
  - attack angle: 평균 10°. 낮은 공 16° / 가운데 9° / 높은 공 7°. ideal(5–20°) 스윙은 시즌당 약 50%
  - attack direction: 평균 2°(당겨치는 쪽). 0°를 기준으로 당겨친 타구와 밀어친 타구의 장타율 차이는 약 120포인트
  - attack angle은 "타이밍 지표"다. 스윙 중에 각도가 계속 변하므로 접촉 시점의 각도만 의미가 있다(Tom Tango 언급)

  — [MLB.com, 2025-05-20](https://www.mlb.com/news/new-statcast-swing-metrics-2025)
- 한가운데 포심을 헛친 스윙은 강타 스윙보다 intercept가 7.3인치 뒤(포수 쪽)였고, 스윙 길이는 0.3ft 짧았으며, 공격 방향은 10° 더 밀어치는 쪽이었다. 즉 헛스윙은 대개 늦거나 공 밑으로 지나간다는 뜻이다 — [FanGraphs, Davy Andrews, 2025-05-21](https://blogs.fangraphs.com/test-driving-statcasts-newest-bat-tracking-metrics/)

**안정성(신뢰도)**
- 평균 배트 스피드와 스윙 길이는 RMSE를 최소화하는 **회귀량이 약 3스윙**이다. Tom Tango는 투구 단위 무작위 반분할로 **약 2스윙**을 얻었다. 이는 투수 구속과 비슷한 수준의 신뢰도다. 비교하면 배럴률(타구당)은 약 60 BBE가 필요하다 — [FanGraphs/RotoGraphs, Jordan Rosenblum, 2024-05-20](https://fantasy.fangraphs.com/a-way-too-early-look-at-the-importance-of-bat-speed/)
  - 같은 표를 인용한 2차 정리에 따르면 wOBAcon은 약 240 BBE가 필요하다 — [Adam Salorio (Substack), 2024-11-11](https://adamsalorio.substack.com/p/evaluating-bat-speeds-predictive)
- 나이 곡선(Tango): 스윙 속도는 31세 무렵까지 대체로 유지되다가 이후 해마다 **0.25–0.5mph씩** 떨어진다 — [FanGraphs, 2025-02-13](https://blogs.fangraphs.com/early-notes-on-the-new-bat-speed-data-release/)
- **(직접 계산, Savant 시즌 CSV)** 2개 연속 시즌에 모두 100 경쟁스윙 이상인 타자 기준 연간 상관 r. 스윙경로 보드는 보드 기본 규정을 적용했다 — [Savant bat-tracking](https://baseballsavant.mlb.com/leaderboard/bat-tracking) · [swing-path](https://baseballsavant.mlb.com/leaderboard/bat-tracking/swing-path-attack-angle)

  | 지표 | 2024→2025 (n=402) | 2025→2026 (n=405) |
  |---|---|---|
  | avg_bat_speed | 0.920 | 0.913 |
  | hard_swing_rate | 0.901 | 0.900 |
  | swing_length | 0.927 | 0.928 |
  | squared_up_per_swing | 0.753 | 0.776 |
  | blast_per_swing | 0.723 | 0.693 |
  | whiff_per_swing | 0.798 | 0.826 |

  | 스윙경로 지표 | 2024→2025 (n=152) | 2025→2026 (n=148) |
  |---|---|---|
  | swing_tilt | 0.927 | 0.926 |
  | attack_angle | 0.848 | 0.889 |
  | attack_direction | 0.849 | 0.894 |
  | ideal_attack_angle_rate | 0.819 | 0.884 |

- **(직접 계산)** 100스윙 이상 타자의 평균 배트 스피드(비가중): 2023년(후반기) 71.3, 2024년 71.15, 2025년 71.56, 2026년 71.86mph — [Savant bat-tracking CSV](https://baseballsavant.mlb.com/leaderboard/bat-tracking)

**결과와의 관계·예측력**
- 2024년 시즌 중반, 80PA 이상 타자 기준 상관:

  | 지표 | wRC+ | K% | Whiff/Swing | BABIP | wOBACON | xwOBACON |
  |---|---|---|---|---|---|---|
  | 평균 스윙 속도 | **0.110** (r²≈0.012) | 0.406 | 0.459 | −0.007 | 0.351 | 0.510 |
  | Hard Swing Rate | 0.164 | 0.301 | 0.376 | 0.016 | 0.357 | 0.511 |
  | Swing Length | −0.013 | 0.277 | 0.390 | −0.087 | 0.148 | 0.186 |
  | Squared-up% | 0.142 | **−0.667** | −0.664 | −0.019 | −0.184 | −0.167 |
  | Blast% | **0.361** | 0.007 | 0.043 | 0.111 | 0.381 | **0.573** |

  결론: 스윙 속도 단독으로는 생산성을 거의 설명하지 못한다. 스윙 속도·길이는 생산성보다 삼진·헛스윙과 더 관련이 있고, Blast%가 생산성과 가장 강하게 연결된다 — [FanGraphs, Ben Clemens, 2024-05-14](https://blogs.fangraphs.com/what-statcasts-new-bat-tracking-data-does-and-doesnt-tell-us/)
- 2024 시즌 전·후반 분할 예측:
  - 전반 배럴률 → 후반 wOBAcon 0.29, 후반 xwOBAcon 0.48로 배트 트래킹 지표보다 높았다. squared-up 지표는 wOBAcon과 **음의 관계**였다
  - 2023 배트 스피드 → 2024 wOBAcon 0.35, 2023 배럴률 → 0.33 (n=320). 표본 크기 가중 시 0.36 vs 0.37이고, 둘을 함께 쓰면 0.40
  - 2023 배트 스피드 1mph ↑ ≈ 2024 wOBAcon +11포인트
  - Tango의 Statcast 시대 분석: 1년 차 배트 스피드 → 2년 차 wOBA r=0.224, 1년 차 xwOBA → 0.446, 둘을 합치면 0.455

  — [Rosenblum, 2024-05-20](https://fantasy.fangraphs.com/a-way-too-early-look-at-the-importance-of-bat-speed/)
- 2023→2024 wOBAcon 예측 상관: 배럴률 0.55가 가장 높았고, 배트 스피드 0.48은 하드히트율 0.49와 비슷했다. 자기 자신을 예측하는 연간 지속성은 배트 스피드가 가장 높았다. 단 2023년 BA 자료는 전 스윙 평균(68.3mph)이라 Savant의 상위 90% 정의(2024년 71.4mph)와 약 1mph 어긋난다는 측정 문제가 있다 — [Salorio (Substack, 비동료심사), 2024-11-11](https://adamsalorio.substack.com/p/evaluating-bat-speeds-predictive)
- 배트 스피드 **변화**의 예측력은 아직 약하다. 2023→24년 접촉 스윙 속도 변화와 wRC+ 변화의 r²는 0.03이었다(반 시즌 wRC+라 잡음이 큼). 스윙 속도 증가 상위자 중에 부진한 선수(Gurriel, Walker)가 섞여 있다. 반면 부상 탐지에는 유용하다: Betts는 손 부상 복귀 후 첫 한 달 평균 스윙 속도가 2mph 떨어졌다 — [FanGraphs, 2025-02-13](https://blogs.fangraphs.com/early-notes-on-the-new-bat-speed-data-release/)
- 학술 연구: 배트 트래킹 측정 시점은 스윙 타이밍에 좌우되고, 스윙 지표와 결과의 관계는 타자의 **구종 인식**에 교란된다. 저자들은 베이지안 계층 skew-normal 모형으로 카운트·코스별 "의도한 스윙"을 추정하고, 카운트 효과를 도구변수로 써서 배트 스피드·스윙 길이의 인과 효과를 추정했다. 결론: 2스트라이크에서 배트 스피드를 낮추면 삼진은 줄지만, 평균 타자는 파워 손실이 그 이득을 거의 상쇄한다 — [Powers & Yurko, arXiv 2507.01238 (2025)](https://arxiv.org/abs/2507.01238)
- **[2026]** Swing Timing(early/late/on time, over/under/lined up, tied up/flail/centered)과 Miss Distance(헛스윙 시 공–배럴 거리)가 2026-06-09에 리더보드로 공개됐다.
  - 파생 지표 **Perfect contact %**(세 범주 모두 "좋음")와 **Flawed swing %**(셋 다 나쁨)
  - 데이터는 2023 후반기부터
  - 예: Arraez 스윙의 70% 이상이 on time. Mason Miller 슬라이더의 평균 miss distance는 10인치 이상

  — [Savant Changelog 2026-06-09](https://baseballsavant.mlb.com/changelog/2026-06-09-swing-timing-miss-distance)

**공개 데이터 (CSV 확인, 2026-12-01)**
- `leaderboard/bat-tracking?type=batter&seasonStart=Y&seasonEnd=Y&minSwings=N&csv=true` 컬럼: `id, name, swings_competitive, percent_swings_competitive, contact, avg_bat_speed, hard_swing_rate, squared_up_per_bat_contact, squared_up_per_swing, blast_per_bat_contact, blast_per_swing, swing_length, swords, batter_run_value, whiffs, whiff_per_swing, batted_ball_events, batted_ball_event_per_swing`. 2023–2026 모두 받아짐 — [Savant](https://baseballsavant.mlb.com/leaderboard/bat-tracking)
- `leaderboard/bat-tracking/swing-path-attack-angle?...&csv=true` 컬럼: `id, name, side, avg_bat_speed, swing_tilt, attack_angle, attack_direction, ideal_attack_angle_rate, avg_intercept_y_vs_plate, avg_intercept_y_vs_batter, avg_batter_y_position, avg_batter_x_position, competitive_swings`. 2023–2026 — [Savant](https://baseballsavant.mlb.com/leaderboard/bat-tracking/swing-path-attack-angle)

### Inferences
- **[S]+[L] 배트 스피드 나이 곡선 재현**: 위 CSV(2023H2–2026)를 Chadwick ID로 Lahman `People`의 생년월일에 붙인다. 같은 선수의 해별 변화(delta method)로 Tango의 "31세 이후 −0.25~−0.5mph/년"을 검증한다. 4시즌뿐이라 생존 편향이 크므로, 이듬해 출전 여부를 함께 모형화해야 한다.
- **[S] 배트 스피드 + xwOBA 결합 예측 재현**: Savant xstats CSV(파이프라인 보유)와 결합해 "1년 차 xwOBA + 배트 스피드 → 2년 차 wOBA"(Tango 0.446→0.455)를 2024–2026으로 재현한다. 증분이 작다는 결론이 유지되는지가 핵심이다.
- **[S] 지표 안정성 표 만들기**: 위 직접 계산처럼 연간 r만으로도 squared-up·blast(0.69–0.78)가 배트 스피드·tilt(0.91–0.93)보다 덜 안정적임을 보일 수 있다. 다만 회귀량(스윙 수) 추정은 투구 단위 반분할이 필요하다 **[P]**.
- **[P] 필수 주제**: 카운트·코스별 의도 분리(Powers & Yurko), 스윙 단위 blast 판정 재계산, 타이밍(early/late) 효과 분해에는 Statcast Search의 스윙 단위 bat_speed·swing_length·attack_angle 등이 필요하다.
- 배트 트래킹은 2023 후반기 이전이 없으므로 Lahman 장기 역사와는 직접 연결되지 않는다. "현대 타자 유형 분류 → 같은 유형의 과거 선수 찾기"처럼 **간접 연결**만 가능하다.

### Gaps
- MLB가 공식 발표한 "경쟁 스윙(competitive swing)"의 정확한 판정 규칙(번트·체크스윙 제외 기준, 속도·squared-up 하한)은 1차 문서에서 확인하지 못했다. Savant는 "상위 90% 평균"만 명시한다.
- squared-up·blast·attack angle의 **스윙 수 기준 안정화 지점**(반분할)을 공식 발표한 출처를 찾지 못했다. 배트 스피드·스윙 길이 외에는 공개 수치가 없다.
- 2025–2026년 데이터로 "배트 스피드 변화 → 이듬해 파워 변화"를 체계적으로 검증한 공개 연구는 찾지 못했다. 2025년 2월 FanGraphs 글은 "앞으로 볼 것"으로 남겼다.
- Tango 블로그 원문(분할 2스윙, 나이 곡선)은 직접 열람하지 못하고 FanGraphs 인용으로 확인했다.

---

## 2. 투구 모델링과 투구 특성 (Stuff+/Pitching+/PitchingBot, arm angle, 구속, run value)

### Takeaway
Stuff+는 약 **80구**면 신뢰할 수 있을 만큼 빠르게 안정되고, 작은 표본에서는 가장 강력한 단일 지표다(FanGraphs 입문서). 그러나 2024–2025년에는 리그 전체가 "Stuff"를 최적화하면서 **분산이 줄고 결과 예측력이 떨어졌다**(2026-01 FanGraphs). 이 둘이 2023–2026 투구 모델 연구의 핵심 논쟁이다. Savant arm angle(2024-09 공개, 2020년부터)과 구종별 run value는 시즌 CSV로 받을 수 있다. Stuff+ 자체는 FanGraphs 시즌 리더보드에만 있다 **[F]**. 모델을 직접 만들려면 투구 단위 데이터가 필요하다 **[P]**.

### Cited Findings

**Stuff+/Location+/Pitching+ (FanGraphs, Max Bay·Eno Sarris 체계)**
- Stuff+는 투구의 물리 특성만 쓴다(릴리스 포인트, 구속, 수직·수평 무브먼트, 회전수, axis differential 등). 2구종 이상은 주 패스트볼 대비 구속·무브먼트 차이로 평가하며, 결정나무 계열 모형이다. Location+는 카운트·구종을 보정한 코스만 평가한다. 포수 미트 위치로 의도를 추정하는 지표는 예측력을 더하지 않아 제외했다 — [FanGraphs Library: Stuff+, Location+, and Pitching+ Primer](https://library.fangraphs.com/pitching/stuff-location-and-pitching-primer/)
- 안정화(같은 입문서):
  - **Stuff+는 시즌 80구 시점에 신뢰 가능**하며, 아주 작은 표본에서 다른 어떤 단일 지표보다 강력하다
  - Location+는 약 400구가 지나야 비슷한 안정도(Cronbach's α ~0.9)에 이른다
  - 불펜 투수는 시즌 중 Pitching+가 약 250구 이후 시즌 전 예측(projection)을 RMSE에서 앞선다
  - Pitching+는 K-BB%보다 빨리 자기 예측 신뢰도에 도달한다

  — [FanGraphs Library](https://library.fangraphs.com/pitching/stuff-location-and-pitching-primer/)
- **[2026] 예측력 하락 논쟁**(5년, 400구 이상, 2,860 투수-시즌):
  - Stuff+ 표준편차: 2020년 9.7 → 2021–23년 9.6 → **2025년 8.8**(약 9% 감소)
  - 94–106 구간 비중: 46%(2021–23) → 49%(2024–25). 90 미만 비중: 12% → 9%
  - Stuff+·PitchingBot과 wOBA·xwOBA의 상관 4개가 모두 최근 두 시즌 하락했고, wOBA 쪽 하락이 가장 컸다. Stuff+가 PitchingBot보다 확실히 강하던 우위도 "대체로 비슷한 수준"으로 좁혀졌다
  - 원인 해석: 굿하트 법칙(지표 최적화), 하위권의 추격으로 분산 축소, 구속 상승·최고 구종 비중 확대
  - Stuff 자체가 덜 중요해진 것이 아니라 **등급이 결과로 이어질 확률이 낮아진 것**이다. 예측력 회복 여부는 "열린 질문"

  — [FanGraphs, Davy Andrews, 2026-01-20](https://blogs.fangraphs.com/they-dont-make-pitch-models-like-they-used-to/)
- PitchingBot(Cameron Grove)과 Stuff+ 계열 모델이 FanGraphs 리더보드에 함께 올라 있다 — [FanGraphs 공지](https://blogs.fangraphs.com/pitchingbot-and-stuff-pitch-modeling-are-now-on-fangraphs)
- 상업 모델(Stockyard)은 자기 Stuff+가 약 50구에 안정되고 연간 r=0.863이며, ERA 상관이 FanGraphs Stuff+보다 높다(−0.394 vs −0.306)고 주장한다. **업체 자체 검증이라 독립성이 없다** — [Stockyard Validation](https://app.stockyardbaseball.com/models/validation)

**Arm angle (Savant, 2024-09)**
- Statcast arm angle은 투수의 던지는 어깨와 릴리스 순간 공 위치로 계산한다. 0°는 사이드암, 90°는 완전한 오버핸드다.
  - 예: Estrada 65°(정규 투수 중 2위), Skenes 24°, Sale 12°, Manaea는 시즌 중 25°→15°로 낮춘 뒤 ERA 2.63
  - 투수의 **약 75%가 해마다 3° 이내로 유지**된다
  - 평균 릴리스 높이는 추적 시대 최저인 5.8ft

  — [MLB.com, 2024-09-25](https://www.mlb.com/news/how-arm-slot-and-arm-angle-affect-pitches)
- **CSV 확인**: `leaderboard/pitcher-arm-angles?season=Y&min=1&csv=true` 컬럼은 `pitcher, pitcher_name, pitch_hand, n_pitches, team_id, ball_angle, relative_release_ball_x, release_ball_z, relative_shoulder_x, shoulder_z`. **2020년부터** 받아지고 2019년은 빈 파일이다 — [Savant arm angles](https://baseballsavant.mlb.com/leaderboard/pitcher-arm-angles)

**구속 추세**
- 포심 평균 구속: 2008년 91.9 → 2025년 94.5(우완 평균이 처음 95.0) → **[2026] 94.8mph**(6시즌 연속 최고)
  - [2026] 우완 95.3 / 좌완 93.5 / 불펜 95.0. 25세 이하 투수는 95.9
  - 100mph+ 투구 수: 2025년 3,701 → **[2026] 5,687**(종전 최고 2023년 3,880). Misiorowski 혼자 1,115구

  — [AP via NBC Bay Area, 2026-09-29](https://www.nbcbayarea.com/mlb/mlb-pitchers-fastball-velocity-record-2026/4150438/); [AP via News4Jax, 2025-09-30](https://www.news4jax.com/sports/2025/09/30/flamethrowers-rule-mound-as-right-hander-average-4-seam-fastball-reaches-95-mph/)
- MLB가 2024년 12월에 낸 연구는 구속 상승·pitch shaping·최대 강도 강조가 투수 부상 급증의 원인일 가능성이 높다고 결론지었다(AP 보도) — [AP via News4Jax](https://www.news4jax.com/sports/2025/09/30/flamethrowers-rule-mound-as-right-hander-average-4-seam-fastball-reaches-95-mph/)

**Run value(투구/타격, 스윙·테이크)**
- Savant run value는 투구마다 결과(볼·스트라이크·홈런 등)에 따른 득점가치를 주고 시즌 동안 합산한다. 기본은 **상황 중립(context-neutral)** 버전이고, 베이스·아웃 상황을 가중한 **leveraged** 버전도 있다 — [Savant Run Value Leaderboard](https://baseballsavant.mlb.com/leaderboard/swing-take)
- **CSV 확인**: `leaderboard/swing-take?year=Y&group=Batter&type=All&min=q&csv=true` 컬럼은 `year, player_id, pa, pitches, runs_all, runs_heart, runs_shadow, runs_chase, runs_waste`(attack zone별 스윙 판단 가치). **2015년부터** 받아진다 — [Savant](https://baseballsavant.mlb.com/leaderboard/swing-take)
- **CSV 확인**: `leaderboard/pitch-arsenal-stats?type=pitcher|batter&year=Y&min=N&csv=true` 컬럼에 구종별 `run_value_per_100, run_value, pitches, pitch_usage, pa, ba, slg, woba, whiff_percent, k_percent, put_away` 등이 있다 — [Savant](https://baseballsavant.mlb.com/leaderboard/pitch-arsenal-stats)
- **CSV 확인**: active spin(구종별 `active_spin_fourseam` 등)과 pitch tempo(주자 없음·있음 중위 초)도 시즌 CSV로 받아진다 — [Savant active spin](https://baseballsavant.mlb.com/leaderboard/active-spin) · [pitch tempo](https://baseballsavant.mlb.com/leaderboard/pitch-tempo)

**학술 연구 (2025–2026, 모두 투구 단위 [P])**
- **xCTRL**: 투수별 의도 코스를 투구 단위로 추론하고, 실제 코스와의 거리로 제구를 측정한다. 저자들은 기존 제구 지표보다 안정성과 예측력이 높다고 보고했다 — [Ludwig, Brill, Wyner, arXiv 2508.19184 (2025-08)](https://arxiv.org/abs/2508.19184)
- **터널링**: 2021–2025 Statcast의 2구 연속 시퀀스 740,936개를 분석했다. 결정 시점 각도 분리(DAS/AAS)가 작을수록(터널이 좋을수록) FB→BR 시퀀스에서 Shadow/Chase 영역 스윙 유도가 늘었다. GBM 모형에 DAS/AAS를 추가하면 표본 외 R²가 크게 개선됐다 — [DiGiovanni & Kurland, arXiv 2610.35714 (2026-10)](https://arxiv.org/abs/2610.35714) **[2026]**
- **구종 패턴 모티프**: 2008–2025 약 1,240만 투구를 분석한 결과, 구종 시퀀스는 Zipf·Heaps 법칙을 따르는 안정된 "문법"을 보이지만 ERA 같은 성과와는 연관이 약했다 — [Park et al., arXiv 2601.11904 (2026-01)](https://arxiv.org/abs/2601.11904) **[2026]**

### Inferences
- **[F]+[L] Stuff+ 예측력 감쇠 검증**: FanGraphs 시즌 Stuff+/Pitching+(2020–2026)를 Chadwick `key_fangraphs`로 Lahman `Pitching`에 붙인다. 해마다 "Stuff+ → 이듬해 RA9/ERA" 상관이 2023 이후 떨어지는지 재현한다. Andrews는 wOBA·xwOBA만 봤으므로 RA9/FIP로 확장하면 새 기여가 된다.
- **[S]+[L] arm angle 변화 → 성과 변화**: arm angle CSV(2020–2026)에서 해마다 3° 이상 바뀐 투수(~25%)를 추려 Lahman의 SO/BB/HR/ERA 변화와 비교한다. 이 효과가 구속·무브먼트 변화로 매개되는지 보려면 arsenal 수준 CSV(구종별 run value·whiff)까지 붙여야 한다. 무브먼트 자체는 Savant pitch-movement 보드나 **[P]**가 필요하다.
- **[S] 스윙 판단 가치(2015–)**: runs_chase·runs_shadow는 선구안 성분이라 Lahman BB%·SO%와 연결하기 좋다. "선구안 가치의 안정성·나이 곡선"은 시즌 CSV만으로 할 수 있다.
- **[P] 필수**: Stuff+ 계열 모델을 직접 만드는 일, 터널링·시퀀싱, 의도 코스(xCTRL), 투구 단위 run value는 Statcast Search가 필요하다. Hawk-Eye 골격(관절) 데이터는 **[X]**다.
- Stuff+ 분산 축소(SD 9.6→8.8)는 "리그 적응"의 예다. 같은 논리로 2023 규칙 변화 이후 도루 성공률이 떨어진 현상(4절)과 묶어 **"새 정보·규칙이 퍼지면 이득이 줄어든다"**는 주제로 다룰 수 있다.

### Gaps
- FanGraphs Stuff+의 공식 **연간 r(year-to-year)** 수치는 입문서가 그래프로만 제시해 숫자를 확인하지 못했다.
- Baseball Prospectus의 StuffPro/PitchPro(2024 공개 추정)는 BP 자체 설명만 검색으로 확인했고, 독립 신뢰도 검증은 찾지 못했다.
- Savant "pitch shape"·"expected movement by arm angle" 같은 보드가 시즌 CSV로 받아지는지는 이번에 검증하지 않았다.
- PitchingBot의 안정화 지점 수치를 찾지 못했다.

---

## 3. 수비 지표의 진화 (OAA·FRV 구성, 포수, 시프트 금지 후 포지셔닝, 외야 점프, DRS/UZR/TZ와의 비교)

### Takeaway
Savant **Fielding Run Value(FRV)**는 OAA(범위)·송구·더블플레이·1루 포구·포수(프레이밍·블로킹·도루저지·**[2026] ABS 챌린지**)를 고정 환산율로 득점화해 합친 지표다. 구성 요소가 **소급해서 계속 추가**되므로(2025-08 DP, 2026-08 1루 포구, 2026-10 ABS) 받아 둔 과거 시즌 값도 바뀐다. FanGraphs WAR는 2024년에 수비·주루를 Statcast로 완전히 전환했다(2016 소급). 신뢰도 비교에서는 OAA가 DRS·UZR 범위 성분보다 해마다 순위가 더 안정적이라는 결과(BP 2023)가 있다. 다만 값 자체의 Pearson 안정성은 모든 지표에서 크게 낮다. FRV와 DRS/TZ의 **규모(득점 스케일)를 체계적으로 비교한 2023–2026 공개 연구는 찾지 못했다**.

### Cited Findings

**FRV 정의·환산율 (1차)**
- FRV 환산율은 아래와 같고, 2018년 이후 모든 시즌이 Savant에 있다 — [MLB Glossary: Fielding Run Value](https://www.mlb.com/glossary/statcast/fielding-run-value)

  | 구성 요소 | 환산 |
  |---|---|
  | OAA(범위) | 1 아웃 = 외야 0.9점 / 내야 0.75점 |
  | 야수 송구 | 1 throwing run = 1점 |
  | 포수 블로킹 | 블록 1개 = 0.25점 |
  | 포수 프레이밍 | 스트라이크 1개 = 0.125점 |
  | 포수 도루저지 | 도루 1개 방지 = 0.65점 |
  | 더블플레이 | DP 1개 추가 = 0.4점 |

  2025 예시: Patrick Bailey(C) +31(프레이밍 25·송구 5·블로킹 1), Pete Crow-Armstrong(CF) +21(OAA 19·송구 3), Bobby Witt Jr.(SS) +20(OAA 18·송구 0·DP 2)
- 2025-08-15: 포수 프레이밍 리더보드가 "받은 모든 투구의 가치와 스트라이크 판정 확률을 더 정밀하게 측정"하는 방식으로 갱신됐다. FRV에는 팀 누적값·새 분할이 추가됐고, 내야 더블플레이 FRV가 개인·팀 단위로 공개됐다 — [Savant Changelog 2025-08-15](https://baseballsavant.mlb.com/changelog/2025-08-15-catcher-framing-frv)
- **[2026]** 2026-08-21: 1루수 **Receiving OAA**(2021–현재)가 송구 6유형(정확·높음·낮음·옆·스쿱·바운드)으로 공개되고 FRV에 반영됐다 — [Savant Changelog 2026-08-21](https://baseballsavant.mlb.com/changelog/2026-08-21-first-base-receiving-scoops)
- **[2026]** 2026-10-08: 포수 ABS 챌린지 가치가 FRV에 반영됐다 — [Savant Changelog 2026-10-08](https://baseballsavant.mlb.com/changelog/2026-10-08-abs-leaderboard-update-frv)
- **CSV 확인(2026 시즌 파일)**: `leaderboard/fielding-run-value?...&csv=true` 헤더는 `name, id, total_runs, inf_of_runs, range_runs, arm_runs, dp_runs, fielding_runs_prevented_on_rec1b, catching_runs, framing_runs, throwing_runs, blocking_runs, abs_runs, outs_total, outs_2 … outs_9`. 2026 1위는 Crow-Armstrong total_runs 26.3 — [Savant FRV](https://baseballsavant.mlb.com/leaderboard/fielding-run-value)

**FanGraphs WAR의 Statcast 전환**
- 전환 과정:
  - 2022년: UZR 범위 성분을 Statcast Fielding Runs Prevented(OAA의 득점 환산)로 교체
  - 2024-04: 포수 블로킹 추가, UZR ARM → FRV 송구, DRS 도루저지 → FRV 포수 송구, UBR+wGDP → Statcast 주루(XBR), UZR DP 제거. **2016년으로 소급**
  - UZR은 2025 시즌 종료 후 계산 중단 예정
  - 2016–2023 선수 대부분은 기존 WAR 대비 ±1 WAR 이내
  - 프레이밍만은 Statcast가 아니라 Jared Cross의 모형을 쓴다

  — [FanGraphs, 2024-04-05](https://blogs.fangraphs.com/2024-fangraphs-war-update/)

**신뢰도 비교 (OAA vs DRS vs UZR)**
- BP는 2016–2022년 팀을 옮긴 야수 1,000명 이상을 대상으로 처리량 가중 Spearman 연간 순위 신뢰도를 비교했다. 순위 일관성은 OAA가 DRS·UZR 범위 성분보다 높았다(검색 추출 수치: OAA 0.31 / DRS 0.23 / UZR 0.15 / 구 FRAA 0.12. 원문 표는 이미지라 직접 확인 못 함). 또 "최신 지표 모두 **Pearson(값 자체)** 연간 상관이 Spearman보다 크게 떨어진다"고 지적했다. 즉 순위는 유지되지만 값이 해마다 크게 출렁인다 — [Baseball Prospectus, 2023-02-08](https://www.baseballprospectus.com/news/article/80209/prospectus-feature-introducing-range-defense-added/)
- (배경, 2017) UZR의 연간 상관은 포지션에 따라 약 0.5, 풀타임 타자 OPS는 약 0.7이다. "UZR 1년 ≈ OPS 1.5–2년치 신뢰도"라는 고전적 경고 — [FanGraphs, 2017-06-06](https://blogs.fangraphs.com/an-annual-reminder-about-defensive-metrics/)

**시프트 금지(2023) 이후**
- 이중차분(DiD) 분석 결과, 2023 시프트 금지로 좌타자의 BABIP·OBP가 **약 9포인트** 올랐고 2024년에도 유지됐다. 합성 대조군 분석에서는 일부 시프트 피해 타자의 OBP/OPS/wOBA가 70포인트 이상 개선됐고, 시프트 비율이 높았어도 효과가 거의 없던 선수도 있었다 — [Kennedy-Shaffer, arXiv 2411.15075 (2024-11)](https://arxiv.org/abs/2411.15075)
- SABR Journal은 좌타자 타율·BABIP가 각각 약 10포인트 올랐다고 정리했다(검색 요약으로 확인, 원문 미열람) — [SABR Journal](https://sabr.org/journal/article/plummeting-batting-averages-are-due-to-far-more-than-infield-shifting-part-one-fielding-and-batting-strategy/)
- **[2026]** Statcast 2015–2024를 사용한 연구가 있다. EV·LA 조건부 기대 루타 대비 잔차(Total Bases Residuals)로 **구장 효과와 팀 수비를 동시에 추정**한다. 공식 MLB 지표와 어긋날 때 이 방법의 추정이 홈/원정 패턴과 더 일치했고, 데이터 기반 포지셔닝·시프트 제한·공인구 변화와 일관된 리그 추세가 보였다 — [Wu, Yan, Chen, arXiv 2603.21163 (2026-03)](https://arxiv.org/abs/2603.21163)

**외야 점프 (CSV 확인)**
- `leaderboard/outfield_jump?year=Y&min=q&csv=true` 컬럼은 `resp_fielder_id, year, outs_above_average, outs_per_play, rel_league_burst_distance, rel_league_reaction_distance, rel_league_routing_distance, rel_league_bootup_distance, f_bootup_distance, n, n_outs`(반응·가속·경로 성분). **2016년부터** — [Savant Outfield Jump](https://baseballsavant.mlb.com/leaderboard/outfield_jump)
- **CSV 확인**: 야수 arm strength(포지션별 송구 수·속도)도 시즌 CSV로 받아진다 — [Savant arm strength](https://baseballsavant.mlb.com/leaderboard/arm-strength)

### Inferences
- **[S]+[L] 이 프로젝트의 직접 과제 — FRV ↔ Total Zone 스케일 교량 검증**: 파이프라인은 2016년 이전에 Total Zone(`06_total_zone.sql`)을, 이후에 Savant OAA/FRV를 쓴다. CLAUDE.md에 따르면 수비는 이미 FRV 눈금에 맞춰져 있어 bbref(TZ·DRS)보다 작다. 그렇다면 남은 연구 과제는 그 눈금 맞춤을 **실증**하는 일이다. 2016–2025 겹치는 구간에서 같은 선수-시즌의 TZ와 FRV(range+arm)를 회귀해 기울기(스케일)·분산 비·연간 Pearson/Spearman 신뢰도를 보고한다. `/analysis/war_check`의 bbref 차이가 이 스케일 차이로 얼마나 설명되는지도 분해한다. 공개된 FRV↔DRS/TZ 규모 비교가 없으므로 독자적 기여가 된다.
- **[S] FRV 스냅샷 관리**: FRV는 구성 요소가 소급 추가되므로(DP 2025-08, 1B 2026-08, ABS 2026-10) `data/raw/savant/frv/<연도>.csv`를 다시 받으면 2021년 이후 값이 바뀐다. 받은 날짜를 함께 기록하거나 `abs_runs`·`fielding_runs_prevented_on_rec1b` 컬럼을 분리해 두는 편이 안전하다.
- **[S]+[L] 시프트 금지 효과 재현(시즌 단위)**: Lahman Batting(좌우 타석은 People.bats)으로 2021–22 대비 2023–25 좌타자 BABIP 변화를 계산한다. 파생 지표 파이프라인의 리그 평균과 비교하면 DiD 9포인트를 시즌 집계로 근사 재현할 수 있다. 개인별 시프트 비율은 Savant에 "shift%" 시즌 보드가 있으면 **[S]**, 없으면 **[P]**.
- **[S] 외야 점프 성분의 안정성**: 2016–2026 jump CSV로 reaction·burst·route 성분의 연간 r을 계산하면, OAA보다 어떤 성분이 더 안정적인지를 시즌 데이터만으로 보일 수 있다.
- 신뢰도 비교는 순위 상관(Spearman)과 값 상관(Pearson)을 **둘 다** 보고해야 한다(BP 지적). WAR에 들어가는 것은 값이기 때문이다.

### Gaps
- FRV와 DRS·UZR·TZ의 **득점 규모(시즌 SD, 극값)를 직접 비교한 2023–2026 공개 연구**를 찾지 못했다.
- OAA·FRV 성분별 안정화(몇 기회가 필요한지) 공식 수치를 찾지 못했다.
- 시프트 금지 이후 "합법 범위 안의 포지셔닝(shade)"이 OAA 기대값 모형에 어떻게 반영되는지 설명한 1차 문서를 찾지 못했다.
- Savant Statcast 시프트/포지셔닝 시즌 보드가 CSV로 받아지는지는 검증하지 않았다.
- BP 신뢰도 표 수치는 이미지라 검색 추출값으로만 확인했다.

---

## 4. 주루 득점가치(Savant)와 2023 규칙 변화(피치 타이머·큰 베이스·견제 제한)의 효과

### Takeaway
2023 규칙 변화 이후 도루 시도는 급증했다(2022 → 2024: 2,486 → 3,617 도루). 성공률은 2023년 정점(약 80%) 이후 수비의 적응으로 서서히 떨어지는 중이다(Lahman/bbref 집계로 2026년 약 77%). 득점 환경은 2023년 4.62 R/G로 뛰었다가 4.4–4.5로 돌아왔다. Savant 주루 득점가치(BRV = 도루 SBX + 추가 진루 XB)는 **2016년부터 시즌 CSV**로 받을 수 있고, FanGraphs WAR 주루 성분(XBR)의 원천이다.

### Cited Findings

**Savant 주루 득점가치**
- 추가 진루(XB) 가치 계산:
  - 주자 속도, 외야수 어깨, 주자 위치, 외야수와 공·베이스의 거리로 기회마다 성공 확률을 추정하고, 실제 성공과 비교해 누적한다
  - 시도하지 않은 경우(holds)도 계산하므로, 평판 때문에 어시스트 기회가 없는 외야수도 가치를 받는다
  - 도루는 포함하지 않는다
  - 예: Acuña가 5% 확률의 송구 아웃에 성공해 +0.95점. 2022년 Michael A. Taylor는 +6점(아웃 +4, holds +6, 진루 허용 −5)

  — [MLB Glossary: Baserunning/Throwing Value](https://www.mlb.com/glossary/statcast/baserunning)
- 도루 성분: 상대 투수·포수, 주자 속도, 리드 거리로 기회별 성공 확률을 매긴다. 성공(보크 진루 포함)은 +0.2점, 실패·견제사는 −0.45점이다(2차 보도. 1차 방법론 문서는 미확인) — [Twins Daily](https://twinsdaily.com/news-rumors/minnesota-twins/statcasts-new-baserunning-metric-highlights-twins-roster-construction-flaw-r17512/)
- **CSV 확인**: `leaderboard/baserunning-run-value?game_type=Regular&season_start=Y&season_end=Y&split=no&n=q&team=&type=Run&with_team_only=1&csv=true` 컬럼은 `player_id, entity_name, team_name, start_year, end_year, runner_runs_tot, runner_runs_XB, runner_runs_SBX, N_runner_moved, runner_runs_XB_swipe, runner_runs_XB_snipe, runner_runs_XB_freeze, N_runner_moved_XB, runner_runs_SB2, runner_runs_SB3, simple_stolen_on_running_act_SB2, simple_stolen_on_running_act_SB3, N_runner_moved_SBX`. **2016년부터**이고 2015년은 빈 파일. 2016 1위 Billy Hamilton 14.0점 — [Savant BRV](https://baseballsavant.mlb.com/leaderboard/baserunning-run-value)
- FanGraphs는 2024-04부터 UBR+wGDP를 Statcast 주루(XBR)로 대체했다(2016 소급) — [FanGraphs, 2024-04-05](https://blogs.fangraphs.com/2024-fangraphs-war-update/)

**2023 규칙 변화의 효과**
- 도루 수는 2022년 2,486 → 2024년 3,617, 성공률은 75.4% → 79.0%로 올랐다.
  - 2024년은 2023년보다 시도가 209회 늘었지만 성공은 114회만 늘었다. 포수 팝타임 개선, 견제 증가 등 "수비의 반응"이다
  - 3루 도루 성공률: 2023년 84.3% → 2024년 82.2% → 2025년 초 80.5%
  - 1루 주자·2루 빈 상황의 2루 도루 시도율("takeoff rate"): 옛 규칙 약 6% → 약 10%
  - 2025년 초 성공률 78.8%

  — [FanGraphs, 2025-04-23](https://blogs.fangraphs.com/the-steals-will-continue-until-success-rates-decline/)
- 손익분기 성공률은 약 70%이고, 2024 Statcast 표본의 성공률은 80.8%였다(검색 요약으로 확인) — [FanGraphs: Breaking Even Is for Suckers](https://blogs.fangraphs.com/breaking-even-is-for-suckers/)
- **리그 집계(팀당 경기당)**, R/G·SB/G·CS/G — [Baseball-Reference MLB 리그 평균](https://www.baseball-reference.com/leagues/majors/bat.shtml)

  | 시즌 | R/G | SB/G | CS/G | 성공률(반올림 값으로 계산) |
  |---|---|---|---|---|
  | 2019 | 4.83 | 0.47 | 0.17 | — |
  | 2021 | 4.53 | 0.46 | 0.15 | — |
  | 2022 | 4.28 | 0.51 | 0.17 | 약 75% |
  | 2023 | 4.62 | 0.72 | 0.18 | 약 80% |
  | 2024 | 4.39 | 0.74 | 0.20 | 약 79% |
  | 2025 | 4.45 | 0.71 | 0.20 | 약 78% |
  | [2026] | 4.48 | 0.68 | 0.20 | 약 77% |

  (성공률은 소수 둘째 자리 반올림 값으로 계산해 ±1%p 오차가 있다)
- **CSV 확인**: 포수 팝타임(`poptime`: 2루·3루 시도별 팝타임, exchange, 어깨)과 포수 도루저지(`catcher-throwing`: `catcher_stealing_runs, caught_stealing_above_average, est_cs_pct` 등, **2016년부터**)도 시즌 CSV로 받아진다. pitch tempo(주자 유무별 중위 초)로 피치 타이머 효과도 볼 수 있다 — [Savant poptime](https://baseballsavant.mlb.com/leaderboard/poptime) · [catcher throwing](https://baseballsavant.mlb.com/leaderboard/catcher-throwing) · [pitch tempo](https://baseballsavant.mlb.com/leaderboard/pitch-tempo)

### Inferences
- **[L] 1871–2026 장기 맥락의 도루 체제 변화**: Lahman `Batting`의 SB/CS(CS는 연대별 미기록 → `toIntOrNull`)로 시즌별 시도율·성공률을 그리면, 2023 규칙 변화가 1880년대·1910년대·1980년대 도루 체제와 어떻게 비교되는지 보일 수 있다. 시도율 분모는 "출루×2루 공석"이 정확하지만 Lahman에는 없으므로 (H−2B−3B−HR+BB+HBP)로 근사한다. 2026 시즌은 Lahman 2025판에 없으므로 bbref 리그 집계로 보충한다.
- **[S]+[L] Savant SBX vs Lahman 선형가중 도루가치**: 2016–2025 선수별로 `runner_runs_SBX`와 Lahman 기반 wSB(+0.2/−0.45 근사)를 비교하면, "상대 배터리·리드 거리 보정"이 얼마나 차이를 만드는지 정량화할 수 있다. 이 차이가 크지 않다면 TZ 시대(1871–2015) 주루 WAR를 Lahman만으로 근사하는 근거가 된다.
- **[S] 수비 적응 측정**: 포수 팝타임·도루저지 CSV(2016–)로 2023년 이후 리그 평균 팝타임과 CS above average 분포가 어떻게 변했는지 시즌 단위로 볼 수 있다. FanGraphs의 "2024 = 수비 반응의 해" 서사를 정량 검증하는 셈이다.
- 득점 환경(R/G)의 변화를 규칙 효과로 분리하려면 공인구·구속·시프트 등 동시 변화를 통제해야 한다. 시즌 단위로는 식별이 약하다. 인과 분리는 Kennedy-Shaffer식 DiD/합성대조(선수 패널 [S]+[L])가 현실적이다.

### Gaps
- Savant BRV의 공식 방법론 문서(도루 +0.2/−0.45 등 정확한 환산)를 1차 출처로 확인하지 못했다.
- 피치 타이머·견제 제한·큰 베이스 각각의 효과를 분리 추정한 공개 연구는 찾지 못했다. 규칙이 동시에 시행돼 식별이 어렵다.
- 2025·2026 시즌 최종 도루 성공률의 공식 수치는 bbref 반올림 값에서 계산한 근사치뿐이다(검색에서 77.7% 등 출처별 불일치).
- `runner_runs_XB_swipe/snipe/freeze` 하위 성분의 정의를 1차 문서로 확인하지 못했다.

---

## 5. 프레이밍 이외의 포수 지표(블로킹·도루저지)와 2026 ABS 챌린지 시스템의 영향

### Takeaway
**[2026]** MLB는 2026 정규시즌에 ABS 챌린지(팀당 경기 2회, 성공 시 유지)를 도입했다. 독립 분석들은 공통으로 **프레이밍은 죽지 않았지만 포수 간 격차가 약 25–45% 줄었다**고 본다. 측정 방식에 따라 수치가 다르다.
- 직접 계산(Savant 프레이밍 SD): 6.32 → 4.59점, 약 27%
- CalledThird: 25–30%
- 대학원생 분석: SD 9.4 → 5.3점, 44%

나쁜 프레이머가 챌린지 가치 상위에 몰리는 이유는 "기술"이 아니라 놓친 스트라이크가 많아 생기는 **자동 리베이트**라는 분석이 있다(CalledThird). Savant는 2026년 ABS 리더보드·run value·"합리적 챌린지"를 공개했고 포수 챌린지 가치를 FRV에 넣었다. 블로킹(2018–)·도루저지(2016–) 성분도 시즌 CSV로 받아진다.

### Cited Findings

**ABS 운영·리그 결과 [2026]**
- 2026년 ABS 챌린지 10,546건 전체와 2025–26 투구를 분석한 결과(USC 통계학 석사 Jordan Salter, 2026-10, 비동료심사):
  - 판정 존 면적이 471 → 436in²로 줄어(−35, 95% CI −40~−29) ABS 존(437in²)에 맞춰졌다. 줄어든 부분은 존 바로 바깥의 얇은 띠이고, 아래 경계에서 가장 컸다. 존 안 투구를 볼로 판정한 비율은 8.1% → 10.1%로 오히려 늘었다
  - **포수 프레이밍 가치의 SD가 9.4 → 5.3점(약 44% 축소)**
  - 포수 챌린지 가치의 반분할 신뢰도 r≈0.14. 한 시즌으로 평균과 구별되는 팀은 30개 중 4개
  - 포수의 위치 판단 오차는 약 1.5인치, 타자는 약 2.4인치. 보이는 오판에 실제로 챌린지하는 비율은 포수 70%, 타자 53%
  - 최적 정책은 팀당 약 1.5승을 더한다. 오버턴율은 챌린지 실력 평가에 부적절하다(최적 정책은 46% 승률, 실제 55%)
  - 검증: 야수 챌린지 5,784건(Savant 5,792건, 둘 다 58% 오버턴)

  — [jlsalter/abs-challenge-analysis (GitHub)](https://github.com/jlsalter/abs-challenge-analysis)
- **측정 기준 변경 주의**: 2026년 Statcast는 투구 위치 기준면을 **홈플레이트 앞면에서 중간면으로** 옮겼다. 2025년 이전 투구를 비교하려면 궤적을 따라 중간면으로 이동시켜야 한다(약 1인치 낮아짐) — [jlsalter](https://github.com/jlsalter/abs-challenge-analysis)
  - 독립 블로그도 같은 보정을 했다. 보정하지 않고 2025와 2026을 비교하면 섀도 존 "훔친 스트라이크"가 오히려 늘어난 것(16.65%→19.83%)처럼 보이는 착시가 생긴다고 보고했다 — [CalledThird, 2026-11-24](https://calledthird.com/analysis/did-the-robot-kill-framing)
- 2026 시즌 챌린지 결과: 포수 5,583회 중 3,268회 성공(58.5%), 타자 48.9%, 투수 39.7%. 공격 측은 4,735회 중 2,315회를 이겨 리그 전체에서 436.7점을 되찾았다 — [CalledThird, 2026-11-24](https://calledthird.com/analysis/did-the-robot-kill-framing)
  - 2025 스프링캠프 시범 운영의 오버턴율은 52.2%, 경기당 4.1회 챌린지(검색 요약으로 확인) — [ESPN](https://africa.espn.com/mlb/story/_/id/44420597/mlb-teams-won-522-pct-abs-challenges-robot-umpire-test)

**프레이밍 축소의 크기와 구조 [2026]**
- CalledThird(독립 블로그, 1인 운영, 비동료심사)의 분석:
  - 기간: 2026 정규시즌 전체, 판정 투구 356,359개, 챌린지 10,497건
  - 1년 차 ABS는 프레이밍을 **약 25–30% 압축**했다. 측정 기준을 맞춘 섀도 존 훔친 스트라이크 비율은 32.8%(2023) / 34.2%(2024) / 27.97%(2025) → 19.83%(2026 최초 판정) → 16.36%(타자 챌린지 후)
  - 가장 크게 압축된 곳은 **아래 경계**(포수 간 격차 비율 R=0.59–0.66)이고, 바깥쪽 경계는 거의 유지됐다(0.86–0.96). 2024→2025 위약 비교는 R=0.97–0.99
  - 타자는 프레이머가 누구든 약 19.5%의 일정한 비율로 챌린지했다. 좋은 프레이머가 타자를 속여 챌린지를 막는다는 가설은 기각됐다(−0.13pp/SD, p=0.79)
  - 나쁜 프레이머일수록 포수 챌린지 가치가 컸다(r=−0.44). 그러나 포수를 모르는 "블라인드 로봇" 모형의 자동 리베이트를 빼면 상관이 +0.06으로 사라졌다
  - 162경기 반분할 신뢰도: ABS Challenge Value(1천 투구당)는 **r=0.03**, 기존 프레이밍은 **r=0.50**
  - 포수 수용 가치의 단일 시즌 분산은 33.8% 줄었다

  — [CalledThird, 2026-11-24](https://calledthird.com/analysis/did-the-robot-kill-framing)
- 시즌 전(2026-04) 같은 블로그의 2025 분석: 존 경계 1.5인치 이내 보더라인 투구의 리그 스트라이크 판정률은 42.6%였다. 포수 74명 중 최고 51.7%, 최저 33.0%로 18.7%p 차이. 당시에는 "프레이밍이 챌린지 결정에 영향을 줘 가치가 유지될 수 있다"는 가설을 냈지만, 위 11월 분석에서 기각됐다 — [CalledThird, 2026-04-05](https://calledthird.com/analysis/catcher-framing-abs-era/)
- SIS는 2026년부터 **챌린지된 투구를 프레이밍 평가(Strike Zone Runs Saved)에서 제외**한다. 판정이 기술로 결정됐기 때문이다. 하위 프레이머 Stephenson(2026 SZRS −4)은 42회 중 32회 성공, Carson Kelly는 28회 중 24회 성공(2026-05 기준) — [Sports Info Solutions, 2026-05-28](https://www.sportsinfosolutions.com/2026/05/28/bad-pitch-framers-lead-in-abs-challenge-success/)
- Savant의 2026 ABS 기능 추가:
  - 2026-02-26: ABS 대시보드·리더보드 — [Changelog 2026-02-26](https://baseballsavant.mlb.com/changelog/2026-02-26-abs-challenge-dashboard-leaderboard)
  - 2026-04-01: 선수 페이지 ABS 탭, 팀 요약, **챌린지 run value 보기**, "합리적 챌린지" 지표 — [Changelog 2026-04-01](https://baseballsavant.mlb.com/changelog/2026-04-01-abs-challenge-stat-updates-documentation-reasonable). 합리적 챌린지 기회는 다음 중 하나다:
    - 원 판정이 틀림
    - 존 경계 3인치 이내이면서 오버턴 시 +0.3점 이상
    - 기대 챌린지율 20% 이상
  - 2026-10-08: "오버턴 가능했던 오판 중 실제 챌린지 비율" 추가. 예: Harper는 가능한 오버턴의 66%를 챌린지(타자 1위), Realmuto는 81% 성공률이지만 가능한 것의 27%만 챌린지해 포수 중 가치 최하. 포수 ABS 가치가 FRV에 편입됐다 — [Changelog 2026-10-08](https://baseballsavant.mlb.com/changelog/2026-10-08-abs-leaderboard-update-frv)
- **CSV 확인**: `leaderboard/abs-challenges?year=2026&challengeType=catcher&csv=true` 컬럼은 `runs_above_average, runs_gained, runs_cost, xruns_gained, xruns_cost, runs_gained_vs_exp, poss_runs, runs_taken_percent, n_challenges, n_overturns, rate_overturns, exp_chal, exp_rate_overturns, poss_overturns, overturns_taken_percent, n_strikeouts_flip, n_walks_flip`와 각각의 `_against` 버전 등 — [Savant ABS](https://baseballsavant.mlb.com/leaderboard/abs-challenges)

**(직접 계산) Savant 프레이밍 득점의 시즌별 분포**
- 규정 포수, 현행(2025-08 갱신) 모형 소급값. 2015–2017년은 `rv_tot`가 비어 있어 2018년부터 — [Savant catcher framing](https://baseballsavant.mlb.com/leaderboard/catcher-framing)

  | 시즌 | n | SD | 최대 | 최소 |
  |---|---|---|---|---|
  | 2018 | 60 | 7.43 | 15.8 | −17.2 |
  | 2019 | 64 | 6.84 | 22.6 | −12.0 |
  | 2020(단축) | 61 | 2.75 | 7.2 | −5.8 |
  | 2021 | 59 | 5.43 | 13.2 | −14.6 |
  | 2022 | 60 | 6.76 | 18.8 | −16.0 |
  | 2023 | 63 | 6.94 | 17.0 | −15.7 |
  | 2024 | 58 | 6.34 | 22.4 | −9.6 |
  | 2025 | 57 | 6.32 | 25.1 | −12.9 |
  | **[2026]** | 56 | **4.59** | **8.7** | −10.9 |

  2025→2026 SD는 27% 줄었고, 최대값은 25.1 → 8.7로 떨어졌다. CalledThird의 25–30%와 일치한다.

**블로킹·도루저지 (CSV 확인)**
- `catcher-blocking` 컬럼은 `pitches, catcher_blocking_runs, blocks_above_average, n_pbwp, x_pbwp, blocks_above_average_per_game, freq_pbwp_easy…`이고 **2018년부터**(2017년은 빈 파일)이다. `catcher-throwing`은 **2016년부터**다. FRV 환산은 블록 1개 = 0.25점, 도루 방지 1개 = 0.65점 — [Savant catcher blocking](https://baseballsavant.mlb.com/leaderboard/catcher-blocking) · [catcher throwing](https://baseballsavant.mlb.com/leaderboard/catcher-throwing) · [MLB Glossary FRV](https://www.mlb.com/glossary/statcast/fielding-run-value)

### Inferences
- **[S] ABS 이후 포수 가치 재평가**: 2018–2026 FRV CSV의 `framing_runs, blocking_runs, throwing_runs, abs_runs`로 "포수 수비 가치에서 프레이밍이 차지하는 비중"이 2025 → 2026에 어떻게 바뀌었는지 보일 수 있다. 블로킹·도루저지의 상대적 중요도가 커졌는지가 시즌 단위로 가능한 핵심 질문이다.
- **[S]+[L] 포수 WAR의 시대 일관성**: 이 프로젝트의 WAR가 프레이밍을 쓴다면, 2026년부터는 프레이밍 분산이 약 27% 작아져 포수 WAR 분포가 구조적으로 바뀐다. 프레이밍 자료가 없는 시대(2017년 이전, Lahman)와 비교할 때 "2026 이후 포수 수비 WAR"를 별도 체계로 표시하는 편이 낫다.
- **[P] 필수**: 블라인드 로봇 리베이트 분해, 경계별 압축, 판정 존 면적 추정, 챌린지 의사결정 모형은 투구 단위 데이터(plate_x/z, 2026 기준면 보정)가 필요하다. 2025 이전과 비교할 때는 **기준면 이동 보정을 반드시** 해야 한다.
- ABS 챌린지 가치의 개인 신뢰도가 매우 낮다(r=0.03–0.14). 그러니 리더보드 1위를 "기술"로 해석하는 앱 화면(1위 강조)을 만든다면 규정·신뢰 구간 표시가 필요하다.

### Gaps
- MLB/Savant가 공식 발표한 **2026 시즌 최종 챌린지 총계·오버턴율**의 1차 문서를 찾지 못했다. 독립 분석의 총계는 10,497–10,557건으로 조금씩 다르다.
- Savant 2026 프레이밍 `rv_tot`가 챌린지 전 최초 판정 기준인지, 오버턴 후 최종 판정 기준인지 문서에서 확인하지 못했다(직접 계산 해석에 영향).
- 블로킹·도루저지 지표의 연간 신뢰도 수치를 공개 출처에서 찾지 못했다.
- 핵심 ABS 분석 둘(CalledThird, GitHub 개인 분석)은 모두 비동료심사다. 동료심사 논문이나 FanGraphs/BP의 시즌 결산 분석은 이번 조사에서 확인하지 못했다.

---

## 6. 2025–2026 Savant 신규 리더보드·지표와 공개 데이터 범위 정리

### Takeaway
2025–2026년 Savant에는 다음이 추가됐다.
- 배트 트래킹 확장: swing path·attack angle(2025-05), swing timing·miss distance(2026-06)
- 수비: 포수 프레이밍 모형 갱신, DP FRV(2025-08), 1루 포구 OAA(2026-08)
- ABS 일체(2026-02~10)
- 도구: Game Strategy Explorer(2026-04, 최근 10시즌 기반 승리확률·득점기대), Player Comparison(2026-07)

이 중 시즌 단위 CSV로 직접 받아지는 것을 2026-12-01에 검증했다(아래 표). **Statcast Park Factors는 CSV가 아니라 HTML 안의 JSON**이다.

### Cited Findings
- Savant 변경 이력 전체 색인에 기록된 2026년 항목 12개:
  - 01-21 Statcast Search 무브먼트 차트
  - 02-02 해마다 존 차트 비교
  - 02-11 WBC 검색
  - 02-19 새 스트라이크존 이미지
  - 02-26 ABS 대시보드·리더보드
  - 04-01 ABS run value·합리적 챌린지
  - 04-17 Game Strategy Explorer
  - 06-09 Swing Timing·Miss Distance
  - 07-20 백분위 필터·Player Comparison
  - 08-21 1루 포구·스쿱
  - 10-08 ABS 리더보드 갱신·FRV 반영

  색인에는 2026년 항목만 나열돼 있다 — [Savant Changelog Index](https://baseballsavant.mlb.com/changelog/index)
- 2025-08-15: 프레이밍 모형 갱신, FRV 팀 누적·분할, 내야 DP FRV — [Changelog 2025-08-15](https://baseballsavant.mlb.com/changelog/2025-08-15-catcher-framing-frv)
- Game Strategy Explorer: 임의의 경기 상황에 대한 승리확률·득점기대를 최근 10시즌 데이터로 제공한다 — [Changelog 2026-04-17](https://baseballsavant.mlb.com/changelog/2026-04-17-game-strategy-explorer)
- Statcast Park Factors: 타자·투수를 좌우 타석으로 통제하고, 같은 선수들의 해당 구장 대비 타 구장 빈도를 비교해 100 기준 지수로 만든다(예: 2018–2020 GABP HR 135). 다년 롤링이며, 데이터는 페이지 안 `var data =` JSON으로 제공된다(`&csv=true` 요청에도 HTML 반환, 2026-12-01 확인) — [Savant Statcast Park Factors](https://baseballsavant.mlb.com/leaderboard/statcast-park-factors)
- Player Comparison Tool은 Statcast 시대(2015–) 선수-시즌을 고를 수 있지만, 일부 지표는 기간이 제한된다(예: 배트 스피드 2023–) — [Savant Changelog](https://baseballsavant.mlb.com/changelog)

**시즌 CSV 가용성 검증표 (2026-12-01 직접 요청, `leaderboard/<경로>?...&csv=true`)**

| 보드(경로) | 첫 시즌(확인) | 주요 컬럼 | 등급 |
|---|---|---|---|
| bat-tracking | 2023(후반기) | avg_bat_speed, hard_swing_rate, squared_up_per_swing, blast_per_swing, swing_length, swords, batter_run_value | [S] |
| bat-tracking/swing-path-attack-angle | 2023 | swing_tilt, attack_angle, attack_direction, ideal_attack_angle_rate, intercept | [S] |
| swing-take (run value) | 2015 | runs_all/heart/shadow/chase/waste | [S] |
| pitch-arsenal-stats | (2025·2026 확인) | 구종별 run_value_per_100, whiff%, put_away | [S] |
| pitcher-arm-angles | 2020 | ball_angle, release·shoulder 좌표 | [S] |
| active-spin, pitch-tempo | (2025 확인) | 구종별 active spin, 주자 유무별 중위 투구 간격 | [S] |
| baserunning-run-value | 2016 | runner_runs_tot/XB/SBX, SB2/SB3 | [S] |
| fielding-run-value (파이프라인 보유) | 2018(문서) | total/range/arm/dp/rec1b/framing/throwing/blocking/**abs**_runs | [S] |
| outfield_jump | 2016 | OAA, reaction/burst/routing distance | [S] |
| catcher-framing | rv_tot는 2018 | rv_tot, 존 구역별 rv/pct | [S] |
| catcher-blocking | 2018 | blocking_runs, blocks_above_average | [S] |
| catcher-throwing | 2016 | catcher_stealing_runs, CS above average | [S] |
| poptime, arm-strength | (2025 확인) | 팝타임·exchange / 포지션별 송구 속도 | [S] |
| abs-challenges | 2026 | runs_above_average, overturns, poss_overturns, K/BB flip | [S] |
| statcast-park-factors | — | HTML 내 JSON(index_wOBA 등) | [S](스크레이핑) |
| swing timing / miss distance | 2023H2(문서) | CSV 미검증 | [S]? / [P](Search 가능) |

— 위 보드는 모두 [Baseball Savant Leaderboards](https://baseballsavant.mlb.com/leaderboard/bat-tracking) 계열이다. 행 수·첫 시즌은 직접 요청 결과다.

### Inferences
- **시즌 CSV만으로 할 수 있는 연구 후보(우선순위)**:
  1. **FRV ↔ Total Zone 스케일 교량**: 프로젝트 WAR의 시대 연결에 직접 쓰인다 — [S]+[L]
  2. **ABS 전후 포수 가치 구조 변화**(framing/blocking/throwing/abs_runs) — [S]
  3. **배트 스피드 나이 곡선·연간 안정성**(2023–2026) — [S]+[L]
  4. **2023 규칙 변화의 장기 도루 맥락**(1871–2026) + Savant SBX와 Lahman 선형가중 비교 — [L]+[S]
  5. **스윙 판단 가치(2015–)의 나이 곡선·안정성** — [S]
  6. **arm angle 변화 → 성과 변화** — [S]+[L]
  7. **Statcast 구장계수 vs 파이프라인 구장계수 비교**: JSON 스크레이핑 — [S]
- **투구 단위가 필요한 주제**: 블라인드 로봇 ABS 분해, 판정 존 면적, Stuff+ 계열 직접 모형, 터널링·시퀀싱, xCTRL, 카운트별 스윙 의도(Powers & Yurko) — [P]
- **독점 영역**: Hawk-Eye 골격 추적(관절 운동학), 구단 내부 포지셔닝 지시, 원시 배트 궤적 프레임 — [X]
- **데이터 함정 체크리스트**(파이프라인 반영 권장):
  - FRV 소급 변경 → 재수집 시 값이 바뀜
  - 2026 투구 위치 기준면 이동 → 투구 단위 비교 시 보정 필요
  - 2023 배트 스피드는 후반기만 있음
  - 프레이밍 rv_tot는 2018년부터
  - 시즌 CSV의 `min=q` 규정은 보드마다 다름 → 표본 크기 컬럼(`swings_competitive`, `pitches`, `n`)을 함께 저장할 것
- Savant 데이터는 MLB 소유라는 프로젝트 규칙(커밋 금지)은 새 보드에도 똑같이 적용된다.

### Gaps
- Savant 변경 이력 색인이 2026년 항목만 보여 2024–2025 신규 보드(arm angle, batting stance, swords 등)의 정확한 공개 날짜는 MLB.com 기사로만 확인했다.
- swing timing·miss distance·batting stance·intercept 보드의 CSV 엔드포인트 파라미터는 확인하지 못했다.
- pitch-arsenal-stats·poptime·arm-strength·active-spin·pitch-tempo의 **최초 가용 시즌**은 이번에 검증하지 않았다(2025 파일만 확인).
- "Statcast 구장계수"와 FanGraphs·bbref 구장계수의 차이를 비교한 2023–2026 공개 연구는 찾지 못했다.
