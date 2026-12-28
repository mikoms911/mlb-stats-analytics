-- 다음 시즌 타자 예상: wRC+·출전은 백테스트로 고른 모형(forecast.py 의 fc_player), 타율·홈런 등 지표별 예상은 projection.py 의 실력 추정을 한 해 옮긴 값
-- 80% 범위 = 앞선 해들의 예측이 실제로 빗나간 크기 (550타석 기준)
CREATE OR REPLACE TABLE analysis_next_season_bat AS
WITH y AS (SELECT MAX(yearID) AS y FROM proj_state), f AS (
    SELECT s.playerID, s.stat, s.age + 1 AS age, s.mean + p.c0 + p.c1 * (s.age + 1 - 27) AS m, lg.mean AS lg
    FROM proj_state s JOIN y ON s.yearID = y.y JOIN proj_param p USING (role, stat)
    LEFT JOIN proj_lg lg USING (role, stat, yearID)
    WHERE s.role = '타자'
), w AS (
    SELECT playerID, ANY_VALUE(age) AS age,
           MAX(SIN(ASIN(SQRT(lg)) + m) ** 2) FILTER (WHERE stat = 'avg') AS avg_exp,
           MAX(SIN(ASIN(SQRT(lg)) + m) ** 2) FILTER (WHERE stat = 'obp') AS obp_exp,
           600 * MAX(SIN(ASIN(SQRT(lg)) + m) ** 2) FILTER (WHERE stat = 'hr') AS hr600,
           MAX(SIN(ASIN(SQRT(lg)) + m) ** 2) FILTER (WHERE stat = 'k') AS k_exp,
           MAX(SIN(ASIN(SQRT(lg)) + m) ** 2) FILTER (WHERE stat = 'bb') AS bb_exp
    FROM f GROUP BY 1
)
SELECT w.playerID, w.age, b.n::INTEGER AS pa_last, h.k::INTEGER AS hr_last, 100 + o.y AS wrc_last, c.exp AS wrc_exp, c.exp - c.half80_typical AS wrc_lo, c.exp + c.half80_typical AS wrc_hi,
       c.exp - (100 + o.y) AS change, avg_exp, obp_exp, hr600, k_exp, bb_exp, c.pt_exp AS pa_exp, c.pt_play AS play, hr600 * c.pt_exp / 600 AS hr_exp
FROM w CROSS JOIN y
JOIN fc_player c ON c.role = '타자' AND c.playerID = w.playerID AND c.yearID = y.y + 1
JOIN bayes_ps b ON b.role = '타자' AND b.stat = 'bb' AND b.playerID = w.playerID AND b.yearID = y.y
JOIN bayes_ps h ON h.role = '타자' AND h.stat = 'hr' AND h.playerID = w.playerID AND h.yearID = y.y
JOIN proj_obs o ON o.role = '타자' AND o.stat = 'wrc' AND o.playerID = w.playerID AND o.yearID = y.y
WHERE b.n >= {min_pa};
