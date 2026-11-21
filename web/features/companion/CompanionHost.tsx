"use client";

import {
  createContext,
  Suspense,
  useCallback,
  useContext,
  useEffect,
  useId,
  useLayoutEffect,
  useRef,
  useState,
  useSyncExternalStore,
  type ReactNode,
} from "react";
import { usePathname, useRouter } from "next/navigation";
import { useTranslation } from "react-i18next";
import PartnerAvatar from "@/components/partners/PartnerAvatar";
import { WorkspaceScopeLabel } from "@/components/workspaces/WorkspaceScopeLabel";
import type { AuthStatusState } from "@/hooks/useAuthStatus";
import {
  recoveryPrincipal,
  RECOVERY_PRINCIPAL_CHANGED,
} from "@/lib/recovery-principal";
import { activeWorkspaceId, scopedUrl } from "@/lib/workspace-scope";
import { Button } from "@/shared/ui/Button";
import { Dialog } from "@/shared/ui/Dialog";
import { useCompanionAccess, type CompanionOptions } from "./access";

/**
 * Editor state carried once across the native own-BIND move /chat → /chat/<id>.
 * The path change retires this host, so the workspace child stages the exact
 * original key, submission and its own editor here while it is still open.
 */
export type CompanionSubmissionStatus = "sending" | "queued" | "unknown";
export type CompanionCarry = {
  originalKey: string;
  submissionId: string;
  sessionId: string;
  draft: string;
  status: CompanionSubmissionStatus;
};
type Handoff = {
  owner: string;
  to: string;
  carry: CompanionCarry;
  claimedBy: string | null;
};
/** One transient record per mounted host; never persisted or shared at root. */
function createHandoffStore() {
  let record: Handoff | null = null;
  const listeners = new Set<() => void>();
  const set = (next: Handoff | null) => {
    if (record === next) return;
    record = next;
    listeners.forEach((listener) => listener());
  };
  return {
    get: () => record,
    set,
    clear: () => set(null),
    subscribe: (listener: () => void) => {
      listeners.add(listener);
      return () => {
        listeners.delete(listener);
      };
    },
  };
}
type HandoffStore = ReturnType<typeof createHandoffStore>;
const ownerSignature = (access: CompanionOptions) =>
  JSON.stringify([
    access.companion.principal,
    access.companion.requestedWorkspace,
    access.companion.workspace,
    access.companion.learningRestricted,
  ]);

type HostValue = {
  auth: AuthStatusState;
  access: CompanionOptions;
  verify: () => Promise<CompanionOptions | null>;
  open: boolean;
  minimize: () => void;
  /** Mark exactly one owned Dialog root (or its wrapper), including in a portal. */
  dialogOwner: string;
  /** Verify current access, then open without a click (route hint or handoff). */
  requestOpen: () => Promise<boolean>;
  /** Stage the single own-BIND handoff; accepted only while open on /chat. */
  stageHandoff: (carry: CompanionCarry) => void;
  /** The handoff this host instance was mounted to receive, if any. */
  handoff: CompanionCarry | null;
  /** Retire the received handoff once it is adopted or refused. */
  settleHandoff: () => void;
};
const MODAL_SELECTOR =
  '[role="dialog"][aria-modal="true"], [role="alertdialog"][aria-modal="true"]';
function foreignModals(owner: string): HTMLElement[] {
  return Array.from(
    document.querySelectorAll<HTMLElement>(MODAL_SELECTOR),
  ).filter((dialog) => {
    const marker = dialog.closest("[data-companion-dialog-owner]");
    return (
      marker?.getAttribute("data-companion-dialog-owner") !== owner ||
      (marker !== dialog && marker.querySelector(MODAL_SELECTOR) !== dialog)
    );
  });
}
const HostContext = createContext<HostValue | null>(null);
export function useCompanionHost(): HostValue {
  const host = useContext(HostContext);
  if (!host)
    throw new Error("Companion children require an eligible local host");
  return host;
}

