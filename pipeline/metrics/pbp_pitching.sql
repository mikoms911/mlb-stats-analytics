-- 사용자 지표: 상황 기록 (투구) — pbp.py의 pbp_pitching(RE24·WPA)·pbp_pitcher_gmli(구원 레버리지)를 팀별 행에 싣는다
-- cov = 타석 기록에서 찾은 상대 타자 ÷ Lahman BFP. BFP가 미기록인 행은 비운다

CREATE OR REPLACE TABLE pbp_pitching_stint AS
WITH stints AS (
    SELECT playerID, yearID, stint, lgID, teamID, BFP,
           ROW_NUMBER() OVER (PARTITION BY playerID, yearID, teamID ORDER BY stint) AS nth
    FROM pitching
)
SELECT
    s.playerID, s.yearID, s.stint, s.lgID,
    p.bf / NULLIF(s.BFP, 0)::DOUBLE                                     AS cov,
    CASE WHEN p.bf >= {min_coverage} * s.BFP AND s.nth = 1 THEN p.re24 END AS re24,
    CASE WHEN p.bf >= {min_coverage} * s.BFP AND s.nth = 1 THEN p.wpa END  AS wpa,
    CASE WHEN s.BFP > 0 AND NOT COALESCE(p.bf >= {min_coverage} * s.BFP, false) THEN 1 ELSE 0 END AS uncovered,
    -- gmLI: 구원 등판의 90% 이상을 찾은 행만 (WAR과 같은 기준)
    CASE WHEN g.coverage >= {min_coverage} AND s.nth = 1 THEN g.gmli * g.relief_apps END AS li_sum,
    CASE WHEN g.coverage >= {min_coverage} AND s.nth = 1 THEN g.relief_apps END         AS apps
FROM stints s
LEFT JOIN pbp_pitching p USING (playerID, yearID, teamID)
LEFT JOIN pbp_pitcher_gmli g USING (playerID, yearID, teamID);
