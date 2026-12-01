import { expect, it } from "vitest";
import { calendarContent, parseCalendar } from "@/features/responsibilities/studyCalendar";

it("stages the exact calendar title and UTC times shown in review", () => {
  const body = calendarContent("Botany lab", "2030-01-14T09:00", "2030-01-14T10:30")!;
  expect(parseCalendar(body)).toEqual({ format: "aven-calendar-session-v1", title: "Botany lab",
    start_utc: "2030-01-14T09:00:00Z", end_utc: "2030-01-14T10:30:00Z" });
  expect(calendarContent("Botany lab", "2030-01-14T10:30", "2030-01-14T09:00")).toBeNull();
  expect(parseCalendar("A normal document")).toBeNull();
});

it("refuses to present malformed stored events for approval", () => {
  const valid = JSON.parse(calendarContent("Botany lab", "2030-01-14T09:00", "2030-01-14T10:30")!);
  const invalid = [
    { ...valid, audience: "unexpected" },
    { ...valid, title: "Botany\nlab" },
    { ...valid, start_utc: "2030-02-31T09:00:00Z" },
    { ...valid, start_utc: "2030-01-14T09:00:00+00:00" },
    { ...valid, end_utc: valid.start_utc },
    { ...valid, end_utc: "2030-01-15T10:30:00Z" },
  ];
  for (const payload of invalid) expect(parseCalendar(JSON.stringify(payload))).toBeNull();
});
