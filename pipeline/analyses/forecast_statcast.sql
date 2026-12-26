-- Statcast 를 보탠 다음 시즌 예상 (forecast.py 의 fc_statcast). 투수는 조정 평균자책점 비율을 ERA+ 로 뒤집어 읽는다
CREATE OR REPLACE TABLE analysis_forecast_statcast AS
WITH y AS (SELECT MAX(yearID) AS y FROM fc_statcast), r AS (
    SELECT f.playerID, f.role AS kind, CASE f.role WHEN '타자' THEN f.base ELSE 100 / f.base END AS base, CASE f.role WHEN '타자' THEN f.adj ELSE 100 / f.adj END AS adj,
           f.gap * CASE f.role WHEN '타자' THEN 1000 ELSE 100 END AS gap, f.barrel, p.n_act AS last_n
    FROM fc_statcast f JOIN y ON f.yearID = y.y JOIN fc_player p ON p.role = f.role AND p.playerID = f.playerID AND p.yearID = y.y - 1
)
-- 투타 겸업 선수는 지난 시즌에 더 많이 나온 쪽 하나로 (행 단위가 선수다)
SELECT *, adj - base AS change FROM r QUALIFY ROW_NUMBER() OVER (PARTITION BY playerID ORDER BY last_n / CASE kind WHEN '타자' THEN 600 ELSE 180 END DESC) = 1;
