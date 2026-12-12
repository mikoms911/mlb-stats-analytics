-- 06. Total Zone 근사 — 시즌 수비 집계(Lahman)로 만드는 수비 득점
--
-- 원래 Total Zone(Sean Smith)은 타구 위치가 담긴 플레이별 기록(Retrosheet)을 쓴다. 여기서는
-- 시즌 집계만으로 "평균 수비수였다면 처리했을 플레이"를 추정하고 실제와의 차이를 득점으로 바꾼다.
-- 2016년 이후는 Savant FRV(실측)가 있어 WAR에는 2016년 이전에만 이 값을 쓴다.
--
--   기회   = 팀 인플레이 타구 = 아웃 − 삼진 + 안타 − 홈런
--   플레이 = 2B·3B·SS: 보살 + 병살 / 1B: 보살 / 외야: 자살 / 포수: 도루저지·포일
--            (보살만·보살+자살·보살+0.5자살·보살+병살을 FRV와 대조해 '보살+병살'이 가장 잘 맞았다)
--   기대   = 리그 처리율 × 팀 기회 × 팀 땅볼 성향 보정^0.5 × 선수 출전 비율
--            땅볼 성향 g = 내야 보살 / (내야 보살 + 외야 자살). 투수진 성향이지 수비 실력이 아니라서 보정한다.
--            강도 0 / 0.5 / 1을 FRV와 대조해 0.5 (1은 오히려 내야 상관이 떨어졌다)
--   외야   = 합쳐진 OF 자살을 쓰되, 중견수가 위치 때문에 더 많이 잡는 효과를 뺀다:
--            팀 기대 외야 자살 × 포지션별 자살 몫(LF·CF·RF) × 그 포지션 출전 비율(Appearances 경기 수)
--            포지션별 몫은 외야 분할 기록이 95% 이상 있는 연도·리그(MLB 1954~)는 그 해 값,
--            그 전은 주 포지션 선수들로 추정한 연대별 값(아래 primary_weights)
--   득점   = (플레이 − 기대) × 득점 환산 계수
--            계수는 2016–2025년 같은 선수-시즌의 Savant FRV에 대한 회귀 기울기로 정했다(아래 tz_slope).
--            시즌 집계 기반 추정은 기회 편차 잡음이 커서 기울기가 이론값(플레이당 약 0.75점)보다 훨씬 작다 —
--            신뢰도만큼 0 쪽으로 줄이는 효과가 있어 그대로 쓴다
--
-- 단위: 선수 × 연도 × 팀 (Appearances가 팀 단위). WAR은 시즌 합을 타석 비율로 팀별 행에 나눈다.
--
--   통산   = 위 계수는 '한 시즌'의 신뢰도만큼 줄인 값이다. 여러 시즌을 합치면 기회 편차 잡음이 서로 상쇄돼
--            신뢰도가 오르므로, 통산에서는 시즌 축소를 그대로 더하면 과하게 줄어든다(명수비수·최악 수비수가 0 쪽으로 몰림).
--            → 통산 배율 m = (1 + k) × X / (X + k × x1)   (X = 그 성분의 통산 수비 아웃, x1 = 규정 시즌 중앙값)
--              신뢰도를 X / (X + k·x1) 꼴로 두고 시즌(X = x1)일 때 1이 되게 맞춘 것. 통산이 길수록 1 + k에 다가가고,
--              한 시즌에 못 미치는 짧은 통산은 1보다 작아진다(교체 출전 위주 시즌까지 시즌 계수를 받은 몫을 되돌림)
--            k는 2016–2025 Savant FRV에서 선수별 여러 시즌 합(TZ 합 ↔ FRV 합)에 맞춰 정했다(아래 tz_slope)
--            통산 범위에서만 쓴다 → 통산 WAR ≠ 시즌 WAR의 합
--   시즌   = 같은 꼴의 m을 시즌 수비 아웃 X로도 쓴다(season_k, 값은 통산과 따로). 계수는 규정 시즌(1,500아웃+) 기준이라
--            그대로 두면 교체 출전 위주 시즌을 과하게 쳐 준다 — 2016–25 비포수 1,500아웃 미만 시즌에서
--            FRV ↔ TZ 기울기가 0.59(값이 1.7배 부풀어 있음)였다

