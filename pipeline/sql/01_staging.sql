-- 01. 적재: 원본 CSV → 타입이 정해진 스테이징 테이블
--
-- 원칙
--  * 쓰는 컬럼만 이름으로 골라 명시적으로 캐스팅한다. SABR 릴리스가 컬럼을 지우거나
--    이름을 바꾸면 여기서 Binder Error로 즉시 실패한다(조용히 0이 되는 것보다 낫다).
--  * nullstr = '' : 빈 칸만 NULL. 1871–75년 리그 코드 'NA'(National Association)가
--    결측으로 바뀌면 안 된다. (pandas 기본값은 'NA'를 NaN으로 바꾸니 주의)
--  * 빈 값(미기록)은 NULL 그대로 둔다. 0으로 바꾸는 판단은 지표 계산 단계에서 한다.
--  * BOM은 DuckDB CSV 리더가 벗겨낸다(Teams.csv·People.csv).

CREATE OR REPLACE TABLE batting AS
SELECT
    playerID,
    yearID::INTEGER  AS yearID,
    stint::INTEGER   AS stint,
    teamID,
    lgID,
    G::INTEGER       AS G,     -- 출전 경기 (WAR: 투수 타격 구분·지명타자 경기 추정)
    AB::INTEGER      AS AB,
    R::INTEGER       AS R,     -- 리그 득점 환경(선형 가중치 보정)에 쓴다
    H::INTEGER       AS H,
    "2B"::INTEGER    AS b2,
    "3B"::INTEGER    AS b3,
    HR::INTEGER      AS HR,
    BB::INTEGER      AS BB,
    IBB::INTEGER     AS IBB,   -- 1955년 이전 미기록. wOBA는 고의사구를 뺀 볼넷(uBB)을 쓴다
    HBP::INTEGER     AS HBP,   -- 1884년 이전 미기록
    SF::INTEGER      AS SF,    -- 1954년 이전 대부분 미기록
    SH::INTEGER      AS SH,
    SO::INTEGER      AS SO,    -- 삼진. 1910년 전 일부 리그 미기록 (분석 contact_rebound)
    SB::INTEGER      AS SB,    -- WAR 주루 성분
    CS::INTEGER      AS CS     -- 도루 실패. 리그마다 기록 시작 시점이 달라 비어 있으면 주루 성분 0
FROM read_csv('{lahman}/Batting.csv', header = true, nullstr = '');

CREATE OR REPLACE TABLE pitching AS
SELECT
    playerID,
    yearID::INTEGER  AS yearID,
    stint::INTEGER   AS stint,
    teamID,
    lgID,
    G::INTEGER       AS G,
    GS::INTEGER      AS GS,    -- WAR 대체 수준(선발/구원 비율)
    CG::INTEGER      AS CG,    -- 완투 (분석 starter_workload)
    SV::INTEGER      AS SV,    -- WAR 구원 레버리지 근사 (Lahman은 1969년 이전도 소급 세이브)
    R::INTEGER       AS R,     -- WAR RA9 판(실점 기준)
    H::INTEGER       AS H,     -- Total Zone: 팀 인플레이 타구 = 아웃 − 삼진 + 안타 − 홈런
    ER::INTEGER      AS ER,
    IPouts::INTEGER  AS IPouts,
    HR::INTEGER      AS HR,    -- 1925년 일부(147행) 미기록 → 그 행은 FIP 없음
    BB::INTEGER      AS BB,
    SO::INTEGER      AS SO,
    HBP::INTEGER     AS HBP,
    IBB::INTEGER     AS IBB,   -- 1921년부터 일부 기록
    BFP::INTEGER     AS BFP    -- 상대 타자 수. 1922–25년 일부(156행) 미기록
FROM read_csv('{lahman}/Pitching.csv', header = true, nullstr = '');

