import { object, one, text, utc } from "./effectsValidation";

const format = "aven-calendar-session-v1";
const target = "test-aven-study-calendar";
type Session = { format: typeof format; title: string; start_utc: string; end_utc: string };
const titleLength = text(1, 160);
const validTime = (value: unknown) =>
  typeof value === "string" && /^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$/.test(value) && utc(value);
const exactSession = object<Session>({
  format: one(format),
  title: value => typeof value === "string" && titleLength(value) && value === value.trim() &&
    !/[\p{C}\p{Z}]/u.test(value.replaceAll(" ", "")),
  start_utc: validTime,
  end_utc: validTime,
});

export const studyCalendarTarget = target;

function validSession(value: unknown): value is Session {
  if (!exactSession(value)) return false;
  const duration = Date.parse(value.end_utc) - Date.parse(value.start_utc);
  return duration > 0 && duration <= 86_400_000;
}

export function parseCalendar(value: string): Session | null {
  try {
    const session: unknown = JSON.parse(value);
    return validSession(session) ? session : null;
  } catch { return null; }
}

export function calendarContent(title: string, start: string, end: string): string | null {
  const candidate = { format, title, start_utc: start + ":00Z", end_utc: end + ":00Z" };
  return validSession(candidate) ? JSON.stringify(candidate) : null;
}
