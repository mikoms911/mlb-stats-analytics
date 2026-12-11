-- 사용자 지표: 야수 WAR (FanGraphs 틀을 Lahman + Savant로 재현)
--
--   WAR = (타격 + 주루 + 수비 + 포지션 + 리그 보정 + 대체 수준) / RPW
--
--   타격   = 구장 보정 wRC − 투수 제외 리그 평균 wRC/PA × PA   (03단계 wRC+ 계산과 같은 재료)
--   주루   = wSB: 도루 × 0.2 + 도루실패 × −(2 × 아웃당 득점 + 0.075) − 리그 wSB × 출루 기회
--            도루실패가 기록되지 않은 시즌은 0 (도루만 세면 과대평가된다)
--   수비   = 2016~ Savant Fielding Run Value (실측, 득점 단위, 포수 프레이밍 포함)
--            그 전은 Total Zone 근사 (06단계 — Lahman 수비 집계를 FRV에 맞춰 보정, 프레이밍 없음)
--   포지션 = Appearances의 포지션별 출전 경기 × 보정값 / 162 (LF·CF·RF 구분, 지명타자 경기 직접)
--            한 경기 여러 포지션이면 수비 경기 합이 G_defense보다 커진다 → 수비 몫을 G_defense 기준으로 눌러 준다
--            Appearances는 선수 × 연도 × 팀 단위 → 같은 팀 여러 stint면 타격 경기 비율로 나눈다
--            외야 분할 미상(1889년 3행)만 LF·CF·RF 평균
--   리그 보정 = 같은 연도·리그에서 위 넷의 합이 0이 되도록 타석 비례로 맞춤
--   투수 타격 = 투수의 타격 행은 같은 연도·리그 투수 타격 평균 대비 득점만 (투수끼리 합 0, bat_role = 'P')
--   대체 수준 = 그 해 타자 승리 풀(05단계) × RPW 를 타석 비례로 나눔
--   → 연도·득점 환경별 타자 WAR 합 = 승리 풀 (검사로 확인)
--
-- 한계: 2016년 이전 수비(Total Zone 근사)는 시즌 집계 기반이라 잡음이 커서 FRV 대비 상관 약 0.4이고,
--       회귀 기울기로 보정해 0 쪽으로 줄어 있다(출전이 적은 시즌일수록 더, 06단계 시즌 배율) — 명수비수는 여전히 공개 값보다 낮게 나온다.
--       통산 범위는 여러 시즌이 합쳐져 신뢰도가 오르므로 축소를 덜 한다(war_fld_career_adj, 06단계 통산 배율)
--       → 통산 WAR은 시즌 WAR의 합과 다르다(2016년 이전 수비 몫과 그 리그 보정만큼). 리그 시즌별 합은 그대로 0
--       주루는 도루만 본다(추가 진루·병살 회피 없음).

