-- 언더핸드(잠수함) 투수 100년: 위키백과 'Submarine (baseball)' 명단의 메이저리그 투수 (pipeline/reference/submarine_pitchers.csv)
-- 행 = 선수 통산 (player_career 계약). 명단은 '이름이 알려진' 투수만 실려 있어 전체 대비 비율을 낼 수 없다 —
-- 그래서 비율이 아니라 시대별 '쓰임새'(선발/구원, 이닝)를 본다.
CREATE OR REPLACE TABLE analysis_submarine_history AS
WITH ref AS (
    SELECT playerID FROM read_csv('{reference_dir}/submarine_pitchers.csv', header = true, all_varchar = true)
), p AS (
    SELECT playerID, MIN(yearID) AS first_year, MAX(yearID) AS last_year,
           SUM(G) AS g, SUM(GS) AS gs, SUM(SV) AS sv, SUM(IPouts) AS ipouts
    FROM pitching SEMI JOIN ref USING (playerID)
    GROUP BY ALL
), c AS (
    SELECT playerID, ERAplus AS eraplus, FIP AS fip FROM pitching_plus WHERE scope = 'career'
), arm AS (
    SELECT i.playerID, AVG(s.arm_angle) AS arm_angle
    FROM savant_arm s JOIN player_ids i USING (mlbam) WHERE s.n_pitches >= 100
    GROUP BY ALL
)
SELECT p.playerID, p.first_year, p.last_year, p.g, p.gs, p.sv,
       p.ipouts / 3.0                                   AS ip,
       p.gs::DOUBLE / p.g                               AS gs_share,
       p.ipouts / 3.0 / (p.last_year - p.first_year + 1) AS ip_per_year,
       c.eraplus, c.fip,
       CASE WHEN p.first_year < 1950 THEN '1908–1949' WHEN p.first_year < 1990 THEN '1950–1989' ELSE '1990–' END AS era,
       arm.arm_angle
FROM p LEFT JOIN c USING (playerID) LEFT JOIN arm USING (playerID);
