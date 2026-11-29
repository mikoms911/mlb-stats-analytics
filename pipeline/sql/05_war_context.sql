-- 05. WAR 공통 환경: 승리당 득점(RPW)과 대체 수준 승리 풀
--
-- FanGraphs·Baseball-Reference가 2013년에 맞춘 '통합 대체 수준'을 따른다.
--   - 2,430경기(162경기 × 30팀 ÷ 2)당 대체 선수 대비 1,000승. 타자 57% · 투수 43%
--   - 짧은 시즌·옛 리그는 경기 수 비례로 줄인다
--   - RPW = 9 × (리그 득점 / 리그 이닝) × 1.5 + 3   (FanGraphs 정의)
-- 득점 환경 묶음(league_group.env: MLB / NEGRO)별로 낸다 — wOBA 가중치·FIP 상수와 같은 단위.

CREATE OR REPLACE TABLE war_env AS
WITH g AS (
    SELECT t.yearID, lg.env, SUM(t.G) / 2.0 AS games
    FROM teams t JOIN league_group lg USING (yearID, lgID)
    GROUP BY ALL
), r AS (
    SELECT b.yearID, lg.env, SUM(b.R)::DOUBLE AS runs
    FROM batting b JOIN league_group lg USING (yearID, lgID)
    GROUP BY ALL
), ip AS (
    SELECT p.yearID, lg.env, SUM(p.IPouts) / 3.0 AS ip,
           27.0 * SUM(p.R) / SUM(p.IPouts)  AS ra9,
           27.0 * SUM(p.ER) / SUM(p.IPouts) AS era
    FROM pitching p JOIN league_group lg USING (yearID, lgID)
    GROUP BY ALL
)
SELECT
    yearID, env, games, runs, ip, ra9, era,
    9 * runs / ip * 1.5 + 3            AS rpw,
    1000 * games / 2430 * 0.57         AS pool_bat_wins,
    1000 * games / 2430 * 0.43         AS pool_pit_wins,
    runs / (ip * 3)                    AS runs_per_out
FROM g JOIN r USING (yearID, env) JOIN ip USING (yearID, env);

-- WAR에서 '타자'로 보는 행: 투수 타격은 뺀다. 투구 경기 × 2 보다 타격 경기가 많으면 타자로 본다
-- (오타니 2023: 투구 23·타격 135 → 타자 포함 / 일반 투수: 투구 32·타격 32 → 제외).
-- OPS+ 리그 평균의 pitcher_batting_stints(투구 기록이 하나라도 있으면 제외)보다 느슨하다 — 이도류를 살리기 위함
CREATE OR REPLACE TABLE war_hitter_stints AS
SELECT b.playerID, b.yearID, b.stint
FROM batting b
LEFT JOIN (SELECT playerID, yearID, stint, SUM(G) AS pg FROM pitching GROUP BY ALL) p
       USING (playerID, yearID, stint)
WHERE p.pg IS NULL OR b.G > 2 * p.pg;
