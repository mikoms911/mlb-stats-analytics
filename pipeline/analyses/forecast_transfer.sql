-- 보관한 예측 모형을 다른 자료로 시험한 결과 (forecast_tests.py 가 채점해 둔 파일을 읽는다. 모형은 models/forecast_v1 이라 여기서 다시 계산하지 않는다)
-- view 'refit': 출전을 일본 기록으로 다시 맞춘 모형의 성적 (forecast_leagues.py --final 이 채점해 둔 파일. 남겨 둔 기간만)
CREATE OR REPLACE TABLE analysis_forecast_transfer AS
WITH t AS (
    SELECT * FROM read_csv('{reference_dir}/forecast_extra_tests.csv', header = true, types = {'part': 'VARCHAR'})
    UNION ALL BY NAME
    SELECT * REPLACE ('refit' AS test, CASE rival WHEN 'v1' THEN '보관한 모형 v1' WHEN '그 리그의 직선' THEN '그 리그에서 맞춘 직선' ELSE rival END AS rival)
    FROM read_csv('{reference_dir}/forecast_leagues.csv', header = true, types = {'part': 'VARCHAR', 'cover80': 'DOUBLE'}) WHERE part LIKE '남겨 둔 기간%'
), nm(test, test_name, t_ord) AS (VALUES ('post', '포스트시즌', 1), ('old_games', '옛날 경기', 2), ('old_players', '옛날 선수', 3), ('npb', '일본', 4), ('refit', '일본', 5), ('stale', '', 6)),
task(task, label, unit, k_ord) AS (VALUES
    ('game', '경기 승패', '로그 손실 × 1000', 1), ('bat', '타자 wRC+', 'wRC+ 점', 2), ('pa', '타자 출전', '타석', 3),
    ('pit', '투수 조정 평균자책점', '리그 평균 = 100', 4), ('ip', '투수 출전', '이닝', 5)),
v AS (
    SELECT *, CASE WHEN test IN ('stale', 'refit') THEN test
                   WHEN part = '더 센 상대' THEN 'tough'
                   -- 옛날 선수의 출전은 전쟁 기간을 뺀 것으로 판정한다 (돌리기 전에 정함)
                   WHEN test = 'old_players' AND task IN ('pa', 'ip') THEN CASE WHEN part = '전쟁 기간 제외' THEN 'main' END
                   WHEN part = '전체' THEN 'main' END AS view
    FROM t
)
SELECT CASE WHEN test = 'stale' THEN label || CASE part WHEN '0' THEN ' · 해마다 다시 맞춤' ELSE ' · ' || part || '년 묵힌 계수' END
            ELSE test_name || ' · ' || label || CASE view WHEN 'tough' THEN ' (더 센 상대)' WHEN 'refit' THEN ' · ' || CASE WHEN rival = '보관한 모형 v1' THEN 'v1과' WHEN rival = '그 리그에서 맞춘 직선' THEN '직선과' ELSE '흔한 방법과' END ELSE '' END END AS category,
       view, test, CASE WHEN test = 'stale' THEN part::INTEGER END AS lag,
       CASE WHEN test = 'stale' THEN k_ord * 100 + part::INTEGER WHEN test = 'refit' THEN k_ord * 10 + CASE rival WHEN '그 리그에서 맞춘 직선' THEN 3 WHEN '보관한 모형 v1' THEN 2 ELSE 1 END
            ELSE t_ord * 10 + k_ord END AS ord,
       first || '–' || last AS span, n, rival, unit, err_rival, err_ours, gain, gain_lo, gain_hi,
       CASE WHEN gain_lo > 0 THEN '앞섬' WHEN gain_hi < 0 THEN '뒤짐' ELSE '가리기 어려움' END AS verdict,
       years_won, years, cover80,
       CASE WHEN test = 'stale' THEN gain / FIRST_VALUE(gain) OVER (PARTITION BY test, task ORDER BY TRY_CAST(part AS INTEGER) NULLS LAST) END AS kept
FROM v JOIN nm USING (test) JOIN task USING (task) WHERE view IS NOT NULL;
