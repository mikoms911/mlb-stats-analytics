-- 통산 안타 도달 확률 (추첨 모형은 milestones.py). 이미 넘은 기록은 1, 추첨에서 한 번도 안 나온 기록은 0
-- old = 노장이 역대 평균만큼 출전, new = 최근처럼 적게 출전, 붙지 않은 값은 둘의 평균
CREATE OR REPLACE TABLE analysis_milestone_hits AS
SELECT d.playerID, s.age, d.now, d.p50 AS final_mid, d.p10 AS final_lo, d.p90 AS final_hi,
       CASE WHEN d.now >= 1500 THEN 1 ELSE COALESCE(n.p1500, 0) END AS p1500,
       CASE WHEN d.now >= 2000 THEN 1 ELSE COALESCE(n.p2000, 0) END AS p2000,
       CASE WHEN d.now >= 2500 THEN 1 ELSE COALESCE(n.p2500, 0) END AS p2500,
       CASE WHEN d.now >= 3000 THEN 1 ELSE COALESCE(n.p3000, 0) END AS p3000,
       CASE WHEN d.now >= 3000 THEN 1 ELSE COALESCE(n.p3000_old, 0) END AS p3000_old,
       CASE WHEN d.now >= 3000 THEN 1 ELSE COALESCE(n.p3000_new, 0) END AS p3000_new,
       CASE WHEN d.now >= 3500 THEN 1 ELSE COALESCE(n.p3500, 0) END AS p3500
FROM mile_dist d
JOIN proj_state s ON s.role = '타자' AND s.stat = 'wrc' AND s.playerID = d.playerID AND s.yearID = d.yearID
LEFT JOIN (
    SELECT playerID,
           MAX(prob) FILTER (WHERE target = 1500) AS p1500,
           MAX(prob) FILTER (WHERE target = 2000) AS p2000,
           MAX(prob) FILTER (WHERE target = 2500) AS p2500,
           MAX(prob) FILTER (WHERE target = 3000) AS p3000,
           MAX(prob_old) FILTER (WHERE target = 3000) AS p3000_old,
           MAX(prob_new) FILTER (WHERE target = 3000) AS p3000_new,
           MAX(prob) FILTER (WHERE target = 3500) AS p3500
    FROM mile_next WHERE kind = 'H' GROUP BY 1
) n ON n.playerID = d.playerID
WHERE d.kind = 'H';
