-- 베이지안 분석 공통 재료: 선수 시즌별 '성공 수 k / 기회 수 n'과 리그 평균
--
-- bayes_ps  (role, stat, playerID, yearID, k, n)   타자(투수의 타격 제외)·투수, 메이저리그(league_group MLB)만
-- bayes_lg  (role, stat, yearID, mean)             그해 메이저리그 평균 (타자 쪽은 투수 타석 제외)
-- bayes_prior (role, stat, prior_n)                사전 표본 크기 K — 실력 차이의 크기를 '몇 번의 기회와 맞먹나'로 적은 것
--
-- K 추정(베타-이항 적률법): 선수 간 관측 분산에서 이항분포로 생기는 분산을 뺀 나머지가 실력 차이.
--   시즌마다 리그 평균을 따로 두고 2000–2014년을 합친다(그해 기회 100 이상). 예측 시험은 2015년부터라 겹치지 않는다.
--   여러 분석이 같은 K를 쓰도록 정의의 params가 아니라 여기에 적는다
--
-- 투수의 타격은 war_hitter_stints(타격 경기 > 투구 경기 × 2)로 가른다. 한 번이라도 등판하면 빼는 pitcher_batting_stints 를 쓰면
-- 오타니와 대패 경기에 1이닝 던진 야수들이 통째로 빠진다(2025년에 250타석 이상만 15명).
-- 같은 해 여러 팀·리그는 합친다. 필요한 칸이 하나라도 미기록인 선수 시즌은 뺀다(빈 값 ≠ 0).
-- 타석 = 타수 + 볼넷 + 사구 + 희생번트 + 희생플라이. 사구·희생타 미기록은 0으로 본다(기록표와 같은 규칙).
CREATE OR REPLACE TABLE bayes_ps AS
WITH bat AS (
    SELECT b.playerID, b.yearID, SUM(b.AB) AS ab, SUM(b.H) AS h, SUM(b.HR) AS hr, SUM(b.BB) AS bb,
           SUM(COALESCE(b.HBP, 0)) AS hbp, SUM(COALESCE(b.SF, 0)) AS sf, SUM(COALESCE(b.SH, 0)) AS sh,
           CASE WHEN COUNT(b.SO) = COUNT(*) THEN SUM(b.SO) END AS so
    FROM batting b JOIN league_group g USING (yearID, lgID)
    SEMI JOIN war_hitter_stints USING (playerID, yearID, stint)
    WHERE g.env = 'MLB'
    GROUP BY ALL
), pit AS (
    SELECT p.playerID, p.yearID, SUM(p.H) AS h, SUM(p.HR) AS hr, SUM(p.BB) AS bb, SUM(p.SO) AS so,
           SUM(COALESCE(p.HBP, 0)) AS hbp,
           CASE WHEN COUNT(p.BFP) = COUNT(*) THEN SUM(p.BFP) END AS bf
    FROM pitching p JOIN league_group g USING (yearID, lgID)
    WHERE g.env = 'MLB'
    GROUP BY ALL
), u AS (
    SELECT '타자' AS role, 'k' AS stat, playerID, yearID, so AS k, ab + bb + hbp + sf + sh AS n FROM bat
    UNION ALL SELECT '타자', 'bb', playerID, yearID, bb, ab + bb + hbp + sf + sh FROM bat
    UNION ALL SELECT '타자', 'hr', playerID, yearID, hr, ab + bb + hbp + sf + sh FROM bat
    UNION ALL SELECT '타자', 'avg', playerID, yearID, h, ab FROM bat
    UNION ALL SELECT '타자', 'obp', playerID, yearID, h + bb + hbp, ab + bb + hbp + sf FROM bat
    UNION ALL SELECT '타자', 'babip', playerID, yearID, h - hr, ab - so - hr + sf FROM bat
    UNION ALL SELECT '투수', 'k', playerID, yearID, so, bf FROM pit
    UNION ALL SELECT '투수', 'bb', playerID, yearID, bb, bf FROM pit
    UNION ALL SELECT '투수', 'hr', playerID, yearID, hr, bf FROM pit
    UNION ALL SELECT '투수', 'babip', playerID, yearID, h - hr, bf - bb - hbp - so - hr FROM pit
)
SELECT role, stat, playerID, yearID, k::DOUBLE AS k, n::DOUBLE AS n
FROM u WHERE k IS NOT NULL AND n > 0 AND k BETWEEN 0 AND n;

CREATE OR REPLACE TABLE bayes_lg AS
SELECT role, stat, yearID, SUM(k) / SUM(n) AS mean FROM bayes_ps GROUP BY ALL;

CREATE OR REPLACE TABLE bayes_prior AS
WITH y AS (
    SELECT role, stat, yearID, COUNT(*) AS r, SUM(n) AS nn, SUM(n * n) AS n2, SUM(k) / SUM(n) AS m,
           SUM(k * k / n) - SUM(k) * SUM(k) / SUM(n) AS s
    FROM bayes_ps WHERE yearID BETWEEN 2000 AND 2014 AND n >= 100
    GROUP BY ALL
)
SELECT role, stat, SUM((nn - n2 / nn) * m * (1 - m)) / SUM(s - (r - 1) * m * (1 - m)) - 1 AS prior_n
FROM y GROUP BY ALL;
