-- 4월에 4할을 친 타자는 남은 시즌에 얼마를 치나 — 시즌 초 타율의 무게
--
-- 행 = (선수, 시즌). 4월까지(3월 경기 포함) {min_apr}타수 이상, 5월부터 {min_rest}타수 이상. 월별 타수·안타는 Retrosheet(pbp_early_batting).
-- 시즌 전 예상 pre  = (직전 3년 안타[가중 1 · {w2} · {w3}, 리그 평균 변화는 차이로 옮김] + K × 지난해 리그 타율) / (가중 타수 + K)
-- 4월 뒤 예상 post  = 여기에 4월 안타·타수를 더한 값 (베타-이항 갱신). K = 타율의 사전 표본 크기(bayes_prior)
-- 남은 시즌의 타율은 예상에 쓰지 않는다 → 그대로 채점이 된다
CREATE OR REPLACE TABLE analysis_april_start AS
WITH e AS (
    SELECT playerID, yearID, ab_apr, h_apr, ab_rest, h_rest FROM pbp_early_batting
    WHERE yearID >= {from_year} AND ab_apr >= {min_apr} AND ab_rest >= {min_rest}
), hist AS (
    SELECT e.playerID, e.yearID,
           SUM(CASE e.yearID - h.yearID WHEN 1 THEN 1 WHEN 2 THEN {w2} ELSE {w3} END * h.n * (h.k / h.n - lh.mean + l1.mean)) AS a,
           SUM(CASE e.yearID - h.yearID WHEN 1 THEN 1 WHEN 2 THEN {w2} ELSE {w3} END * h.n) AS b
    FROM e JOIN bayes_ps h ON h.role = '타자' AND h.stat = 'avg' AND h.playerID = e.playerID AND h.yearID BETWEEN e.yearID - 3 AND e.yearID - 1
    JOIN bayes_lg lh ON lh.role = '타자' AND lh.stat = 'avg' AND lh.yearID = h.yearID
    JOIN bayes_lg l1 ON l1.role = '타자' AND l1.stat = 'avg' AND l1.yearID = e.yearID - 1
    GROUP BY ALL
), x AS (
    SELECT e.*, COALESCE(a, 0) AS a, COALESCE(b, 0) AS b, l1.mean AS m, pr.prior_n AS k0
    FROM e LEFT JOIN hist USING (playerID, yearID)
    JOIN bayes_lg l1 ON l1.role = '타자' AND l1.stat = 'avg' AND l1.yearID = e.yearID - 1
    JOIN bayes_prior pr ON pr.role = '타자' AND pr.stat = 'avg'
)
SELECT playerID, yearID, ab_apr, h_apr, h_apr / ab_apr AS avg_apr,
       (a + k0 * m) / (b + k0)                     AS avg_pre,
       (a + k0 * m + h_apr) / (b + k0 + ab_apr)    AS avg_post,
       ab_apr / (b + k0 + ab_apr)                  AS april_share,
       ab_rest, h_rest, h_rest / ab_rest           AS avg_rest,
       (h_apr + h_rest) / (ab_apr + ab_rest)       AS avg_season,
       m                                           AS lg_avg
FROM x;
