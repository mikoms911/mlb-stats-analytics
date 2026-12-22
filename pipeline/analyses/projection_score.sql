-- 다음 시즌 예측 채점: 우리 모형(projection.py) 대 마르셀 방식 대 직전 시즌 그대로 대 리그 평균
--
-- 마르셀(Tom Tango, 2004): 직전 3년을 5·4·3(타자) / 3·2·1(투수)로 가중하고 리그 평균 1,200타석을 더한 뒤 나이를 보정한다
--   나이 = 해당 연도 − 태어난 해. 29세 미만 (29 − 나이) × .006, 29세 이상 (29 − 나이) × .003 만큼 좋아진다
--   http://www.tangotiger.net/archives/stud0346.shtml (벨트란 2004년 예제를 검사에 쓴다)
-- 원문은 타석당 기록만 다룬다. 타수·인플레이 타구·이닝이 분모인 지표는 1,200타석에 해당하는 양으로 바꿨고,
-- wRC+·ERA 비율에는 같은 식을 그대로 썼다(원문에 없는 부분)
CREATE OR REPLACE TABLE marcel AS
WITH val AS (
    SELECT role, stat, playerID, yearID, k / n AS v, n FROM bayes_ps WHERE yearID >= 2001
    UNION ALL
    SELECT role, stat, playerID, yearID, y + CASE stat WHEN 'wrc' THEN 100 ELSE 1 END, n
    FROM proj_obs WHERE stat IN ('wrc', 'era') AND yearID >= 2001
), lg AS (
    SELECT role, stat, yearID, mean AS m FROM bayes_lg
    UNION ALL
    SELECT DISTINCT role, stat, yearID, CASE stat WHEN 'wrc' THEN 100.0 ELSE 1.0 END FROM proj_obs WHERE stat IN ('wrc', 'era')
), reg AS (      -- 1,200타석(상대 타자)에 해당하는 그 지표의 기회 수
    SELECT s.role, s.stat, s.yearID, 1200 * s.n / b.n AS r
    FROM (SELECT role, stat, yearID, SUM(n) AS n FROM proj_obs GROUP BY ALL) s
    JOIN (SELECT role, yearID, SUM(n) AS n FROM proj_obs WHERE stat = 'bb' GROUP BY ALL) b USING (role, yearID)
), w AS (
    SELECT * FROM (VALUES ('타자', 1, 5), ('타자', 2, 4), ('타자', 3, 3), ('투수', 1, 3), ('투수', 2, 2), ('투수', 3, 1)) t(role, j, w)
), s AS (
    SELECT v.role, v.stat, v.playerID, v.yearID + w.j AS yearID,
           SUM(w.w * v.n) AS wn, SUM(w.w * v.n * v.v) AS wk, SUM(w.w * v.n * lg.m) AS wl
    FROM val v JOIN w USING (role) JOIN lg USING (role, stat, yearID)
    GROUP BY ALL
)
SELECT s.role, s.stat, s.playerID, s.yearID, wn, wk, (wk + r * wl / wn) / (wn + r) AS rate0,
       (wk + r * wl / wn) / (wn + r)
       * (1 + CASE WHEN (s.role = '타자') = (s.stat = 'k') THEN -1 ELSE 1 END
            * (29 - (s.yearID - p.birthYear)) * CASE WHEN s.yearID - p.birthYear < 29 THEN 0.006 ELSE 0.003 END) AS rate
FROM s JOIN reg ON reg.role = s.role AND reg.stat = s.stat AND reg.yearID = s.yearID - 1
JOIN people p USING (playerID)
WHERE p.birthYear IS NOT NULL;

