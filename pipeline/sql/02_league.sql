-- 02. 리그 환경: 연도·리그별 평균과 구장 계수
--
-- 리그 평균의 출처는 Batting.csv / Pitching.csv 합계다. Teams.csv 팀 합계는
-- 27개 연도·리그에서 선수 합계와 어긋나므로 쓰지 않는다(선수 값과 같은 출처로 맞춘다).

-- 리그 평균을 낼 만한 규모인 연도·리그만 남긴다.
-- 1~3팀짜리 '리그'(IND·EAS·WES 등 니그로리그 독립팀 묶음)는 평균이 그 팀 자신이라
-- 비교 기준이 못 된다(예: 1907 WES는 리그 ERA 0.00 → 소속 투수 ERA+가 전부 0).
-- 이 리그의 시즌은 OPS+·ERA+를 만들지 않는다(앱에서 '—'). 통산도 기준이 있는 시즌만으로 계산.
CREATE OR REPLACE TABLE league_seasons AS
SELECT yearID, lgID, COUNT(*) AS n_teams
FROM teams
GROUP BY ALL
HAVING COUNT(*) >= 4;

-- 투수의 타격 행: 타격 경기가 투구 경기의 2배 이하인 행 (일반 투수: 투구 32·타격 32).
-- bbref처럼 리그 타격 평균에서 투수 타격을 뺀다. 빼지 않으면 OPS+가 평균 +8점 부풀었다
-- (기준 시즌 22개 대조, pipeline/README.md 참고).
-- '투구 기록이 하나라도 있으면 투수'로 보지 말 것: 오타니(2025년 725타석)와 대패 경기에 1이닝 던진 야수들이 통째로 빠져
-- 2020년대 리그 평균이 실제보다 높아진다(2026-12-23까지 그랬다). Retrosheet 타석 기록과 견준 오차는 pipeline/README.md 'OPS+'.
-- WAR·시대 보정·예측·분석이 모두 이 표 하나로 투수 타격을 가른다
CREATE OR REPLACE TABLE pitcher_batting_stints AS
SELECT b.playerID, b.yearID, b.stint
FROM batting b
JOIN (SELECT playerID, yearID, stint, SUM(G) AS pg FROM pitching GROUP BY ALL) p USING (playerID, yearID, stint)
WHERE b.G <= 2 * p.pg;

CREATE OR REPLACE TABLE league_batting AS
SELECT
    b.yearID,
    b.lgID,
    -- 비율 계산에서 미기록(NULL)은 0으로 본다 (앱·bbref와 동일)
    SUM(H + BB + COALESCE(HBP, 0))::DOUBLE
        / SUM(AB + BB + COALESCE(HBP, 0) + COALESCE(SF, 0))       AS lgOBP,
    SUM(H + b2 + 2 * b3 + 3 * HR)::DOUBLE / SUM(AB)               AS lgSLG
FROM batting b
SEMI JOIN league_seasons USING (yearID, lgID)
ANTI JOIN pitcher_batting_stints USING (playerID, yearID, stint)
GROUP BY ALL;

CREATE OR REPLACE TABLE league_pitching AS
SELECT
    yearID,
    lgID,
    27.0 * SUM(ER) / SUM(IPouts) AS lgERA
FROM pitching
SEMI JOIN league_seasons USING (yearID, lgID)
GROUP BY ALL;

-- ---------------------------------------------------------------- 득점 환경 묶음
-- FanGraphs는 wOBA 가중치·FIP 상수를 연도별 '메이저리그 전체'로 낸다(AL·NL 따로가 아님).
-- 같은 해의 니그로리그를 AL·NL과 같은 득점 환경으로 섞으면 안 되므로 묶음을 둘로 나눈다.
--   MLB   : 19세기~현재의 백인 메이저리그 계열 7개 코드
--   NEGRO : 그 외 (니그로리그·독립 클럽)
--   KBO   : KBO 리그 (run.py --league kbo — 같은 DB에 MLB와 섞이지 않지만 이름은 제대로 둔다)
--   NPB   : 일본프로야구 1리그 시대(JBL)·센트럴·퍼시픽 (run.py --league npb). 'PL'은 1890년 플레이어스 리그와 코드가 같아 연도로 가른다
CREATE OR REPLACE TABLE league_group AS
SELECT yearID, lgID,
       CASE WHEN lgID IN ('NA', 'NL', 'AA', 'UA', 'AL', 'FL') OR (lgID = 'PL' AND yearID = 1890) THEN 'MLB'
            WHEN lgID = 'KBO' THEN 'KBO'
            WHEN lgID IN ('JBL', 'CL', 'PL') THEN 'NPB'
            ELSE 'NEGRO' END AS env
FROM league_seasons;

