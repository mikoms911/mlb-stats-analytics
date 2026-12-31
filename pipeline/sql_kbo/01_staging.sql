-- KBO 01. 적재: data/kbo/*.csv (pipeline/kbo.py 가 MyKBO 원본 + 2000–13 보강 수집본을 Lahman 모양으로 정규화한 것) → 스테이징
--
-- MLB의 sql/01_staging.sql 과 같은 테이블 이름·컬럼을 만든다 → 02–04 단계 SQL을 그대로 쓴다.
-- MLB 쪽과 다른 점
--  * 시즌 수준(Seasons.csv level): full(모든 칸) · core(보강 시즌 2000–13, 리그 전체 선수지만 칸이 빠짐) · partial(일부 선수)
--  * teams 에는 full·core 시즌만 넣는다. 02단계 league_seasons 가 teams 에서 나오므로 partial 시즌(1999년 전)은
--    리그 평균을 만들지 않는다 — 일부 선수로 낸 평균은 오래 뛴 선수만 남은 표본이라 실제 리그 평균이 아니다.
--    core 시즌의 타격 평균은 02b 단계가 지운다(타격 볼넷이 비어 출루율·wOBA를 낼 수 없다). 투구 평균(ERA·FIP 상수)은 남긴다
--  * 구장 계수(BPF·PPF)는 2014년부터 있다(kbo_splits.py park_factors). 그 전은 02단계 park 가 중립(100)으로 보고 parkAdjusted = 0
--  * 분석용 테이블(명예의 전당·수상·포스트시즌·수비·출전 포지션)은 없다 — KBO는 사용자 지표·분석을 돌리지 않는다

CREATE OR REPLACE TABLE kbo_seasons AS
SELECT yearID::INTEGER AS yearID, level, complete = '1' AS complete, core = '1' AS core,
       teams::INTEGER AS teams, TRY_CAST(teamGames AS INTEGER) AS teamGames
FROM read_csv('{lahman}/Seasons.csv', header = true, nullstr = '', all_varchar = true);

CREATE OR REPLACE TABLE batting AS
SELECT
    playerID,
    yearID::INTEGER  AS yearID,
    stint::INTEGER   AS stint,
    teamID,
    lgID,
    G::INTEGER       AS G,
    AB::INTEGER      AS AB,
    R::INTEGER       AS R,
    H::INTEGER       AS H,
    "2B"::INTEGER    AS b2,
    "3B"::INTEGER    AS b3,
    HR::INTEGER      AS HR,
    BB::INTEGER      AS BB,    -- 보강 행(2002–13 수집본)은 빈 칸
    IBB::INTEGER     AS IBB,   -- 옛 시즌 빈 칸(미기록)
    HBP::INTEGER     AS HBP,
    SF::INTEGER      AS SF,    -- 옛 시즌 빈 칸(미기록)
    SH::INTEGER      AS SH,
    SO::INTEGER      AS SO,
    SB::INTEGER      AS SB,
    CS::INTEGER      AS CS
FROM read_csv('{lahman}/Batting.csv', header = true, nullstr = '', all_varchar = true);

CREATE OR REPLACE TABLE pitching AS
SELECT
    playerID,
    yearID::INTEGER  AS yearID,
    stint::INTEGER   AS stint,
    teamID,
    lgID,
    G::INTEGER       AS G,
    GS::INTEGER      AS GS,    -- 보강 행은 빈 칸
    CG::INTEGER      AS CG,
    SV::INTEGER      AS SV,
    R::INTEGER       AS R,
    H::INTEGER       AS H,
    ER::INTEGER      AS ER,
    IPouts::INTEGER  AS IPouts,
    HR::INTEGER      AS HR,
    BB::INTEGER      AS BB,
    SO::INTEGER      AS SO,
    HBP::INTEGER     AS HBP,
    IBB::INTEGER     AS IBB,
    BFP::INTEGER     AS BFP
FROM read_csv('{lahman}/Pitching.csv', header = true, nullstr = '', all_varchar = true);

CREATE OR REPLACE TABLE teams AS
SELECT
    yearID::INTEGER  AS yearID,
    lgID,
    teamID,
    franchID,
    G::INTEGER       AS G,     -- core 시즌은 공식 역대 구단성적의 팀당 경기 수
    W::INTEGER       AS W,     -- core 시즌은 빈 칸(수집본이 이적 선수를 한 팀에 몰아 실어 팀 승패를 낼 수 없다)
    L::INTEGER       AS L,
    R::INTEGER       AS R,
    RA::INTEGER      AS RA,
    BPF::INTEGER     AS BPF,
    PPF::INTEGER     AS PPF
FROM read_csv('{lahman}/Teams.csv', header = true, nullstr = '', all_varchar = true)
WHERE yearID::INTEGER IN (SELECT yearID FROM kbo_seasons WHERE core);

CREATE OR REPLACE TABLE people AS
SELECT
    playerID,
    TRY_CAST(birthYear AS INTEGER)  AS birthYear,
    TRY_CAST(birthMonth AS INTEGER) AS birthMonth,
    TRY_CAST(birthDay AS INTEGER)   AS birthDay
FROM read_csv('{lahman}/People.csv', header = true, nullstr = '', all_varchar = true);