CREATE OR REPLACE TABLE war_batting_stint AS
WITH team_pos AS (
    -- 선수 × 연도 × 팀의 포지션 득점 (162경기 기준 보정값)
    SELECT
        playerID, yearID, teamID,
        COALESCE(G_c, 0) * 12.5 + COALESCE(G_ss, 0) * 7.5
          + (COALESCE(G_2b, 0) + COALESCE(G_3b, 0) + COALESCE(G_cf, 0)) * 2.5
          + (COALESCE(G_lf, 0) + COALESCE(G_rf, 0)) * -7.5
          + COALESCE(G_1b, 0) * -12.5
          -- 외야 분할 미상이면 OF 경기를 LF·CF·RF 평균으로
          + CASE WHEN COALESCE(G_lf, 0) + COALESCE(G_cf, 0) + COALESCE(G_rf, 0) = 0
                 THEN COALESCE(G_of, 0) * (-7.5 + 2.5 - 7.5) / 3.0 ELSE 0 END      AS field_runs_raw,
        COALESCE(G_c, 0) + COALESCE(G_1b, 0) + COALESCE(G_2b, 0) + COALESCE(G_3b, 0) + COALESCE(G_ss, 0)
          + GREATEST(COALESCE(G_lf, 0) + COALESCE(G_cf, 0) + COALESCE(G_rf, 0), COALESCE(G_of, 0)) AS field_games,
        GREATEST(COALESCE(G_defense, 0) - COALESCE(G_p, 0), 0)                     AS field_cap,
        COALESCE(G_dh, 0)                                                           AS dh_games
    FROM appearances
), team_pos_runs AS (
    SELECT playerID, yearID, teamID,
        (field_runs_raw * LEAST(1, field_cap / NULLIF(field_games, 0)) - 17.5 * dh_games) / 162.0 AS pos_runs
    FROM team_pos
), hit AS (
    SELECT
        c.playerID, c.yearID, c.stint, c.lgID, g.env,
        c.pa, c.bpf, c.lg_r_pa, c.wraa, lw.lg_wrc_pa,
        b.teamID, b.G AS bg, b.SB, b.CS,
        (b.H - b.b2 - b.b3 - b.HR) + (b.BB - COALESCE(b.IBB, 0)) + COALESCE(b.HBP, 0) AS sb_opp
    FROM batting_stint_ctx c
    JOIN batting b ON b.playerID = c.playerID AND b.yearID = c.yearID AND b.stint = c.stint
    JOIN war_hitter_stints h ON h.playerID = c.playerID AND h.yearID = c.yearID AND h.stint = c.stint
    JOIN league_group g ON g.yearID = c.yearID AND g.lgID = c.lgID
    JOIN league_wrc lw ON lw.yearID = c.yearID AND lw.lgID = c.lgID
    WHERE c.wraa IS NOT NULL                       -- 가중치가 없는 1871–73은 제외
), env AS (
    SELECT yearID, env, rpw, runs_per_out, pool_bat_wins,
           -(2 * runs_per_out + 0.075) AS run_cs
    FROM war_env
), lg_sb AS (
    -- 리그 wSB 기준: 도루실패가 기록된 행만으로
    SELECT h.yearID, h.lgID,
           (SUM(h.SB) * 0.2 + SUM(h.CS) * MAX(e.run_cs)) / NULLIF(SUM(h.sb_opp), 0) AS lg_wsb
    FROM hit h JOIN env e USING (yearID, env)
    WHERE h.CS IS NOT NULL AND h.SB IS NOT NULL
    GROUP BY ALL
), pos AS (
    -- 팀 단위 포지션 득점을 그 팀의 stint들에 타격 경기 비율로 나눈다(대부분 팀당 stint 1개)
    SELECT h.playerID, h.yearID, h.stint,
           t.pos_runs * h.bg / NULLIF(SUM(h.bg) OVER (PARTITION BY h.playerID, h.yearID, h.teamID), 0) AS pos_r
    FROM hit h
    JOIN team_pos_runs t ON t.playerID = h.playerID AND t.yearID = h.yearID AND t.teamID = h.teamID
), fld_src AS (
    -- 수비 득점 출처: fld_source.frv_from(Savant가 있으면 2016)부터 Savant FRV(실측) / 그 전 Total Zone 근사
    -- (06단계, Lahman 수비 집계). Savant가 없으면(공개판) frv_from = 9999 → 전 기간 Total Zone
    -- FRV 시대에 FRV가 없는 선수(출전이 아주 적음)는 0 — 실측 시대에 추정값을 섞지 않는다
    -- fld_career: 통산 범위용 수비 득점. TZ는 통산 축소(06단계 total_zone_career), FRV는 실측이라 그대로
    SELECT i.playerID, f.year AS yearID, f.frv AS fld, f.frv AS fld_career, 'frv' AS src
    FROM savant_fld f JOIN player_ids i USING (mlbam)
    WHERE f.frv IS NOT NULL AND f.year >= (SELECT frv_from FROM fld_source)
    UNION ALL
    SELECT playerID, yearID, tz_runs, tz_runs_career, 'tz' FROM total_zone WHERE yearID < (SELECT frv_from FROM fld_source)
), parts AS (
    SELECT
        h.*, e.rpw, e.pool_bat_wins,
        h.wraa + h.pa * h.lg_r_pa * (2 - h.bpf) - h.pa * h.lg_wrc_pa              AS bat_r,
        CASE WHEN h.CS IS NOT NULL AND h.SB IS NOT NULL AND s.lg_wsb IS NOT NULL
             THEN h.SB * 0.2 + h.CS * e.run_cs - s.lg_wsb * h.sb_opp ELSE 0 END    AS bsr_r,
        -- 수비 득점은 선수·시즌 값 → 타석 비율로 팀별 행에 나눈다
        COALESCE(fr.fld * h.pa / NULLIF(SUM(h.pa) OVER (PARTITION BY h.playerID, h.yearID), 0), 0) AS fld_r,
        COALESCE(fr.fld_career * h.pa / NULLIF(SUM(h.pa) OVER (PARTITION BY h.playerID, h.yearID), 0), 0) AS fld_career_r,
        fr.fld IS NOT NULL                                                        AS fld_measured,
        fr.src                                                                    AS fld_src,
        COALESCE(p.pos_r, 0)                                                      AS pos_r
    FROM hit h
    JOIN env e USING (yearID, env)
    LEFT JOIN lg_sb s USING (yearID, lgID)
    LEFT JOIN pos p USING (playerID, yearID, stint)
    LEFT JOIN fld_src fr USING (playerID, yearID)
), adj AS (
    SELECT *,
        -- 리그 보정: 같은 연도·리그에서 (타격+주루+수비+포지션) 합이 0이 되도록
        -SUM(bat_r + bsr_r + fld_r + pos_r) OVER (PARTITION BY yearID, lgID)
           / SUM(pa) OVER (PARTITION BY yearID, lgID) * pa                       AS lg_r,
        -- 대체 수준: 득점 환경·연도의 타자 승리 풀을 타석 비례로
        pool_bat_wins * rpw * pa / SUM(pa) OVER (PARTITION BY yearID, env)       AS rep_r
    FROM parts
), pit_bat AS (
    -- 투수의 타격 (war_hitter_stints에 들지 않는 타격 행): 같은 연도·리그 '투수 타격 평균' 대비 득점.
    -- 투수끼리 합이 0이 되게 맞추므로 승리 풀·야수 리그 보정은 그대로다. 대체 수준·포지션·수비·주루는 없다.
    -- 예전에는 이 행들을 WAR에서 통째로 뺐다 → 팀 득점에 섞인 투수 타격 차이를 아무도 설명하지 못했고,
    -- 월터 존슨·웨스 페럴처럼 잘 친 투수, 투수 시절 루스(1915–17)의 타격이 0으로 처리됐다
    SELECT c.playerID, c.yearID, c.stint, c.lgID, e.rpw, c.pa,
           c.wraa + c.pa * c.lg_r_pa * (2 - c.bpf) - c.pa * lw.lg_wrc_pa AS bat_r
    FROM batting_stint_ctx c
    ANTI JOIN war_hitter_stints h USING (playerID, yearID, stint)
    JOIN league_group g USING (yearID, lgID)
    JOIN league_wrc lw USING (yearID, lgID)
    JOIN env e ON e.yearID = c.yearID AND e.env = g.env
    WHERE c.wraa IS NOT NULL
), pit_adj AS (
    SELECT *,
        -SUM(bat_r) OVER (PARTITION BY yearID, lgID) / NULLIF(SUM(pa) OVER (PARTITION BY yearID, lgID), 0) * pa AS lg_r
    FROM pit_bat
)
SELECT
    playerID, yearID, stint, lgID, 'H' AS bat_role,
    bat_r, bsr_r, fld_r, pos_r, lg_r, rep_r, rpw, fld_measured, fld_src,
    (bat_r + bsr_r + fld_r + pos_r + lg_r + rep_r) / rpw    AS war,
    (fld_r) / rpw                                           AS war_fld,
    -- 통산 범위에서만 더하는 몫 (career_expr). 시즌 값은 그대로다
    --   war_fld_career_adj  수비: 통산 축소 − 시즌 축소. 배율이 선수마다 달라(긴 통산일수록 크다) 리그 합이 0이 아니다
    --                       — 오래 뛴 선수일수록 수비가 좋은 생존 편향 때문에 역사 전체로 +500승가량 쏠린다
    --   war_lg_career_adj   리그 보정: 위 몫을 같은 연도·리그 야수에게 타석 비례로 되돌려 합을 0으로 (시즌 lg_r과 같은 방식)
    --                       수비 득점은 리그 평균 대비 값이라 리그 시즌 합이 0이어야 하고, 그래야 통산 WAR 합도 승리 풀에 묶인다
    (fld_career_r - fld_r) / rpw                            AS war_fld_career_adj,
    -SUM(fld_career_r - fld_r) OVER (PARTITION BY yearID, lgID)
       / SUM(pa) OVER (PARTITION BY yearID, lgID) * pa / rpw AS war_lg_career_adj
FROM adj
UNION ALL
SELECT
    playerID, yearID, stint, lgID, 'P' AS bat_role,
    bat_r, 0.0 AS bsr_r, 0.0 AS fld_r, 0.0 AS pos_r, COALESCE(lg_r, 0) AS lg_r, 0.0 AS rep_r, rpw,
    FALSE AS fld_measured, NULL AS fld_src,
    (bat_r + COALESCE(lg_r, 0)) / rpw                       AS war,
    0.0                                                     AS war_fld,
    -- 투수 타격 행은 수비 성분이 없어 통산 보정도 0
    0.0                                                     AS war_fld_career_adj,
    0.0                                                     AS war_lg_career_adj
FROM pit_adj;
