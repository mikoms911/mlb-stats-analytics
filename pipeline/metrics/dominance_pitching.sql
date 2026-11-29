-- 사용자 지표: 투구 압도도 (같은 해·같은 리그 규정 투수 사이의 ERA+ z점수)
--
--   z = (선수 ERA+ − 규정 투수 평균 ERA+) / 규정 투수 ERA+ 표준편차
--
-- ERA+는 리그·구장 보정 값이다. 압도도는 동료 분포 대비 위치를 더한다(타격 압도도와 같은 구조).
-- 규정: 한 리그 시즌 전체 아웃 ≥ 팀 경기 수 × 3 (= 경기당 1이닝, 앱 leaders.ts와 같다)
-- 풀: 규정 투수 {min_pool}명 미만인 연도·리그는 비운다
-- 통산: 규정 시즌의 이닝 가중 평균 z. 규정 시즌 {min_career_seasons}개 이상만
--       (없으면 규정 시즌이 몇 개뿐인 스넬·윌헬름이 통산 1·2위가 됐다)

CREATE OR REPLACE TABLE dominance_pitching_stint AS
WITH stints AS (
    SELECT p.playerID, p.yearID, p.stint, p.lgID, p.IPouts, t.G AS team_games
    FROM pitching p
    JOIN teams t USING (yearID, teamID)
), league_season AS (
    SELECT
        s.playerID, s.yearID, s.lgID,
        SUM(s.IPouts)        AS outs,
        MAX(s.team_games)    AS team_games,
        COUNT(*)             AS n_stints,
        MIN(s.stint)         AS first_stint
    FROM stints s
    GROUP BY ALL
), rated AS (
    SELECT ls.*, pp.ERAplus
    FROM league_season ls
    JOIN pitching_plus pp
      ON pp.playerID = ls.playerID AND pp.yearID = ls.yearID AND pp.lgID = ls.lgID
     AND pp.stint = CASE WHEN ls.n_stints > 1 THEN 0 ELSE ls.first_stint END
    WHERE ls.outs >= ls.team_games * 3 AND pp.ERAplus IS NOT NULL
), pool AS (
    SELECT yearID, lgID, AVG(ERAplus) AS mean, STDDEV_SAMP(ERAplus) AS sd, COUNT(*) AS n
    FROM rated
    GROUP BY ALL
    HAVING COUNT(*) >= {min_pool}
), z AS (
    SELECT r.playerID, r.yearID, r.lgID, (r.ERAplus - p.mean) / p.sd AS z
    FROM rated r
    JOIN pool p USING (yearID, lgID)
    WHERE p.sd > 0
)
SELECT
    s.playerID, s.yearID, s.stint, s.lgID,
    z.z * s.IPouts                                  AS z_w,
    CASE WHEN z.z IS NOT NULL THEN s.IPouts END     AS w,
    CASE WHEN z.z IS NOT NULL
          AND s.stint = MIN(s.stint) OVER (PARTITION BY s.playerID, s.yearID, s.lgID)
         THEN 1 ELSE 0 END                          AS q
FROM stints s
LEFT JOIN z USING (playerID, yearID, lgID);
