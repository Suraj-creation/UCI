import type { SavedDocument } from "@/lib/session-api";

export function validSavedDocument(value: SavedDocument | null | undefined): SavedDocument | null {
  if (!value || typeof value.material_id !== "string" || !/^[A-Za-z0-9_-]{1,128}$/.test(value.material_id)) return null;
  const validPage = Number.isInteger(value.locator) && value.locator >= 1 && value.locator <= 1_000_000;
  const validRevision = Number.isSafeInteger(value.revision) && value.revision > 0;
  return validPage && validRevision && ["focused", "workspace", "minimized"].includes(value.presentation) ? value : null;
}

export function validSavedDocuments(
  values: Record<string, SavedDocument> | undefined,
): Record<string, SavedDocument> {
  return Object.fromEntries(Object.entries(values ?? {}).filter(([id, document]) =>
    document?.material_id === id && validSavedDocument(document) !== null
  ));
}
