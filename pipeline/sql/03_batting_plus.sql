-- 03. 타격 파생 지표: OPS+ · wOBA · wRC+
--
-- OPS+ (bbref 방식 재현)
--   OPS+ = 100 × ( OBP / lgOBP* + SLG / lgSLG* − 1 )
--   lgX* = lgX × √BPF   ← BPF는 '득점' 단위 계수이고 득점 ≈ OPS² 이므로 성분에는 제곱근
--
-- wOBA (FanGraphs 정의, 가중치는 02_league.sql의 BaseRuns 유도값)
--   wOBA = (wBB·(uBB+HBP) + w1B·1B + w2B·2B + w3B·3B + wHR·HR) / (AB + uBB + HBP + SF)
--   uBB = BB − IBB (고의사구 제외. 1955년 이전은 IBB 미기록이라 BB 전체)
--
-- wRC+ (FanGraphs 정의)
--   wRAA = (wOBA − lgwOBA) / wOBAscale × PA
--   wRC+ = 100 × (wRAA/PA + lgR/PA + (lgR/PA − PF·lgR/PA)) / (투수 제외 리그 wRC/PA)
--   PF는 BPF 그대로(득점 단위 지표이므로)
--
-- 집계 단위 4종을 GROUPING SETS 한 번으로 만든다.
--   stint       : 팀별 개별 행 (앱의 일반 행)
--   season_total: 같은 해·같은 리그 2팀 이상일 때의 합계 행 (앱의 2TM/3TM 행, stint = 0)
--   season_all  : 한 해에 2개 리그 이상 뛴 경우의 리그 통합 시즌 (lgID = 'TOT', stint = 0)
--                 리더보드 '전체' 보기에서 쓴다
--   career      : 통산
-- 여러 행을 묶을 때는 행마다 기대값(분자·분모)을 구해 합산한다. 단일 행이면 위 공식과 같다.
-- 개별 행 지표를 평균 내면 구장·연도가 달라 틀린다.

CREATE OR REPLACE TABLE batting_stint_ctx AS
WITH base AS (
    SELECT
        b.playerID, b.yearID, b.stint, b.lgID,
        b.H + b.BB + COALESCE(b.HBP, 0)                              AS on_base,
        b.AB + b.BB + COALESCE(b.HBP, 0) + COALESCE(b.SF, 0)         AS obp_den,
        b.AB + b.BB + COALESCE(b.HBP, 0) + COALESCE(b.SF, 0) + COALESCE(b.SH, 0) AS pa,
        b.H + b.b2 + 2 * b.b3 + 3 * b.HR                             AS tb,
        b.AB,
        lb.lgOBP * SQRT(pk.bpf)                                      AS lg_obp_adj,
        lb.lgSLG * SQRT(pk.bpf)                                      AS lg_slg_adj,
        lw.w_bb * (b.BB - COALESCE(b.IBB, 0) + COALESCE(b.HBP, 0))
          + lw.w_1b * (b.H - b.b2 - b.b3 - b.HR)
          + lw.w_2b * b.b2 + lw.w_3b * b.b3 + lw.w_hr * b.HR         AS woba_num,
        b.AB + b.BB - COALESCE(b.IBB, 0) + COALESCE(b.HBP, 0) + COALESCE(b.SF, 0) AS woba_den,
        lw.lg_woba, lw.woba_scale, lw.lg_r_pa,
        pk.bpf,
        pk.park_known,
        ps.playerID IS NOT NULL                                      AS is_pitcher_stint
    FROM batting b
    JOIN league_batting lb USING (yearID, lgID)
    -- 가중치를 버린 묶음(1871–73 NA)도 OPS+는 내야 하므로 LEFT JOIN. 그 행의 wOBA 계열은 NULL
    LEFT JOIN league_weights lw USING (yearID, lgID)
    JOIN park pk USING (yearID, teamID)
    LEFT JOIN pitcher_batting_stints ps USING (playerID, yearID, stint)
)
SELECT * REPLACE (
        -- 가중치가 없는 행은 분모도 NULL → 통산 합산에서 분자·분모가 함께 빠진다
        -- (분모만 남으면 통산 wOBA가 실제보다 낮게 희석된다)
        CASE WHEN lg_woba IS NOT NULL THEN woba_den END AS woba_den
    ),
    -- wRAA: wOBA 분모가 0이면 0 (분모 0 회피), 가중치가 없으면 NULL
    CASE WHEN lg_woba IS NULL THEN NULL
         WHEN woba_den > 0 THEN (woba_num / woba_den - lg_woba) / woba_scale * pa
         ELSE 0 END                                                   AS wraa
