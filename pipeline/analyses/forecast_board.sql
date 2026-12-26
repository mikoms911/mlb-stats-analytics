-- 예측 성적표 (forecast.py 의 fc_board 를 화면용 이름으로)
-- 새 시즌: Lahman 새 판이 들어오면 fc_board 에 period = 'new' 가 생긴다. 그 전에는 score_new_season.py 가 채점해 둔 결과 파일을 쓴다(경기·팀만)
CREATE OR REPLACE TABLE analysis_forecast_board AS
WITH nm(task, label, unit) AS (VALUES
    ('game', '경기 승패', '로그 손실 × 1000'), ('team', '팀 승수', '승 (162경기)'), ('bat', '타자 wRC+', 'wRC+ 점'), ('pa', '타자 출전', '타석'),
    ('pit', '투수 조정 평균자책점', '리그 평균 = 100'), ('ip', '투수 출전', '이닝')),
fresh AS (
    SELECT task, CASE task WHEN 'game' THEN 1 ELSE 2 END AS ord, 'new' AS period, CASE task WHEN 'game' THEN 'elo' ELSE 'last_wpct' END AS rival, n,
           err_naive, err_rival, err_ours, 1 - POWER(err_ours / err_rival, CASE task WHEN 'game' THEN 1 ELSE 2 END) AS gain,
           NULL::DOUBLE AS gain_lo, NULL::DOUBLE AS gain_hi, (err_ours < err_rival)::INTEGER AS years_won, 1 AS years, cover80
    FROM read_csv('{reference_dir}/forecast_new_season.csv', header = true)
    WHERE NOT EXISTS (SELECT 1 FROM fc_board WHERE period = 'new')
), b AS (
    SELECT task, ord, period, rival, n, err_naive, err_rival, err_ours, gain, gain_lo, gain_hi, years_won, years, cover80 FROM fc_board
    UNION ALL SELECT * FROM fresh
), rv(rival, rival_name) AS (VALUES ('elo', 'Elo'), ('last_wpct', '작년 승률'), ('marcel', '마르셀'), ('pt_marcel', '마르셀'), ('pt_prev', '작년 그대로'))
SELECT label || CASE period WHEN 'dev' THEN ' · 고른 기간' WHEN 'new' THEN ' · 새 시즌' ELSE '' END AS category, period, CASE period WHEN 'dev' THEN '모형을 고른 기간' WHEN 'final' THEN '남겨 둔 기간' ELSE '새 시즌' END AS period_name, ord, n, rival_name, unit,
       err_naive, err_rival, err_ours, gain, gain_lo, gain_hi, years_won, years, cover80
FROM b JOIN nm USING (task) JOIN rv USING (rival);
