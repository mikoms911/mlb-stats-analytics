-- 홈 어드밴티지: 연도별 홈 팀 승률과 경기당 득점 차 (Retrosheet 타석 기록의 최종 점수)
--
-- 행 = 연도 × 리그 묶음(MLB / NEGRO, three_outcomes.sql과 같은 규칙). 경기의 리그는 홈 팀 리그로 센다.
-- Lahman에는 홈·원정 성적이 없다 → 타석 기록의 경기별 최종 점수로 센다. 무승부는 승률에서 뺀다.
-- 그 리그 시즌 경기(팀 경기 합 ÷ 2)의 {min_coverage} 이상을 찾은 시즌만 값을 낸다.
CREATE OR REPLACE TABLE analysis_home_advantage AS
WITH g AS (
    SELECT r.yearID, lg.env AS lgID, COUNT(*) AS games,
           SUM((r.final_h > r.final_v)::INTEGER) AS hw,
           SUM((r.final_h < r.final_v)::INTEGER) AS hl,
           SUM(r.final_h - r.final_v) AS rd
    FROM pbp_game_results r JOIN league_group lg ON lg.yearID = r.yearID AND lg.lgID = r.home_lg
    GROUP BY ALL
), tg AS (
    SELECT t.yearID, lg.env AS lgID, SUM(t.G) / 2.0 AS games
    FROM teams t JOIN league_group lg USING (yearID, lgID)
    GROUP BY ALL
), j AS (
    SELECT tg.yearID, tg.lgID, tg.games, g.games AS pbp_games, g.hw, g.hl, g.rd,
           g.games >= {min_coverage} * tg.games AS covered
    FROM tg LEFT JOIN g USING (yearID, lgID)
)
SELECT yearID, lgID,
       ROUND(games)::INTEGER                                  AS games,
       COALESCE(pbp_games, 0) / games                         AS pbp_coverage,
       CASE WHEN covered THEN hw::DOUBLE / (hw + hl) END      AS home_wpct,
       CASE WHEN covered THEN rd::DOUBLE / pbp_games END      AS home_run_diff,
       CASE WHEN covered THEN hw END                          AS home_w,
       CASE WHEN covered THEN hl END                          AS home_l
FROM j;
