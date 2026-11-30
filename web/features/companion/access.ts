"use client";

import {
  useCallback,
  useLayoutEffect,
  useRef,
  useState,
  useSyncExternalStore,
} from "react";
import { usePathname, useSearchParams } from "next/navigation";
import { useCapabilityAccess } from "@/components/access/CapabilityAccessContext";
import type { AuthStatusState } from "@/hooks/useAuthStatus";
import { apiFetch } from "@/lib/api";
import { fetchAuthStatus, type AuthStatus } from "@/lib/auth";
import { capabilityForPath } from "@/lib/capability-routes";
import type { LLMOption, LLMOptionsResponse } from "@/lib/llm-options";
import {
  recoveryPrincipal,
  RECOVERY_PRINCIPAL_CHANGED,
} from "@/lib/recovery-principal";
import { activeWorkspaceId, scopedUrl } from "@/lib/workspace-scope";
import { useSettingsAccess } from "@/features/settings/navigation/SettingsAccessProvider";
import {
  settingsAccessFromAuthStatus,
  type SettingsAccess,
} from "@/features/settings/navigation/settings-access";
import { visibleSettingsPages } from "@/features/settings/navigation/settings-pages";
import { resolveSettingsKey } from "@/features/settings/navigation/settings-nav";

export type CompanionProjection = {
  principal: string;
  requestedWorkspace: string;
  workspace: string;
  writable: boolean;
  chatAllowed: boolean;
  learningRestricted: boolean;
  stt: string | null;
  tts: string | null;
};
export type CompanionOptions = LLMOptionsResponse & {
  companion: CompanionProjection;
};
const record = (v: unknown): v is Record<string, unknown> =>
  typeof v === "object" && v !== null && !Array.isArray(v);
const text = (v: unknown): v is string =>
  typeof v === "string" && v.trim().length > 0;
const validator = (v: unknown): v is string | null =>
  v === null || (typeof v === "string" && /^[0-9a-f]{64}$/.test(v));

const BUSY_RETRY_DELAYS_MS = [300, 1000];
/** A refocus recheck that cannot finish in time is treated as unavailable. */
export const RECHECK_TIMEOUT_MS = 10_000;
/** Further rechecks after a transient failure, while the view stays hidden. */
export const RECHECK_RETRY_DELAYS_MS = [2_000, 5_000];

/** The projection could not be read; `transient` marks a server or network fault, not a denial. */
export class CompanionAccessUnavailable extends Error {
  constructor(readonly transient: boolean) {
    super("Companion access unavailable");
  }
}

