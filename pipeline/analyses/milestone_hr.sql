-- 통산 홈런 도달 확률 (추첨 모형은 milestones.py). 이미 넘은 기록은 1, 추첨에서 한 번도 안 나온 기록은 0
-- old = 노장이 역대 평균만큼 출전, new = 최근처럼 적게 출전, 붙지 않은 값은 둘의 평균
CREATE OR REPLACE TABLE analysis_milestone_hr AS
SELECT d.playerID, s.age, d.now, d.p50 AS final_mid, d.p10 AS final_lo, d.p90 AS final_hi,
       CASE WHEN d.now >= 300 THEN 1 ELSE COALESCE(n.p300, 0) END AS p300,
       CASE WHEN d.now >= 400 THEN 1 ELSE COALESCE(n.p400, 0) END AS p400,
       CASE WHEN d.now >= 500 THEN 1 ELSE COALESCE(n.p500, 0) END AS p500,
       CASE WHEN d.now >= 500 THEN 1 ELSE COALESCE(n.p500_old, 0) END AS p500_old,
       CASE WHEN d.now >= 500 THEN 1 ELSE COALESCE(n.p500_new, 0) END AS p500_new,
       CASE WHEN d.now >= 600 THEN 1 ELSE COALESCE(n.p600, 0) END AS p600,
       CASE WHEN d.now >= 700 THEN 1 ELSE COALESCE(n.p700, 0) END AS p700
FROM mile_dist d
JOIN proj_state s ON s.role = '타자' AND s.stat = 'wrc' AND s.playerID = d.playerID AND s.yearID = d.yearID
LEFT JOIN (
    SELECT playerID,
           MAX(prob) FILTER (WHERE target = 300) AS p300,
           MAX(prob) FILTER (WHERE target = 400) AS p400,
           MAX(prob) FILTER (WHERE target = 500) AS p500,
           MAX(prob_old) FILTER (WHERE target = 500) AS p500_old,
           MAX(prob_new) FILTER (WHERE target = 500) AS p500_new,
           MAX(prob) FILTER (WHERE target = 600) AS p600,
           MAX(prob) FILTER (WHERE target = 700) AS p700
    FROM mile_next WHERE kind = 'HR' GROUP BY 1
) n ON n.playerID = d.playerID
WHERE d.kind = 'HR';
