-- 분석: 명예의 전당 — JAWS(통산 WAR과 최고 7시즌 WAR의 평균)로 본 입성 자격
--
--   시즌 WAR  = 야수 WAR(팀별 행 합) + 투수 WAR((FIP 판 + RA9 판)/2, FIP 판 없으면 RA9 판)
--   통산 WAR  = 시즌 WAR 합 + 야수 수비 통산 보정(war_fld_career_adj — 기록표 통산 WAR과 같은 값)
--   WAR7     = 시즌 WAR 상위 7시즌 합 (연속일 필요 없음, bbref JAWS와 같은 정의)
--   JAWS     = (통산 WAR + WAR7) / 2
--   포지션    = 야수: Appearances 통산 출전 경기가 가장 많은 포지션 / 투수: 선발 비율 50% 이상이면 SP, 아니면 RP
--   투수 판정 = 투구 경기 ≥ 타격 경기의 절반 (루스·오타니는 야수)
--   입성 기준 = 같은 포지션 입성자(MLB 위주 선수)의 평균 JAWS (bbref 'JAWS 기준'과 같은 발상)
--   자격     = MLB 10시즌 이상 + 마지막 시즌이 {eligible_gap}년 이상 지난 선수
--   니그로리그 위주(출전 경기 절반 이상) 선수는 시즌이 짧아 WAR 규모가 달라 기준·요약에서 뺀다
CREATE OR REPLACE TABLE analysis_hof_jaws AS
WITH last_year AS (SELECT MAX(yearID) AS y FROM teams),
bat_season AS (
    SELECT playerID, yearID, SUM(war) AS war, SUM(war_fld_career_adj) AS adj
    FROM war_batting_stint GROUP BY ALL
), pit_season AS (
    SELECT playerID, yearID, SUM(COALESCE((war_f + war_r) / 2, war_r)) AS war
    FROM war_pitching_stint GROUP BY ALL
), season AS (
    SELECT playerID, yearID,
           COALESCE(b.war, 0) + COALESCE(p.war, 0) AS war,
           COALESCE(b.adj, 0)                      AS adj
    FROM bat_season b FULL JOIN pit_season p USING (playerID, yearID)
), ranked AS (
    SELECT *, ROW_NUMBER() OVER (PARTITION BY playerID ORDER BY war DESC) AS rn FROM season
), war AS (
    SELECT playerID,
           SUM(war) + SUM(adj)                    AS career_war,
           SUM(war) FILTER (WHERE rn <= 7)        AS war7
    FROM ranked GROUP BY ALL
), games AS (
    -- 시즌 수·마지막 시즌·니그로리그 비중 (타격·투구 경기 중 큰 쪽)
    SELECT playerID,
           COUNT(DISTINCT yearID) FILTER (WHERE env = 'MLB')       AS mlb_seasons,
           MIN(yearID)                                             AS first_year,
           MAX(yearID)                                             AS final_year,
           SUM(g) FILTER (WHERE env = 'NEGRO') / NULLIF(SUM(g), 0) AS negro_share
    FROM (
        SELECT b.playerID, b.yearID, g.env, b.G AS g FROM batting b JOIN league_group g USING (yearID, lgID)
        UNION ALL
        SELECT p.playerID, p.yearID, g.env, p.G FROM pitching p JOIN league_group g USING (yearID, lgID)
    ) GROUP BY ALL
), role AS (
    -- 투수: 투구 경기 ≥ 타격 경기의 절반, 또는 (투구 경기가 1/5 이상이면서) WAR 대부분이 투구에서 나온 선수
    -- (19세기 이도류 캐러더스: 투구 340경기·타격 705경기지만 WAR은 투구 몫이 크다 → SP)
    SELECT playerID,
           COALESCE(pg, 0) > 0 AND (
               COALESCE(pg, 0) >= 0.5 * COALESCE(bg, 0)
               OR (COALESCE(pg, 0) >= 0.2 * COALESCE(bg, 0) AND COALESCE(pw.war, 0) > GREATEST(COALESCE(bw.war, 0), 0))
           )                                                               AS is_pitcher,
           gs::DOUBLE / NULLIF(pg, 0)                                      AS gs_share
    FROM (SELECT playerID, SUM(G) AS bg FROM batting GROUP BY ALL) b
    FULL JOIN (SELECT playerID, SUM(G) AS pg, SUM(GS) AS gs FROM pitching GROUP BY ALL) p USING (playerID)
    LEFT JOIN (SELECT playerID, SUM(war) AS war FROM bat_season GROUP BY ALL) bw USING (playerID)
    LEFT JOIN (SELECT playerID, SUM(war) AS war FROM pit_season GROUP BY ALL) pw USING (playerID)
), field_pos AS (
    SELECT playerID, pos FROM (
        SELECT a.playerID, u.pos, SUM(u.g) AS g
        FROM appearances a
        CROSS JOIN LATERAL (VALUES ('C', a.G_c), ('1B', a.G_1b), ('2B', a.G_2b), ('3B', a.G_3b), ('SS', a.G_ss),
                                   ('LF', a.G_lf), ('CF', a.G_cf), ('RF', a.G_rf), ('DH', a.G_dh)) AS u(pos, g)
        GROUP BY ALL
    ) QUALIFY ROW_NUMBER() OVER (PARTITION BY playerID ORDER BY g DESC, pos) = 1
), hof AS (
    SELECT playerID, yearID AS hof_year,
           CASE WHEN votedBy IN ('BBWAA', 'Run Off') THEN '기자단'
                WHEN votedBy = 'Negro League' THEN '니그로리그 위원회'
                WHEN votedBy = 'Special Election' THEN '특별 선출'
                ELSE '원로·시대 위원회' END AS hof_by
    FROM hall_of_fame WHERE inducted
    QUALIFY ROW_NUMBER() OVER (PARTITION BY playerID ORDER BY yearID) = 1
), base AS (
    SELECT w.playerID,
           CASE WHEN r.is_pitcher THEN CASE WHEN r.gs_share >= 0.5 THEN 'SP' ELSE 'RP' END
                ELSE COALESCE(f.pos, 'DH') END                       AS pos,
           g.first_year, g.final_year, g.mlb_seasons,
           CASE WHEN g.negro_share >= 0.5 THEN 'NeL' ELSE 'MLB' END  AS env,
           w.career_war, w.war7,
           (w.career_war + w.war7) / 2                               AS jaws,
           (h.playerID IS NOT NULL)::INTEGER                         AS hof,
           h.hof_year, h.hof_by,
           (g.mlb_seasons >= 10 AND g.final_year <= (SELECT y FROM last_year) - {eligible_gap})::INTEGER AS eligible
    FROM war w
    JOIN games g USING (playerID)
    JOIN role r USING (playerID)
    LEFT JOIN field_pos f USING (playerID)
    LEFT JOIN hof h USING (playerID)
), standard AS (
    SELECT pos, AVG(jaws) AS std_jaws, COUNT(*) AS n_std
    FROM base WHERE hof = 1 AND env = 'MLB' GROUP BY ALL
)
SELECT b.*,
       s.std_jaws,
       b.jaws - s.std_jaws                                                     AS jaws_vs_std,
       RANK() OVER (PARTITION BY b.pos ORDER BY b.jaws DESC)                   AS pos_rank,
       CASE b.pos WHEN 'C' THEN 1 WHEN '1B' THEN 2 WHEN '2B' THEN 3 WHEN '3B' THEN 4 WHEN 'SS' THEN 5
                  WHEN 'LF' THEN 6 WHEN 'CF' THEN 7 WHEN 'RF' THEN 8 WHEN 'DH' THEN 9
                  WHEN 'SP' THEN 10 ELSE 11 END                                AS pos_order
FROM base b
LEFT JOIN standard s USING (pos)
-- 통산 WAR이 아주 작은 선수까지 다 넣으면 2만 명이 넘는다 — 표·요약에 쓸 범위만
WHERE b.career_war >= 5 OR b.hof = 1;
