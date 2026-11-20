/** Recovery ownership comes only from a resolved server authentication status. */
export const RECOVERY_PRINCIPAL_CHANGED = "deeptutor:recovery-principal-changed";
export type RecoveryPrincipalResolution = "confirmed" | "unavailable";
type RecoveryPrincipalSnapshot = Readonly<{
  principal: string | null;
  resolution: RecoveryPrincipalResolution;
}>;
let snapshot: RecoveryPrincipalSnapshot = { principal: null, resolution: "confirmed" };

export function recoveryPrincipal(): string | null {
  return snapshot.principal;
}

export function recoveryPrincipalSnapshot(): RecoveryPrincipalSnapshot {
  return snapshot;
}

export function updateRecoveryPrincipal(status: {
  enabled: boolean; authenticated: boolean; user_id?: string;
} | null, nextResolution: RecoveryPrincipalResolution = "confirmed"): void {
  const next = status?.enabled === false ? "single-user"
    : status?.enabled === true && status.authenticated === true &&
      typeof status.user_id === "string" && status.user_id.trim()
      ? "user:" + status.user_id : null;
  if (next === snapshot.principal && nextResolution === snapshot.resolution) return;
  snapshot = { principal: next, resolution: nextResolution };
  if (typeof window !== "undefined")
    window.dispatchEvent(new CustomEvent(RECOVERY_PRINCIPAL_CHANGED, { detail: nextResolution }));
}
