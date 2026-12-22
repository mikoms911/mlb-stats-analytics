-- 기록은 몇 타석부터 믿을 수 있나 — 지표별 '실력이 절반이 되는 표본 크기'와 다음 시즌 예측 시험
--
-- 모형(베타-이항): 선수의 진짜 비율 p ~ 리그 평균 m 둘레의 베타분포(사전 표본 크기 K), 기록 k ~ 이항(n, p).
--   사후 평균 = (k + K·m) / (n + K)  →  본인 기록의 몫 = n / (n + K). n = K 이면 절반
--   같은 크기 표본 둘의 상관도 n / (n + K) 이다 → 상관 .70 지점 = K × 7/3
-- K 추정은 bayes_base.sql(2000–2014년 자료)
-- 시험: {test_from}–{test_to}년을 직전 3년(가중 1 · {w2} · {w3}, 리그 평균 변화는 차이로 옮김)으로 예측한다.
--   시험 기간은 K 추정에 쓰지 않는다. 다음 시즌 표본 {min_next} 이상 · 직전 시즌 {min_n} 이상인 선수
CREATE OR REPLACE TABLE analysis_stat_reliability AS
WITH pairs AS (
    SELECT t.role, t.stat, t.playerID, t.yearID, t.k / t.n AS actual, t.n, l1.mean AS m,
           p1.k / p1.n AS prev,
           SUM(CASE t.yearID - h.yearID WHEN 1 THEN 1 WHEN 2 THEN {w2} ELSE {w3} END * h.n * (h.k / h.n - lh.mean + l1.mean)) AS a,
           SUM(CASE t.yearID - h.yearID WHEN 1 THEN 1 WHEN 2 THEN {w2} ELSE {w3} END * h.n)                                   AS b
    FROM bayes_ps t
    JOIN bayes_ps p1 ON p1.role = t.role AND p1.stat = t.stat AND p1.playerID = t.playerID AND p1.yearID = t.yearID - 1
    JOIN bayes_ps h  ON h.role = t.role AND h.stat = t.stat AND h.playerID = t.playerID AND h.yearID BETWEEN t.yearID - 3 AND t.yearID - 1
    JOIN bayes_lg l1 ON l1.role = t.role AND l1.stat = t.stat AND l1.yearID = t.yearID - 1
    JOIN bayes_lg lh ON lh.role = h.role AND lh.stat = h.stat AND lh.yearID = h.yearID
    WHERE t.yearID BETWEEN {test_from} AND {test_to} AND t.n >= {min_next} AND p1.n >= {min_n}
    GROUP BY ALL
), pred AS (
    SELECT pairs.*, (a + prior_n * m) / (b + prior_n) AS post, b + prior_n AS post_n
    FROM pairs JOIN bayes_prior USING (role, stat)
), score AS (
    SELECT role, stat, COUNT(*) AS n_pairs,
           SQRT(SUM(n * (prev - actual) ** 2) / SUM(n)) AS rmse_prev,
           SQRT(SUM(n * (m - actual) ** 2) / SUM(n))    AS rmse_lg,
           SQRT(SUM(n * (post - actual) ** 2) / SUM(n)) AS rmse_bayes,
           AVG((ABS(post - actual) <= 1.2816 * SQRT(post * (1 - post) * (1 / (post_n + 1) + 1 / n)))::INTEGER) AS cover80
    FROM pred GROUP BY ALL
), season AS (
    -- 주전 한 시즌의 표본 크기: 타자 500타석 이상, 투수 600타자(약 150이닝) 이상 선수의 중앙값
    SELECT role, stat, MEDIAN(n) AS season_n FROM bayes_ps p
    WHERE yearID BETWEEN {test_from} AND {test_to} AND yearID <> 2020
      AND EXISTS (SELECT 1 FROM bayes_ps q WHERE q.role = p.role AND q.stat = 'k' AND q.playerID = p.playerID AND q.yearID = p.yearID
                  AND q.n >= CASE q.role WHEN '타자' THEN 500 ELSE 600 END)
    GROUP BY ALL
), names(role, stat, category, unit, published, ord) AS (
    -- published: Russell Carleton의 안정화 지점(상관 .70) — FanGraphs Library 'Sample Size'
    VALUES ('타자', 'k', '타자 삼진율', '타석', 60, 1), ('타자', 'bb', '타자 볼넷율', '타석', 120, 2),
           ('타자', 'hr', '타자 홈런율', '타석', 170, 3), ('타자', 'obp', '타자 출루율', '타석', 460, 4),
           ('타자', 'avg', '타자 타율', '타수', 910, 5), ('타자', 'babip', '타자 BABIP', '인플레이 타구', 820, 6),
           ('투수', 'k', '투수 삼진율', '상대 타자', 70, 7), ('투수', 'bb', '투수 볼넷율', '상대 타자', 170, 8),
           ('투수', 'hr', '투수 피홈런율', '상대 타자', 1320, 9), ('투수', 'babip', '투수 BABIP', '인플레이 타구', 2000, 10)
)
SELECT category, role, stat, unit, ord,
       l.mean AS lg_mean, f.prior_n AS half_n, f.prior_n * 7 / 3 AS r70_n, published,
       100 / (100 + f.prior_n) AS share_100, season_n, season_n / (season_n + f.prior_n) AS share_season,
       n_pairs, rmse_prev, rmse_lg, rmse_bayes, rmse_lg / rmse_prev AS err_lg, rmse_bayes / rmse_prev AS err_bayes, cover80
FROM names JOIN bayes_prior f USING (role, stat) JOIN score USING (role, stat) JOIN season USING (role, stat)
JOIN bayes_lg l ON l.role = names.role AND l.stat = names.stat AND l.yearID = {test_to};