function EligibleHost({
  mode,
  children,
  auth,
  access,
  verify,
  store,
}: {
  mode: "workspace" | "handoff";
  children?: ReactNode;
  auth: AuthStatusState;
  access: CompanionOptions;
  verify: () => Promise<CompanionOptions | null>;
  store: HandoffStore;
}) {
  const { t } = useTranslation();
  const router = useRouter();
  const dialogOwner = useId();
  const staged = useSyncExternalStore(store.subscribe, store.get, () => null);
  const [open, setOpen] = useState(false);
  const [pending, setPending] = useState(false);
  const [obscured, setObscured] = useState(false);
  const obscuredRef = useRef(false);
  const operation = useRef(0);
  const busy = useRef(false);
  const launcher = useRef<HTMLButtonElement>(null);
  const restoreFocus = useRef(false);
  const foreignFocus = useRef<HTMLElement | null>(null);
  useLayoutEffect(() => {
    if (
      !open &&
      !obscured &&
      restoreFocus.current &&
      !foreignModals(dialogOwner).length
    ) {
      restoreFocus.current = false;
      launcher.current?.focus();
    }
  }, [open, obscured, dialogOwner]);
  const latest = useRef(access);
  useLayoutEffect(() => {
    latest.current = access;
  }, [access]);
  const pathname =
    typeof window === "undefined" ? "" : window.location.pathname;
  const owner = ownerSignature(access);
  const receives = (record: Handoff | null) =>
    !!record &&
    mode === "workspace" &&
    record.owner === owner &&
    record.to === pathname &&
    (record.claimedBy === null || record.claimedBy === dialogOwner);
  const handoff = receives(staged) ? staged!.carry : null;
  useLayoutEffect(() => {
    // The first host mounted after staging either claims the record at its
    // exact destination or retires it. A later host can never adopt it.
    const record = store.get();
    if (!record || record.claimedBy === dialogOwner) return;
    if (
      record.claimedBy === null &&
      mode === "workspace" &&
      record.owner === ownerSignature(access) &&
      record.to === window.location.pathname
    )
      store.set({ ...record, claimedBy: dialogOwner });
    else store.clear();
    // Mount-only: a record staged later belongs to this host's successor.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);
  const mounted = useRef(true);
  useLayoutEffect(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
    };
  }, []);
  const retireForForeign = useCallback((dialogs: HTMLElement[]) => {
    store.clear();
    const active = document.activeElement;
    if (
      active instanceof HTMLElement &&
      dialogs.some((dialog) => dialog.contains(active))
    )
      foreignFocus.current = active;
    restoreFocus.current = false;
    operation.current++;
    busy.current = false;
    setPending(false);
    setOpen(false);
    if (!obscuredRef.current) {
      obscuredRef.current = true;
      setObscured(true);
    }
  }, [store]);
  useLayoutEffect(() => {
    const check = () => {
      const blockers = foreignModals(dialogOwner);
      if (blockers.length) {
        if (!obscuredRef.current) retireForForeign(blockers);
      } else if (obscuredRef.current) {
        obscuredRef.current = false;
        setObscured(false);
      }
    };
    check();
    const observer = new MutationObserver(check);
    observer.observe(document.body, {
      childList: true,
      subtree: true,
      attributes: true,
      attributeFilter: ["aria-modal", "role", "data-companion-dialog-owner"],
    });
    return () => observer.disconnect();
  }, [dialogOwner, retireForForeign]);
  useEffect(() => {
    if (!obscured) return;
    // Shared Dialog cleanup may restore its old trigger. Preserve the foreign
    // modal's actual focus after that cleanup, without replacing its focus owner.
    const blockers = foreignModals(dialogOwner);
    const target = foreignFocus.current;
    if (
      target?.isConnected &&
      blockers.some((dialog) => dialog.contains(target)) &&
      !blockers.some((dialog) => dialog.contains(document.activeElement))
    )
      target.focus({ preventScroll: true });
  }, [obscured, dialogOwner]);
  const minimize = useCallback(() => {
    const blockers = foreignModals(dialogOwner);
    if (blockers.length) {
      retireForForeign(blockers);
      return;
    }
    store.clear();
    restoreFocus.current = true;
    operation.current++;
    busy.current = false;
    setPending(false);
    setOpen(false);
  }, [dialogOwner, retireForForeign, store]);
  const act = async (navigate: boolean): Promise<boolean> => {
    const blockers = foreignModals(dialogOwner);
    if (blockers.length) {
      retireForForeign(blockers);
      return false;
    }
    if (
      busy.current ||
      latest.current !== access ||
      recoveryPrincipal() !== access.companion.principal ||
      activeWorkspaceId() !== access.companion.requestedWorkspace ||
      window.location.pathname !== pathname
    )
      return false;
    busy.current = true;
    setPending(true);
    const ticket = ++operation.current;
    try {
      const checked = await verify();
      if (!mounted.current) return false;
      const blockers = foreignModals(dialogOwner);
      if (blockers.length) {
        retireForForeign(blockers);
        return false;
      }
      if (
        ticket !== operation.current ||
        !checked ||
        checked !== access ||
        latest.current !== access ||
        recoveryPrincipal() !== checked.companion.principal ||
        activeWorkspaceId() !== checked.companion.requestedWorkspace ||
        window.location.pathname !== pathname
      )
        return false;
      if (navigate)
        router.push(
          scopedUrl(
            "/chat?companion=open",
            checked.companion.requestedWorkspace,
          ),
        );
      else setOpen(true);
      return true;
    } finally {
      if (mounted.current && ticket === operation.current) {
        busy.current = false;
        setPending(false);
      }
    }
  };
  const latestAct = useRef(act);
  useLayoutEffect(() => {
    latestAct.current = act;
  });
  const requestOpen = useCallback(() => latestAct.current(false), []);
  const visible = open && !obscured;
  const stageHandoff = useCallback(
    (carry: CompanionCarry) => {
      const record = store.get();
      // Only an open panel on the fresh-draft route can promote, and a record
      // this host is receiving is never replaced by its own child.
      if (
        !visible ||
        mode !== "workspace" ||
        pathname !== "/chat" ||
        window.location.pathname !== pathname ||
        record?.claimedBy
      )
        return;
      const to = "/chat/" + encodeURIComponent(carry.sessionId);
      if (
        record &&
        record.owner === owner &&
        record.to === to &&
        record.carry.draft === carry.draft &&
        record.carry.status === carry.status &&
        record.carry.originalKey === carry.originalKey &&
        record.carry.submissionId === carry.submissionId
      )
        return;
      store.set({ owner, to, carry: { ...carry }, claimedBy: null });
    },
    [mode, owner, pathname, store, visible],
  );
  const settleHandoff = useCallback(() => {
    if (store.get()?.claimedBy === dialogOwner) store.clear();
  }, [dialogOwner, store]);
  return (
    <HostContext.Provider
      value={{
        auth,
        access,
        verify,
        open: visible,
        minimize,
        dialogOwner,
        requestOpen,
        stageHandoff,
        handoff,
        settleHandoff,
      }}
    >
      {!open && !obscured ? (
        <Button
          ref={launcher}
          variant="secondary"
          aria-label={t("companion.open")}
          aria-expanded={false}
          disabled={pending}
          onClick={() => {
            void act(false);
          }}
          className="min-h-11 min-w-11 rounded-full px-3"
        >
          <PartnerAvatar
            name={t("companion.name")}
            color="var(--primary)"
            size={26}
          />
          <span>{t("companion.name")}</span>
        </Button>
      ) : null}
      {mode === "workspace" ? (
        children
      ) : open && !obscured ? (
        <div data-companion-dialog-owner={dialogOwner}>
          <Dialog
            open={open}
            title={t("companion.name")}
            closeLabel={t("companion.close")}
            onClose={minimize}
            size="sm"
            className="max-h-[calc(100dvh-2rem)] pb-[env(safe-area-inset-bottom)] [&>header_button]:min-h-11 [&>header_button]:min-w-11"
          >
            <div className="mb-3 space-y-1 rounded-lg border border-border px-3 py-2 text-sm">
              <p className="font-medium">{t("New conversation")}</p>
              <p className="text-muted-foreground [overflow-wrap:anywhere]">
                <WorkspaceScopeLabel workspace={access.companion.requestedWorkspace} />
              </p>
            </div>
            <p className="text-sm leading-6 text-muted-foreground">
              {t("companion.handoffDescription")}
            </p>
            <div className="mt-5 flex flex-wrap justify-end gap-2">
              <Button
                variant="secondary"
                className="min-h-11"
                onClick={minimize}
              >
                {t("companion.close")}
              </Button>
              <Button
                className="min-h-11"
                disabled={pending}
                aria-busy={pending || undefined}
                onClick={() => {
                  void act(true);
                }}
              >
                {t("companion.openConversation")}
              </Button>
            </div>
          </Dialog>
        </div>
      ) : null}
    </HostContext.Provider>
  );
}
function HostAccess({
  mode,
  children,
}: {
  mode: "workspace" | "handoff";
  children?: ReactNode;
}) {
  const { auth, current, verify, hidden, lifetime } = useCompanionAccess();
  const [store] = useState(createHandoffStore);
  const frame = useRef<HTMLDivElement>(null);
  const focused = useRef<HTMLElement | null>(null);
  useLayoutEffect(() => {
    // Hiding drops keyboard focus; give it back when the same view returns,
    // but only if nothing else took focus meanwhile.
    const active = document.activeElement;
    if (hidden) {
      focused.current =
        active instanceof HTMLElement && frame.current?.contains(active)
          ? active
          : null;
    } else {
      const lost =
        !document.activeElement || document.activeElement === document.body;
      if (lost && focused.current?.isConnected) focused.current.focus();
      focused.current = null;
    }
  }, [hidden]);
  useEffect(() => {
    if (!hidden) return;
    // A hidden panel must not react to keys it cannot show: Escape would
    // otherwise close it unseen. Other dialogs keep their own Escape.
    const swallow = (event: KeyboardEvent) => {
      if (event.key !== "Escape") return;
      const target = event.target;
      if (
        target instanceof Element &&
        target !== document.body &&
        !frame.current?.contains(target)
      )
        return;
      if (!frame.current?.querySelector('[role="dialog"]')) return;
      event.stopImmediatePropagation();
    };
    window.addEventListener("keydown", swallow, true);
    return () => window.removeEventListener("keydown", swallow, true);
  }, [hidden]);
  const livePath = usePathname();
  useEffect(() => {
    // Leaving for anywhere but the exact destination retires the record,
    // including routes where access is denied and no host ever mounts.
    const record = store.get();
    if (record && record.to !== livePath) store.clear();
  }, [livePath, store]);
  useEffect(() => {
    // Any access refresh other than the one the promotion's own navigation
    // causes (account boundary, refocus, return to the tab) retires the intent.
    const retire = () => store.clear();
    const visible = () => {
      if (document.visibilityState === "visible") retire();
    };
    window.addEventListener(RECOVERY_PRINCIPAL_CHANGED, retire);
    window.addEventListener("focus", retire);
    document.addEventListener("visibilitychange", visible);
    return () => {
      window.removeEventListener(RECOVERY_PRINCIPAL_CHANGED, retire);
      window.removeEventListener("focus", retire);
      document.removeEventListener("visibilitychange", visible);
    };
  }, [store]);
  if (!auth || !current) return null;
  return (
    // While a refocus recheck is pending nothing private is shown or reachable,
    // but the host, its open panel and the typed draft stay mounted.
    <div
      ref={frame}
      hidden={hidden}
      inert={hidden}
      className={hidden ? undefined : "contents"}
    >
      <EligibleHost
        key={JSON.stringify([
          current.companion.principal,
          current.companion.requestedWorkspace,
          current.companion.workspace,
          window.location.pathname,
          lifetime,
        ])}
        mode={mode}
        auth={auth}
        access={current}
        verify={verify}
        store={store}
      >
        {children}
      </EligibleHost>
    </div>
  );
}
/**
 * Stand-in for the workspace panel when its code could not be loaded: the
 * opened companion offers the conversation itself instead of vanishing.
 * It carries no draft, session or page content.
 */
