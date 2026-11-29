-- 사용자 지표: 시대 보정 성적 (차이법)
--
--   사건 e ∈ {1B, 2B, 3B, HR, BB+HBP}, 기회 = AB + BB + HBP + SF (출루율 분모)
--   선수 비율  r = nₑ / 기회
--   리그 기대  L = 그 해 그 리그 투수 제외 타자의 비율 × √BPF   (OPS+와 같은 리그 기준·구장 보정)
--   기준 비율  R = 기준 연도({reference_year}) 메이저리그 투수 제외 타자의 비율 (중립 구장)
--   보정 개수  n'ₑ = max(0, r − L + R) × 기회
--
-- 기회 수와 희생플라이는 그대로 두고, 타수 = 기회 − 보정 볼넷 − 희생플라이로 다시 맞춘다.
-- 성분은 모두 더할 수 있는 값이라 2TM·통산 집계는 틀(metrics.py)이 SUM으로 처리한다.
-- 한계: 사건별 구장 계수가 없어 모든 사건에 같은 √BPF를 쓴다(홈런 구장 효과는 과소 반영).

CREATE OR REPLACE TABLE era_translation_stint AS
WITH rates AS (
    -- 연도·리그별 투수 제외 타자의 사건 비율
    SELECT
        yearID, lgID,
        SUM(H - b2 - b3 - HR)::DOUBLE      / SUM(AB + BB + COALESCE(HBP, 0) + COALESCE(SF, 0)) AS p1b,
        SUM(b2)::DOUBLE                    / SUM(AB + BB + COALESCE(HBP, 0) + COALESCE(SF, 0)) AS p2b,
        SUM(b3)::DOUBLE                    / SUM(AB + BB + COALESCE(HBP, 0) + COALESCE(SF, 0)) AS p3b,
        SUM(HR)::DOUBLE                    / SUM(AB + BB + COALESCE(HBP, 0) + COALESCE(SF, 0)) AS phr,
        SUM(BB + COALESCE(HBP, 0))::DOUBLE / SUM(AB + BB + COALESCE(HBP, 0) + COALESCE(SF, 0)) AS pbb
    FROM batting
    SEMI JOIN league_seasons USING (yearID, lgID)
    ANTI JOIN pitcher_batting_stints USING (playerID, yearID, stint)
    GROUP BY ALL
), ref AS (
    -- 기준 환경: 기준 연도 메이저리그 전체(투수 제외)
    SELECT
        SUM(H - b2 - b3 - HR)::DOUBLE      / SUM(AB + BB + COALESCE(HBP, 0) + COALESCE(SF, 0)) AS p1b,
        SUM(b2)::DOUBLE                    / SUM(AB + BB + COALESCE(HBP, 0) + COALESCE(SF, 0)) AS p2b,
        SUM(b3)::DOUBLE                    / SUM(AB + BB + COALESCE(HBP, 0) + COALESCE(SF, 0)) AS p3b,
        SUM(HR)::DOUBLE                    / SUM(AB + BB + COALESCE(HBP, 0) + COALESCE(SF, 0)) AS phr,
        SUM(BB + COALESCE(HBP, 0))::DOUBLE / SUM(AB + BB + COALESCE(HBP, 0) + COALESCE(SF, 0)) AS pbb
    FROM batting
    JOIN league_group USING (yearID, lgID)
    ANTI JOIN pitcher_batting_stints USING (playerID, yearID, stint)
    WHERE yearID = {reference_year} AND env = 'MLB'
), base AS (
    SELECT
        b.playerID, b.yearID, b.stint, b.lgID,
        (b.AB + b.BB + COALESCE(b.HBP, 0) + COALESCE(b.SF, 0))::DOUBLE AS den,
        COALESCE(b.SF, 0)::DOUBLE                                     AS sf,
        (b.H - b.b2 - b.b3 - b.HR)::DOUBLE AS n1b, b.b2::DOUBLE AS n2b, b.b3::DOUBLE AS n3b,
        b.HR::DOUBLE AS nhr, (b.BB + COALESCE(b.HBP, 0))::DOUBLE AS nbb,
        SQRT(pk.bpf) AS pf,
        lg.p1b AS l1b, lg.p2b AS l2b, lg.p3b AS l3b, lg.phr AS lhr, lg.pbb AS lbb
    FROM batting b
    JOIN rates lg USING (yearID, lgID)
    JOIN park pk USING (yearID, teamID)
), t AS (
    SELECT
        playerID, yearID, stint, lgID, den, sf,
        CASE WHEN den > 0 THEN GREATEST(0, n1b / den - l1b * pf + ref.p1b) * den ELSE 0 END AS t_1b,
        CASE WHEN den > 0 THEN GREATEST(0, n2b / den - l2b * pf + ref.p2b) * den ELSE 0 END AS t_2b,
        CASE WHEN den > 0 THEN GREATEST(0, n3b / den - l3b * pf + ref.p3b) * den ELSE 0 END AS t_3b,
        CASE WHEN den > 0 THEN GREATEST(0, nhr / den - lhr * pf + ref.phr) * den ELSE 0 END AS t_hr,
        CASE WHEN den > 0 THEN GREATEST(0, nbb / den - lbb * pf + ref.pbb) * den ELSE 0 END AS t_bb
    FROM base, ref
)
SELECT
    playerID, yearID, stint, lgID,
    t_1b, t_2b, t_3b, t_hr, t_bb,
    t_1b + t_2b + t_3b + t_hr                       AS t_h,
    t_1b + 2 * t_2b + 3 * t_3b + 4 * t_hr           AS t_tb,
    den - t_bb - sf                                 AS t_ab,
    den                                             AS t_den
FROM t;