-- ---------------------------------------------------------------- wOBA 선형 가중치
--
-- FanGraphs는 타석별 기록(득점 기대값, RE24)에서 가중치를 뽑지만 Lahman에는 그 기록이 없다.
-- 대신 연도·리그마다 BaseRuns 득점 추정식으로 가중치를 유도한다.
--
--   BsR = A·B/(B+C) + D
--     A = H − HR + BB + HBP        (주자)
--     B = m·(1.4·TB − 0.6·H − 3·HR + 0.1·(BB+HBP))   (진루)
--     C = AB − H                   (아웃)
--     D = HR
--   1) m: BsR이 그 리그의 실제 득점과 같아지도록 닫힌 식으로 보정
--   2) 사건별 득점 가치 = 리그 합계 지점의 편미분
--   3) 아웃 가치에 '이닝 비용'(리그 득점 / 아웃)을 더한다. 편미분 아웃 가치(약 −0.09)는
--      이닝 안의 효과만 담고, RE24 기준 아웃 가치(약 −0.27)는 이닝을 끝내 가는 비용까지 담는다.
--      이 보정 후 2023년 가중치가 FanGraphs와 ±0.02 안에서 맞았다(README 참고)
--   4) 아웃 대비 가치 × 배율. 배율은 리그 wOBA = 리그 OBP가 되게 정한다(FanGraphs 규칙)
--
--   5) 가중치가 물리적으로 말이 안 되면(홈런 ≤ 3루타) 그 묶음은 버린다. 경기당 10점 넘게 나던
--      1871–73년 NA에서 BaseRuns가 무너져 이런 값이 나왔다 → 그 시즌 wOBA·wRC+는 '—'
--
-- 묶음 단위: 연도 × 득점 환경(league_group.env). FanGraphs처럼 메이저리그 전체로 낸다.
-- 가중치 유도는 고의사구 포함 전체 볼넷으로 한다(고의사구도 실제 주자이므로 득점 환경의 일부).
-- 선수 wOBA는 FanGraphs처럼 고의사구를 뺀 볼넷(uBB)을 쓰고, 배율도 그 정의로 맞춘다.
-- 고의사구가 미기록인 1955년 이전은 볼넷 전체를 uBB로 본다(FanGraphs도 같은 한계).
-- 투수 타격을 포함한 전체로 계산한다(득점 환경 자체를 재는 것이므로).

CREATE OR REPLACE TABLE env_weights AS
WITH t AS (
    SELECT
        b.yearID, g.env,
        SUM(R)::DOUBLE                                      AS R,
        SUM(H - b2 - b3 - HR)::DOUBLE                       AS s1,
        SUM(b2)::DOUBLE                                     AS s2,
        SUM(b3)::DOUBLE                                     AS s3,
        SUM(HR)::DOUBLE                                     AS hr,
        SUM(BB + COALESCE(HBP, 0))::DOUBLE                  AS bb,     -- 볼넷+사구 (유도용, IBB 포함)
        SUM(BB - COALESCE(IBB, 0) + COALESCE(HBP, 0))::DOUBLE AS ubb,  -- wOBA용 (IBB 제외)
        SUM(AB - H)::DOUBLE                                 AS outs,
        SUM(H + BB + COALESCE(HBP, 0))::DOUBLE              AS on_base,
        SUM(AB + BB + COALESCE(HBP, 0) + COALESCE(SF, 0))::DOUBLE AS obp_den,
        SUM(AB + BB - COALESCE(IBB, 0) + COALESCE(HBP, 0) + COALESCE(SF, 0))::DOUBLE AS woba_den,
        SUM(AB + BB + COALESCE(HBP, 0) + COALESCE(SF, 0) + COALESCE(SH, 0))::DOUBLE AS pa
    FROM batting b
    JOIN league_group g USING (yearID, lgID)
    GROUP BY ALL
), base AS (
    SELECT *,
        s1 + s2 + s3 + bb                                   AS a,
        0.8 * s1 + 2.2 * s2 + 3.6 * s3 + 2.0 * hr + 0.1 * bb AS b0,
        outs                                                AS c
    FROM t
), cal AS (
    -- A·m·b0/(m·b0 + C) = R − D  →  m = (R−D)·C / (b0·(A − (R−D)))
    SELECT *, (R - hr) * c / (b0 * (a - (R - hr))) AS m FROM base
), d AS (
    SELECT *, m * b0 AS b FROM cal
), lw AS (
    -- ∂BsR/∂e = (aₑ·B + A·bₑ·m)/(B+C) − A·B·(bₑ·m + cₑ)/(B+C)² + dₑ
    SELECT *,
        (1 * b + a * 0.8 * m) / (b + c) - a * b * (0.8 * m) / POWER(b + c, 2)        AS lw_1b,
        (1 * b + a * 2.2 * m) / (b + c) - a * b * (2.2 * m) / POWER(b + c, 2)        AS lw_2b,
        (1 * b + a * 3.6 * m) / (b + c) - a * b * (3.6 * m) / POWER(b + c, 2)        AS lw_3b,
        (a * 2.0 * m) / (b + c) - a * b * (2.0 * m) / POWER(b + c, 2) + 1            AS lw_hr,
        (1 * b + a * 0.1 * m) / (b + c) - a * b * (0.1 * m) / POWER(b + c, 2)        AS lw_bb,
        -a * b / POWER(b + c, 2) - R / outs                                          AS lw_out
    FROM d
), rel AS (
    SELECT *,
        lw_1b - lw_out AS r1, lw_2b - lw_out AS r2, lw_3b - lw_out AS r3,
        lw_hr - lw_out AS rhr, lw_bb - lw_out AS rbb
    FROM lw
), scaled AS (
    -- 배율: uBB 정의의 리그 wOBA가 리그 OBP와 같아지도록
    SELECT *,
        (on_base / obp_den)
          / ((r1 * s1 + r2 * s2 + r3 * s3 + rhr * hr + rbb * ubb) / woba_den)       AS woba_scale
    FROM rel
)
SELECT
    yearID, env,
    on_base / obp_den        AS lg_woba,
    woba_scale,
    R / pa                   AS lg_r_pa,
    rbb * woba_scale         AS w_bb,     -- 고의사구 제외 볼넷·사구 공통
    r1  * woba_scale         AS w_1b,
    r2  * woba_scale         AS w_2b,
    r3  * woba_scale         AS w_3b,
    rhr * woba_scale         AS w_hr