CREATE OR REPLACE TABLE teams AS
SELECT
    yearID::INTEGER  AS yearID,
    lgID,
    teamID,
    franchID,
    G::INTEGER       AS G,     -- 팀 경기 수 (규정타석·규정이닝 기준, 앱 leaders.ts와 같은 규칙)
    W::INTEGER       AS W,     -- 분석(팀 승수 · 피타고라스)
    L::INTEGER       AS L,
    R::INTEGER       AS R,     -- 팀 득점·실점 (Teams.csv 공식 팀 합계 — 선수 합계와 27개 연도·리그에서 조금 다르다)
    RA::INTEGER      AS RA,
    BPF::INTEGER     AS BPF,   -- 타자용 3년 구장 계수(100 = 중립). 니그로리그 등은 없음
    PPF::INTEGER     AS PPF    -- 투수용
FROM read_csv('{lahman}/Teams.csv', header = true, nullstr = '');

-- ---------------------------------------------------------------- 분석용 (analyses/)
-- 인물: 이름은 넣지 않는다 — 파생 CSV에 문자열(쉼표 가능)을 쓰지 않는 원칙. 이름은 앱이 People.csv에서 찾는다
CREATE OR REPLACE TABLE people AS
SELECT
    playerID,
    birthYear::INTEGER  AS birthYear,
    birthMonth::INTEGER AS birthMonth,
    birthDay::INTEGER   AS birthDay,
    bats,                       -- L·R·B(스위치)
    TRY_CAST(debut AS DATE)     AS debut,
    TRY_CAST(finalGame AS DATE) AS finalGame
FROM read_csv('{lahman}/People.csv', header = true, nullstr = '', all_varchar = true);

-- 시즌 나이: bbref 기준 그해 6월 30일 현재 만 나이 (앱 src/lib/age.ts 와 같은 규칙).
-- 생월·생일이 없으면 연도 차이로 어림
CREATE OR REPLACE MACRO season_age(b_year, b_month, b_day, yr) AS
    CASE WHEN b_year IS NULL THEN NULL
         WHEN b_month IS NULL OR b_day IS NULL THEN yr - b_year
         ELSE yr - b_year - CASE WHEN b_month > 6 OR (b_month = 6 AND b_day > 30) THEN 1 ELSE 0 END END;

-- 명예의 전당 투표. 선수 부문만. 한 선수가 여러 해 투표에 오르고 입성은 한 번(inducted)
CREATE OR REPLACE TABLE hall_of_fame AS
SELECT
    playerID,
    yearid::INTEGER  AS yearID,
    votedBy,
    ballots::INTEGER AS ballots,
    needed::INTEGER  AS needed,
    votes::INTEGER   AS votes,
    inducted = 'Y'   AS inducted
FROM read_csv('{lahman}/HallOfFame.csv', header = true, nullstr = '', all_varchar = true)
WHERE category = 'Player';

-- 수상 투표 (MVP · 사이영 · 신인왕). awardID를 짧은 코드로 바꿔 둔다
CREATE OR REPLACE TABLE awards_share AS
SELECT
    CASE awardID WHEN 'Most Valuable Player' THEN 'MVP'
                 WHEN 'Cy Young Award'       THEN 'CYA'
                 WHEN 'Rookie of the Year'   THEN 'ROY' END AS award,
    yearID::INTEGER     AS yearID,
    lgID,                                   -- 사이영 1956–66은 'ML'(양 리그 통합 1명)
    playerID,
    pointsWon::DOUBLE   AS pointsWon,
    pointsMax::DOUBLE   AS pointsMax,
    votesFirst::DOUBLE  AS votesFirst
FROM read_csv('{lahman}/AwardsSharePlayers.csv', header = true, nullstr = '', all_varchar = true);

-- 포스트시즌 (라운드별 행: WS · ALCS · NLDS1 ...)
CREATE OR REPLACE TABLE batting_post AS
SELECT
    yearID::INTEGER AS yearID, round, playerID, teamID, lgID,
    G::INTEGER AS G, AB::INTEGER AS AB, R::INTEGER AS R, H::INTEGER AS H,
    "2B"::INTEGER AS b2, "3B"::INTEGER AS b3, HR::INTEGER AS HR,
    BB::INTEGER AS BB, IBB::INTEGER AS IBB, HBP::INTEGER AS HBP, SF::INTEGER AS SF, SH::INTEGER AS SH,
    SO::INTEGER AS SO
