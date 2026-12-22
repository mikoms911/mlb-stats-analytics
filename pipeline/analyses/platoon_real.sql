-- 좌우 상대 성적 차이는 얼마나 실력인가 — 반대 손 투수에게 강한 정도
--
-- 행 = 선수 통산(1969–, retrosplits). 좌투·우투 상대 타석이 각각 {min_pa} 이상인 좌타자·우타자(스위치 타자는 늘 반대쪽에 서므로 뺀다).
-- 차이 d = 반대 손 투수 상대 출루율 − 같은 손 투수 상대 출루율. 고의4구는 빼고 센다(감독의 선택이라 타자의 좌우 실력이 아니다)
-- 모형은 clutch_real 과 같다(정규-정규, DerSimonian–Laird). 평균 μ와 실력 차이 τ는 좌타자·우타자를 따로 추정한다
-- 단위 '포인트' = 출루율 .001
CREATE OR REPLACE TABLE platoon_half AS
SELECT r.playerID, r.yearID % 2 AS odd, p.bats,
       SUM(H + BB - IBB + HBP) FILTER (WHERE split <> 'vs' || p.bats)      AS k_opp,
       SUM(AB + BB - IBB + HBP + SF) FILTER (WHERE split <> 'vs' || p.bats) AS n_opp,
       SUM(H + BB - IBB + HBP) FILTER (WHERE split = 'vs' || p.bats)       AS k_same,
       SUM(AB + BB - IBB + HBP + SF) FILTER (WHERE split = 'vs' || p.bats)  AS n_same
FROM rs_batting r JOIN people p USING (playerID)
WHERE split IN ('vsL', 'vsR') AND p.bats IN ('L', 'R')
GROUP BY ALL;

CREATE OR REPLACE TABLE analysis_platoon_real AS
WITH s AS (
    SELECT playerID, bats, SUM(k_opp) AS k_opp, SUM(n_opp) AS n_opp, SUM(k_same) AS k_same, SUM(n_same) AS n_same
    FROM platoon_half GROUP BY ALL
    HAVING SUM(n_opp) >= {min_pa} AND SUM(n_same) >= {min_pa}
), d AS (
    SELECT *, k_opp / n_opp AS obp_opp, k_same / n_same AS obp_same, k_opp / n_opp - k_same / n_same AS d,
           (k_opp + k_same) / (n_opp + n_same) * (1 - (k_opp + k_same) / (n_opp + n_same)) * (1 / n_opp + 1 / n_same) AS v
    FROM s
), dl AS (
    SELECT bats, GREATEST(0, (SUM(d * d / v) - SUM(d / v) ** 2 / SUM(1 / v) - (COUNT(*) - 1)) / (SUM(1 / v) - SUM(1 / v ** 2) / SUM(1 / v))) AS t2
    FROM d GROUP BY ALL
), mu AS (
    SELECT bats, ANY_VALUE(t2) AS t2, SUM(d / (v + t2)) / SUM(1 / (v + t2)) AS mu FROM d JOIN dl USING (bats) GROUP BY ALL
)
SELECT playerID, CASE bats WHEN 'L' THEN '좌타' ELSE '우타' END AS hand,
       n_opp, k_opp, obp_opp, n_same, k_same, obp_same,
       1000 * d AS diff, t2 / (t2 + v) AS share,
       1000 * (t2 / (t2 + v) * d + v / (t2 + v) * mu) AS diff_est,
       1000 * 1.2816 * SQRT(t2 * v / (t2 + v)) AS diff_pm,
       1000 * mu AS mu, 1000 * SQRT(t2) AS tau, 1000 * SQRT(v) AS se, last_year
FROM d JOIN mu USING (bats)
JOIN (SELECT playerID, MAX(yearID) AS last_year FROM rs_batting WHERE playerID IS NOT NULL GROUP BY ALL) ly USING (playerID);