-- 득점 환산 계수: 2016–2025, 한 포지션만 뛴 1,500아웃(약 500이닝)+ 선수-시즌에서 Savant FRV에 대한 회귀 기울기.
-- 괄호는 그때의 상관. 포수는 FRV의 throwing_runs / blocking_runs 성분과 대조했다(FRV 총합은 프레이밍 포함이라 못 씀)
--   OF 0.157 (0.42) · 3B 0.135 (0.55) · SS 0.111 (0.34) · 2B 0.095 (0.37) · 1B 0.034 (0.08 — 거의 잡음)
--   C_arm 0.457 (0.83) · C_block 0.304 (0.48)
--
-- 통산 배율 상수 (career_k, season_outs) — 2016–2025, 한 포지션 90%+ 선수-시즌을 선수별로 합쳐
-- FRV 합 ≈ runs_per_play × m(X) × TZ 플레이 차 합 이 되도록 k를 가중 최소제곱(가중치 1/X)으로 맞췄다.
-- season_outs = 그 성분의 1,500아웃+ 시즌 수비 아웃 중앙값. 괄호는 선수 단위 부트스트랩 10–90%
--   2B·3B·SS·OF: 공통 k = 1.2 (0.86~1.52). 포지션별로 따로 맞추면 2B·SS는 표본(선수 100명 안팎)이 작아
--                 0.1~5로 흔들려 묶었다. 10시즌이면 약 2.0배, 상한 2.2배
--   C_arm 0.16 (0.10~0.28): 도루저지는 시도마다 직접 세는 기록이라 시즌 단위로도 이미 믿을 만하다 → 통산 배율 약 1.15
--   C_block 1.36 (0.61~2.13)
--   1B 0: FRV와 상관이 0.1 안팎이라 늘어날 신호가 없다 → 배율 1 (시즌 값 그대로)
-- 2016–25 범위라 10시즌을 넘는 통산은 모형으로 늘려 본 값이다
--
-- 시즌 배율 상수 (season_k) — 2016–25 비포수 선수-시즌(출전량 제한 없음)에서 FRV ↔ TZ 기울기가
-- 1,500아웃 미만 · 이상 · 전체 모두 1에 가깝게 되는 값을 골랐다
--   k     0      0.2    0.35   0.5    0.8    1.2
--   <1500 0.59   0.84   0.94   1.03   1.13   1.22    (1.2를 그대로 쓰면 짧은 시즌을 너무 줄인다)
--   1500+ 0.99   1.03   1.03   1.03   1.02   1.02
--   MSE는 18.17~18.26으로 거의 같다 — 순서(상관)는 안 바뀌고 눈금만 맞추는 보정이다
--   통산 k(1.2)와 다른 이유: 통산 k는 여러 시즌 합에서 잡음이 상쇄되는 정도까지 담고, 시즌 k는 한 시즌 안의 출전량 차이만 본다.
--   TZ 잡음이 '독립 잡음 + 신호' 꼴을 정확히 따르지 않아 한 k로 둘 다 맞출 수 없었다
--   2B·3B·SS·OF: 0.5 · 포수: 0 (시즌 안에서 출전량별 기울기가 0.84 · 1.03 · 0.98 · 1.03으로 평평) · 1B: 0 (신호 없음)
CREATE OR REPLACE TABLE tz_slope AS
SELECT * FROM (VALUES
    ('1B',      0.034, 0.0,  0.0, 3150),
    ('2B',      0.095, 1.2,  0.5, 3267),
    ('3B',      0.135, 1.2,  0.5, 3266),
    ('SS',      0.111, 1.2,  0.5, 3496),
    ('OF',      0.157, 1.2,  0.5, 2758),
    ('C_arm',   0.457, 0.16, 0.0, 2298),
    ('C_block', 0.304, 1.36, 0.0, 2298)
) AS t(component, runs_per_play, career_k, season_k, season_outs);

