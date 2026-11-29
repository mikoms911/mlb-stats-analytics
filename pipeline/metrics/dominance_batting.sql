-- 사용자 지표: 타격 압도도 (같은 해·같은 리그 규정 타자 사이의 wRC+ z점수)
--
--   z = (선수 wRC+ − 규정 타자 평균 wRC+) / 규정 타자 wRC+ 표준편차
--
-- wRC+는 이미 리그·구장 보정이 된 값이다. 압도도는 여기에 '동료들이 얼마나 퍼져 있었나'를 더한다.
-- 시대가 지날수록 wRC+ 표준편차가 줄어(MLB 평균 1900년대 30 → 2025년 22, 재능 압축)
-- 같은 wRC+라도 현대의 압도도가 더 크게 나온다 — 이 지표가 새로 보여 주는 정보다.
--
-- 규정: 한 리그 시즌 전체 타석 ≥ ROUND(팀 경기 수 × 3.1), 이적 시즌은 경기 수가 많은 팀 기준
--       (앱 leaders.ts의 규정과 같다 → 리더보드·기록표 강조와 같은 대상)
-- 풀: 규정 타자가 {min_pool}명 미만인 연도·리그는 표준편차를 믿을 수 없어 비운다
-- 통산: 규정 시즌의 타석 가중 평균 z ('평균적으로 얼마나 압도했나'). 규정 시즌 {min_career_seasons}개 이상만
--       (규정 시즌이 몇 개뿐인 선수가 평균으로 통산 1위가 되는 것을 막는다)

CREATE OR REPLACE TABLE dominance_batting_stint AS
WITH stints AS (
    SELECT
        b.playerID, b.yearID, b.stint, b.lgID,
        b.AB + b.BB + COALESCE(b.HBP, 0) + COALESCE(b.SH, 0) + COALESCE(b.SF, 0) AS pa,
        t.G AS team_games
    FROM batting b
    JOIN teams t USING (yearID, teamID)
), league_season AS (
    -- 한 리그 시즌 전체: 타석 합, 팀 경기 수(최대), 그 범위의 wRC+ (단일 팀이면 그 행, 이적이면 stint 0 행)
    SELECT
        s.playerID, s.yearID, s.lgID,
        SUM(s.pa)            AS pa,
        MAX(s.team_games)    AS team_games,
        COUNT(*)             AS n_stints,
        MIN(s.stint)         AS first_stint
    FROM stints s
    GROUP BY ALL
), rated AS (
    SELECT ls.*, bp.wRCplus
    FROM league_season ls
    JOIN batting_plus bp
      ON bp.playerID = ls.playerID AND bp.yearID = ls.yearID AND bp.lgID = ls.lgID
     AND bp.stint = CASE WHEN ls.n_stints > 1 THEN 0 ELSE ls.first_stint END
    WHERE ls.pa >= ROUND(ls.team_games * 3.1) AND bp.wRCplus IS NOT NULL
), pool AS (
    SELECT yearID, lgID, AVG(wRCplus) AS mean, STDDEV_SAMP(wRCplus) AS sd, COUNT(*) AS n
    FROM rated
    GROUP BY ALL
    HAVING COUNT(*) >= {min_pool}
), z AS (
    SELECT r.playerID, r.yearID, r.lgID, (r.wRCplus - p.mean) / p.sd AS z
    FROM rated r
    JOIN pool p USING (yearID, lgID)
    WHERE p.sd > 0
)
-- 팀별 행에 리그 시즌 z를 타석 비율로 나눠 싣는다 → 합계 행 = z, 통산 = 타석 가중 평균 z
-- q: 규정 시즌 수를 세기 위한 표시. 리그 시즌마다 한 행(첫 stint)에만 1
SELECT
    s.playerID, s.yearID, s.stint, s.lgID,
    z.z * s.pa                                   AS z_w,
    CASE WHEN z.z IS NOT NULL THEN s.pa END      AS w,
    CASE WHEN z.z IS NOT NULL
          AND s.stint = MIN(s.stint) OVER (PARTITION BY s.playerID, s.yearID, s.lgID)
         THEN 1 ELSE 0 END                       AS q
FROM stints s
LEFT JOIN z USING (playerID, yearID, lgID);
