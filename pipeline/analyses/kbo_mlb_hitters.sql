-- MLB와 KBO를 모두 뛴 타자: 같은 선수의 두 리그 성적 비교
--
-- 행 = 선수(MLB playerID). KBO 선수는 kbo_people.lahmanID(Wikidata·생년월일+이름)로 MLB 선수에 잇는다.
-- 각 리그 OPS+ = 그 리그 시즌 OPS+를 타석으로 가중 평균한 값. OPS+가 있는 시즌만 쓴다:
--   MLB  모든 시즌(구장 보정 포함)
--   KBO  완전한 시즌(2014–)만 — 보강 시즌(2000–13)은 타격 리그 평균이 없어 OPS+가 없다. 구장 보정 없음
-- 두 리그에서 각각 100타석 이상(OPS+가 있는 시즌의 합)인 선수만.
-- 첫·마지막 시즌과 '어느 리그가 먼저'는 OPS+와 관계없이 모든 타격 시즌으로 정한다
-- (이대호는 KBO 2001–11 OPS+가 없지만 KBO 먼저다).
-- 삼진%·홈런%·볼넷%는 같은 시즌들의 합으로 낸 비율이다(타석 분모, 삼진이 빈 시즌이 섞이면 삼진%만 '—').
-- 투수의 타격은 뺀다 — 두 리그 모두 투수 등판 기록이 있는 시즌의 타격 행은 쓰지 않는다.
CREATE OR REPLACE TABLE analysis_kbo_mlb_hitters AS
WITH link AS (
    SELECT playerID AS kboID, lahmanID AS playerID
    FROM kbo_people
    WHERE lahmanID IS NOT NULL
), mlb_season AS (
    SELECT b.playerID, b.yearID,
           SUM(b.AB + b.BB + COALESCE(b.HBP, 0) + COALESCE(b.SH, 0) + COALESCE(b.SF, 0)) AS pa,
           SUM(b.HR) AS hr, SUM(b.BB) AS bb, SUM(b.SO) AS so, COUNT(*) - COUNT(b.SO) AS so_missing
    FROM batting b
    WHERE b.playerID IN (SELECT playerID FROM link)
      AND NOT EXISTS (SELECT 1 FROM pitching p WHERE p.playerID = b.playerID AND p.yearID = b.yearID)
    GROUP BY ALL
), mlb_span AS (
    SELECT playerID, MIN(yearID) AS mlb_first, MAX(yearID) AS mlb_last FROM mlb_season GROUP BY ALL
), kbo_span AS (
    SELECT l.playerID, MIN(b.yearID) AS kbo_first, MAX(b.yearID) AS kbo_last
    FROM kbo_batting b JOIN link l ON l.kboID = b.playerID
    WHERE NOT EXISTS (SELECT 1 FROM kbo_pitching q WHERE q.playerID = b.playerID AND q.yearID = b.yearID)
    GROUP BY ALL
), mlb AS (
    SELECT s.playerID, SUM(s.pa) AS mlb_PA, SUM(p.OPSplus * s.pa) / SUM(s.pa) AS mlb_OPSplus,
           SUM(s.hr) / SUM(s.pa) AS mlb_hr_pct, SUM(s.bb) / SUM(s.pa) AS mlb_bb_pct,
           CASE WHEN SUM(s.so_missing) = 0 THEN SUM(s.so) / SUM(s.pa) END AS mlb_k_pct
    FROM mlb_season s JOIN batting_plus_season p USING (playerID, yearID)
    WHERE p.OPSplus IS NOT NULL AND s.pa > 0
    GROUP BY ALL
), kbo_season AS (
    SELECT l.playerID, b.yearID, SUM(b.PA) AS pa, SUM(b.HR) AS hr, SUM(b.BB) AS bb, SUM(b.SO) AS so,
           COUNT(*) - COUNT(b.SO) AS so_missing, COUNT(*) - COUNT(b.BB) AS bb_missing,
           ANY_VALUE(p.OPSplus) AS ops_plus
    FROM kbo_batting b
    JOIN link l ON l.kboID = b.playerID
    JOIN kbo_batting_plus p ON p.playerID = b.playerID AND p.yearID = b.yearID
    WHERE p.OPSplus IS NOT NULL
      AND NOT EXISTS (SELECT 1 FROM kbo_pitching q WHERE q.playerID = b.playerID AND q.yearID = b.yearID)
    GROUP BY ALL
), kbo AS (
    SELECT playerID, SUM(pa) AS kbo_PA, SUM(ops_plus * pa) / SUM(pa) AS kbo_OPSplus,
           SUM(hr) / SUM(pa) AS kbo_hr_pct,
           CASE WHEN SUM(bb_missing) = 0 THEN SUM(bb) / SUM(pa) END AS kbo_bb_pct,
           CASE WHEN SUM(so_missing) = 0 THEN SUM(so) / SUM(pa) END AS kbo_k_pct
    FROM kbo_season
    WHERE pa > 0
    GROUP BY ALL
)
SELECT playerID,
       -- 어느 리그를 먼저 뛰었나: MLB→KBO(대부분 외국인 선수·복귀 선수) / KBO→MLB(MLB 진출 선수)
       CASE WHEN mlb_first < kbo_first THEN 'MLB→KBO' ELSE 'KBO→MLB' END AS direction,
       mlb_first, mlb_last, kbo_first, kbo_last,
       mlb_PA, mlb_OPSplus, kbo_PA, kbo_OPSplus,
       kbo_OPSplus - mlb_OPSplus AS ops_plus_diff,
       LEAST(mlb_PA, kbo_PA) AS weight_PA,
       mlb_hr_pct, kbo_hr_pct, mlb_k_pct, kbo_k_pct, mlb_bb_pct, kbo_bb_pct
FROM mlb JOIN kbo USING (playerID) JOIN mlb_span USING (playerID) JOIN kbo_span USING (playerID)
WHERE mlb_PA >= 100 AND kbo_PA >= 100;
