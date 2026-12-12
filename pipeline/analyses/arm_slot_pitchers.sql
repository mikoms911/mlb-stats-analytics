-- 사이드암·언더핸드 투수 시즌 목록 (Savant 팔 각도, 2020~). 재료는 arm_slot_base.sql
-- 행 = (투수, 시즌). 로우 스리쿼터·오버핸드는 뺀다(비교는 arm_slot_compare).
CREATE OR REPLACE TABLE analysis_arm_slot_pitchers AS
SELECT playerID, yearID, slot, slot_order, throws, arm_angle, fb_velo, age, g, gs,
       ipouts / 3.0                         AS ip,
       eraplus, fip,
       so::DOUBLE / bfp                     AS k_pct,
       ops_same, ops_opp, ops_opp - ops_same AS platoon_gap
FROM arm_slot_ps
WHERE slot_order <= 2;
