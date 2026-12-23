-- NPB 01. 적재: data/npb/*.csv (pipeline/npb.py 가 일본어 위키백과 선수 문서를 Lahman 모양으로 정규화한 것) → 스테이징
--
-- MLB의 sql/01_staging.sql 과 같은 테이블 이름·컬럼을 만든다 → 02–04 단계 SQL을 그대로 쓴다. MLB 쪽과 다른 점
--  * teams 에는 full·core 시즌만 넣는다. 02단계 league_seasons 가 teams 에서 나오므로 덜 모인 시즌(partial)은 리그 평균을 만들지 않는다
--  * 투수의 타격은 원문에 대개 없다. 리그 타격 평균(OPS+)은 어차피 투수의 타격을 빼고 내므로 영향이 없고,
--    wOBA 가중치·리그 득점/타석은 투수를 포함해 재는 값이라 센트럴리그·1974년까지의 퍼시픽리그에서 타자 쪽으로 조금 치우친다
--  * 구장 계수(BPF·PPF)가 없다 → 02단계 park 가 중립(100)으로 보고 parkAdjusted = 0
--  * 1936–38년은 봄·가을 시즌이 따로였지만 리그 평균은 한 해로 묶어 낸다

CREATE OR REPLACE TABLE npb_seasons AS
SELECT yearID::INTEGER AS yearID, level, level IN ('full', 'core') AS core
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
    BB::INTEGER      AS BB,
    IBB::INTEGER     AS IBB,   -- 1954년까지 빈 칸(미기록)
    HBP::INTEGER     AS HBP,
    SF::INTEGER      AS SF,    -- 1953년까지 빈 칸(미기록)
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
    GS::INTEGER      AS GS,
    CG::INTEGER      AS CG,
    SV::INTEGER      AS SV,    -- 1973년까지 빈 칸(미기록)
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
    G::INTEGER       AS G,     -- 1936년은 선발 투수 수
    W::INTEGER       AS W,
    L::INTEGER       AS L,
    R::INTEGER       AS R,
    RA::INTEGER      AS RA,
    BPF::INTEGER     AS BPF,
    PPF::INTEGER     AS PPF
FROM read_csv('{lahman}/Teams.csv', header = true, nullstr = '', all_varchar = true)
WHERE yearID::INTEGER IN (SELECT yearID FROM npb_seasons WHERE core);

CREATE OR REPLACE TABLE people AS
SELECT
    playerID,
    TRY_CAST(birthYear AS INTEGER)  AS birthYear,
    TRY_CAST(birthMonth AS INTEGER) AS birthMonth,
    TRY_CAST(birthDay AS INTEGER)   AS birthDay
FROM read_csv('{lahman}/People.csv', header = true, nullstr = '', all_varchar = true);
