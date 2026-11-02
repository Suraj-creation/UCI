import type { ExplanationCoordinator } from "@/features/chat/model/explanation";
import { ExplanationFailure } from "@/lib/explanation-errors";
export type ExplanationPolicy = { explainer?: boolean; quiet?: boolean; interactive?: boolean; generation?: boolean;
  strict_narration?: boolean; explanation_narration?: boolean; atomic_retirement?: boolean;
  guarded_admission?: boolean; checkpoint_cas?: boolean };
export function quietPolicyEnabled(policy: ExplanationPolicy) {
  return policy.explainer === true && policy.quiet === true && policy.generation === true && policy.strict_narration === true
    && policy.explanation_narration === true && policy.atomic_retirement === true && policy.guarded_admission === true && policy.checkpoint_cas === true;
}
export function audioPolicyEnabled(policy: ExplanationPolicy, mode: "quiet" | "interactive") {
  return mode === "quiet" ? quietPolicyEnabled(policy)
    : policy.interactive === true && quietPolicyEnabled({ ...policy, quiet: true });
}
/** Foreground bound: next 2s poll plus a 2s request deadline. Never grants resume. */
export function createExplanationPolicyMonitor(options: { coordinator: ExplanationCoordinator;
  fetchPolicy(options: { fresh: true; signal: AbortSignal }): Promise<ExplanationPolicy> }) {
  const { coordinator } = options;
  let disposed = false;
  const requests = new Set<AbortController>();
  const captures = new Set<{ revoke(): void }>();
  let background: { controller: AbortController; owners: Set<{ revoke(): void }> } | null = null;
  const revokeCaptures = (owned = [...captures]) => {
    for (const capture of owned) {
      if (!captures.delete(capture)) continue;
      try { capture.revoke(); } catch { /* Policy revocation must still fence teaching. */ }
    }
  };
  async function authorize(signal: AbortSignal): Promise<boolean> {
    if (disposed || signal.aborted) return false;
    const epoch = coordinator.getSnapshot().epoch;
    const mode = coordinator.getSnapshot().experience?.mode;
    const captureOwners = [...captures];
    const controller = new AbortController(); requests.add(controller);
    let timer: ReturnType<typeof setTimeout> | undefined;
    const abort = () => controller.abort(); signal.addEventListener("abort", abort, { once: true });
    try {
      const result = await Promise.race([
        options.fetchPolicy({ fresh: true, signal: controller.signal }),
        new Promise<never>((_, reject) => {
          const cancel = () => reject(new DOMException("Policy check aborted", "AbortError"));
          controller.signal.addEventListener("abort", cancel, { once: true });
          timer = setTimeout(() => controller.abort(), 2000);
        }),
      ]);
      if (disposed || signal.aborted || controller.signal.aborted) return false;
      const enabled = audioPolicyEnabled(result, mode ?? "quiet");
      if (!enabled) revokeCaptures(captureOwners);
      if (coordinator.getSnapshot().epoch !== epoch) return false;
      if (!enabled) coordinator.dispatch({ type: "POLICY_CHANGED", enabled: false });
      return enabled;
    } catch {
      if (disposed || signal.aborted) return false;
      revokeCaptures(captureOwners);
      if (coordinator.getSnapshot().epoch !== epoch) return false;
      // Unknown access stops all work but preserves an explicit, freshly checked Retry.
      // Only an affirmative server denial disables the feature itself.
      coordinator.dispatch({ type: "POLICY_UNAVAILABLE" });
      throw new ExplanationFailure("policy_unavailable");
    } finally {
      if (timer) clearTimeout(timer);
      signal.removeEventListener("abort", abort); requests.delete(controller);
    }
  }
  const interval = setInterval(() => {
    const snapshot = coordinator.getSnapshot();
    const needsCaptureCheck = captures.size > 0
      && (!background || [...captures].some(capture => !background!.owners.has(capture)));
    if (!disposed && (captures.size ? needsCaptureCheck : !requests.size) && snapshot.experience && !snapshot.modeExited && snapshot.enabled
      && (snapshot.runAuthorized || captures.size > 0)) {
      // authorize publishes a recoverable failure; the timer has no work caller.
      // Capture's heartbeat is independent of a cancelled foreground STT check.
      const owned = { controller: new AbortController(), owners: new Set(captures) };
      background = owned;
      void authorize(owned.controller.signal).catch(() => {}).finally(() => { if (background === owned) background = null; });
    }
  }, 2000);
  return { authorize,
    /** Explicit capture owns monitoring even when teaching has no playback authority. */
    registerCapture(revoke: () => void) {
      if (disposed) { revoke(); return () => {}; }
      const registration = { revoke }; captures.add(registration);
      return () => {
        captures.delete(registration);
        if (background && background.owners.size && [...background.owners].every(owner => !captures.has(owner))) {
          const obsolete = background; background = null; obsolete.controller.abort();
        }
      };
    },
    dispose() { disposed = true; clearInterval(interval); revokeCaptures(); for (const request of requests) request.abort(); requests.clear(); },
  };
}
