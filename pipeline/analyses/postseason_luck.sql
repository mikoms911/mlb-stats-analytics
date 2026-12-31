-- 단기전의 운: 포스트시즌에 나간 팀(1903년~, AL·NL)의 정규 시즌 전력과 우승 확률
-- 행 = 팀 시즌. 전력·확률은 pipeline/short_series.py 가 만든 ss_team (정규 시즌 승패만 쓴다)
CREATE OR REPLACE TABLE analysis_postseason_luck AS
SELECT s.yearID, s.teamID, s.lgID,
       t.W, t.L,
       s.strength, s.strength_rank, s.p_best, s.p_title, s.won, s.n_post, s.best_title,
       t.W::DOUBLE / (t.W + t.L) AS wpct
FROM ss_team s JOIN teams t USING (yearID, teamID, lgID);
