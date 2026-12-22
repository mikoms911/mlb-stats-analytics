-- 다음 시즌 투수 예상 (모형은 projection.py)
-- 평균자책점은 구장·리그 보정 비율(1 = 평균)로 예측하고, 마지막 시즌 메이저리그 평균자책점을 곱해 읽기 쉬운 값으로 바꾼다(중립 구장 기준)
-- 80% 범위 = 실력을 모르는 폭 + 한 해 변동 + {range_ip}이닝을 던졌을 때의 운
CREATE OR REPLACE TABLE analysis_next_season_pit AS
WITH y AS (SELECT MAX(yearID) AS y FROM proj_state), f AS (
    SELECT s.playerID, s.stat, s.age + 1 AS age, s.mean + p.c0 + p.c1 * (s.age + 1 - 27) AS m, s.var + p.q AS v, p.r0, p.s2, lg.mean AS lg
    FROM proj_state s JOIN y ON s.yearID = y.y JOIN proj_param p USING (role, stat)
    LEFT JOIN proj_lg lg USING (role, stat, yearID)
    WHERE s.role = '투수'
), w AS (
    SELECT playerID, ANY_VALUE(age) AS age, 1 + MAX(m) FILTER (WHERE stat = 'era') AS ratio,
           1.2816 * SQRT(MAX(v + r0 + s2 / {range_ip}) FILTER (WHERE stat = 'era')) AS half,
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
SELECT w.playerID, w.age, ip_last, era_last, ratio * lg_era AS era_exp, GREATEST(ratio - half, 0) * lg_era AS era_lo, (ratio + half) * lg_era AS era_hi,
       100 / ratio AS eraplus_exp, k_exp, bb_exp, hr_exp
FROM w JOIN l USING (playerID) CROSS JOIN a
WHERE ip_last >= {min_ip};
