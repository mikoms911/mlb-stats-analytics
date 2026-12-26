-- 재료의 값어치 (forecast.py 의 fc_signal). 몫 = 그 재료가 줄인 로그 손실 ÷ 반반 찍기 대비 줄인 전체
CREATE OR REPLACE TABLE analysis_forecast_signals AS
WITH nm(signal, category, related) AS (VALUES
    ('home', '홈 이점', '홈 어드밴티지'), ('staff', '투수 (선발과 구원진)', '선발 투수 이닝'), ('line', '타선 (선발 출장 타자)', '다음 시즌 예측'),
    ('elo', '팀 전적 (Elo)', '팀 승수'), ('def', '수비 (인플레이 타구)', ''), ('new', '기록이 적은 타자의 비율', '믿을 수 있는 표본'),
    ('platoon', '좌우 상대 (선발의 평소 대비)', '좌우 상대 성적'), ('sp_relief', '구원으로 던지던 선발', '선발 투수 이닝'),
    ('shrink', '표본 크기 보정', '믿을 수 있는 표본'), ('share', '선발마다 다른 이닝 몫', '선발 투수 이닝'),
    ('platoon_raw', '좌우 상대 (반대손 타자 수 그대로)', '좌우 상대 성적'), ('pyth_luck', '득실차보다 많이 이긴 팀', '팀 승수'),
    ('form', '최근 며칠의 상승세', '4월 성적'), ('pen_used', '구원진 피로', ''), ('rest', '팀 휴식일', ''), ('sp_rest', '선발 휴식일', ''), ('park', '구장', '')),
d AS (SELECT * FROM fc_signal WHERE period = 'dev'), f AS (SELECT * FROM fc_signal WHERE period = 'final')
SELECT nm.category, d.signal, d.ord, (d.kind <> 'add')::INTEGER AS used, d.gain / d.total AS share_dev, f.gain / f.total AS share_final,
       d.years_better AS won_dev, f.years_better AS won_final,
       CASE WHEN d.lo > 0 AND f.gain > 0 THEN '확인됨' WHEN d.kind = 'add' THEN '보탬 없음' ELSE '흐릿함' END AS verdict, NULLIF(nm.related, '') AS related
FROM d JOIN f USING (signal) JOIN nm USING (signal);