CREATE OR REPLACE TABLE projection_pairs AS
WITH o AS (
    SELECT o.role, o.stat, o.playerID, o.yearID, o.n, p.n AS n0,
           o.y + CASE o.stat WHEN 'wrc' THEN 100 WHEN 'era' THEN 1 END AS idx, p.y + CASE o.stat WHEN 'wrc' THEN 100 WHEN 'era' THEN 1 END AS idx0,
           a.k / a.n AS r, b.k / b.n AS r0, lg.mean AS lg0,
           q.mean AS m, q.var AS v, par.r0 AS pr0, par.s2
    FROM proj_obs o
    JOIN proj_obs p ON p.role = o.role AND p.stat = o.stat AND p.playerID = o.playerID AND p.yearID = o.yearID - 1
    JOIN proj_prior q ON q.role = o.role AND q.stat = o.stat AND q.playerID = o.playerID AND q.yearID = o.yearID
    JOIN proj_param par ON par.role = o.role AND par.stat = o.stat
    LEFT JOIN bayes_ps a ON a.role = o.role AND a.stat = o.stat AND a.playerID = o.playerID AND a.yearID = o.yearID
    LEFT JOIN bayes_ps b ON b.role = o.role AND b.stat = o.stat AND b.playerID = o.playerID AND b.yearID = o.yearID - 1
    LEFT JOIN bayes_lg lg ON lg.role = o.role AND lg.stat = o.stat AND lg.yearID = o.yearID - 1
    WHERE o.yearID >= {test_from} AND o.stat <> 'hpa'
      AND o.n >= CASE o.stat WHEN 'era' THEN 70 WHEN 'babip' THEN 200 ELSE 300 END
      AND p.n >= CASE o.stat WHEN 'era' THEN 25 WHEN 'babip' THEN 70 ELSE 100 END
)
SELECT role, stat, playerID, yearID, n, COALESCE(r, idx) AS act, COALESCE(r0, idx0) AS prev,
       COALESCE(lg0, CASE stat WHEN 'wrc' THEN 100 ELSE 1 END) AS lg,
       CASE WHEN lg0 IS NULL THEN CASE stat WHEN 'wrc' THEN 100 ELSE 1 END + m
            ELSE SIN(ASIN(SQRT(lg0)) + m) ** 2 END AS ours,
       CASE WHEN lg0 IS NULL THEN idx - CASE stat WHEN 'wrc' THEN 100 ELSE 1 END
            ELSE ASIN(SQRT((r * n + 0.375) / (n + 0.75))) - ASIN(SQRT(lg0)) END AS y_act,
       m, SQRT(v + pr0 + s2 / n) AS sd
FROM o;

CREATE OR REPLACE TABLE analysis_projection_score AS
WITH e AS (
    SELECT p.role, p.stat, COUNT(*) AS n_pairs, SUM(p.n) AS w,
           SQRT(SUM(p.n * (act - prev) ** 2) / SUM(p.n)) AS rmse_prev, SQRT(SUM(p.n * (act - lg) ** 2) / SUM(p.n)) AS rmse_lg,
           SQRT(SUM(p.n * (act - k.rate) ** 2) / SUM(p.n)) AS rmse_marcel, SQRT(SUM(p.n * (act - ours) ** 2) / SUM(p.n)) AS rmse_ours,
           AVG((ABS(y_act - m) <= 1.2816 * sd)::INTEGER) AS cover80
    FROM projection_pairs p JOIN marcel k USING (role, stat, playerID, yearID)
    GROUP BY ALL
), nm(role, stat, label, ord) AS (VALUES
    ('타자', 'wrc', 'wRC+', 1), ('타자', 'k', '삼진율', 2), ('타자', 'bb', '볼넷율', 3), ('타자', 'hr', '홈런율', 4),
    ('타자', 'avg', '타율', 5), ('타자', 'obp', '출루율', 6), ('타자', 'babip', 'BABIP', 7),
    ('투수', 'era', '조정 평균자책점', 8), ('투수', 'k', '삼진율', 9), ('투수', 'bb', '볼넷율', 10), ('투수', 'hr', '피홈런율', 11), ('투수', 'babip', 'BABIP', 12))
SELECT role || ' ' || label AS category, role, stat, ord, n_pairs, rmse_prev, rmse_lg, rmse_marcel, rmse_ours,
       rmse_lg / rmse_prev AS err_lg, rmse_marcel / rmse_prev AS err_marcel, rmse_ours / rmse_prev AS err_ours,
       rmse_ours / rmse_marcel - 1 AS vs_marcel, cover80
FROM e JOIN nm USING (role, stat);
