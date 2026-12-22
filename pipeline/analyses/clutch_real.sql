-- 득점권에 강한 타자는 정말 있나 — 통산 득점권 타율 차이에서 실력의 몫
--
-- 행 = 선수 통산(1969–, retrosplits). 득점권·주자 없음 타수가 각각 {min_ab} 이상.
-- 차이 d = 득점권 타율 − 주자 없음 타율. 표본오차 분산 v = p(1−p)(1/n득점권 + 1/n없음), p = 둘을 합친 타율
-- 모형(정규-정규): 진짜 차이 ~ N(μ, τ²), d ~ N(진짜 차이, v)
--   τ² = DerSimonian–Laird 적률 추정(관측된 흩어짐 − 표본오차로 생길 흩어짐), μ = 정밀도 가중 평균
--   실력의 몫 share = τ² / (τ² + v), 추정한 진짜 차이 est = share × d + (1 − share) × μ
-- 단위 '포인트' = 타율 .001
CREATE OR REPLACE TABLE clutch_half AS
-- 홀수 해·짝수 해를 따로 센 것: 득점권 강점이 실력이면 두 쪽이 닮아야 한다
SELECT playerID, yearID % 2 AS odd,
       SUM(AB) FILTER (WHERE split = 'scoring') AS ab_risp, SUM(H) FILTER (WHERE split = 'scoring') AS h_risp,
       SUM(AB) FILTER (WHERE split = 'empty')   AS ab_empty, SUM(H) FILTER (WHERE split = 'empty')  AS h_empty
FROM rs_batting WHERE playerID IS NOT NULL AND split IN ('scoring', 'empty')
GROUP BY ALL;

CREATE OR REPLACE TABLE analysis_clutch_real AS
WITH s AS (
    SELECT playerID, SUM(ab_risp) AS ab_risp, SUM(h_risp) AS h_risp, SUM(ab_empty) AS ab_empty, SUM(h_empty) AS h_empty
    FROM clutch_half GROUP BY ALL
    HAVING SUM(ab_risp) >= {min_ab} AND SUM(ab_empty) >= {min_ab}
), d AS (
    SELECT *, h_risp / ab_risp AS avg_risp, h_empty / ab_empty AS avg_empty, h_risp / ab_risp - h_empty / ab_empty AS d,
           (h_risp + h_empty) / (ab_risp + ab_empty) AS p,
           (h_risp + h_empty) / (ab_risp + ab_empty) * (1 - (h_risp + h_empty) / (ab_risp + ab_empty)) * (1 / ab_risp + 1 / ab_empty) AS v
    FROM s
), dl AS (
    SELECT GREATEST(0, (SUM(d * d / v) - SUM(d / v) ** 2 / SUM(1 / v) - (COUNT(*) - 1)) / (SUM(1 / v) - SUM(1 / v ** 2) / SUM(1 / v))) AS t2 FROM d
), mu AS (
    SELECT ANY_VALUE(t2) AS t2, SUM(d / (v + t2)) / SUM(1 / (v + t2)) AS mu FROM d, dl
)
SELECT playerID, ab_risp, h_risp, avg_risp, ab_empty, h_empty, avg_empty,
       1000 * d AS diff, 1000 * (d - mu) AS edge,
       t2 / (t2 + v) AS share,
       1000 * t2 / (t2 + v) * (d - mu) AS edge_est,
       1000 * 1.2816 * SQRT(t2 * v / (t2 + v)) AS edge_pm,
       1000 * mu AS mu, 1000 * SQRT(t2) AS tau, 1000 * SQRT(v) AS se, last_year
FROM d CROSS JOIN mu
JOIN (SELECT playerID, MAX(yearID) AS last_year FROM rs_batting WHERE playerID IS NOT NULL GROUP BY ALL) ly USING (playerID);
