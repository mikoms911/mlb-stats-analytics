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
    R::INTEGER       AS R,     -- WAR RA9 판(실점 기준)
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
    G::INTEGER       AS G,     -- 팀 경기 수 (규정타석·규정이닝 기준, 앱 leaders.ts와 같은 규칙)
    BPF::INTEGER     AS BPF,   -- 타자용 3년 구장 계수(100 = 중립). 니그로리그 등은 없음
    PPF::INTEGER     AS PPF    -- 투수용
FROM read_csv('{lahman}/Teams.csv', header = true, nullstr = '');

-- 수비 출전 (WAR 포지션 보정). 외야는 OF 하나로 합쳐져 있다(LF·CF·RF 구분 없음).
-- PH·PR(대타·대주자)은 1917–48 니그로리그 일부에만 있는 행이다
CREATE OR REPLACE TABLE fielding AS
SELECT
    playerID,
    yearID::INTEGER  AS yearID,
    stint::INTEGER   AS stint,
    lgID,
    POS,
    G::INTEGER       AS G
FROM read_csv('{lahman}/Fielding.csv', header = true, nullstr = '');