/** Decode the uncached projection; optimistic shell access is never a grant. */
export async function readCompanionAccess(
  rawWorkspace: string,
  signal: AbortSignal,
): Promise<CompanionOptions> {
  const read = () =>
    apiFetch(
      scopedUrl(
        "/api/settings/llm-options?companion_workspace=" +
          encodeURIComponent(rawWorkspace),
        rawWorkspace,
      ),
      { signal, cache: "no-store", skipAuthRedirect: true },
    );
  let response: Response;
  try {
    response = await read();
  } catch (error) {
    if (signal.aborted) throw error;
    throw new CompanionAccessUnavailable(true);
  }
  // The server answers 503 instead of waiting when its account-policy lock is
  // momentarily held. That is transient, so this idempotent read is repeated a
  // bounded number of times; any other failure still fails closed at once.
  for (const delay of BUSY_RETRY_DELAYS_MS) {
    if (response.status !== 503) break;
    await new Promise<void>((resolve, reject) => {
      const abort = () => {
        clearTimeout(timer);
        reject(new Error("Companion access aborted"));
      };
      const timer = setTimeout(() => {
        signal.removeEventListener("abort", abort);
        resolve();
      }, delay);
      signal.addEventListener("abort", abort, { once: true });
      if (signal.aborted) abort();
    });
    try {
      response = await read();
    } catch (error) {
      if (signal.aborted) throw error;
      throw new CompanionAccessUnavailable(true);
    }
  }
  if (!response.ok)
    throw new CompanionAccessUnavailable(response.status >= 500);
  const data: unknown = await response.json();
  if (!record(data) || !record(data.companion) || !Array.isArray(data.options))
    throw new Error("Invalid companion access");
  const c = data.companion;
  if (
    !text(c.principal) ||
    !(c.principal === "single-user" || /^user:\S+$/.test(c.principal)) ||
    c.requestedWorkspace !== rawWorkspace ||
    typeof c.workspace !== "string" ||
    (c.workspace !== "" && c.workspace !== rawWorkspace.trim()) ||
    typeof c.writable !== "boolean" ||
    typeof c.chatAllowed !== "boolean" ||
    typeof c.learningRestricted !== "boolean" ||
    !validator(c.stt) ||
    !validator(c.tts) ||
    (c.learningRestricted && (c.stt !== null || c.tts !== null))
  )
    throw new Error("Invalid companion scope");
  const options: LLMOption[] = data.options.map((row: unknown) => {
    if (
      !record(row) ||
      ![
        "profile_id",
        "model_id",
        "profile_name",
        "model_name",
        "model",
        "provider",
      ].every((k) => text(row[k])) ||
      typeof row.is_active_default !== "boolean"
    )
      throw new Error("Invalid companion model");
    if (
      (row.provider_label !== undefined &&
        typeof row.provider_label !== "string") ||
      (row.reasoning_effort != null &&
        typeof row.reasoning_effort !== "string") ||
      (row.context_window !== undefined &&
        (typeof row.context_window !== "number" ||
          !Number.isFinite(row.context_window) ||
          row.context_window <= 0)) ||
      (row.supports_vision !== undefined &&
        typeof row.supports_vision !== "boolean") ||
      (row.supported_reasoning_efforts != null &&
        (!Array.isArray(row.supported_reasoning_efforts) ||
          !row.supported_reasoning_efforts.every(text)))
    )
      throw new Error("Invalid companion model options");
    return {
      ...row,
      reasoning_effort: row.reasoning_effort ?? undefined,
      supported_reasoning_efforts: row.supported_reasoning_efforts ?? undefined,
    } as unknown as LLMOption;
  });
  if (
    new Set(
      options.map((row) => JSON.stringify([row.profile_id, row.model_id])),
    ).size !== options.length
  )
    throw new Error("Ambiguous companion models");
  const active = data.active;
  if (
    active !== null &&
    (!record(active) ||
      !text(active.profile_id) ||
      !text(active.model_id) ||
      (active.reasoning_effort !== undefined &&
        active.reasoning_effort !== null &&
        typeof active.reasoning_effort !== "string") ||
      !options.some(
        (row) =>
          row.profile_id === active.profile_id &&
          row.model_id === active.model_id,
      ))
  )
    throw new Error("Invalid companion selection");
  return {
    active: active as LLMOptionsResponse["active"],
    options,
    companion: c as CompanionProjection,
  };
}

function settingsPathAllowed(path: string, owner: SettingsAccess): boolean {
  if (path !== "/settings" && !path.startsWith("/settings/")) return true;
  // This route belongs to the utility shell, outside SettingsAccessProvider.
  if (path === "/settings/progress") return true;
  if (!owner.resolved) return false;
  const match = /^\/settings(?:\/([^/]+))?$/.exec(path);
  if (!match) return false;
  try {
    const section = resolveSettingsKey(
      decodeURIComponent(match[1] ?? "general"),
    );
    return visibleSettingsPages(owner).some((page) => page.key === section);
  } catch {
    return false;
  }
}

// Compare decoded fields by value, independent of JSON member insertion order.
function proofSignature(value: unknown): string {
  return JSON.stringify(value, (_key, field: unknown) =>
    record(field)
      ? Object.fromEntries(
          Object.keys(field)
            .sort()
            .map((key) => [key, field[key]]),
        )
      : field,
  );
}

