-- 전력 평준화(경쟁 균형): 팀 승률의 흩어짐을 '운만으로 생기는 흩어짐'과 비교 (Noll–Scully 비율)
--
-- 행 = 연도 × 실제 리그 — 균형은 리그 안에서 보는 값이라 묶지 않는다(4팀 이상 리그만, league_seasons).
--   실제 표준편차 = 그 리그 팀 승률(무승부 제외)의 모표준편차
--   이상적 표준편차 = 0.5 / √(팀당 평균 경기) — 모든 팀이 동전 던지기로 이길 때의 흩어짐
--   Noll–Scully = 실제 ÷ 이상적. 1이면 운만큼만 흩어진 리그, 클수록 강약이 갈린 리그
-- 경기 수가 적으면 이상적 표준편차가 커져 비율이 작아진다(2020년 60경기, 니그로리그) — 비교할 때 주의
CREATE OR REPLACE TABLE analysis_competitive_balance AS
WITH t AS (
    SELECT yearID, lgID, W, L, W::DOUBLE / (W + L) AS wp, W + L AS g
    FROM teams SEMI JOIN league_seasons USING (yearID, lgID)
    WHERE W + L > 0
)
SELECT yearID, lgID,
       COUNT(*)::INTEGER                          AS n_teams,
       AVG(g)                                     AS games_avg,
       STDDEV_POP(wp)                             AS sd_wpct,
       0.5 / SQRT(AVG(g))                         AS ideal_sd,
       STDDEV_POP(wp) / (0.5 / SQRT(AVG(g)))      AS noll_scully,
       MAX(wp)                                    AS best_wpct,
       MIN(wp)                                    AS worst_wpct
FROM t
GROUP BY ALL;
