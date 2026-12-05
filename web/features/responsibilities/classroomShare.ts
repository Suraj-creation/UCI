import type { ClassroomShare } from "@/lib/classroom-api";

export function parseClassroomShare(content: string): ClassroomShare | null {
  try {
    const value = JSON.parse(content);
    const worksheet = value?.worksheet;
    if (
      value?.format !== "aven-classroom-worksheet-v1" ||
      typeof value.class_name !== "string" ||
      !Number.isSafeInteger(value.roster_revision) ||
      !Array.isArray(value.recipients) ||
      !value.recipients.every((name: unknown) => typeof name === "string") ||
      typeof worksheet?.id !== "string" ||
      !Number.isSafeInteger(worksheet.revision) ||
      typeof worksheet.title !== "string" ||
      typeof worksheet.body !== "string" ||
      typeof worksheet.digest !== "string"
    ) return null;
    return value;
  } catch {
    return null;
  }
}