// Positive mappings for the actual three host groups, on segment boundaries.
const HOST_PATHS = [
  "/chat",
  "/partners",
  "/co-writer",
  "/learning",
  "/kanban",
  "/responsibilities",
  "/whisper",
  "/agents",
  "/memory",
  "/profile",
  "/courses",
  "/space",
  "/knowledge-bases",
  "/notebooks",
  "/settings",
  "/avatar-preview",
];
function eligibleRoute(path: string, status: AuthStatus): boolean {
  if (!settingsPathAllowed(path, settingsAccessFromAuthStatus(status)))
    return false;
  if (
    path !== "/" &&
    !HOST_PATHS.some(
      (prefix) => path === prefix || path.startsWith(prefix + "/"),
    )
  )
    return false;
  const policy = status.learning_policy;
  if (!policy) return true;
  const surfaces = policy.allowed_surfaces?.length
    ? policy.allowed_surfaces
    : ["chat", "reading"];
  if (
    !surfaces.includes("chat") ||
    !policy.allowed_capabilities.includes("chat")
  )
    return false;
  return (
    /^\/chat(?:\/[^/]+)?$/.test(path) ||
    (surfaces.includes("reading") &&
      (path === "/learning/reading" || path.startsWith("/learning/reading/")))
  );
}
function authState(status: AuthStatus): AuthStatusState {
  return {
    enabled: status.enabled,
    authenticated: status.authenticated,
    isAdmin: status.role === "admin",
    userId: text(status.user_id) ? status.user_id : null,
    username: status.username,
    statusAvailable: true,
    loading: false,
    learningPolicy: status.learning_policy
      ? {
          allowedSurfaces: status.learning_policy.allowed_surfaces?.length
            ? status.learning_policy.allowed_surfaces
            : ["chat", "reading"],
        }
      : null,
  };
}
function subscribePrincipal(listener: () => void) {
  window.addEventListener(RECOVERY_PRINCIPAL_CHANGED, listener);
  return () => window.removeEventListener(RECOVERY_PRINCIPAL_CHANGED, listener);
}
type Accepted = {
  key: string;
  auth: AuthStatusState;
  access: CompanionOptions;
  epoch: number;
  lifetime: number;
  effectOwner: symbol;
};

