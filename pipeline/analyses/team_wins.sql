-- 분석: 팀 승수는 득실점(피타고라스)과 선수 WAR로 얼마나 설명되나
--
--   피타고라스 기대 승수 (Pythagenpat)
--     지수 x = ((R + RA) / G)^0.287   — 득점 환경이 높을수록 지수가 커진다(고정 1.83보다 시대 차에 강하다)
--     기대 승률 = R^x / (R^x + RA^x),  기대 승수 = 기대 승률 × (W + L)   (무승부 제외)
--   WAR 기대 승수
--     대체 수준 팀 승수 + 팀 선수 WAR 합
--     대체 수준 = 경기 수 × (0.5 − 500/2430) ≈ 0.294 × G   (05단계 승리 풀: 2,430경기당 1,000승 → 팀당 경기당 0.206승)
--     선수 WAR: 타격(war_batting_stint.war — 투수의 타격 행 포함) + 투수(대표 WAR = war_pitching의 war, 기본은 RA9 판(수비 보정))
--               팀별 stint 행 단위로 그 팀에 붙인다 — 기록표의 시즌 WAR과 같은 값(통산 수비 보정은 넣지 않는다)
--   운 = 실제 승수 − 기대 승수
--
-- 투수의 타격은 war_batting_stint의 bat_role = 'P' 행(투수 타격 평균 대비)으로 야수 WAR 합에 들어 있다.
CREATE OR REPLACE TABLE analysis_team_wins AS
WITH bat AS (
    SELECT b.yearID, b.teamID, SUM(w.war) AS war_bat
    FROM war_batting_stint w JOIN batting b USING (playerID, yearID, stint)
    GROUP BY ALL
), pit AS (
    SELECT p.yearID, p.teamID, SUM(COALESCE(w.war, w.war_r)) AS war_pit
    FROM war_pitching_stint w JOIN pitching p USING (playerID, yearID, stint)
    GROUP BY ALL
), t AS (
    SELECT t.yearID, t.teamID, t.lgID, g.env, t.G, t.W, t.L, t.R, t.RA,
           POWER((t.R + t.RA)::DOUBLE / NULLIF(t.G, 0), 0.287) AS x
    FROM teams t
    JOIN league_group g USING (yearID, lgID)    -- 리그 기준이 있는 리그(4팀 이상)만
    WHERE t.W + t.L > 0 AND t.R > 0 AND t.RA > 0
)
SELECT
    t.yearID, t.teamID, t.lgID, t.env,
    t.G, t.W, t.L, t.R, t.RA,
    t.R - t.RA                                                           AS run_diff,
    (t.W + t.L) * POWER(t.R, t.x) / (POWER(t.R, t.x) + POWER(t.RA, t.x)) AS pyth_w,
    t.W - (t.W + t.L) * POWER(t.R, t.x) / (POWER(t.R, t.x) + POWER(t.RA, t.x)) AS pyth_luck,
    b.war_bat,
    p.war_pit,
    t.G * (0.5 - 500.0 / 2430)                                           AS repl_w,
    t.G * (0.5 - 500.0 / 2430) + COALESCE(b.war_bat, 0) + COALESCE(p.war_pit, 0) AS war_w,
    t.W - (t.G * (0.5 - 500.0 / 2430) + COALESCE(b.war_bat, 0) + COALESCE(p.war_pit, 0)) AS war_luck
FROM t
LEFT JOIN bat b USING (yearID, teamID)
LEFT JOIN pit p USING (yearID, teamID);