FROM scaled
WHERE rhr > r3;   -- 5) 홈런 > 3루타 (아니면 모형이 무너진 묶음)

-- 리그별로 펼친 표 (조인 편의)
CREATE OR REPLACE TABLE league_weights AS
SELECT g.yearID, g.lgID, w.* EXCLUDE (yearID, env)
FROM league_group g
JOIN env_weights w USING (yearID, env);

-- ---------------------------------------------------------------- FIP 상수
--   FIP  = (13·HR + 3·(BB + HBP) − 2·SO) / IP + cFIP
--   cFIP = 묶음 ERA − 묶음 (13·HR + 3·(BB + HBP) − 2·SO) / 묶음 IP   → 묶음 FIP = 묶음 ERA
-- FanGraphs 정의를 따른다: 고의사구를 빼지 않고(BB 전체), 상수는 연도별 메이저리그 전체.
-- 고의사구 차감·리그별 상수 조합과 비교했을 때 이 조합만 기준 5건과 소수 둘째 자리까지 일치했다.
-- 미기록 HBP는 0. 피홈런 미기록 행(1925년 일부)은 상수 계산에서도 뺀다.
CREATE OR REPLACE TABLE env_fip AS
SELECT
    p.yearID, g.env,
    27.0 * SUM(p.ER) / SUM(p.IPouts)
      - SUM(13 * p.HR + 3 * (p.BB + COALESCE(p.HBP, 0)) - 2 * p.SO) / (SUM(p.IPouts) / 3.0) AS cfip
FROM pitching p
JOIN league_group g USING (yearID, lgID)
WHERE p.HR IS NOT NULL
GROUP BY ALL;

CREATE OR REPLACE TABLE league_fip AS
SELECT g.yearID, g.lgID, g.env, f.cfip
FROM league_group g
JOIN env_fip f USING (yearID, env);

-- 구장 계수가 없는 팀(니그로리그·초기 독립 리그 등 509개 팀-시즌)은 중립(100)으로 보고
-- park_known = false 로 표시해 둔다.
CREATE OR REPLACE TABLE park AS
SELECT
    yearID,
    teamID,
    COALESCE(BPF, 100) / 100.0 AS bpf,
    COALESCE(PPF, 100) / 100.0 AS ppf,
    BPF IS NOT NULL AND PPF IS NOT NULL AS park_known
FROM teams;

-- 앱·탐색 분석용 리그 환경 표
CREATE OR REPLACE TABLE league_context AS
SELECT
    yearID,
    lgID,
    ROUND(lb.lgOBP, 4)                AS lgOBP,
    ROUND(lb.lgSLG, 4)                AS lgSLG,
    ROUND(lb.lgOBP + lb.lgSLG, 4)     AS lgOPS,
    ROUND(lp.lgERA, 3)                AS lgERA,
    ROUND(lw.lg_woba, 4)              AS lgwOBA,
    ROUND(lw.woba_scale, 4)           AS wOBAscale,
    ROUND(lw.lg_r_pa, 4)              AS lgRperPA,
    ROUND(lw.w_bb, 3)                 AS wBB,
    ROUND(lw.w_1b, 3)                 AS w1B,
    ROUND(lw.w_2b, 3)                 AS w2B,
    ROUND(lw.w_3b, 3)                 AS w3B,
    ROUND(lw.w_hr, 3)                 AS wHR,
    ROUND(lf.cfip, 3)                 AS cFIP
FROM league_batting lb
FULL JOIN league_pitching lp USING (yearID, lgID)
LEFT JOIN league_weights lw USING (yearID, lgID)
LEFT JOIN league_fip lf USING (yearID, lgID)
ORDER BY yearID, lgID;