CREATE OR REPLACE TABLE total_zone_parts AS
WITH team_bip AS (
    SELECT yearID, teamID, SUM(IPouts - SO + H - HR)::DOUBLE AS bip
    FROM pitching GROUP BY ALL
), team_lg AS (
    SELECT DISTINCT yearID, teamID, lgID FROM fielding
    SEMI JOIN league_seasons USING (yearID, lgID)
), lg_bip AS (
    SELECT yearID, lgID, SUM(bip) AS bip FROM team_bip JOIN team_lg USING (yearID, teamID) GROUP BY ALL
),
-- 팀 땅볼 성향
tg AS (
    SELECT yearID, teamID, lgID,
        SUM(A) FILTER (WHERE POS IN ('2B', '3B', 'SS'))::DOUBLE
          / NULLIF(SUM(A) FILTER (WHERE POS IN ('2B', '3B', 'SS')) + SUM(PO) FILTER (WHERE POS = 'OF'), 0) AS g
    FROM fielding SEMI JOIN team_lg USING (yearID, teamID, lgID)
    GROUP BY ALL
), lgg AS (
    SELECT yearID, lgID, AVG(g) AS g FROM tg GROUP BY ALL
),
-- ---------------------------------------------------------------- 내야 (선수 × 팀 × 포지션)
inf AS (
    SELECT playerID, yearID, teamID, lgID, POS,
        SUM(CASE WHEN POS = '1B' THEN A ELSE A + COALESCE(DP, 0) END) AS plays,
        SUM(G) AS g_pos, SUM(InnOuts) AS inn, BOOL_OR(InnOuts IS NULL) AS inn_missing
    FROM fielding SEMI JOIN team_lg USING (yearID, teamID, lgID)
    WHERE POS IN ('1B', '2B', '3B', 'SS')
    GROUP BY ALL
), inf_share AS (
    SELECT *,
        CASE WHEN BOOL_OR(inn_missing) OVER w THEN g_pos::DOUBLE / SUM(g_pos) OVER w
             ELSE inn::DOUBLE / NULLIF(SUM(inn) OVER w, 0) END AS sh
    FROM inf
    WINDOW w AS (PARTITION BY yearID, teamID, POS)
), inf_rate AS (
    SELECT i.yearID, i.lgID, i.POS, SUM(i.plays) / MAX(b.bip) AS rate
    FROM inf i JOIN lg_bip b USING (yearID, lgID) GROUP BY ALL
), inf_d AS (
    SELECT s.playerID, s.yearID, s.teamID, s.lgID, s.POS AS component,
        s.plays - r.rate * b.bip * POWER(t.g / gg.g, 0.5) * s.sh AS d
    FROM inf_share s
    JOIN inf_rate r USING (yearID, lgID, POS)
    JOIN team_bip b USING (yearID, teamID)
    JOIN tg t USING (yearID, teamID, lgID)
    JOIN lgg gg USING (yearID, lgID)
),
-- ---------------------------------------------------------------- 외야 (선수 × 팀)
of_po AS (
    SELECT playerID, yearID, teamID, lgID, SUM(PO) AS po
    FROM fielding SEMI JOIN team_lg USING (yearID, teamID, lgID)
    WHERE POS = 'OF' GROUP BY ALL
), of_rate AS (
    SELECT o.yearID, o.lgID, SUM(o.po) / MAX(b.bip) AS rate
    FROM of_po o JOIN lg_bip b USING (yearID, lgID) GROUP BY ALL
),
-- 포지션별 자살 몫: 분할 기록이 95% 이상인 연도·리그는 그 해 값, 아니면 MLB 1954–73 평균
split_cov AS (
    SELECT s.yearID, s.lgID, s.pos, s.po_pos, s.po_split, o.po_total
    -- 창 함수가 섞이면 GROUP BY ALL이 창 식까지 묶으려 해 실패한다 → 묶는 컬럼을 적어 준다
    FROM (SELECT yearID, lgID, POS AS pos, SUM(PO)::DOUBLE AS po_pos,
                 SUM(SUM(PO)) OVER (PARTITION BY yearID, lgID)::DOUBLE AS po_split
          FROM fielding_of GROUP BY yearID, lgID, POS) s
    JOIN (SELECT yearID, lgID, SUM(po)::DOUBLE AS po_total FROM of_po GROUP BY ALL) o USING (yearID, lgID)
),
-- 분할 기록이 없는 연도(AL·NL은 1953년까지 아예 없다)의 포지션별 몫:
-- 외야 경기의 90% 이상을 한 포지션에서 뛴 '주 포지션' 선수들의 경기당 자살로 연대 × 득점 환경별로 추정한다.
-- 분할 기록이 있는 1960–2020년에 돌려 보면 실제 몫과 ±0.01 안에서 맞았다.
-- 처음엔 1954–73 평균을 썼는데, 데드볼 시대 좌익수 몫(약 .345)이 현대(약 .29)보다 커서
-- 클라크·셰카드·위트 같은 당시 좌익수들이 통산 TZ 1~3위로 부풀었다
primary_of AS (
    SELECT a.playerID, a.yearID, a.teamID, lg.env,
        CASE WHEN a.G_lf >= 0.9 * (a.G_lf + a.G_cf + a.G_rf) THEN 'LF'
             WHEN a.G_cf >= 0.9 * (a.G_lf + a.G_cf + a.G_rf) THEN 'CF'
             WHEN a.G_rf >= 0.9 * (a.G_lf + a.G_cf + a.G_rf) THEN 'RF' END AS pos,
        a.G_lf + a.G_cf + a.G_rf AS g
    FROM appearances a JOIN league_group lg USING (yearID, lgID)
    WHERE a.G_lf + a.G_cf + a.G_rf >= 20
), primary_rate AS (
    SELECT p.yearID // 10 * 10 AS decade, p.env, p.pos, SUM(o.po)::DOUBLE / SUM(p.g) AS po_per_g
    FROM primary_of p JOIN of_po o USING (playerID, yearID, teamID)
    WHERE p.pos IS NOT NULL
    GROUP BY ALL
), primary_weights AS (
    SELECT decade, env, pos, po_per_g / SUM(po_per_g) OVER (PARTITION BY decade, env) AS w
    FROM primary_rate
), weights AS (
    SELECT tl.yearID, tl.lgID, pw.pos,
        CASE WHEN sc.po_split >= 0.95 * sc.po_total THEN sc.po_pos / sc.po_split ELSE pw.w END AS w
    FROM (SELECT DISTINCT t.yearID, t.lgID, lg.env FROM team_lg t JOIN league_group lg USING (yearID, lgID)) tl
    JOIN primary_weights pw ON pw.decade = tl.yearID // 10 * 10 AND pw.env = tl.env
    LEFT JOIN split_cov sc ON sc.yearID = tl.yearID AND sc.lgID = tl.lgID AND sc.pos = pw.pos
), split_ok AS (
    SELECT DISTINCT yearID, lgID FROM split_cov WHERE po_split >= 0.95 * po_total
), app_of AS (
    -- 팀 안에서의 포지션별 출전 비율.
    -- 분할 기록이 완전한 연도·리그(MLB 1954~)는 포지션별 수비 이닝, 그 전은 Appearances 경기 수.
    -- 처음엔 전 기간 경기 수로 했다가 FRV 대비 외야 상관이 0.25로 떨어졌다 — 경기 수는 대수비·부분 출전을
    -- 한 경기로 쳐서 출전량을 크게 틀리게 잡는다. 이닝으로 바꾸고 회복했다
    SELECT f.playerID, f.yearID, f.teamID, f.POS AS pos,
        SUM(f.InnOuts)::DOUBLE / NULLIF(SUM(SUM(f.InnOuts)) OVER (PARTITION BY f.yearID, f.teamID, f.POS), 0) AS sh
    FROM fielding_of f SEMI JOIN split_ok USING (yearID, lgID)
    GROUP BY f.playerID, f.yearID, f.teamID, f.POS
    UNION ALL
    SELECT a.playerID, a.yearID, a.teamID, p.pos,
        p.g::DOUBLE / NULLIF(SUM(p.g) OVER (PARTITION BY a.yearID, a.teamID, p.pos), 0) AS sh
    FROM appearances a
    CROSS JOIN LATERAL (VALUES ('LF', COALESCE(a.G_lf, 0)), ('CF', COALESCE(a.G_cf, 0)), ('RF', COALESCE(a.G_rf, 0))) AS p(pos, g)
    WHERE p.g > 0 AND NOT EXISTS (SELECT 1 FROM split_ok s WHERE s.yearID = a.yearID AND s.lgID = a.lgID)
), of_exp AS (
    SELECT ap.playerID, ap.yearID, ap.teamID,
        SUM(r.rate * b.bip * POWER((1 - t.g) / (1 - gg.g), 0.5) * w.w * ap.sh) AS expected
    FROM app_of ap
    JOIN team_lg tl USING (yearID, teamID)
    JOIN of_rate r ON r.yearID = ap.yearID AND r.lgID = tl.lgID
    JOIN weights w ON w.yearID = ap.yearID AND w.lgID = tl.lgID AND w.pos = ap.pos
    JOIN team_bip b ON b.yearID = ap.yearID AND b.teamID = ap.teamID
    JOIN tg t ON t.yearID = ap.yearID AND t.teamID = ap.teamID
    JOIN lgg gg ON gg.yearID = ap.yearID AND gg.lgID = tl.lgID
    GROUP BY ALL
), of_d AS (
    -- 기대 자살을 못 구한 행(포지션 몫·출전 비율이 없음)은 d를 NULL로 둔다 → 아래 WHERE d IS NOT NULL에서 빠진다.
    -- 예전엔 COALESCE(expected, 0)이라 자살 전부가 수비 플러스로 들어갔다(1905–07 니그로리그 36행, 최대 +41플레이)
    SELECT o.playerID, o.yearID, o.teamID, o.lgID, 'OF' AS component, o.po - e.expected AS d
    FROM of_po o LEFT JOIN of_exp e USING (playerID, yearID, teamID)
),
-- ---------------------------------------------------------------- 포수 (도루저지·포일)
cat AS (
    SELECT playerID, yearID, teamID, lgID, SUM(SB) AS sb, SUM(CS) AS cs, SUM(PB) AS pb,
           SUM(COALESCE(InnOuts, G * 27))::DOUBLE AS expo
    FROM fielding SEMI JOIN team_lg USING (yearID, teamID, lgID)
    WHERE POS = 'C' GROUP BY ALL
), cat_lg AS (
    SELECT yearID, lgID,
        SUM(cs) FILTER (WHERE sb IS NOT NULL AND cs IS NOT NULL)::DOUBLE
          / NULLIF(SUM(sb + cs) FILTER (WHERE sb IS NOT NULL AND cs IS NOT NULL), 0) AS cs_rate,
        SUM(pb) FILTER (WHERE pb IS NOT NULL) / NULLIF(SUM(expo) FILTER (WHERE pb IS NOT NULL), 0) AS pb_rate
    FROM cat GROUP BY ALL
), cat_d AS (
    SELECT c.playerID, c.yearID, c.teamID, c.lgID, 'C_arm' AS component, c.cs - l.cs_rate * (c.sb + c.cs) AS d
    FROM cat c JOIN cat_lg l USING (yearID, lgID) WHERE c.sb IS NOT NULL AND c.cs IS NOT NULL
    UNION ALL
    SELECT c.playerID, c.yearID, c.teamID, c.lgID, 'C_block', -(c.pb - l.pb_rate * c.expo)
    FROM cat c JOIN cat_lg l USING (yearID, lgID) WHERE c.pb IS NOT NULL
)
SELECT * FROM inf_d UNION ALL SELECT * FROM of_d UNION ALL SELECT * FROM cat_d;

