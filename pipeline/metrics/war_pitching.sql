-- 사용자 지표: 투수 WAR — FIP 판(fWAR식)과 RA9 판(bWAR식), 그리고 둘의 산술 평균
--
-- bWAR와 fWAR의 투수 차이는 대부분 '무엇을 투수 책임으로 보나'다.
--   FIP 판: 삼진·볼넷·피홈런만 (수비 영향 제거)          ← FanGraphs
--   RA9 판: 실제 실점 전부 (수비·운까지 투수 몫)          ← Baseball-Reference (bbref는 팀 수비 보정을 더 하지만 여기선 없음)
-- 둘을 산술 평균해 'WAR'로 쓴다. 조화 평균은 WAR가 0·음수일 수 있어 쓰지 않는다(0.1과 3.0 → 0.19, −1과 2 → −4).
--
-- 계산 (FanGraphs 투수 WAR 틀)
--   R9      FIP 판: FIP + (리그 RA9 − 리그 ERA)  — ERA 눈금을 실점 눈금으로 / RA9 판: 27 × 실점 / 아웃
--   구장    pR9 = R9 / PPF
--   RAAP9   = 같은 연도·리그 RA9 − pR9          (리그 평균 대비 9이닝당 막은 실점)
--   dRPW    = (((18 − IP/G) × 리그 RA9 + IP/G × pR9) / 18 + 2) × 1.5   (투수 자신이 득점 환경을 바꾸는 효과)
--   WAA     = RAAP9 / dRPW × IP / 9
--   대체 수준 = (0.12 × 선발 비율 + 0.03 × 구원 비율) × IP / 9 — 연도·득점 환경별 투수 WAR 합이
--             승리 풀(05단계, 2,430경기당 430승)이 되도록 배율 k로 맞춘다
-- 한계: 구원 투수의 레버리지(접전 등판) 보정이 없다 — 마무리 투수가 공식 값보다 낮게 나온다.

CREATE OR REPLACE TABLE war_pitching_stint AS
WITH lg AS (
    SELECT yearID, lgID, 27.0 * SUM(R) / SUM(IPouts) AS lg_ra9
    FROM pitching SEMI JOIN league_seasons USING (yearID, lgID)
    GROUP BY ALL
), base AS (
    SELECT
        p.playerID, p.yearID, p.stint, p.lgID, g.env,
        p.IPouts / 3.0                                    AS ip,
        p.G, COALESCE(p.GS, 0)                            AS gs,
        pk.ppf, lg.lg_ra9, e.ra9 AS env_ra9, e.era AS env_era, e.pool_pit_wins,
        CASE WHEN p.IPouts > 0 THEN 27.0 * p.R / p.IPouts END                         AS ra9,
        CASE WHEN p.IPouts > 0 AND c.fip_core IS NOT NULL AND c.cfip IS NOT NULL
             THEN c.fip_core / (p.IPouts / 3.0) + c.cfip END                          AS fip
    FROM pitching p
    JOIN league_group g USING (yearID, lgID)
    JOIN lg USING (yearID, lgID)
    JOIN war_env e ON e.yearID = p.yearID AND e.env = g.env
    JOIN park pk USING (yearID, teamID)
    JOIN pitching_stint_ctx c USING (playerID, yearID, stint)
), r9 AS (
    SELECT *,
        (fip + (env_ra9 - env_era)) / ppf  AS pr9_f,
        ra9 / ppf                          AS pr9_r,
        CASE WHEN G > 0 THEN ip / G ELSE 0 END AS ipg,
        CASE WHEN G > 0 THEN 0.12 * gs / G + 0.03 * (1 - gs / G) ELSE 0 END * ip / 9 AS repl_raw
    FROM base
), waa AS (
    SELECT *,
        CASE WHEN ip > 0 THEN (lg_ra9 - pr9_f)
             / ((((18 - ipg) * lg_ra9 + ipg * pr9_f) / 18 + 2) * 1.5) * ip / 9 END AS waa_f,
        CASE WHEN ip > 0 THEN (lg_ra9 - pr9_r)
             / ((((18 - ipg) * lg_ra9 + ipg * pr9_r) / 18 + 2) * 1.5) * ip / 9 ELSE 0 END AS waa_r
    FROM r9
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
    ip, waa_f, waa_r, repl_raw, k_f, k_r,
    waa_f + k_f * repl_raw   AS war_f,
    waa_r + k_r * repl_raw   AS war_r
FROM cal;
