-- KBO 02b. 보강 시즌(core)의 타격 리그 평균을 지운다 — 02_league.sql 다음, 03 앞에서
--
-- 보강 수집본은 2002–13 타격 볼넷·사구·삼진·도루, 2000–01 득점·희생플라이가 비어 있다.
-- 그대로 두면 리그 출루율·wOBA 가중치(BaseRuns는 득점이 필요)가 틀린 채로 만들어진다.
-- 03단계 batting_stint_ctx 가 league_batting 과 내부 조인하므로 여기서 지우면 그 시즌 OPS+·wOBA·wRC+가 비게 된다.
-- 투구 평균(league_pitching·league_fip)은 투구 칸이 다 있어 남긴다 → 보강 시즌에도 ERA+·FIP를 낸다.

DELETE FROM league_batting WHERE yearID NOT IN (SELECT yearID FROM kbo_seasons WHERE complete);
DELETE FROM league_weights WHERE yearID NOT IN (SELECT yearID FROM kbo_seasons WHERE complete);
UPDATE league_context
SET lgOBP = NULL, lgSLG = NULL, lgOPS = NULL, lgwOBA = NULL, wOBAscale = NULL, lgRperPA = NULL,
    wBB = NULL, w1B = NULL, w2B = NULL, w3B = NULL, wHR = NULL
WHERE yearID NOT IN (SELECT yearID FROM kbo_seasons WHERE complete);
