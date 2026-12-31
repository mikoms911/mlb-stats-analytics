-- 판타지 부문별 예측 정확도 (2015–2025년): 행 = 부문. 채점은 pipeline/fantasy.py 의 score_table
CREATE OR REPLACE TABLE analysis_fantasy_score AS SELECT * FROM fan_score;
