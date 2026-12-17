-- KBO와 MLB의 리그 환경: 연도별 득점·타율·홈런·삼진·볼넷 (2000–)
--
-- 행 = 연도 × 리그. lgID 칸은 'MLB'(AL·NL 합계) / 'KBO'.
-- KBO는 리그 전체 선수가 있는 2000년 이후만(보강·완전 시즌) — 1982–99는 일부 선수뿐이라 리그 값을 낼 수 없다.
--
-- 같은 정의로 두 리그를 낸다:
--   타석 PA   MLB = AB + BB + HBP + SH + SF (three_outcomes와 같은 식, 미기록 0)
--             KBO = 원본의 공식 타석(PA). 보강 시즌 타격 볼넷·삼진은 일부 빈 칸이라 직접 더하지 않는다
--   삼진·볼넷·사구·실점·자책 = 투구 기록 합계 — KBO 투구 쪽은 2000년부터 이 칸이 모두 있다(타격 쪽은 2002–13 일부 빈 칸)
--   안타·홈런·타수·루타 = 타격 기록 합계
--   경기당 득점 = 실점 합 ÷ 팀 경기 수 합 (MLB teams.G, KBO 팀 수 × 팀당 경기 수). 한 팀 기준 값
-- 출루율은 희생플라이가 다 있는 시즌만(KBO 2000–01은 타격 희생플라이가 비어 있어 '—').
-- 볼넷에는 고의사구가 들어 있다(두 리그 원본 모두).
CREATE OR REPLACE TABLE analysis_kbo_mlb_environment AS
WITH mlb_bat AS (
    SELECT b.yearID,
           SUM(b.AB + b.BB + COALESCE(b.HBP, 0) + COALESCE(b.SH, 0) + COALESCE(b.SF, 0)) AS pa,
           SUM(b.AB) AS ab, SUM(b.H) AS h, SUM(b.HR) AS hr,
           SUM(b.H + b.b2 + 2 * b.b3 + 3 * b.HR) AS tb,
           SUM(COALESCE(b.SF, 0)) AS sf, COUNT(*) - COUNT(b.SF) AS sf_missing
    FROM batting b JOIN league_group g USING (yearID, lgID)
    WHERE g.env = 'MLB' AND b.yearID >= 2000
    GROUP BY ALL
), mlb_pit AS (
    SELECT p.yearID, SUM(p.SO) AS so, SUM(p.BB) AS bb, SUM(COALESCE(p.HBP, 0)) AS hbp,
           SUM(p.R) AS r, SUM(p.ER) AS er, SUM(p.IPouts) AS outs
    FROM pitching p JOIN league_group g USING (yearID, lgID)
    WHERE g.env = 'MLB' AND p.yearID >= 2000
    GROUP BY ALL
), mlb_games AS (
    SELECT t.yearID, SUM(t.G) AS team_g
    FROM teams t JOIN league_group g USING (yearID, lgID)
    WHERE g.env = 'MLB' AND t.yearID >= 2000
    GROUP BY ALL
), kbo_bat AS (
    SELECT yearID, SUM(PA) AS pa, SUM(AB) AS ab, SUM(H) AS h, SUM(HR) AS hr,
           SUM(H + "2B" + 2 * "3B" + 3 * HR) AS tb,
           SUM(COALESCE(SF, 0)) AS sf, COUNT(*) - COUNT(SF) AS sf_missing
    FROM kbo_batting
    WHERE yearID >= 2000
    GROUP BY ALL
), kbo_pit AS (
    SELECT yearID, SUM(SO) AS so, SUM(BB) AS bb, SUM(HBP) AS hbp,
           SUM(R) AS r, SUM(ER) AS er, SUM(IPouts) AS outs
    FROM kbo_pitching
    WHERE yearID >= 2000
    GROUP BY ALL
), kbo_games AS (
    SELECT yearID, teams * teamGames AS team_g FROM kbo_seasons WHERE core = 1
), both_leagues AS (
    SELECT 'MLB' AS lgID, * FROM mlb_bat JOIN mlb_pit USING (yearID) JOIN mlb_games USING (yearID)
    UNION ALL
    SELECT 'KBO' AS lgID, * FROM kbo_bat JOIN kbo_pit USING (yearID) JOIN kbo_games USING (yearID)
)
SELECT yearID, lgID,
       pa                                              AS PA,
       r / team_g                                      AS r_per_g,
       h / ab                                          AS ba,
       CASE WHEN sf_missing = 0 THEN (h + bb + hbp) / (ab + bb + hbp + sf) END AS obp,
       tb / ab                                         AS slg,
       hr / pa                                         AS hr_pct,
       so / pa                                         AS k_pct,
       bb / pa                                         AS bb_pct,
       er * 27.0 / outs                                AS era,
       h AS H, hr AS HR, so AS SO
FROM both_leagues;
