-- 사용자 지표: 투수 WAR — RA9 판(bWAR식, 팀 수비 보정)과 FIP 판(fWAR식)
--
-- bWAR와 fWAR의 투수 차이는 대부분 '무엇을 투수 책임으로 보나'다.
--   FIP 판: 삼진·볼넷·피홈런만 (수비 영향 제거)          ← FanGraphs
--   RA9 판: 실점 − 뒤에 선 야수들의 수비 득점 몫           ← Baseball-Reference
--           팀 야수 수비 득점(war_batting_stint.fld_r 합 — TZ 근사·Savant FRV)을 투수마다 인플레이 타구 비율로 나눠
--           실점에 더한다(수비가 막아 준 실점은 투수 몫이 아니므로 되돌린다)
-- 대표 WAR = {fip_weight} × FIP 판 + (1 − {fip_weight}) × RA9 판. 기본 0 = RA9 판(수비 보정).
--   예전에는 둘의 산술 평균이었다. 팀 승수 검증(analyses/team_wins)에서 평균은 팀 실점 중 인플레이 타구 몫의
--   절반을 아무에게도 배분하지 않았다 — FIP 판은 그 몫을 투수에게서 빼는데, 야수 수비(Total Zone)는 잡음 때문에
--   크게 축소돼 있어 받아 주지 못한다. RA9 판(수비 보정)이면 팀 실점 = 투수 몫 + 야수 수비 몫으로 남김없이 나뉜다.
--   피타고라스 승수 대비 팀 WAR 상관 .960 → .978, 평균 오차 3.18 → 2.28승. bWAR 통산 상관도 .942 → .957
--   (pipeline/README.md 'WAR 검증'). 조화 평균은 WAR가 0·음수일 수 있어 쓰지 않는다.
-- 이 지표는 야수 WAR(war_batting) 결과를 쓴다 — 지표는 파일 이름 순서로 만들어지므로 war_batting이 먼저다.
--
-- 계산 (FanGraphs 투수 WAR 틀)
--   R9      FIP 판: FIP + (리그 RA9 − 리그 ERA)  — ERA 눈금을 실점 눈금으로 / RA9 판: 27 × 실점 / 아웃
--   구장    pR9 = R9 / PPF
--   RAAP9   = 같은 연도·리그 RA9 − pR9          (리그 평균 대비 9이닝당 막은 실점)
--   dRPW    = (((18 − IP/G) × 리그 RA9 + IP/G × pR9) / 18 + 2) × 1.5   (투수 자신이 득점 환경을 바꾸는 효과)
--   WAA     = RAAP9 / dRPW × IP / 9
--   대체 수준 = (0.12 × 선발 비율 + 0.03 × 구원 비율) × IP / 9 — 연도·득점 환경별 투수 WAR 합이
--             승리 풀(05단계, 2,430경기당 430승)이 되도록 배율 k로 맞춘다
--   레버리지 = FanGraphs는 구원 몫에 (1 + gmLI) / 2 를 곱한다. gmLI(구원 등판 시점 평균 레버리지)는
--             Retrosheet 타석 기록(pbp.py → pbp_pitcher_gmli)에서 구원 등판의 {pbp_min_coverage} 이상을 찾은
--             투수-팀-시즌이면 그 실측값을 쓴다. 그 밖(타석 기록이 일부뿐인 옛 시즌, Retrosheet 미수집)은 세이브로 근사한다:
--               gmLI ≈ 1 + ({closer_li} − 1) × min(1, 구원 등판당 세이브 / {full_closer_save_rate})
--             풀타임 마무리(구원 등판당 세이브 0.6 이상) = {closer_li}, 세이브 없는 구원 = 1.0.
--             {closer_li}는 FanGraphs가 보여 주는 마무리 투수의 대표적 gmLI 수준(기억에 의존한 가정값)이다.
--             배율 = 1 + 구원 비율 × ((1 + gmLI) / 2 − 1), WAA와 대체 수준 모두에 곱한 뒤 k로 풀에 맞춘다
-- 한계: 근사 구간의 레버리지는 세이브가 적은 셋업맨을 낮게, 패전 처리조를 약간 높게 본다(실측 구간은 해당 없음).

