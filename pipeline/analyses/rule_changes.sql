-- 2023년 규칙 변경(피치 클록·견제 제한·베이스 확대·수비 시프트 제한)이 바꾼 것
--
-- 행 = 연도 × 리그 묶음(MLB / NEGRO). 끊어진 시계열(interrupted time series)로 본다:
-- 2015–2022 추세를 2023년으로 늘린 값과 실제 값의 차이가 규칙 변경의 몫이다(요약 수치).
--   도루: Lahman SB·CS. 도루 실패(CS)는 1951년부터 양대 리그에 다 있다 → 그 전은 비운다
--   BABIP: Retrosheet 타석 기록의 타자 좌우별(스위치 타자는 투수 반대쪽으로 — pbp.py) (안타 − 홈런) ÷ (타수 − 삼진 − 홈런 + 희생플라이).
--          시프트 제한은 당겨 치는 좌타자에게 몫이 크다는 것이 통설 → 좌·우를 따로 본다.
--          그 리그 시즌 타석(Lahman)의 {min_coverage} 이상을 찾은 시즌만
CREATE OR REPLACE TABLE analysis_rule_changes AS
WITH bat AS (
    SELECT b.yearID, g.env AS lgID, SUM(b.SB) AS sb, SUM(b.CS) AS cs, COUNT(*) - COUNT(b.CS) AS cs_missing,
           SUM(b.AB + b.BB + COALESCE(b.HBP, 0) + COALESCE(b.SH, 0) + COALESCE(b.SF, 0)) AS pa
    FROM batting b JOIN league_group g USING (yearID, lgID)
    GROUP BY ALL
), tg AS (
    SELECT t.yearID, g.env AS lgID, SUM(t.G) AS team_g
    FROM teams t JOIN league_group g USING (yearID, lgID)
    GROUP BY ALL
), hand AS (
    SELECT h.yearID, g.env AS lgID, SUM(h.pa) AS pa,
           SUM(CASE WHEN h.bathand = 'L' THEN h.h - h.hr END)::DOUBLE
               / SUM(CASE WHEN h.bathand = 'L' THEN h.ab - h.k - h.hr + h.sf END) AS babip_l,
           SUM(CASE WHEN h.bathand = 'R' THEN h.h - h.hr END)::DOUBLE
               / SUM(CASE WHEN h.bathand = 'R' THEN h.ab - h.k - h.hr + h.sf END) AS babip_r,
           SUM(CASE WHEN h.bathand = 'L' THEN h.pa END)::DOUBLE / SUM(h.pa) AS lhb_share
    FROM pbp_hand_batting h JOIN league_group g USING (yearID, lgID)
    GROUP BY ALL
)
SELECT bat.yearID, bat.lgID,
       CASE WHEN cs_missing = 0 THEN (sb + cs)::DOUBLE / team_g END AS sb_att_pg,
       CASE WHEN cs_missing = 0 THEN sb::DOUBLE / (sb + cs) END     AS sb_pct,
       CASE WHEN hand.pa >= {min_coverage} * bat.pa THEN babip_l END AS babip_l,
       CASE WHEN hand.pa >= {min_coverage} * bat.pa THEN babip_r END AS babip_r,
       CASE WHEN hand.pa >= {min_coverage} * bat.pa THEN lhb_share END AS lhb_share,
       sb AS SB, CASE WHEN cs_missing = 0 THEN cs END AS CS
FROM bat JOIN tg USING (yearID, lgID) LEFT JOIN hand USING (yearID, lgID);
