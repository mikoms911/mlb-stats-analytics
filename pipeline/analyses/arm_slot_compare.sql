-- 팔 슬롯 유형별 비교 (Savant 팔 각도, 2020~ 전 시즌 합산). 재료는 arm_slot_base.sql
-- 행 = 슬롯 4종 (category 계약). 비율·평균은 투수-시즌 합산 기준, ERA+·FIP는 이닝 가중 평균.
CREATE OR REPLACE TABLE analysis_arm_slot_compare AS
SELECT slot AS category, ANY_VALUE(slot_order) AS slot_order,
       COUNT(*)::INTEGER                                                           AS n,
       COUNT(*)::DOUBLE / SUM(COUNT(*)) OVER ()                                    AS share,
       AVG((throws = 'R')::INTEGER)                                                AS rhp_share,
       AVG(arm_angle)                                                              AS angle,
       AVG(fb_velo)                                                                AS velo,
       SUM(so)::DOUBLE / SUM(bfp)                                                  AS k_pct,
       SUM(bb)::DOUBLE / SUM(bfp)                                                  AS bb_pct,
       SUM(eraplus * ipouts) / SUM(CASE WHEN eraplus IS NOT NULL THEN ipouts END)  AS eraplus,
       SUM(fip * ipouts) / SUM(CASE WHEN fip IS NOT NULL THEN ipouts END)          AS fip,
       SUM(gs)::DOUBLE / SUM(g)                                                    AS gs_share,
       AVG(ipouts) / 3                                                             AS ip_per,
       AVG(ops_same)                                                               AS ops_same,
       AVG(ops_opp)                                                                AS ops_opp,
       AVG(ops_opp - ops_same)                                                     AS platoon_gap,
       AVG(opp_share)                                                              AS opp_share,
       AVG(came_back)                                                              AS came_back,
       AVG(age)                                                                    AS age
FROM arm_slot_ps
GROUP BY slot;
