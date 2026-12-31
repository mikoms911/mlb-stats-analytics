-- 판타지 투수 순위 (로티세리 5x5): 행 = 선수. 예측·가치는 pipeline/fantasy.py 가 만든 fan_board
CREATE OR REPLACE TABLE analysis_fantasy_pit AS
SELECT b.playerID, b.rank, b.pick, b.pos, season_age(p.birthYear, p.birthMonth, p.birthDay, b.yearID) AS age, b.value, b.dollar, b.h2h_rank, b.last_rank, b.last_rank - b.rank AS rise,
       b.n AS ip, b.w, b.sv, b.k, b.era, b.whip
FROM fan_board b JOIN people p USING (playerID)
WHERE b.role = '투수' AND b.rank <= {max_rank};
