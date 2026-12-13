-- 04. 투구 파생 지표: ERA+ · FIP
--
-- ERA+ (bbref 방식 재현)
--   ERA+ = 100 × lgERA × PPF / ERA
--   여러 행을 묶을 때는 "리그·구장 기준 기대 자책점 합 / 실제 자책점 합" (이닝 가중과 같다)
--   자책점 0(ERA 0.00)이면 무한대라 NULL
--
-- FIP (FanGraphs 정의, cFIP는 02_league.sql — 연도별 메이저리그 전체 상수)
--   FIP = (13·HR + 3·(BB + HBP) − 2·SO) / IP + cFIP    ← 고의사구를 빼지 않는다(FanGraphs와 같음)
--   여러 행: 성분 합 / 이닝 합 + 이닝 가중 cFIP
--   피홈런 미기록 행이 섞이면 NULL (부분 합으로 만든 FIP는 실제보다 좋아 보인다)
--   구장 보정은 하지 않는다(FanGraphs FIP와 같음; 구장 보정판은 FIP−)

CREATE OR REPLACE TABLE pitching_stint_ctx AS
SELECT
    p.playerID, p.yearID, p.stint, p.lgID,
    p.ER,
    p.IPouts,
    p.IPouts / 27.0 * lp.lgERA * pk.ppf                                   AS x_er,
    13 * p.HR + 3 * (p.BB + COALESCE(p.HBP, 0)) - 2 * p.SO               AS fip_core,
    lf.cfip,
    pk.park_known
FROM pitching p
JOIN league_pitching lp USING (yearID, lgID)
JOIN park pk USING (yearID, teamID)
LEFT JOIN league_fip lf USING (yearID, lgID);

CREATE OR REPLACE TABLE pitching_plus AS
WITH agg AS (
    SELECT
        playerID, yearID, lgID, stint,
        GROUPING(yearID, lgID, stint)   AS grp,  -- 0 개별 / 1 시즌합계 / 3 리그통합 / 7 통산
        COUNT(*)                        AS n_rows,
        COUNT(DISTINCT lgID)            AS n_leagues,
        SUM(ER)                         AS er,
        SUM(IPouts)                     AS ipouts,
        SUM(x_er)                       AS x_er,
        -- 피홈런 미기록 행이 하나라도 있으면 NULL (SUM은 NULL을 건너뛰므로 직접 막는다)
        CASE WHEN COUNT(fip_core) = COUNT(*) AND COUNT(cfip) = COUNT(*)
             THEN SUM(fip_core) END     AS fip_core,
        SUM(IPouts * cfip)              AS cfip_w,
        BOOL_AND(park_known)            AS park_adjusted
    FROM pitching_stint_ctx
    GROUP BY GROUPING SETS (
        (playerID, yearID, lgID, stint),
        (playerID, yearID, lgID),
        (playerID, yearID),
        (playerID)
    )
)
SELECT
    playerID,
    yearID,
    CASE WHEN grp = 3 THEN 'TOT' ELSE lgID END                AS lgID,
    CASE grp WHEN 0 THEN stint WHEN 1 THEN 0 WHEN 3 THEN 0 END AS stint,
    CASE grp WHEN 0 THEN 'stint' WHEN 1 THEN 'season_total'
             WHEN 3 THEN 'season_all' ELSE 'career' END       AS scope,
    CASE WHEN er > 0 AND ipouts > 0
         THEN ROUND(100 * x_er / er)::INTEGER END             AS ERAplus,
    CASE WHEN ipouts > 0
         THEN ROUND(fip_core / (ipouts / 3.0) + cfip_w / ipouts, 2) END AS FIP,
    park_adjusted
FROM agg
WHERE (grp <> 1 OR n_rows > 1)
  AND (grp <> 3 OR n_leagues > 1);

-- 선수 시즌 대표값 (분석이 쓴다): 우선순위·NULL 동작은 03_batting_plus.sql 의 batting_plus_season 과 같다
CREATE OR REPLACE TABLE pitching_plus_season AS
SELECT playerID, yearID, ARG_MAX(ERAplus, pr) AS ERAplus, ARG_MAX(FIP, pr) AS FIP
FROM (SELECT *, CASE scope WHEN 'season_all' THEN 3 WHEN 'season_total' THEN 2 ELSE 1 END AS pr
      FROM pitching_plus WHERE scope <> 'career')
GROUP BY ALL;