export function ConversationUnavailable() {
  const { t } = useTranslation();
  const router = useRouter();
  const host = useCompanionHost();
  if (!host.open) return null;
  return (
    <div data-companion-dialog-owner={host.dialogOwner}>
      <Dialog
        open
        title={t("companion.name")}
        closeLabel={t("companion.close")}
        onClose={host.minimize}
        size="sm"
        className="max-h-[calc(100dvh-2rem)] pb-[env(safe-area-inset-bottom)] [&>header_button]:min-h-11 [&>header_button]:min-w-11"
      >
        <p className="text-sm leading-6 text-muted-foreground">
          {t("companion.handoffDescription")}
        </p>
        <div className="mt-5 flex flex-wrap justify-end gap-2">
          <Button
            variant="secondary"
            className="min-h-11"
            onClick={host.minimize}
          >
            {t("companion.close")}
          </Button>
          <Button
            className="min-h-11"
            onClick={() => {
              host.minimize();
              // Stay on the conversation already open; otherwise go to chat.
              const path = window.location.pathname;
              router.push(
                scopedUrl(
                  /^\/chat(?:\/[^/]+)?\/?$/.test(path) ? path : "/chat",
                  activeWorkspaceId(),
                ),
              );
            }}
          >
            {t("companion.openConversation")}
          </Button>
        </div>
      </Dialog>
    </div>
  );
}
/** Only the access consumer suspends; page content keeps its own boundary. */
export function CompanionHost(props: {
  mode: "workspace" | "handoff";
  children?: ReactNode;
}) {
  return (
    <Suspense fallback={null}>
      <HostAccess {...props} />
    </Suspense>
  );
}
