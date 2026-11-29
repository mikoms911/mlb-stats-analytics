-- 사용자 지표: Statcast 투구 (Baseball Savant 리더보드, 2015~)
--
-- 타격판(savant_batting.sql)과 같은 구조. 시즌 값을 Lahman 아웃 비율(share)로 팀별 행에 나눠 싣는다.
--   xwOBA·xERA: 상대 Savant 타석으로 가중 / 타구 지표: 허용 타구 수로 가중

CREATE OR REPLACE TABLE savant_pitching_stint AS
WITH stints AS (
    SELECT p.playerID, p.yearID, p.stint, p.lgID, p.IPouts::DOUBLE AS outs
    FROM pitching p
    WHERE p.yearID >= 2015
), shared AS (
    SELECT *, outs / NULLIF(SUM(outs) OVER (PARTITION BY playerID, yearID), 0) AS share
    FROM stints
), sv AS (
    SELECT i.playerID, v.year AS yearID, v.sv_pa, v.xwoba, v.xera, v.bbe, v.avg_ev,
           v.hardhit_pct, v.barrel_pct
    FROM savant_pit v JOIN player_ids i USING (mlbam)
)
SELECT
    s.playerID, s.yearID, s.stint, s.lgID,
    v.xwoba * v.sv_pa * s.share                                         AS xw_n,
    CASE WHEN v.xwoba IS NOT NULL THEN v.sv_pa * s.share END            AS xw_d,
    v.xera * v.sv_pa * s.share                                          AS xera_n,
    CASE WHEN v.xera IS NOT NULL THEN v.sv_pa * s.share END             AS xera_d,
    v.avg_ev * v.bbe * s.share                                          AS ev_n,
    v.hardhit_pct * v.bbe * s.share                                     AS hh_n,
    v.barrel_pct * v.bbe * s.share                                      AS br_n,
    CASE WHEN v.avg_ev IS NOT NULL AND v.bbe > 0 THEN v.bbe * s.share END AS bbe_d
FROM shared s
LEFT JOIN sv v USING (playerID, yearID);
