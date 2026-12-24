// The server sends times in clinic (India) time, so we show them as written.
const DAYS = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
const MONTHS = [
  'Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun',
  'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec',
];
const INDIA_OFFSET_MS = 5.5 * 60 * 60 * 1000;
const DAY_MS = 24 * 60 * 60 * 1000;

// Today and the next 30 days, as YYYY-MM-DD.
export function bookingDates(): string[] {
  const now = Date.now() + INDIA_OFFSET_MS;
  return Array.from({ length: 31 }, (_, i) =>
    new Date(now + i * DAY_MS).toISOString().slice(0, 10),
  );
}

export function formatDay(value: string): string {
  const date = new Date(`${value.slice(0, 10)}T00:00:00Z`);
  const month = MONTHS[date.getUTCMonth()];
  return `${DAYS[date.getUTCDay()]} ${date.getUTCDate()} ${month}`;
}

export function hourOf(value: string): number {
  return Number(value.slice(11, 13));
}

export function formatTime(value: string): string {
  const hour = hourOf(value);
  const suffix = hour < 12 ? 'AM' : 'PM';
  return `${hour % 12 || 12}:${value.slice(14, 16)} ${suffix}`;
}
