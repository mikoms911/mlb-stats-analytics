-- 다음 시즌 타자 예상: 마지막 시즌 뒤의 실력(proj_state)을 한 해 옮긴 값 (모형은 projection.py)
-- 80% 범위 = 실력을 모르는 폭 + 한 해 변동 + {range_pa}타석을 나왔을 때의 운
CREATE OR REPLACE TABLE analysis_next_season_bat AS
WITH y AS (SELECT MAX(yearID) AS y FROM proj_state), f AS (
    SELECT s.playerID, s.stat, s.age + 1 AS age, s.mean + p.c0 + p.c1 * (s.age + 1 - 27) AS m, s.var + p.q AS v, p.r0, p.s2, lg.mean AS lg
    FROM proj_state s JOIN y ON s.yearID = y.y JOIN proj_param p USING (role, stat)
    LEFT JOIN proj_lg lg USING (role, stat, yearID)
    WHERE s.role = '타자'
), w AS (
    SELECT playerID, ANY_VALUE(age) AS age,
           100 + MAX(m) FILTER (WHERE stat = 'wrc') AS wrc_exp,
           1.2816 * SQRT(MAX(v + r0 + s2 / {range_pa}) FILTER (WHERE stat = 'wrc')) AS half,
           MAX(SIN(ASIN(SQRT(lg)) + m) ** 2) FILTER (WHERE stat = 'avg') AS avg_exp,
           MAX(SIN(ASIN(SQRT(lg)) + m) ** 2) FILTER (WHERE stat = 'obp') AS obp_exp,
           600 * MAX(SIN(ASIN(SQRT(lg)) + m) ** 2) FILTER (WHERE stat = 'hr') AS hr600,
           MAX(SIN(ASIN(SQRT(lg)) + m) ** 2) FILTER (WHERE stat = 'k') AS k_exp,
           MAX(SIN(ASIN(SQRT(lg)) + m) ** 2) FILTER (WHERE stat = 'bb') AS bb_exp
    FROM f GROUP BY 1
)
SELECT w.playerID, w.age, b.n::INTEGER AS pa_last, h.k::INTEGER AS hr_last, 100 + o.y AS wrc_last, wrc_exp, wrc_exp - half AS wrc_lo, wrc_exp + half AS wrc_hi,
       wrc_exp - (100 + o.y) AS change, avg_exp, obp_exp, hr600, k_exp, bb_exp
FROM w CROSS JOIN y
JOIN bayes_ps b ON b.role = '타자' AND b.stat = 'bb' AND b.playerID = w.playerID AND b.yearID = y.y
JOIN bayes_ps h ON h.role = '타자' AND h.stat = 'hr' AND h.playerID = w.playerID AND h.yearID = y.y
JOIN proj_obs o ON o.role = '타자' AND o.stat = 'wrc' AND o.playerID = w.playerID AND o.yearID = y.y
WHERE b.n >= {min_pa};