FROM read_csv('{lahman}/BattingPost.csv', header = true, nullstr = '');

CREATE OR REPLACE TABLE pitching_post AS
SELECT
    playerID, yearID::INTEGER AS yearID, round, teamID, lgID,
    G::INTEGER AS G, GS::INTEGER AS GS, IPouts::INTEGER AS IPouts, H::INTEGER AS H,
    ER::INTEGER AS ER, R::INTEGER AS R, HR::INTEGER AS HR, BB::INTEGER AS BB, SO::INTEGER AS SO,
    HBP::INTEGER AS HBP, BFP::INTEGER AS BFP
FROM read_csv('{lahman}/PitchingPost.csv', header = true, nullstr = '');

-- 수비 집계 (Total Zone 근사). 외야는 OF 하나로 합쳐져 있다. 포수 행의 SB·CS·PB는 포수가 허용한 도루·저지·포일
-- InnOuts는 1900–1959년 절반가량 비어 있다 → 출전 비율은 InnOuts가 다 있으면 InnOuts, 아니면 경기 수
CREATE OR REPLACE TABLE fielding AS
SELECT
    playerID,
    yearID::INTEGER  AS yearID,
    stint::INTEGER   AS stint,
    teamID,
    lgID,
    POS,
    G::INTEGER       AS G,
    InnOuts::INTEGER AS InnOuts,
    PO::INTEGER      AS PO,
    A::INTEGER       AS A,
    DP::INTEGER      AS DP,
    SB::INTEGER      AS SB,
    CS::INTEGER      AS CS,
    PB::INTEGER      AS PB
FROM read_csv('{lahman}/Fielding.csv', header = true, nullstr = '');

-- 외야 포지션별 수비 (LF·CF·RF). MLB에서 95% 이상 채워진 건 1954년부터(1920년은 외야 자살의 14%만)
CREATE OR REPLACE TABLE fielding_of AS
SELECT
    playerID,
    yearID::INTEGER  AS yearID,
    teamID,
    lgID,
    POS,
    InnOuts::INTEGER AS InnOuts,   -- 포지션별 수비 이닝 (출전 비율은 경기 수보다 이닝이 훨씬 정확하다)
    PO::INTEGER      AS PO
FROM read_csv('{lahman}/FieldingOFsplit.csv', header = true, nullstr = '');

-- 포지션별 출전 경기 (WAR 포지션 보정). 선수 × 연도 × 팀 단위(stint 없음).
-- Fielding.csv는 외야가 OF 하나로 합쳐져 있어 Appearances를 쓴다: LF·CF·RF가 나뉘고(분할 미상은 1889년 3행뿐)
-- 지명타자 경기(G_dh)가 직접 있다 — NL도 1997년부터 인터리그 원정 DH 경기가 있다
CREATE OR REPLACE TABLE appearances AS
SELECT
    yearID::INTEGER  AS yearID,
    teamID,
    lgID,
    playerID,
    G_all::INTEGER     AS G_all,
    G_defense::INTEGER AS G_defense,
    G_p::INTEGER   AS G_p,
    G_c::INTEGER   AS G_c,
    G_1b::INTEGER  AS G_1b,
    G_2b::INTEGER  AS G_2b,
    G_3b::INTEGER  AS G_3b,
    G_ss::INTEGER  AS G_ss,
    G_lf::INTEGER  AS G_lf,
    G_cf::INTEGER  AS G_cf,
    G_rf::INTEGER  AS G_rf,
    G_of::INTEGER  AS G_of,
    G_dh::INTEGER  AS G_dh
FROM read_csv('{lahman}/Appearances.csv', header = true, nullstr = '');
