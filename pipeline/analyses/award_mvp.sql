-- 분석: MVP 수상자 vs 리그 WAR 1위 (재료: award_war.sql)
CREATE OR REPLACE TABLE analysis_award_mvp AS
WITH ranked AS (
    SELECT *, ROW_NUMBER() OVER (PARTITION BY yearID, lgID ORDER BY war_total DESC) AS war_rank
    FROM award_war_season
), seasons AS (
    SELECT DISTINCT yearID, lgID FROM award_votes WHERE award = 'MVP'
), winner AS (
    SELECT v.yearID, v.lgID, v.playerID AS mvp, r.war_total AS mvp_war, r.war_rank AS mvp_war_rank,
           (r.war_pit IS NOT NULL AND r.war_pit > r.war_total / 2)::INTEGER AS mvp_pitcher
    FROM award_votes v
    LEFT JOIN ranked r USING (playerID, yearID, lgID)
    WHERE v.award = 'MVP' AND v.vote_order = 1
), leader AS (
    SELECT r.yearID, r.lgID, r.playerID AS leader, r.war_total AS leader_war, v.vote_rank AS leader_vote_rank
    FROM ranked r
    LEFT JOIN award_votes v ON v.award = 'MVP' AND v.playerID = r.playerID AND v.yearID = r.yearID AND v.lgID = r.lgID
    WHERE r.war_rank = 1
)
SELECT s.yearID, s.lgID, w.mvp, w.mvp_war, w.mvp_war_rank, w.mvp_pitcher,
       l.leader, l.leader_war, l.leader_vote_rank,
       l.leader_war - w.mvp_war              AS war_gap,
       (l.leader = w.mvp)::INTEGER           AS leader_won
FROM seasons s
JOIN winner w USING (yearID, lgID)
JOIN leader l USING (yearID, lgID);
