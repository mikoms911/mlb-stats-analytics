-- 다음 시즌 투수 예상: 평균자책점·출전은 백테스트로 고른 모형(forecast.py 의 fc_player), 삼진·볼넷·피홈런율은 projection.py
-- 평균자책점은 구장·리그 보정 비율(1 = 평균)로 예측하고, 마지막 시즌 메이저리그 평균자책점을 곱해 읽기 쉬운 값으로 바꾼다(중립 구장 기준)
-- 80% 범위 = 앞선 해들의 예측이 실제로 빗나간 크기 (120이닝 기준)
CREATE OR REPLACE TABLE analysis_next_season_pit AS
WITH y AS (SELECT MAX(yearID) AS y FROM proj_state), f AS (
    SELECT s.playerID, s.stat, s.age + 1 AS age, s.mean + p.c0 + p.c1 * (s.age + 1 - 27) AS m, lg.mean AS lg
    FROM proj_state s JOIN y ON s.yearID = y.y JOIN proj_param p USING (role, stat)
    LEFT JOIN proj_lg lg USING (role, stat, yearID)
    WHERE s.role = '투수'
), w AS (
    SELECT playerID, ANY_VALUE(age) AS age,
           MAX(SIN(ASIN(SQRT(lg)) + m) ** 2) FILTER (WHERE stat = 'k') AS k_exp,
           MAX(SIN(ASIN(SQRT(lg)) + m) ** 2) FILTER (WHERE stat = 'bb') AS bb_exp,
           MAX(SIN(ASIN(SQRT(lg)) + m) ** 2) FILTER (WHERE stat = 'hr') AS hr_exp
    FROM f GROUP BY 1
), l AS (
    SELECT playerID, SUM(IPouts) / 3.0 AS ip_last, 27.0 * SUM(ER) / SUM(IPouts) AS era_last
    FROM pitching JOIN y ON yearID = y.y GROUP BY 1
), a AS (
    SELECT 27.0 * SUM(ER) / SUM(IPouts) AS lg_era FROM pitching JOIN y ON yearID = y.y JOIN league_group USING (yearID, lgID) WHERE env = 'MLB'
)
SELECT w.playerID, w.age, ip_last, era_last, c.exp * lg_era AS era_exp, GREATEST(c.exp - c.half80_typical, 0) * lg_era AS era_lo, (c.exp + c.half80_typical) * lg_era AS era_hi,
       100 / c.exp AS eraplus_exp, k_exp, bb_exp, hr_exp, c.pt_exp AS ip_exp, c.pt_play AS play
FROM w JOIN l USING (playerID) CROSS JOIN a CROSS JOIN y
JOIN fc_player c ON c.role = '투수' AND c.playerID = w.playerID AND c.yearID = y.y + 1
WHERE ip_last >= {min_ip};
