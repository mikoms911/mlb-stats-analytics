-- 판타지 타자 순위 (로티세리 5x5): 행 = 선수. 예측·가치는 pipeline/fantasy.py 가 만든 fan_board
CREATE OR REPLACE TABLE analysis_fantasy_bat AS
SELECT b.playerID, b.rank, b.pick, b.pos, season_age(p.birthYear, p.birthMonth, p.birthDay, b.yearID) AS age, b.value, b.dollar, b.h2h_rank, b.last_rank, b.last_rank - b.rank AS rise,
       b.n AS pa, b.r, b.hr, b.rbi, b.sb, b.avg
FROM fan_board b JOIN people p USING (playerID)
WHERE b.role = '타자' AND b.rank <= {max_rank};
