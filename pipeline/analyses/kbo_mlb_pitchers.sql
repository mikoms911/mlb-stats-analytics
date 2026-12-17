-- MLB와 KBO를 모두 뛴 투수: 같은 선수의 두 리그 성적 비교
--
-- 행 = 선수(MLB playerID). KBO 선수는 kbo_people.lahmanID로 MLB 선수에 잇는다.
-- 각 리그 ERA+ = 그 리그 시즌 ERA+를 이닝(아웃 수)으로 가중 평균한 값. ERA+가 있는 시즌만:
--   MLB  모든 시즌(구장 보정 포함)
--   KBO  2000년 이후(보강·완전 시즌 — 투구 리그 평균이 있다). 구장 보정 없음
-- 두 리그에서 각각 30이닝(90아웃) 이상(ERA+가 있는 시즌의 합)인 선수만.
-- 9이닝당 삼진·볼넷·홈런은 같은 시즌들의 합으로 낸 비율이다.
-- 첫·마지막 시즌과 '어느 리그가 먼저'는 ERA+와 관계없이 모든 투구 시즌으로 정한다.
CREATE OR REPLACE TABLE analysis_kbo_mlb_pitchers AS
WITH link AS (
    SELECT playerID AS kboID, lahmanID AS playerID
    FROM kbo_people
    WHERE lahmanID IS NOT NULL
), mlb_season AS (
    SELECT playerID, yearID, SUM(IPouts) AS outs, SUM(SO) AS so, SUM(BB) AS bb, SUM(HR) AS hr
    FROM pitching
    WHERE playerID IN (SELECT playerID FROM link)
    GROUP BY ALL
), kbo_season AS (
    SELECT l.playerID, p.yearID, SUM(p.IPouts) AS outs, SUM(p.SO) AS so, SUM(p.BB) AS bb, SUM(p.HR) AS hr,
           ANY_VALUE(x.ERAplus) AS era_plus
    FROM kbo_pitching p
    JOIN link l ON l.kboID = p.playerID
    LEFT JOIN kbo_pitching_plus x ON x.playerID = p.playerID AND x.yearID = p.yearID
    GROUP BY ALL
), mlb_span AS (
    SELECT playerID, MIN(yearID) AS mlb_first, MAX(yearID) AS mlb_last FROM mlb_season GROUP BY ALL
), kbo_span AS (
    SELECT playerID, MIN(yearID) AS kbo_first, MAX(yearID) AS kbo_last FROM kbo_season GROUP BY ALL
), mlb AS (
    SELECT s.playerID, SUM(s.outs) AS mlb_outs, SUM(x.ERAplus * s.outs) / SUM(s.outs) AS mlb_ERAplus,
           SUM(s.so) * 27.0 / SUM(s.outs) AS mlb_k9, SUM(s.bb) * 27.0 / SUM(s.outs) AS mlb_bb9,
           SUM(s.hr) * 27.0 / SUM(s.outs) AS mlb_hr9
    FROM mlb_season s JOIN pitching_plus_season x USING (playerID, yearID)
    WHERE x.ERAplus IS NOT NULL AND s.outs > 0
    GROUP BY ALL
), kbo AS (
    SELECT playerID, SUM(outs) AS kbo_outs, SUM(era_plus * outs) / SUM(outs) AS kbo_ERAplus,
           SUM(so) * 27.0 / SUM(outs) AS kbo_k9, SUM(bb) * 27.0 / SUM(outs) AS kbo_bb9,
           SUM(hr) * 27.0 / SUM(outs) AS kbo_hr9
    FROM kbo_season
    WHERE era_plus IS NOT NULL AND outs > 0
    GROUP BY ALL
)
SELECT playerID,
       -- 어느 리그를 먼저 뛰었나: MLB→KBO(대부분 외국인 선수·복귀 선수) / KBO→MLB(MLB 진출 선수)
       CASE WHEN mlb_first < kbo_first THEN 'MLB→KBO' ELSE 'KBO→MLB' END AS direction,
       mlb_first, mlb_last, kbo_first, kbo_last,
       mlb_outs / 3.0 AS mlb_IP, mlb_ERAplus, kbo_outs / 3.0 AS kbo_IP, kbo_ERAplus,
       kbo_ERAplus - mlb_ERAplus AS era_plus_diff,
       LEAST(mlb_outs, kbo_outs) / 3.0 AS weight_IP,
       mlb_k9, kbo_k9, mlb_bb9, kbo_bb9, mlb_hr9, kbo_hr9
FROM mlb JOIN kbo USING (playerID) JOIN mlb_span USING (playerID) JOIN kbo_span USING (playerID)
WHERE mlb_outs >= 90 AND kbo_outs >= 90;
