-- 통산 기록 도달 확률의 채점: 과거 시점의 예상 인원(확률의 합)과 실제 도달 인원 (milestones.py 의 mile_test)
-- phase 0 = 1980–2005년 시점, 1 = 2010–2016년 시점(노장의 출전이 줄기 시작한 때). 모두 모형을 고치는 동안 본 시점이다
CREATE OR REPLACE TABLE analysis_milestone_score AS
WITH t AS (
    SELECT *, CASE kind WHEN 'HR' THEN '홈런' ELSE '안타' END AS kind_name, (cutoff >= 2010)::INTEGER AS phase,
           CASE WHEN prob < 0.2 THEN 1 WHEN prob < 0.4 THEN 2 WHEN prob < 0.6 THEN 3 WHEN prob < 0.8 THEN 4 ELSE 5 END AS b
    FROM mile_test
), r AS (
    SELECT 'phase' AS part, kind_name, phase, phase AS ord, CASE phase WHEN 1 THEN '2010–2016년' ELSE '1980–2005년' END || ' · ' || kind_name AS category,
           COUNT(*) AS n, SUM(prob) AS expected, SUM(reached) AS actual FROM t GROUP BY ALL
    UNION ALL
    SELECT 'cutoff', kind_name, phase, cutoff, cutoff || '년 시점 · ' || kind_name, COUNT(*), SUM(prob), SUM(reached) FROM t GROUP BY ALL
    UNION ALL
    SELECT 'target', kind_name, phase, target, kind_name || ' ' || target || CASE phase WHEN 1 THEN ' · 2010년 뒤' ELSE '' END, COUNT(*), SUM(prob), SUM(reached) FROM t GROUP BY ALL
    UNION ALL
    SELECT 'bucket', kind_name, phase, b, kind_name || ' · 확률 ' || (['20% 미만', '20–40%', '40–60%', '60–80%', '80% 이상'])[b] || CASE phase WHEN 1 THEN ' · 2010년 뒤' ELSE '' END,
           COUNT(*), SUM(prob), SUM(reached) FROM t GROUP BY ALL
)
SELECT category, part, kind_name, phase, ord, n, expected, actual, expected / n AS p_exp, actual / n AS p_act, actual / expected AS ratio FROM r;