-- 선수 × 연도 × 성분 시즌 배율과 수비 아웃 (팀을 합친 시즌 단위)
-- X = 그 성분 포지션의 수비 아웃(이닝 미기록 시대는 경기 × 27 — 교체 출전이 많으면 X가 부풀어 배율이 약간 커진다)
-- 배율 m(X, k) = (1 + k) · X / (X + k · season_outs), k = 0이면 1. 수비 아웃 0인 대수비는 0
CREATE OR REPLACE TABLE total_zone_season AS
WITH yrs AS (
    SELECT DISTINCT playerID, yearID, component,
        CASE WHEN component LIKE 'C_%' THEN 'C' ELSE component END AS pos
    FROM total_zone_parts WHERE d IS NOT NULL
), outs AS (
    -- 플레이 차(total_zone_parts)와 같은 행 범위로 센다: league_seasons에 든 리그만(team_lg와 같은 필터).
    -- 빼면 같은 해 1~3팀 규모 리그에서도 뛴 선수는 TZ 표본에 없는 아웃까지 X에 들어가 배율이 부푼다
    SELECT playerID, yearID, POS AS pos, SUM(COALESCE(InnOuts, G * 27))::DOUBLE AS x
    FROM fielding SEMI JOIN league_seasons USING (yearID, lgID)
    WHERE POS IN ('1B', '2B', '3B', 'SS', 'OF', 'C') GROUP BY ALL
)
SELECT y.playerID, y.yearID, y.component, o.x AS season_outs_player,
    CASE WHEN s.season_k = 0 THEN 1.0
         ELSE (1 + s.season_k) * o.x / (o.x + s.season_k * s.season_outs) END AS season_mult
