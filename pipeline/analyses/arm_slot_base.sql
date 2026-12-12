-- 팔 슬롯 분석 공통 재료: 투수 시즌 × 팔 각도(Savant, 2020~) × 성적·플래툰·다음 해 복귀
-- arm_slot_trend · arm_slot_compare · arm_slot_pitchers 가 "sql": ["arm_slot_base.sql", ...] 로 쓴다.
--
-- 팔 각도(Savant): 던지는 쪽 어깨 → 공 놓는 점을 잇는 선과 수평선의 각도. 0° = 완전 사이드암, 90° = 정 오버핸드,
-- 음수 = 어깨보다 낮은 데서 놓는 언더핸드(잠수함). 시즌 평균.
-- 슬롯 경계(params, 우리가 정한 값): 언더핸드 < {under_max}° ≤ 사이드암 < {side_max}° ≤ 로우 스리쿼터 < {low_max}° ≤ 스리쿼터·오버핸드.
--   0° 경계는 위키백과 '현역·근래 언더핸드' 6명(로저스·톰프슨·힐·심버·오데이·조 스미스)이 2020년 뒤 모든 시즌 음수인 것으로 확인했다.
-- 대상: 그 시즌 {min_pitches}구 이상 던진 투수(포지션 플레이어 등판 등 표본이 작은 시즌 제외).
CREATE OR REPLACE TABLE arm_slot_ps AS
WITH a AS (
    SELECT i.playerID, s.year AS yearID, s.throws, s.n_pitches, s.arm_angle, s.fb_velo
    FROM savant_arm s JOIN player_ids i USING (mlbam)
    WHERE s.n_pitches >= {min_pitches} AND s.arm_angle IS NOT NULL
), pp AS (
    SELECT playerID, yearID, SUM(G) AS g, SUM(GS) AS gs, SUM(IPouts) AS ipouts,
           SUM(SO) AS so, SUM(BB) AS bb, SUM(BFP) AS bfp, SUM(ER) AS er
    FROM pitching GROUP BY ALL
), plus AS (
    -- 시즌 ERA+·FIP: 리그 통합 > 같은 리그 여러 팀 > 단일 팀 행 (기록표·리더보드와 같은 값)
    SELECT playerID, yearID,
           ARG_MAX(ERAplus, CASE scope WHEN 'season_all' THEN 3 WHEN 'season_total' THEN 2 ELSE 1 END) AS eraplus,
           ARG_MAX(FIP, CASE scope WHEN 'season_all' THEN 3 WHEN 'season_total' THEN 2 ELSE 1 END) AS fip
    FROM pitching_plus WHERE scope <> 'career'
    GROUP BY ALL
), sp AS (
    -- 상대 타자 좌우별 허용 OPS (Chadwick retrosplits, 투수 기준)
    SELECT playerID, yearID,
           SUM(CASE WHEN split = 'vsL' THEN H + BB + COALESCE(HBP, 0) END)::DOUBLE
               / SUM(CASE WHEN split = 'vsL' THEN AB + BB + COALESCE(HBP, 0) + COALESCE(SF, 0) END)
             + SUM(CASE WHEN split = 'vsL' THEN TB END)::DOUBLE / SUM(CASE WHEN split = 'vsL' THEN AB END) AS ops_vl,
           SUM(CASE WHEN split = 'vsR' THEN H + BB + COALESCE(HBP, 0) END)::DOUBLE
               / SUM(CASE WHEN split = 'vsR' THEN AB + BB + COALESCE(HBP, 0) + COALESCE(SF, 0) END)
             + SUM(CASE WHEN split = 'vsR' THEN TB END)::DOUBLE / SUM(CASE WHEN split = 'vsR' THEN AB END) AS ops_vr,
           SUM(CASE WHEN split = 'vsL' THEN PA END) AS pa_vl,
           SUM(CASE WHEN split = 'vsR' THEN PA END) AS pa_vr
    FROM rs_pitching GROUP BY ALL
), last AS (SELECT MAX(yearID) AS y FROM pitching)
SELECT a.playerID, a.yearID, a.throws, a.n_pitches, a.arm_angle, a.fb_velo,
       CASE WHEN a.arm_angle < {under_max} THEN 1 WHEN a.arm_angle < {side_max} THEN 2
            WHEN a.arm_angle < {low_max} THEN 3 ELSE 4 END                                   AS slot_order,
       CASE WHEN a.arm_angle < {under_max} THEN '언더핸드' WHEN a.arm_angle < {side_max} THEN '사이드암'
            WHEN a.arm_angle < {low_max} THEN '로우 스리쿼터' ELSE '스리쿼터·오버핸드' END     AS slot,
       season_age(pe.birthYear, pe.birthMonth, pe.birthDay, a.yearID)                     AS age,
       pp.g, pp.gs, pp.ipouts, pp.so, pp.bb, pp.bfp, pp.er,
       plus.eraplus, plus.fip,
       -- 같은 손 / 반대 손 타자 (우투수에게 좌타자가 반대 손)
       CASE WHEN a.throws = 'R' THEN sp.ops_vr ELSE sp.ops_vl END                          AS ops_same,
       CASE WHEN a.throws = 'R' THEN sp.ops_vl ELSE sp.ops_vr END                          AS ops_opp,
       CASE WHEN a.throws = 'R' THEN sp.pa_vl ELSE sp.pa_vr END::DOUBLE / (sp.pa_vl + sp.pa_vr) AS opp_share,
       -- 다음 시즌에도 메이저리그에서 던졌나 (마지막 시즌은 알 수 없어 NULL)
       CASE WHEN a.yearID < last.y THEN (nx.playerID IS NOT NULL)::INTEGER END             AS came_back
FROM a
JOIN pp USING (playerID, yearID)
JOIN people pe USING (playerID)
CROSS JOIN last
LEFT JOIN plus USING (playerID, yearID)
LEFT JOIN sp USING (playerID, yearID)
LEFT JOIN (SELECT DISTINCT playerID, yearID - 1 AS yearID FROM pitching) nx USING (playerID, yearID);
