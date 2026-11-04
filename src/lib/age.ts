// 생년월일·나이 계산.
// Lahman 날짜는 "YYYY-MM-DD"(완전) 또는 "YYYY"(옛 선수 — 월·일 미기록) 두 형태다.

export interface PartialDate {
  year: number;
  month: number | null;
  day: number | null;
}

interface FullDate {
  year: number;
  month: number;
  day: number;
}

export function parseLahmanDate(text: string | null): PartialDate | null {
  if (!text) return null;
  const m = text.match(/^(\d{4})(?:-(\d{2})-(\d{2}))?$/);
  if (!m) return null;
  return { year: Number(m[1]), month: m[2] ? Number(m[2]) : null, day: m[3] ? Number(m[3]) : null };
}

function isFull(d: PartialDate): d is FullDate {
  return d.month !== null && d.day !== null;
}

const DAY_MS = 86_400_000;
// Date.UTC 는 2월 29일을 평년에 넣으면 3월 1일로 넘겨준다 → 윤일생의 평년 생일은 3월 1일로 본다.
const utc = (year: number, month: number, day: number) => Date.UTC(year, month - 1, day);

/** baseball-reference 방식 나이: 마지막 생일까지의 만 나이 + 그 뒤로 지난 일수 (예: 53세 192일). */
export function exactAge(birth: FullDate, on: FullDate): { years: number; days: number } {
  const onTime = utc(on.year, on.month, on.day);
  let years = on.year - birth.year;
  if (utc(on.year, birth.month, birth.day) > onTime) years -= 1;
  const lastBirthday = utc(birth.year + years, birth.month, birth.day);
  return { years, days: Math.round((onTime - lastBirthday) / DAY_MS) };
}

/**
 * 시즌 나이 — baseball-reference 기준인 "그해 6월 30일 현재 만 나이".
 * 월·일이 기록되지 않은 옛 선수는 연도 차이로 어림한다.
 */
export function seasonAge(birthDate: string | null, season: number): number | null {
  const birth = parseLahmanDate(birthDate);
  if (!birth) return null;
  if (!isFull(birth)) return season - birth.year;
  return exactAge(birth, { year: season, month: 6, day: 30 }).years;
}

// 사망 기록이 없는데 이 나이를 넘으면 "생존"이 아니라 "사망일 미기록"일 가능성이 높아 나이를 표시하지 않는다.
const MAX_PLAUSIBLE_LIVING_AGE = 100;

/**
 * 인물 정보용 나이 문구.
 * - 사망: "향년 53세 192일" (사망일 기준)
 * - 생존: "만 34세 75일" (오늘 기준)
 * - 월·일 미상이면 "약 N세", 계산할 수 없거나 신뢰할 수 없으면 null
 */
export function describeAge(birthDate: string | null, deathDate: string | null, today: Date): string | null {
  const birth = parseLahmanDate(birthDate);
  if (!birth) return null;

  const death = parseLahmanDate(deathDate);
  if (death) {
    if (isFull(birth) && isFull(death)) {
      const { years, days } = exactAge(birth, death);
      return `향년 ${years}세 ${days}일`;
    }
    return `향년 약 ${death.year - birth.year}세`;
  }

  const now: FullDate = { year: today.getFullYear(), month: today.getMonth() + 1, day: today.getDate() };
  if (isFull(birth)) {
    const { years, days } = exactAge(birth, now);
    return years >= MAX_PLAUSIBLE_LIVING_AGE ? null : `만 ${years}세 ${days}일`;
  }
  const approx = now.year - birth.year;
  return approx >= MAX_PLAUSIBLE_LIVING_AGE ? null : `약 ${approx}세`;
}