export function useCompanionAccess(): {
  auth: AuthStatusState | null;
  current: CompanionOptions | null;
  verify: () => Promise<CompanionOptions | null>;
  /** True while a refocus recheck is pending: keep the view mounted, show nothing. */
  hidden: boolean;
  /** Changes whenever the accepted view must be rebuilt from scratch. */
  lifetime: number | null;
} {
  const pathname = usePathname() ?? "";
  const query = useSearchParams();
  const workspace = query.get("dt_workspace") ?? query.get("workspace") ?? "";
  const principal = useSyncExternalStore(
    subscribePrincipal,
    recoveryPrincipal,
    () => null,
  );
  const { has } = useCapabilityAccess();
  const settingsOwner = useSettingsAccess();
  const settingsOwnerKey =
    pathname === "/settings" ||
    (pathname.startsWith("/settings/") && pathname !== "/settings/progress")
      ? JSON.stringify([
          settingsOwner.resolved,
          settingsOwner.hideAdminOnly,
          settingsOwner.showLearnerOnly,
          settingsOwner.showGuardianOnly,
        ])
      : null;
  const required = capabilityForPath(pathname);
  const guidedReview =
    pathname === "/responsibilities" &&
    query.has("study_review") &&
    query.get("guided") === "1";
  const capable =
    !guidedReview &&
    has("llm") &&
    (!required || has(required)) &&
    settingsPathAllowed(pathname, settingsOwner);
  const locationKey = JSON.stringify([
    pathname,
    workspace,
    capable,
    settingsOwnerKey,
  ]);
  const renderKey = JSON.stringify([principal, locationKey]);
  const live = useRef({ locationKey, capable });
  useLayoutEffect(() => {
    live.current = { locationKey, capable };
  }, [locationKey, capable]);
  const [accepted, setAccepted] = useState<Accepted | null>(null);
  const [suspended, setSuspended] = useState<Accepted | null>(null);
  const answer = useRef<Accepted | null>(null);
  const held = useRef<Accepted | null>(null);
  const proof = useRef<{ signature: string; access: CompanionOptions } | null>(
    null,
  );
  const accessEpoch = useRef(0);
  const lifetime = useRef(0);
  const effectOwner = useRef<symbol | null>(null);
  const request = useRef(0);
  const abort = useRef<AbortController | null>(null);
  const recheckRetries = useRef(0);
  const retryTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const recheckRef = useRef<() => void>(() => {});

  const refresh = useCallback(
    async (
      mode: "passive" | "recheck" | "verify",
    ): Promise<CompanionOptions | null> => {
      const attempt = ++request.current;
      if (retryTimer.current) {
        clearTimeout(retryTimer.current);
        retryTimer.current = null;
      }
      if (mode !== "recheck") recheckRetries.current = 0;
      abort.current?.abort();
      const controller = new AbortController();
      abort.current = controller;
      const owner = recoveryPrincipal();
      const capturedEffectOwner = effectOwner.current;
      const prior = answer.current;
      const passive = mode !== "verify";
      // A refocus must not destroy an accepted view and what the user typed in
      // it. The view stays mounted but hidden, and no captured action can use
      // it, until the same proof returns; anything else rebuilds it.
      const keep = mode === "recheck" ? (answer.current ?? held.current) : null;
      const release = () => {
        recheckRetries.current = 0;
        if (held.current) {
          held.current = null;
          lifetime.current++;
        }
        setSuspended(null);
      };
      if (keep) {
        held.current = keep;
        answer.current = null;
        setSuspended(keep);
      } else if (passive) {
        held.current = null;
        setSuspended(null);
        lifetime.current++;
        answer.current = null;
        setAccepted(null);
      }
      // Still this attempt's scope, ignoring only its own deadline abort.
      const ours = () =>
        attempt === request.current &&
        effectOwner.current === capturedEffectOwner &&
        live.current.locationKey === locationKey &&
        live.current.capable &&
        recoveryPrincipal() === owner &&
        window.location.pathname === pathname &&
        activeWorkspaceId() === workspace;
      const current = () =>
        attempt === request.current &&
        !controller.signal.aborted &&
        effectOwner.current === capturedEffectOwner &&
        live.current.locationKey === locationKey &&
        live.current.capable &&
        recoveryPrincipal() === owner &&
        window.location.pathname === pathname &&
        activeWorkspaceId() === workspace;
      const deny = () => {
        if (attempt !== request.current) return;
        release();
        if (proof.current) {
          accessEpoch.current++;
          proof.current = null;
        }
        answer.current = null;
        setAccepted(null);
      };
      if (
        !capturedEffectOwner ||
        !capable ||
        window.location.pathname !== pathname ||
        activeWorkspaceId() !== workspace
      ) {
        deny();
        return null;
      }
      // A hidden view must never stay hidden indefinitely: a recheck has a
      // deadline, and a transient fault is retried a bounded number of times
      // while the view stays hidden; only then is it retired.
      let timedOut = false;
      let deadline: ReturnType<typeof setTimeout> | null = null;
      const expired =
        mode === "recheck"
          ? new Promise<never>((_, reject) => {
              deadline = setTimeout(() => {
                timedOut = true;
                controller.abort();
                reject(new CompanionAccessUnavailable(true));
              }, RECHECK_TIMEOUT_MS);
            })
          : null;
      expired?.catch(() => {});
      const bounded = <T,>(work: Promise<T>): Promise<T> =>
        expired ? Promise.race([work, expired]) : work;
      const transientRecheck = () => {
        if (
          mode !== "recheck" ||
          !held.current ||
          !ours() ||
          recheckRetries.current >= RECHECK_RETRY_DELAYS_MS.length
        )
          return false;
        const delay = RECHECK_RETRY_DELAYS_MS[recheckRetries.current++];
        retryTimer.current = setTimeout(() => {
          retryTimer.current = null;
          recheckRef.current();
        }, delay);
        return true;
      };
      try {
        const status = await bounded(fetchAuthStatus({ force: true }));
        // A failed auth read clears the recovery principal app-wide, which is an
        // identity boundary by design: the boundary handler retires the view.
        if (!current()) return null;
        const resolved =
          status?.enabled === false
            ? "single-user"
            : status?.enabled === true &&
                status.authenticated &&
                text(status.user_id)
              ? "user:" + status.user_id
              : null;
        if (
          !status ||
          !resolved ||
          resolved !== owner ||
          !eligibleRoute(pathname, status)
        ) {
          deny();
          return null;
        }
        const access = await bounded(
          readCompanionAccess(workspace, controller.signal),
        );
        if (!current()) return null;
        if (
          access.companion.principal !== resolved ||
          !access.companion.writable ||
          !access.companion.chatAllowed ||
          !access.options.length ||
          access.companion.learningRestricted !== !!status.learning_policy
        ) {
          deny();
          return null;
        }
        const auth = authState(status);
        const key = JSON.stringify([owner, locationKey]);
        const signature = proofSignature([
          key,
          status.learning_policy ?? null,
          auth,
          access,
        ]);
        const restored = held.current;
        if (
          restored &&
          restored.key === key &&
          restored.epoch === accessEpoch.current &&
          restored.effectOwner === capturedEffectOwner &&
          proof.current?.signature === signature
        ) {
          held.current = null;
          recheckRetries.current = 0;
          answer.current = restored;
          setSuspended(null);
          return restored.access;
        }
        release();
        if (proof.current?.signature !== signature) {
          accessEpoch.current++;
          proof.current = { signature, access };
        }
        const next = {
          key,
          auth,
          access: proof.current.access,
          epoch: accessEpoch.current,
          lifetime: lifetime.current,
          effectOwner: capturedEffectOwner,
        };
        answer.current = next;
        setAccepted(next);
        // A changed proof can qualify the new view, never an already captured action.
        return !passive && prior && prior.epoch !== next.epoch
          ? null
          : next.access;
      } catch (error) {
        const transient =
          timedOut ||
          (error instanceof CompanionAccessUnavailable && error.transient);
        if (transient && transientRecheck()) return null;
        if (current() || (timedOut && ours())) deny();
        return null;
      } finally {
        if (deadline) clearTimeout(deadline);
      }
    },
    [capable, locationKey, pathname, workspace],
  );

  useLayoutEffect(() => {
    const token = Symbol("companion-access-effect");
    effectOwner.current = token;
    answer.current = null;
    held.current = null;
    let disposed = false;
    const boundary = () => {
      answer.current = null;
      setAccepted(null);
      accessEpoch.current++;
      proof.current = null;
      void refresh("passive");
    };
    const focus = () => {
      void refresh("recheck");
    };
    recheckRef.current = focus;
    const visible = () => {
      if (document.visibilityState === "visible") focus();
    };
    window.addEventListener(RECOVERY_PRINCIPAL_CHANGED, boundary);
    window.addEventListener("focus", focus);
    document.addEventListener("visibilitychange", visible);
    // Render keys and the layout invalidation already withhold the old view.
    // Begin the external read after this commit without a cascading sync render.
    queueMicrotask(() => {
      if (!disposed) void refresh("passive");
    });
    return () => {
      disposed = true;
      if (effectOwner.current !== token) return;
      effectOwner.current = null;
      abort.current?.abort();
      if (retryTimer.current) clearTimeout(retryTimer.current);
      retryTimer.current = null;
      answer.current = null;
      window.removeEventListener(RECOVERY_PRINCIPAL_CHANGED, boundary);
      window.removeEventListener("focus", focus);
      document.removeEventListener("visibilitychange", visible);
    };
  }, [refresh]);
  const visible =
    accepted?.key === renderKey &&
    capable &&
    recoveryPrincipal() === principal &&
    window.location.pathname === pathname &&
    activeWorkspaceId() === workspace
      ? accepted
      : null;
  const capturedKey = visible?.key;
  const capturedEpoch = visible?.epoch;
  const capturedLifetime = visible?.lifetime;
  const capturedAccess = visible?.access;
  const capturedEffectOwner = visible?.effectOwner;
  const verify = useCallback(async () => {
    const current = () =>
      !!capturedAccess &&
      !!answer.current &&
      answer.current.key === capturedKey &&
      answer.current.epoch === capturedEpoch &&
      answer.current.lifetime === capturedLifetime &&
      answer.current.effectOwner === capturedEffectOwner &&
      effectOwner.current === capturedEffectOwner &&
      answer.current.access === capturedAccess &&
      recoveryPrincipal() === capturedAccess.companion.principal &&
      answer.current.key ===
        JSON.stringify([recoveryPrincipal(), live.current.locationKey]) &&
      window.location.pathname === pathname &&
      activeWorkspaceId() === workspace &&
      live.current.capable;
    // A retired child's callback must not even read a successor's authority.
    if (!current()) return null;
    const result = await refresh("verify");
    return current() && result === capturedAccess ? result : null;
  }, [
    capturedAccess,
    capturedEffectOwner,
    capturedKey,
    capturedEpoch,
    capturedLifetime,
    pathname,
    workspace,
    refresh,
  ]);
  return {
    auth: visible?.auth ?? null,
    current: visible?.access ?? null,
    verify,
    hidden: !!visible && suspended === visible,
    lifetime: visible?.lifetime ?? null,
  };
}
