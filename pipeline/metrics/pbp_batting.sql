-- 사용자 지표: 상황 기록 (타격) — pbp.py가 만든 pbp_batting(선수 × 연도 × Lahman 팀)을 팀별 행(stint)에 싣는다
-- 같은 해 같은 팀에 두 번 있는 드문 경우는 첫 stint에만 싣는다(타석 기록은 팀 단위라 나눌 근거가 없다)
-- cov = 타석 기록에서 찾은 타석 ÷ Lahman 타석. 1969년 전은 경기 일부만 있어 낮다 → 그 행은 비운다

CREATE OR REPLACE TABLE pbp_batting_stint AS
WITH stints AS (
    SELECT playerID, yearID, stint, lgID, teamID,
           AB + BB + COALESCE(HBP, 0) + COALESCE(SH, 0) + COALESCE(SF, 0) AS pa_l,
           ROW_NUMBER() OVER (PARTITION BY playerID, yearID, teamID ORDER BY stint) AS nth
    FROM batting
)
SELECT
    s.playerID, s.yearID, s.stint, s.lgID,
    p.pa / NULLIF(s.pa_l, 0)::DOUBLE                                   AS cov,
    CASE WHEN p.pa >= {min_coverage} * s.pa_l AND s.nth = 1 THEN p.re24 END AS re24,
    CASE WHEN p.pa >= {min_coverage} * s.pa_l AND s.nth = 1 THEN p.wpa END  AS wpa,
    -- 타석이 있는데 값을 못 낸 행 (통산은 이런 행이 하나도 없을 때만)
    CASE WHEN s.pa_l > 0 AND NOT COALESCE(p.pa >= {min_coverage} * s.pa_l, false) THEN 1 ELSE 0 END AS uncovered
FROM stints s
LEFT JOIN pbp_batting p USING (playerID, yearID, teamID);
