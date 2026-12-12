-- 팔 슬롯 분포의 연도별 변화 (Savant 팔 각도, 2020~). 재료는 arm_slot_base.sql
-- 행 = 연도 × 'MLB' (league_season 계약). 2020년은 60경기 시즌이라 투수 수가 적다.
CREATE OR REPLACE TABLE analysis_arm_slot_trend AS
SELECT yearID, 'MLB' AS lgID,
       COUNT(*)::INTEGER                                                       AS n_pitchers,
       AVG((slot_order = 1)::INTEGER)                                          AS under_share,
       AVG((slot_order = 2)::INTEGER)                                          AS side_share,
       AVG((slot_order <= 2)::INTEGER)                                         AS low_share,
       SUM(CASE WHEN slot_order <= 2 THEN ipouts ELSE 0 END)::DOUBLE / SUM(ipouts) AS low_ip_share,
       SUM((slot_order = 1)::INTEGER)::INTEGER                                 AS n_under,
       SUM((slot_order = 2)::INTEGER)::INTEGER                                 AS n_side,
       SUM(arm_angle * n_pitches) / SUM(n_pitches)                             AS avg_angle,
       AVG(fb_velo)                                                            AS velo_all,
       AVG(CASE WHEN slot_order <= 2 THEN fb_velo END)                         AS velo_low
FROM arm_slot_ps
GROUP BY ALL;
