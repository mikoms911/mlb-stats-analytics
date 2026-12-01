-- 분석: MVP·사이영 투표는 WAR 1위를 따라갔나 — 공통 재료 (award_mvp·award_cy가 함께 쓴다)
--   선수 시즌 WAR(리그별) = 야수 WAR + 투수 WAR((FIP 판 + RA9 판)/2, FIP 판 없으면 RA9 판)
--   사이영 1956–66은 양 리그 통합 1명('ML') → 두 리그 투수를 합쳐 순위를 낸다
--   공동 수상(1979 NL MVP: 스타젤·에르난데스 동점)은 1위표가 많은 쪽을 수상자로 본다
CREATE OR REPLACE TABLE award_war_season AS
WITH bat AS (
    SELECT playerID, yearID, lgID, SUM(war) AS war FROM war_batting_stint GROUP BY ALL
), pit AS (
    SELECT playerID, yearID, lgID, SUM(COALESCE((war_f + war_r) / 2, war_r)) AS war
    FROM war_pitching_stint GROUP BY ALL
)
SELECT playerID, yearID, lgID,
       COALESCE(b.war, 0) + COALESCE(p.war, 0) AS war_total,
       p.war                                   AS war_pit
FROM bat b FULL JOIN pit p USING (playerID, yearID, lgID);

CREATE OR REPLACE TABLE award_votes AS
SELECT award, yearID, lgID, playerID, pointsWon, votesFirst,
       RANK() OVER (PARTITION BY award, yearID, lgID ORDER BY pointsWon DESC)                   AS vote_rank,
       ROW_NUMBER() OVER (PARTITION BY award, yearID, lgID ORDER BY pointsWon DESC, votesFirst DESC) AS vote_order
FROM awards_share;
