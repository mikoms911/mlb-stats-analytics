-- 사용자 지표: 투수 시대 보정 성적 (기준 연도 {reference_year} 메이저리그·중립 구장)
--
-- 사건마다 방법이 다르다. 비교 실험 근거는 pipeline/README.md '투수 시대 보정'.
--
--  ERA: 비율법 — ER' = ER × 기준 ERA / (리그 ERA × PPF)
--       = ERA+를 기준 시대 눈금으로 옮긴 값 (보정 ERA ≈ 기준 ERA × 100 / ERA+).
--       차이법은 고득점 시대의 에이스를 0점대로 밀고(페드로 2000 0.83) 저득점 시대 에이스를 깎아
--       ERA+ 순서(페드로 291 > 깁슨 258)를 뒤집었다.
--  삼진·볼넷(+사구)·피홈런: 차이법 — n' = max(0, n/BFP − 리그 비율 × √PPF + 기준 비율) × BFP
--       옛 리그 삼진율은 지금의 절반 이하라 비율법이 폭주했다(라이언 1973 643삼진).
--
-- 리그 비율은 그 해 그 리그 투수 전체, 기준은 기준 연도 MLB 투수 전체.
-- 구장 보정은 피홈런에만 √PPF. PPF는 득점 단위 계수라 삼진·볼넷에 곱하면 그 리그 구장 계수 평균만큼
-- 리그 평균이 틀어진다(검증에서 1914–15 FL이 걸렸다).
--
-- BFP 신뢰성 (원본 데이터 함정):
--   - 미기록이 빈 칸이 아니라 0으로 들어간 행이 있다 (1914–15 FL 선발들: 571아웃·BFP 0)
--   - 아웃보다 적은 BFP가 들어간 행도 있다 (1925 NNL 드레이크: 371아웃·BFP 8)
--   → BFP < 아웃 이면 BFP 미기록으로 본다 (견제사·도루저지 아웃을 감안해도 불가능한 값). 84행
--   - 리그 비율은 유효 BFP 행이 리그 아웃의 {min_bfp_coverage} 이상을 덮을 때만 낸다
--     (1925 NNL·ECL은 유효 행이 0개 — 커버리지가 NULL이므로 COALESCE로 0 처리)
-- BFP·피홈런 미기록 행은 그 사건 성분과 짝 분모를 함께 NULL로 둔다(통산 비율이 희석되지 않게).

CREATE OR REPLACE TABLE era_translation_pitching_stint AS
WITH valid AS (
    SELECT *, CASE WHEN BFP >= IPouts AND BFP > 0 THEN BFP END AS bfp_ok
    FROM pitching
), lg AS (
    SELECT
        yearID, lgID,
        SUM(SO) FILTER (WHERE bfp_ok IS NOT NULL)::DOUBLE / SUM(bfp_ok)                       AS so,
        SUM(BB + COALESCE(HBP, 0)) FILTER (WHERE bfp_ok IS NOT NULL)::DOUBLE / SUM(bfp_ok)    AS bb,
        SUM(HR) FILTER (WHERE bfp_ok IS NOT NULL AND HR IS NOT NULL)::DOUBLE
          / SUM(bfp_ok) FILTER (WHERE HR IS NOT NULL)                                         AS hr
    FROM valid
    SEMI JOIN league_seasons USING (yearID, lgID)
    GROUP BY ALL
    HAVING COALESCE(SUM(IPouts) FILTER (WHERE bfp_ok IS NOT NULL), 0)::DOUBLE / SUM(IPouts)
           >= {min_bfp_coverage}
), ref AS (
    SELECT
        27.0 * SUM(ER) / SUM(IPouts)                    AS era,
        SUM(SO)::DOUBLE / SUM(BFP)                      AS so,
        SUM(BB + COALESCE(HBP, 0))::DOUBLE / SUM(BFP)   AS bb,
        SUM(HR)::DOUBLE / SUM(BFP)                      AS hr
    FROM pitching
    JOIN league_group USING (yearID, lgID)
    WHERE yearID = {reference_year} AND env = 'MLB'
), base AS (
    SELECT
        p.playerID, p.yearID, p.stint, p.lgID, p.IPouts AS outs,
        p.ER, p.SO, p.BB + COALESCE(p.HBP, 0) AS bb, p.HR,
        p.bfp_ok AS bfp,                -- 신뢰할 수 없는 BFP는 NULL
        pk.ppf,
        lp.lgERA,                       -- ERA는 ERA+와 같은 리그 ERA (BFP 결측과 무관)
        lg.so AS l_so, lg.bb AS l_bb, lg.hr AS l_hr
    FROM valid p
    JOIN league_pitching lp USING (yearID, lgID)
    JOIN park pk USING (yearID, teamID)
    LEFT JOIN lg USING (yearID, lgID)
)
SELECT
    b.playerID, b.yearID, b.stint, b.lgID,
    b.outs,
    b.ER * ref.era / (b.lgERA * b.ppf)                                       AS t_er,
    CASE WHEN b.bfp IS NOT NULL AND b.l_so IS NOT NULL
         THEN GREATEST(0, b.SO / b.bfp - b.l_so + ref.so) * b.bfp END                    AS t_so,
    CASE WHEN b.bfp IS NOT NULL AND b.l_bb IS NOT NULL
         THEN GREATEST(0, b.bb / b.bfp - b.l_bb + ref.bb) * b.bfp END                    AS t_bb,
    CASE WHEN b.bfp IS NOT NULL AND b.HR IS NOT NULL AND b.l_hr IS NOT NULL
         THEN GREATEST(0, b.HR / b.bfp - b.l_hr * SQRT(b.ppf) + ref.hr) * b.bfp END      AS t_hr,
    -- 짝 분모: 그 사건 성분이 있을 때만 상대 타자 수.
    -- 비율 출력은 타자당(K%·BB%·HR%)으로 낸다. 9이닝당(K/9)으로 내면 그 시대의 '이닝당 상대 타자 수'
    -- (고득점 시대일수록 많다)가 섞여 평균 투수도 기준 환경 평균과 달라진다(검증에서 실제로 걸렸다).
    CASE WHEN b.bfp IS NOT NULL AND b.l_so IS NOT NULL THEN b.bfp END                    AS bfp_k,
    CASE WHEN b.bfp IS NOT NULL AND b.HR IS NOT NULL AND b.l_hr IS NOT NULL THEN b.bfp END AS bfp_hr
FROM base b, ref;
