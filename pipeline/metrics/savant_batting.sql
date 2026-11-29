-- 사용자 지표: Statcast 타격 (Baseball Savant 리더보드, 2015~ / OAA는 2016~)
--
-- Savant 값은 '선수 × 시즌' 단위(소속 팀·리그 구분 없음)다. 앱의 팀별 행 구조에 맞추려고
-- 시즌 값을 Lahman 타석 비율(share)로 팀별 행에 나눠 싣는다.
--   비율 지표: 분자 = 값 × 가중치 × share, 분모 = 가중치 × share
--     xwOBA는 Savant 타석, 타구 지표는 타구 수(BBE), 스프린트는 경쟁 주루 횟수로 가중
--     → 시즌 합계 행에서는 Savant 원본 값이 그대로 나오고, 통산은 가중 평균이 된다
--   누적 지표(OAA): 값 × share → 시즌 합계 = 원본, 통산 = 합
-- season_level: 이적 시즌 팀별 행은 비운다(Savant는 팀별로 나눠 주지 않는다).
-- 시즌 중 리그를 옮긴 선수의 리그별 합계 행은 근사(비율 지표는 시즌 전체 값, OAA는 타석 비율 몫)다.

CREATE OR REPLACE TABLE savant_batting_stint AS
WITH stints AS (
    SELECT
        b.playerID, b.yearID, b.stint, b.lgID,
        (b.AB + b.BB + COALESCE(b.HBP, 0) + COALESCE(b.SH, 0) + COALESCE(b.SF, 0))::DOUBLE AS pa
    FROM batting b
    WHERE b.yearID >= 2015
), shared AS (
    SELECT *, pa / NULLIF(SUM(pa) OVER (PARTITION BY playerID, yearID), 0) AS share
    FROM stints
), sv AS (
    SELECT i.playerID, v.year AS yearID, v.sv_pa, v.xwoba, v.bbe, v.avg_ev, v.hardhit_pct,
           v.barrel_pct, v.sprint, v.sprint_runs
    FROM savant_bat v JOIN player_ids i USING (mlbam)
), fld AS (
    SELECT i.playerID, f.year AS yearID, f.oaa
    FROM savant_fld f JOIN player_ids i USING (mlbam)
)
SELECT
    s.playerID, s.yearID, s.stint, s.lgID,
    v.xwoba * v.sv_pa * s.share                                         AS xw_n,
    CASE WHEN v.xwoba IS NOT NULL THEN v.sv_pa * s.share END            AS xw_d,
    v.avg_ev * v.bbe * s.share                                          AS ev_n,
    v.hardhit_pct * v.bbe * s.share                                     AS hh_n,
    v.barrel_pct * v.bbe * s.share                                      AS br_n,
    CASE WHEN v.avg_ev IS NOT NULL AND v.bbe > 0 THEN v.bbe * s.share END AS bbe_d,
    v.sprint * v.sprint_runs * s.share                                  AS sp_n,
    CASE WHEN v.sprint IS NOT NULL THEN v.sprint_runs * s.share END     AS sp_d,
    f.oaa * s.share                                                     AS oaa
FROM shared s
LEFT JOIN sv v USING (playerID, yearID)
LEFT JOIN fld f USING (playerID, yearID);
