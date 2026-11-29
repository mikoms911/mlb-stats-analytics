-- 사용자 지표: 야수 WAR (FanGraphs 틀을 Lahman + Savant로 재현)
--
--   WAR = (타격 + 주루 + 수비 + 포지션 + 리그 보정 + 대체 수준) / RPW
--
--   타격   = 구장 보정 wRC − 투수 제외 리그 평균 wRC/PA × PA   (03단계 wRC+ 계산과 같은 재료)
--   주루   = wSB: 도루 × 0.2 + 도루실패 × −(2 × 아웃당 득점 + 0.075) − 리그 wSB × 출루 기회
--            도루실패가 기록되지 않은 시즌은 0 (도루만 세면 과대평가된다)
--   수비   = Savant Fielding Run Value (2016~, 득점 단위, 포수 프레이밍 포함). 그 전은 0
--   포지션 = 포지션별 출전 경기 × 보정값 / 162. 외야는 OF 하나라 LF·CF·RF 평균
--            지명타자 경기 = 타격 경기 − 수비 경기 (DH 규칙이 있는 리그·연도만, 그 외 대타 경기는 무시)
--   리그 보정 = 같은 연도·리그에서 위 넷의 합이 0이 되도록 타석 비례로 맞춤
--   대체 수준 = 그 해 타자 승리 풀(05단계) × RPW 를 타석 비례로 나눔
--   → 연도·득점 환경별 타자 WAR 합 = 승리 풀 (검사로 확인)
--
-- 한계: 2016년 이전 수비가 0이라 명수비수(오지 스미스 등)는 낮게, 수비가 약한 강타자는 높게 나온다.
--       주루는 도루만 본다(추가 진루·병살 회피 없음).

CREATE OR REPLACE TABLE war_batting_stint AS
WITH pos_adj(POS, runs_per_162) AS (
    VALUES ('C', 12.5), ('SS', 7.5), ('2B', 2.5), ('3B', 2.5),
           ('OF', (-7.5 + 2.5 - 7.5) / 3.0), ('1B', -12.5)
), hit AS (
    SELECT
        c.playerID, c.yearID, c.stint, c.lgID, g.env,
        c.pa, c.bpf, c.lg_r_pa, c.wraa, lw.lg_wrc_pa,
        b.G AS bg, b.SB, b.CS,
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
    SELECT f.playerID, f.yearID, f.stint,
           SUM(f.G * a.runs_per_162) / 162.0 AS pos_raw,
           SUM(f.G)                          AS fg
    FROM fielding f JOIN pos_adj a USING (POS)
    GROUP BY ALL
), frv AS (
    SELECT i.playerID, f.year AS yearID, f.frv
    FROM savant_fld f JOIN player_ids i USING (mlbam)
    WHERE f.frv IS NOT NULL
), parts AS (
    SELECT
        h.*, e.rpw, e.pool_bat_wins,
        h.wraa + h.pa * h.lg_r_pa * (2 - h.bpf) - h.pa * h.lg_wrc_pa              AS bat_r,
        CASE WHEN h.CS IS NOT NULL AND h.SB IS NOT NULL AND s.lg_wsb IS NOT NULL
             THEN h.SB * 0.2 + h.CS * e.run_cs - s.lg_wsb * h.sb_opp ELSE 0 END    AS bsr_r,
        -- FRV는 선수·시즌 값 → 타석 비율로 팀별 행에 나눈다
        COALESCE(fr.frv * h.pa / NULLIF(SUM(h.pa) OVER (PARTITION BY h.playerID, h.yearID), 0), 0) AS fld_r,
        fr.frv IS NOT NULL                                                        AS fld_measured,
        -- 한 경기 여러 포지션이면 수비 경기 합이 타격 경기보다 클 수 있다 → 타격 경기로 눌러 준다
        COALESCE(p.pos_raw * LEAST(1, h.bg / NULLIF(p.fg, 0)), 0)
          + CASE WHEN (h.lgID = 'AL' AND h.yearID >= 1973) OR (h.lgID = 'NL' AND h.yearID IN (2020) OR h.lgID = 'NL' AND h.yearID >= 2022)
                 THEN -17.5 * GREATEST(0, h.bg - COALESCE(p.fg, 0)) / 162.0 ELSE 0 END AS pos_r
    FROM hit h
    JOIN env e USING (yearID, env)
    LEFT JOIN lg_sb s USING (yearID, lgID)
    LEFT JOIN pos p USING (playerID, yearID, stint)
    LEFT JOIN frv fr USING (playerID, yearID)
), adj AS (
    SELECT *,
        -- 리그 보정: 같은 연도·리그에서 (타격+주루+수비+포지션) 합이 0이 되도록
        -SUM(bat_r + bsr_r + fld_r + pos_r) OVER (PARTITION BY yearID, lgID)
           / SUM(pa) OVER (PARTITION BY yearID, lgID) * pa                       AS lg_r,
        -- 대체 수준: 득점 환경·연도의 타자 승리 풀을 타석 비례로
        pool_bat_wins * rpw * pa / SUM(pa) OVER (PARTITION BY yearID, env)       AS rep_r
    FROM parts
)
SELECT
    playerID, yearID, stint, lgID,
    bat_r, bsr_r, fld_r, pos_r, lg_r, rep_r, rpw, fld_measured,
    (bat_r + bsr_r + fld_r + pos_r + lg_r + rep_r) / rpw    AS war,
    (fld_r) / rpw                                           AS war_fld
FROM adj;
