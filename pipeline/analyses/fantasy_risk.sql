-- 슬리퍼와 버스트 (다음 시즌): 행 = 예상 순번 350위 안의 선수. 확률은 pipeline/fantasy.py 의 risk_table
CREATE OR REPLACE TABLE analysis_fantasy_risk AS
SELECT r.playerID, NULLIF(r.kind, '') AS kind, r.pick AS order_, b.pick, b.pos, season_age(p.birthYear, p.birthMonth, p.birthDay, r.yearID) AS age,
       r.star, r.star_same, r.star / r.star_same AS star_ratio, r.flop, r.flop_same, r.flop - r.flop_same AS flop_more, b.rank, b.last_rank, b.role
FROM fan_risk r JOIN fan_board b USING (playerID, yearID) JOIN people p USING (playerID)
WHERE r.yearID = (SELECT MAX(yearID) FROM fan_risk);
