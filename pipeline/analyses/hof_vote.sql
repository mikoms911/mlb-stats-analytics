-- 명예의 전당 기자단 투표 예측: 행 = 후보 × 투표 (1992년~, 마지막은 아직 열리지 않은 투표)
-- 예측은 pipeline/hof_vote.py 가 그 전 투표들만 보고 만든 hv_cand
CREATE OR REPLACE TABLE analysis_hof_vote AS
SELECT playerID, yearID, kind, n, CASE WHEN kind = '재수' THEN prev END AS prev,
       exp, lo, hi, share, share - exp AS miss, p_in, p_out, simple, jaws,
       CASE WHEN share IS NOT NULL THEN (share >= 0.75)::INTEGER END AS elected,
       CASE WHEN share IS NOT NULL THEN (share BETWEEN lo AND hi)::INTEGER END AS inside
FROM (SELECT * REPLACE (CASE WHEN isnan(share) THEN NULL ELSE share END AS share, CASE WHEN isnan(prev) THEN NULL ELSE prev END AS prev) FROM hv_cand);
