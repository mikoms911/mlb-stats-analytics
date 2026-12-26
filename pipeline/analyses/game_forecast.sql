-- 경기 승패 예측의 해마다 성적 (모형은 forecast.py)
CREATE OR REPLACE TABLE analysis_game_forecast AS
SELECT yearID, 'MLB' AS lgID, COUNT(*) AS games,
       AVG(home_win) AS acc_home,
       AVG(((p_elo > 0.5) = (home_win = 1))::INTEGER) AS acc_elo,
       AVG(((p_ours > 0.5) = (home_win = 1))::INTEGER) AS acc_ours,
       -1000 * AVG(LN(CASE home_win WHEN 1 THEN p_home ELSE 1 - p_home END)) AS ll_home,
       -1000 * AVG(LN(CASE home_win WHEN 1 THEN p_elo ELSE 1 - p_elo END)) AS ll_elo,
       -1000 * AVG(LN(CASE home_win WHEN 1 THEN p_ours ELSE 1 - p_ours END)) AS ll_ours,
       AVG((ABS(p_ours - 0.5) >= 0.1)::INTEGER) AS sure,
       AVG(((p_ours > 0.5) = (home_win = 1))::INTEGER) FILTER (WHERE ABS(p_ours - 0.5) >= 0.1) AS acc_sure
FROM fc_game GROUP BY yearID;
