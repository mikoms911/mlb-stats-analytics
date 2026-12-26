-- 확률의 눈금: 더 유리하다고 본 팀의 확률을 5%p씩 묶는다 (75% 이상은 하나로)
CREATE OR REPLACE TABLE analysis_game_calibration AS
WITH g AS (
    SELECT CASE WHEN yearID <= 2014 THEN 'dev' ELSE 'final' END AS period, GREATEST(p_ours, 1 - p_ours) AS p,
           CASE WHEN p_ours >= 0.5 THEN home_win ELSE 1 - home_win END AS won
    FROM fc_game WHERE yearID <= 2025
), b AS (
    SELECT period, LEAST(FLOOR((p - 0.5) * 20)::INTEGER, 5) + 1 AS ord, COUNT(*) AS n, AVG(p) AS expected, AVG(won) AS actual FROM g GROUP BY ALL
)
SELECT CASE ord WHEN 6 THEN '75% 이상' ELSE (45 + 5 * ord) || '–' || (50 + 5 * ord) || '%' END || CASE period WHEN 'dev' THEN ' · 고른 기간' ELSE '' END AS category,
       period, ord, n, expected, actual, actual - expected AS diff,
       actual - 1.96 * SQRT(actual * (1 - actual) / n) AS lo, actual + 1.96 * SQRT(actual * (1 - actual) / n) AS hi
FROM b;