CREATE OR REPLACE TABLE war_pitching_stint AS
WITH team_fld AS (
    -- 팀 야수 수비 득점 (+ = 실점을 막아 줌)
    SELECT b.yearID, b.teamID, SUM(w.fld_r) AS fld_r
    FROM war_batting_stint w JOIN batting b USING (playerID, yearID, stint)
    GROUP BY ALL
), bip AS (
    -- 투수별 인플레이 타구 비율 (아웃 − 삼진 + 안타 − 홈런, Total Zone 기회와 같은 정의)
    SELECT playerID, yearID, stint, teamID,
           GREATEST(IPouts - SO + H - COALESCE(HR, 0), 0)::DOUBLE
             / NULLIF(SUM(GREATEST(IPouts - SO + H - COALESCE(HR, 0), 0)) OVER (PARTITION BY yearID, teamID), 0) AS bip_share
    FROM pitching
), def AS (
    SELECT bip.playerID, bip.yearID, bip.stint, COALESCE(tf.fld_r, 0) * COALESCE(bip.bip_share, 0) AS def_r
    FROM bip LEFT JOIN team_fld tf USING (yearID, teamID)
), lg AS (
    SELECT yearID, lgID, 27.0 * SUM(R) / SUM(IPouts) AS lg_ra9
    FROM pitching SEMI JOIN league_seasons USING (yearID, lgID)
    GROUP BY ALL
), base AS (
    SELECT
        p.playerID, p.yearID, p.stint, p.lgID, g.env,
        p.IPouts / 3.0                                    AS ip,
        p.G, COALESCE(p.GS, 0)                            AS gs, COALESCE(p.SV, 0) AS sv,
        lv.gmli                                           AS pbp_gmli,   -- Retrosheet 실측 (없으면 NULL → 근사)
        pk.ppf, lg.lg_ra9, e.ra9 AS env_ra9, e.era AS env_era, e.pool_pit_wins,
        d.def_r,
        -- 수비 보정 RA9: 야수가 막아 준 실점(def_r > 0)을 투수 실점에 되돌린다
        CASE WHEN p.IPouts > 0 THEN 27.0 * (p.R + d.def_r) / p.IPouts END             AS ra9,
        CASE WHEN p.IPouts > 0 AND c.fip_core IS NOT NULL AND c.cfip IS NOT NULL
             THEN c.fip_core / (p.IPouts / 3.0) + c.cfip END                          AS fip
    FROM pitching p
    JOIN league_group g USING (yearID, lgID)
    JOIN lg USING (yearID, lgID)
    JOIN war_env e ON e.yearID = p.yearID AND e.env = g.env
    JOIN park pk USING (yearID, teamID)
    JOIN pitching_stint_ctx c USING (playerID, yearID, stint)
    JOIN def d USING (playerID, yearID, stint)
    LEFT JOIN pbp_pitcher_gmli lv
           ON lv.playerID = p.playerID AND lv.yearID = p.yearID AND lv.teamID = p.teamID
          AND lv.coverage >= {pbp_min_coverage}
), r9 AS (
    SELECT *,
        (fip + (env_ra9 - env_era)) / ppf  AS pr9_f,
        ra9 / ppf                          AS pr9_r,
        CASE WHEN G > 0 THEN ip / G ELSE 0 END AS ipg,
        CASE WHEN G > 0 THEN 1 - gs / G ELSE 0 END AS relief_share,
        -- 레버리지 근사: 구원 등판당 세이브. 구원 등판이 없으면 1.0
        -- (DuckDB의 LEAST는 NULL을 무시해 LEAST(1, NULL) = 1 → 선발 투수가 1.8로 찍혔다. 그래서 CASE로 막는다)
        CASE WHEN G - gs <= 0 THEN 1
             WHEN pbp_gmli IS NOT NULL THEN pbp_gmli
             ELSE 1 + ({closer_li} - 1) * LEAST(1, sv / (G - gs) / {full_closer_save_rate}) END AS gmli_raw,
        pbp_gmli IS NOT NULL AND G - gs > 0                                   AS gmli_measured
    FROM base
), lev AS (
    SELECT *,
        COALESCE(gmli_raw, 1)                                                AS gmli,
        1 + relief_share * ((1 + COALESCE(gmli_raw, 1)) / 2 - 1)             AS lev_mult,
        CASE WHEN G > 0 THEN 0.12 * gs / G + 0.03 * relief_share ELSE 0 END * ip / 9 AS repl_base
    FROM r9
), waa AS (
    SELECT *,
        repl_base * lev_mult AS repl_raw,
        CASE WHEN ip > 0 THEN (lg_ra9 - pr9_f)
             / ((((18 - ipg) * lg_ra9 + ipg * pr9_f) / 18 + 2) * 1.5) * ip / 9 * lev_mult END AS waa_f,
        CASE WHEN ip > 0 THEN (lg_ra9 - pr9_r)
             / ((((18 - ipg) * lg_ra9 + ipg * pr9_r) / 18 + 2) * 1.5) * ip / 9 * lev_mult ELSE 0 END AS waa_r
    FROM lev
), cal AS (
    -- 대체 수준 배율: Σ(WAA + k × repl_raw) = 승리 풀
    -- FIP 판은 피홈런이 기록된 투수가 그 해 이닝의 {min_fip_coverage} 이상일 때만 낸다.
    -- 1925 니그로리그처럼 대부분 미기록이면 소수 투수에게 풀 전체가 몰려 k가 7.6까지 튀었다
    SELECT *,
        (pool_pit_wins - SUM(waa_r) OVER w) / NULLIF(SUM(repl_raw) OVER w, 0)           AS k_r,
        CASE WHEN SUM(ip) FILTER (WHERE waa_f IS NOT NULL) OVER w
                  >= {min_fip_coverage} * SUM(ip) OVER w
             THEN (pool_pit_wins - SUM(waa_f) OVER w)
                  / NULLIF(SUM(repl_raw) FILTER (WHERE waa_f IS NOT NULL) OVER w, 0) END AS k_f
    FROM waa
    WINDOW w AS (PARTITION BY yearID, env)
)
SELECT
    playerID, yearID, stint, lgID,
    ip, gmli, gmli_measured, lev_mult, def_r, waa_f, waa_r, repl_raw, k_f, k_r,
    war_f, war_r,
    -- 대표 WAR. fip_weight > 0인데 FIP 판이 없으면(피홈런 미기록) 비운다
    CASE WHEN {fip_weight} = 0 THEN war_r
         ELSE {fip_weight} * war_f + (1 - {fip_weight}) * war_r END AS war
FROM (
    SELECT *, waa_f + k_f * repl_raw AS war_f, waa_r + k_r * repl_raw AS war_r FROM cal
);
