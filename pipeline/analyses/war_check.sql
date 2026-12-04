-- 분석: WAR 검증 — 이 사이트 통산 WAR vs Baseball-Reference 통산 WAR (기준값: pipeline/reference/bwar_career.csv)
--   우리 통산 WAR = 야수 WAR(통산 수비 보정 포함) + 투수 WAR + 투수의 타격 — 명예의 전당 분석(hof_jaws)과 같은 값
--   bbref 값은 투구 + 타격 합(현역은 2025년까지로 맞춤)
CREATE OR REPLACE TABLE analysis_war_check AS
WITH ref AS (
    SELECT playerID, bwar FROM read_csv('{reference_dir}/bwar_career.csv', header = true)
), ours AS (
    -- hof_jaws와 같은 정의를 여기서도 계산한다 (분석끼리 순서 의존을 만들지 않기 위해)
    SELECT playerID, SUM(war) + SUM(adj) AS career_war FROM (
        SELECT playerID, war, war_fld_career_adj AS adj FROM war_batting_stint
        UNION ALL
        SELECT playerID, COALESCE(war, war_r), 0 FROM war_pitching_stint
    ) GROUP BY ALL
), role AS (
    -- hof_jaws와 같은 투수 판정: 투구 경기 ≥ 타격 경기의 절반, 또는 투구 경기 1/5 이상 + WAR 대부분이 투구
    SELECT playerID,
           COALESCE(pg, 0) > 0 AND (
               COALESCE(pg, 0) >= 0.5 * COALESCE(bg, 0)
               OR (COALESCE(pg, 0) >= 0.2 * COALESCE(bg, 0) AND COALESCE(pw.war, 0) > GREATEST(COALESCE(bw.war, 0), 0))
           ) AS is_pitcher
    FROM (SELECT playerID, SUM(G) AS bg FROM batting GROUP BY ALL) b
    FULL JOIN (SELECT playerID, SUM(G) AS pg FROM pitching GROUP BY ALL) p USING (playerID)
    LEFT JOIN (SELECT playerID, SUM(war) AS war FROM war_batting_stint GROUP BY ALL) bw USING (playerID)
    LEFT JOIN (SELECT playerID, SUM(COALESCE(war, war_r)) AS war FROM war_pitching_stint GROUP BY ALL) pw USING (playerID)
), span AS (
    SELECT playerID, MIN(yearID) AS first_year, MAX(yearID) AS final_year FROM (
        SELECT playerID, yearID FROM batting UNION ALL SELECT playerID, yearID FROM pitching
    ) GROUP BY ALL
), fld AS (
    SELECT playerID, SUM(war_fld + war_fld_career_adj) AS fld_war FROM war_batting_stint GROUP BY ALL
), pit_bat AS (
    SELECT playerID, SUM(war) AS pit_bat_war FROM war_batting_stint WHERE bat_role = 'P' GROUP BY ALL
), def_support AS (
    -- 투수 뒤 야수들이 막아 준 실점의 통산 합(승 단위, 대략 10점 = 1승) — RA9 판이 투수에게서 되돌린 몫
    SELECT playerID, SUM(def_r) / 10.0 AS def_support FROM war_pitching_stint GROUP BY ALL
)
SELECT r.playerID,
       CASE WHEN ro.is_pitcher THEN '투수' ELSE '야수' END AS role,
       s.first_year, s.final_year,
       r.bwar,
       o.career_war                    AS our_war,
       o.career_war - r.bwar           AS diff,
       f.fld_war,
       pb.pit_bat_war,
       CASE WHEN ro.is_pitcher THEN ds.def_support END AS def_support
FROM ref r
JOIN ours o USING (playerID)
JOIN role ro USING (playerID)
JOIN span s USING (playerID)
LEFT JOIN fld f USING (playerID)
LEFT JOIN pit_bat pb USING (playerID)
LEFT JOIN def_support ds USING (playerID);
