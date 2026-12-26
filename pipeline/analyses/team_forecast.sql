-- 팀 승수 예측 (forecast.py 의 fc_team). 예상 승 = 첫 10경기 승 + 예측 승률 × 남은 경기
CREATE OR REPLACE TABLE analysis_team_forecast AS
SELECT f.yearID, f.teamID, t.lgID, f.w_early + f.ours * f.n_rest AS exp_w, f.w_early + (f.ours - f.half80) * f.n_rest AS w_lo, f.w_early + (f.ours + f.half80) * f.n_rest AS w_hi,
       t.W, f.w_early + f.act * f.n_rest AS w_count, f.act * f.n_rest - f.ours * f.n_rest AS diff, f.w_early AS w10, f.ours AS exp_wpct, f.last_wpct
FROM fc_team f JOIN teams t USING (yearID, teamID);
