-- 삼진·볼넷·홈런: 타석당 비율의 연도별 추이
--
-- 행 = 연도 × 리그 묶음. lgID 칸에 실제 리그 코드 대신 득점 환경 묶음(league_group.env)을 쓴다:
--   MLB   = NA·NL·AA·UA·PL·AL·FL (19세기 메이저리그 계열 + AL·NL)
--   NEGRO = 니그로리그(4팀 이상 리그 시즌만 — 1~3팀 규모 리그는 league_group에 없다)
-- 리그를 나누면 한 해에 선이 여러 개가 되고 니그로리그·옛 리그의 작은 표본이 선을 흔든다.
--
-- 분모(타석)와 볼넷·홈런·안타는 Batting 합계. 삼진은 Pitching 합계를 쓴다 —
-- Batting의 SO는 1882–86·1890 AA, 1884 UA가 통째로 비어 있지만 Pitching의 SO는 전 기간 기록이 있다.
-- (Pitching의 BFP를 분모로 쓰지 않는 이유: 1894–1919년 BFP가 타석보다 2~3% 작다 — 희생번트 제외로 보인다)
-- 미기록 HBP·SH·SF는 0으로 본다(앱·bbref와 같은 규칙). 투수의 타격도 포함한다(리그 전체 타석).
CREATE OR REPLACE TABLE analysis_three_outcomes AS
WITH bat AS (
    SELECT b.yearID, g.env AS lgID,
           SUM(b.AB + b.BB + COALESCE(b.HBP, 0) + COALESCE(b.SH, 0) + COALESCE(b.SF, 0)) AS pa,
           SUM(b.AB) AS ab, SUM(b.H) AS h, SUM(b.BB) AS bb, SUM(b.HR) AS hr
    FROM batting b JOIN league_group g USING (yearID, lgID)
    GROUP BY ALL
), pit AS (
    SELECT p.yearID, g.env AS lgID, SUM(p.SO) AS so, COUNT(*) - COUNT(p.SO) AS so_missing
    FROM pitching p JOIN league_group g USING (yearID, lgID)
    GROUP BY ALL
)
SELECT yearID, lgID,
       pa AS PA,
       CASE WHEN so_missing = 0 THEN so / pa END                AS k_pct,
       bb / pa                                                  AS bb_pct,
       hr / pa                                                  AS hr_pct,
       CASE WHEN so_missing = 0 THEN (so + bb + hr) / pa END    AS tto_pct,
       h / ab                                                   AS ba,
       CASE WHEN so_missing = 0 THEN so - h END                 AS so_minus_h,
       so AS SO, h AS H, hr AS HR
FROM bat JOIN pit USING (yearID, lgID);
