-- 분석: 사이영 수상자 vs 투수 WAR 1위 (재료: award_war.sql)
-- 1956–66은 양 리그 통합 1명 → 'ML'로 두 리그 투수를 합쳐 비교한다
CREATE OR REPLACE TABLE analysis_award_cy AS
WITH pit AS (
    SELECT playerID, yearID,
           CASE WHEN yearID <= 1966 THEN 'ML' ELSE lgID END AS lgID,
           SUM(war_pit) AS war
    FROM award_war_season WHERE war_pit IS NOT NULL
    GROUP BY ALL
), ranked AS (
    SELECT *, ROW_NUMBER() OVER (PARTITION BY yearID, lgID ORDER BY war DESC) AS war_rank FROM pit
), seasons AS (
    SELECT DISTINCT yearID, lgID FROM award_votes WHERE award = 'CYA'
), winner AS (
    SELECT v.yearID, v.lgID, v.playerID AS winner, r.war AS winner_war, r.war_rank AS winner_war_rank
    FROM award_votes v LEFT JOIN ranked r USING (playerID, yearID, lgID)
    WHERE v.award = 'CYA' AND v.vote_order = 1
), leader AS (
    SELECT r.yearID, r.lgID, r.playerID AS leader, r.war AS leader_war, v.vote_rank AS leader_vote_rank
    FROM ranked r
    LEFT JOIN award_votes v ON v.award = 'CYA' AND v.playerID = r.playerID AND v.yearID = r.yearID AND v.lgID = r.lgID
    WHERE r.war_rank = 1
)
SELECT s.yearID, s.lgID, w.winner, w.winner_war, w.winner_war_rank,
       l.leader, l.leader_war, l.leader_vote_rank,
       l.leader_war - w.winner_war       AS war_gap,
       (l.leader = w.winner)::INTEGER    AS leader_won
FROM seasons s
JOIN winner w USING (yearID, lgID)
JOIN leader l USING (yearID, lgID);