FROM base;

-- wRC+ 분모: 투수 타격을 뺀 리그 wRC/PA
CREATE OR REPLACE TABLE league_wrc AS
SELECT yearID, lgID, SUM(wraa + lg_r_pa * pa) / SUM(pa) AS lg_wrc_pa
FROM batting_stint_ctx
WHERE NOT is_pitcher_stint AND wraa IS NOT NULL
GROUP BY ALL;

CREATE OR REPLACE TABLE batting_plus AS
WITH ctx AS (
    SELECT c.*,
        c.wraa + c.pa * c.lg_r_pa * (2 - c.bpf)   AS wrc_num,   -- 구장 보정 wRC (가중치 없으면 NULL)
        CASE WHEN c.wraa IS NOT NULL THEN c.pa * lw.lg_wrc_pa END AS wrc_den
    FROM batting_stint_ctx c
    LEFT JOIN league_wrc lw USING (yearID, lgID)
), agg AS (
    SELECT
        playerID, yearID, lgID, stint,
        GROUPING(yearID, lgID, stint)                         AS grp,  -- 0 개별 / 1 시즌합계 / 3 리그통합 / 7 통산
        COUNT(*)                                              AS n_rows,
        COUNT(DISTINCT lgID)                                  AS n_leagues,
        SUM(on_base)::DOUBLE / NULLIF(SUM(obp_den), 0)        AS obp,
        SUM(tb)::DOUBLE / NULLIF(SUM(AB), 0)                  AS slg,
        SUM(obp_den * lg_obp_adj) / NULLIF(SUM(obp_den), 0)   AS x_obp,
        SUM(AB * lg_slg_adj) / NULLIF(SUM(AB), 0)             AS x_slg,
        SUM(woba_num) / NULLIF(SUM(woba_den), 0)              AS woba,
        SUM(wrc_num) / NULLIF(SUM(wrc_den), 0)                AS wrc_ratio,
        BOOL_AND(park_known)                                  AS park_adjusted
    FROM ctx
    GROUP BY GROUPING SETS (
        (playerID, yearID, lgID, stint),
        (playerID, yearID, lgID),
        (playerID, yearID),
        (playerID)
    )
)
SELECT
    playerID,
    yearID,
    CASE WHEN grp = 3 THEN 'TOT' ELSE lgID END                AS lgID,
    CASE grp WHEN 0 THEN stint WHEN 1 THEN 0 WHEN 3 THEN 0 END AS stint,
    CASE grp WHEN 0 THEN 'stint' WHEN 1 THEN 'season_total'
             WHEN 3 THEN 'season_all' ELSE 'career' END       AS scope,
    ROUND(100 * (obp / x_obp + slg / x_slg - 1))::INTEGER     AS OPSplus,
    ROUND(woba, 3)                                            AS wOBA,
    ROUND(100 * wrc_ratio)::INTEGER                           AS wRCplus,
    park_adjusted
FROM agg
-- 시즌 합계는 한 리그에서 2팀 이상 뛴 경우만 (앱에 2TM 행이 생기는 조건과 같다)
-- 리그 통합은 2개 리그 이상 뛴 경우만 (아니면 시즌 합계/개별 행과 같은 값)
WHERE (grp <> 1 OR n_rows > 1)
  AND (grp <> 3 OR n_leagues > 1);

-- 선수 시즌 대표값 (분석이 쓴다): 리그 통합(season_all) > 같은 리그 여러 팀(season_total) > 단일 팀 행 — 기록표 시즌 행과 같은 우선순위.
-- 분석마다 이 고르는 식을 따로 쓰던 것을 한 곳으로 모았다(2026-12-14).
-- ARG_MAX는 값이 빈(NULL) 행을 건너뛴다 → 우선순위 높은 행의 값이 비면 다음 행의 값을 쓴다(예전 분석 SQL과 같은 동작)
CREATE OR REPLACE TABLE batting_plus_season AS
SELECT playerID, yearID,
       ARG_MAX(OPSplus, pr) AS OPSplus, ARG_MAX(wOBA, pr) AS wOBA, ARG_MAX(wRCplus, pr) AS wRCplus
FROM (SELECT *, CASE scope WHEN 'season_all' THEN 3 WHEN 'season_total' THEN 2 ELSE 1 END AS pr
      FROM batting_plus WHERE scope <> 'career')
GROUP BY ALL;
