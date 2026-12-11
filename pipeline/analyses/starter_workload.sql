-- 선발 투수의 몫: 완투 비율·경기당 등판 투수 수(Lahman, 1871–)와 선발 평균 이닝(Retrosheet 타석 기록)
--
-- 행 = 연도 × 리그 묶음(MLB / NEGRO) — three_outcomes.sql과 같은 규칙.
-- 분모 = 선발 등판 합(GS): 경기마다 팀당 선발이 한 명. 메이저리그는 팀 경기 수와 0.5% 안에서 같다(검사).
--
-- 니그로리그는 투구 기록이 팀 경기의 일부만 남아 있다(1948년은 이닝 기준 절반). 기록이 있는 경기 안에서는
-- 완투÷선발·등판÷선발이 의미가 있으므로, 투구 이닝이 팀 경기 이닝(27아웃 × 팀 경기)의 {min_pitch_coverage} 이상인
-- 시즌만 값을 낸다. (9회말 없는 승리·콜드 게임 때문에 메이저리그도 0.95–0.99다)
--
-- 선발 이닝은 Lahman에 없다(투수의 이닝이 선발·구원으로 나뉘어 있지 않다) → Retrosheet 타석 기록으로 센다.
-- 그 리그 시즌 경기의 {min_coverage} 이상을 타석 기록에서 찾은 시즌만 값을 낸다(옛 시즌은 일부 경기만 있어 표본이 치우친다).
CREATE OR REPLACE TABLE analysis_starter_workload AS
WITH pit AS (
    SELECT p.yearID, g.env AS lgID, SUM(p.GS) AS gs, SUM(p.CG) AS cg, SUM(p.G) AS apps, SUM(p.IPouts) AS ipouts
    FROM pitching p JOIN league_group g USING (yearID, lgID)
    GROUP BY ALL
), tg AS (
    SELECT t.yearID, g.env AS lgID, SUM(t.G) AS team_g
    FROM teams t JOIN league_group g USING (yearID, lgID)
    GROUP BY ALL
), st AS (
    SELECT s.yearID, g.env AS lgID, SUM(s.games) AS games,
           SUM(s.starter_outs) AS starter_outs, SUM(s.outs) AS outs
    FROM pbp_team_starters s JOIN league_group g USING (yearID, lgID)
    GROUP BY ALL
), j AS (
    SELECT p.*, tg.team_g, st.games AS pbp_games, st.starter_outs, st.outs AS pbp_outs,
           p.ipouts / (27.0 * tg.team_g) AS pitch_coverage
    FROM pit p JOIN tg USING (yearID, lgID) LEFT JOIN st USING (yearID, lgID)
)
SELECT yearID, lgID,
       team_g                                   AS team_games,
       gs                                       AS GS,
       pitch_coverage,
       CASE WHEN pitch_coverage >= {min_pitch_coverage} THEN cg::DOUBLE / gs END   AS cg_pct,
       CASE WHEN pitch_coverage >= {min_pitch_coverage} THEN apps::DOUBLE / gs END AS pitchers_per_game,
       COALESCE(pbp_games, 0)::DOUBLE / team_g  AS pbp_coverage,
       CASE WHEN pbp_games >= {min_coverage} * team_g THEN starter_outs / 3.0 / pbp_games END AS starter_ip,
       CASE WHEN pbp_games >= {min_coverage} * team_g THEN starter_outs::DOUBLE / pbp_outs END AS starter_share,
       cg AS CG, ipouts AS IPouts, pbp_outs
FROM j;
