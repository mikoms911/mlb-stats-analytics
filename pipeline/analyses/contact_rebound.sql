-- 30세 이상 고컨택 타자의 '컨택 부진' 뒤 전체 성적(wRC+)은 돌아오나 — 타자 유형별
--
-- 행 = (선수, 부진 시즌). 기준 시즌(부진 전해) · 부진 시즌 · 다음 시즌이 모두 규정 타석 이상인 세 시즌 연속만 본다.
-- 컨택률 = (타수 − 삼진) ÷ 타수 — 타석 단위 기록만으로 낼 수 있는 컨택 지표(헛스윙률은 투구 기록이 있어야 한다).
-- 해마다 리그 삼진 환경이 달라서(1968 vs 2020) 컨택률 비교는 '리그 평균과의 차'(%p)로 한다.
--
-- 대상(기준 시즌):  컨택률 > 리그 평균 (고컨택)
-- 유형(기준 시즌):  장타 = ISO(장타율 − 타율) > 리그 평균
--                   출루 = 순출루율(OBP − AVG) ≥ {min_isod} 또는 볼넷% ≥ 리그 평균 × {min_bb_ratio}
--                   출루형(장타 X·출루 O) · 단타형(X·X) · 장타·출루형(O·O) · 장타형(O·X)
-- 부진(계기):       부진 시즌 나이 ≥ {min_age}, 리그 대비 컨택률이 기준 시즌보다 {min_drop} 이상 하락
-- 결과(전체 성적 wRC+ — 리그·구장 보정, 100 = 평균):
--   유지    부진 시즌 wRC+가 기준 시즌보다 {min_wrc_drop} 미만으로 떨어짐(컨택은 꺾였어도 성적은 버팀)
--   반등    {min_wrc_drop} 이상 떨어졌고, 다음 시즌에 떨어진 폭의 {recover_share} 이상을 되찾음
--   미회복  그 밖
-- 규정 타석: {min_pa}타석 × (그해 팀당 경기 ÷ 162) — 짧은 시즌(1981·1994·1995·2020)도 같은 비율
-- 리그 평균은 메이저리그(league_group MLB) 투수 타석을 뺀 합계. 메이저리그 시즌만(니그로리그는 삼진 기록이 없다).
CREATE OR REPLACE TABLE analysis_contact_rebound AS
WITH lg AS (
    SELECT b.yearID,
           1 - SUM(b.SO)::DOUBLE / SUM(b.AB)                                         AS lg_con,
           SUM(b.BB)::DOUBLE / SUM(b.AB + b.BB + COALESCE(b.HBP, 0) + COALESCE(b.SH, 0) + COALESCE(b.SF, 0)) AS lg_bbp,
           SUM(b.b2 + 2 * b.b3 + 3 * b.HR)::DOUBLE / SUM(b.AB)                       AS lg_iso,
           COUNT(*) - COUNT(b.SO)                                                    AS so_missing
    FROM batting b JOIN league_group g USING (yearID, lgID)
    ANTI JOIN pitcher_batting_stints USING (playerID, yearID, stint)
    WHERE g.env = 'MLB'
    GROUP BY ALL
), games AS (
    SELECT t.yearID, AVG(t.G) AS team_g
    FROM teams t JOIN league_group g USING (yearID, lgID) WHERE g.env = 'MLB'
    GROUP BY ALL
), ps AS (
    -- 선수 시즌(같은 해 여러 팀·리그 합계, 메이저리그만)
    SELECT b.playerID, b.yearID,
           SUM(b.AB) AS ab, SUM(b.H) AS h, SUM(b.b2) AS b2, SUM(b.b3) AS b3, SUM(b.HR) AS hr,
           SUM(b.BB) AS bb, SUM(COALESCE(b.HBP, 0)) AS hbp, SUM(COALESCE(b.SF, 0)) AS sf, SUM(b.SO) AS so,
           SUM(b.AB + b.BB + COALESCE(b.HBP, 0) + COALESCE(b.SH, 0) + COALESCE(b.SF, 0)) AS pa,
           COUNT(*) - COUNT(b.SO) AS so_missing
    FROM batting b JOIN league_group g USING (yearID, lgID)
    WHERE g.env = 'MLB'
    GROUP BY ALL
), wrc AS (
    -- 시즌 wRC+: 리그 통합(season_all) > 같은 리그 여러 팀(season_total) > 단일 팀 행 — 기록표·리더보드와 같은 값
    SELECT playerID, yearID,
           ARG_MAX(wRCplus, CASE scope WHEN 'season_all' THEN 3 WHEN 'season_total' THEN 2 ELSE 1 END) AS wrc
    FROM batting_plus WHERE scope <> 'career'
    GROUP BY ALL
), s AS (
    SELECT ps.playerID, ps.yearID, ps.pa,
           (ps.ab - ps.so)::DOUBLE / ps.ab                                                AS con,
           (ps.ab - ps.so)::DOUBLE / ps.ab - lg.lg_con                                    AS con_rel,
           (ps.h + ps.bb + ps.hbp)::DOUBLE / (ps.ab + ps.bb + ps.hbp + ps.sf) - ps.h::DOUBLE / ps.ab AS isod,
           ps.bb::DOUBLE / ps.pa / lg.lg_bbp                                              AS bb_ratio,
           (ps.b2 + 2 * ps.b3 + 3 * ps.hr)::DOUBLE / ps.ab                                AS iso,
           lg.lg_iso,
           ps.h::DOUBLE / ps.ab                                                           AS ba,
           wrc.wrc,
           season_age(p.birthYear, p.birthMonth, p.birthDay, ps.yearID)                   AS age
    FROM ps JOIN lg USING (yearID) JOIN games USING (yearID) JOIN people p USING (playerID)
    JOIN wrc USING (playerID, yearID)
    WHERE ps.so_missing = 0 AND lg.so_missing = 0 AND ps.ab > 0 AND wrc.wrc IS NOT NULL
      AND ps.pa >= {min_pa} * games.team_g / 162
), t AS (
    SELECT s1.playerID, s1.yearID, s1.age,
           s0.con AS con_prev, s1.con AS con_slump, s2.con AS con_next,
           s0.con_rel AS rel_prev, s1.con_rel AS rel_slump, s2.con_rel AS rel_next,
           s0.wrc AS wrc_prev, s1.wrc AS wrc_slump, s2.wrc AS wrc_next,
           s0.isod AS isod_prev, s0.bb_ratio AS bb_ratio_prev, s0.iso AS iso_prev, s0.lg_iso AS lg_iso_prev,
           s0.ba AS ba_prev, s1.ba AS ba_slump, s2.ba AS ba_next,
           s0.iso > s0.lg_iso                                          AS power,
           (s0.isod >= {min_isod} OR s0.bb_ratio >= {min_bb_ratio})    AS eye
    FROM s s1
    JOIN s s0 ON s0.playerID = s1.playerID AND s0.yearID = s1.yearID - 1
    JOIN s s2 ON s2.playerID = s1.playerID AND s2.yearID = s1.yearID + 1
    WHERE s1.age >= {min_age} AND s0.con_rel > 0 AND s0.con_rel - s1.con_rel >= {min_drop}
)
SELECT * EXCLUDE (power, eye),
       CASE WHEN NOT power AND eye THEN '출루형' WHEN NOT power THEN '단타형'
            WHEN eye THEN '장타·출루형' ELSE '장타형' END                                  AS hitter_type,
       100 * (rel_slump - rel_prev)                                                       AS drop_pp,
       wrc_slump - wrc_prev                                                               AS wrc_change,
       CASE WHEN wrc_prev - wrc_slump < {min_wrc_drop} THEN '유지'
            WHEN wrc_next - wrc_slump >= {recover_share} * (wrc_prev - wrc_slump) THEN '반등'
            ELSE '미회복' END                                                              AS outcome,
       CASE WHEN wrc_prev - wrc_slump >= {min_wrc_drop}
            THEN (wrc_next - wrc_slump)::DOUBLE / (wrc_prev - wrc_slump) END             AS regained
FROM t;