FROM yrs y
JOIN outs o USING (playerID, yearID, pos)
JOIN tz_slope s USING (component);

-- 선수 × 성분 통산 배율 (WAR에서 TZ를 쓰는 범위만 센다 — fld_source.frv_from 전. Savant가 있으면 2016년 전,
-- 없으면(공개판) 전 기간. fld_source는 run.py가 외부 데이터 적재 후 만든다)
CREATE OR REPLACE TABLE total_zone_career AS
SELECT t.playerID, t.component, SUM(t.season_outs_player) AS career_outs,
    CASE WHEN MAX(s.career_k) = 0 THEN 1.0
         ELSE (1 + MAX(s.career_k)) * SUM(t.season_outs_player)
              / (SUM(t.season_outs_player) + MAX(s.career_k) * MAX(s.season_outs)) END AS career_mult
FROM total_zone_season t
JOIN tz_slope s USING (component)
WHERE t.yearID < (SELECT frv_from FROM fld_source)
GROUP BY ALL;

-- 선수 × 연도 수비 득점 (WAR 입력)
--   tz_runs        시즌 축소 × 시즌 배율 (기록표·시즌 리더보드)
--   tz_runs_career 통산 축소 — 그 시즌 몫(플레이 차 × 계수)에 선수의 통산 배율을 곱한 값. 통산 범위에서 합칠 때만 쓴다
--                  (시즌 배율 대신 통산 배율 — 둘을 곱하면 출전량 보정이 두 번 들어간다)
-- 배율 행이 없을 때 1배로 메우지 않는다(COALESCE 금지) — 스키마가 바뀌어 조인이 깨지면 축소 없는 값이 조용히 들어간다.
-- 누락은 war_batting.json 검사가 잡는다. 통산 배율은 TZ를 쓰는 범위(frv_from 전)에만 있으므로 그 뒤는 NULL(WAR은 FRV를 쓴다)
CREATE OR REPLACE TABLE total_zone AS
SELECT p.playerID, p.yearID,
    SUM(p.d * s.runs_per_play * ts.season_mult) AS tz_runs,
    SUM(p.d * s.runs_per_play * c.career_mult)  AS tz_runs_career
FROM total_zone_parts p
JOIN tz_slope s USING (component)
LEFT JOIN total_zone_season ts USING (playerID, yearID, component)
LEFT JOIN total_zone_career c USING (playerID, component)
WHERE p.d IS NOT NULL
GROUP BY ALL;
