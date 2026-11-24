"use client";

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useId,
  useLayoutEffect,
  useRef,
  useState,
} from "react";
import Image from "next/image";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { Menu, X } from "lucide-react";
import { useTranslation } from "react-i18next";
import { useDevice } from "@/hooks/useDevice";
import type { ReactNode } from "react";

/* Lets the sidebar dismiss the drawer after a nav click without every layout
   threading a callback down through WorkspaceSidebar/UtilitySidebar. Null on
   desktop and anywhere outside AppShell, so `drawer?.close()` is a no-op there
   rather than a crash. */
const SidebarDrawerContext = createContext<{ close: () => void } | null>(null);

export function useSidebarDrawer() {
  return useContext(SidebarDrawerContext);
}

function drawerTabStops(drawer: HTMLElement) {
  return Array.from(
    drawer.querySelectorAll<HTMLElement>(
      'a[href], button, input, select, textarea, [tabindex], [contenteditable="true"]',
    ),
  ).filter(
    (element) =>
      element.tabIndex >= 0 &&
      !element.matches(":disabled") &&
      !element.closest('[inert], [aria-hidden="true"]') &&
      element.getClientRects().length > 0 &&
      getComputedStyle(element).visibility === "visible",
  );
}

interface AppShellProps {
  /** The route group's sidebar (workspace or utility). */
  sidebar: ReactNode;
  children: ReactNode;
  /** Eligible route-local UI, removed while the navigation drawer is open. */
  floating?: ReactNode;
}

/**
 * The app frame, shared by the (workspace) and (utility) route groups.
 *
 * Two layouts, picked by width:
 *
 *   >= 768px  sidebar and content are siblings in a flex row — unchanged from
 *             what this app has always rendered.
 *   <  768px  the sidebar leaves the flow entirely and becomes an overlay
 *             drawer behind a scrim, with a compact top bar owning the toggle.
 *             A 220px fixed column against a 390px viewport leaves 170px of
 *             content, and the overflow is clipped rather than scrollable.
 *
 * The split is expressed in CSS (`max-md:` / `md:`), not in `useDevice()`, so
 * the very first server-rendered paint is already correct on a phone. JS only
 * owns the part that is stateful anyway: whether the drawer is open.
 */
export default function AppShell({ sidebar, children, floating }: AppShellProps) {
  const { t } = useTranslation();
  const pathname = usePathname();
  const { isMobile } = useDevice();
  const [drawerOpen, setDrawerOpen] = useState(false);
  const isDrawerOpen = isMobile && drawerOpen;
  const drawerId = useId();
  const drawerRef = useRef<HTMLDivElement>(null);
  const launcherRef = useRef<HTMLButtonElement>(null);
  const closeButtonRef = useRef<HTMLButtonElement>(null);
  const restoreLauncher = useRef(false);
  const wasOpen = useRef(false);
  const focusedInSidebar = useRef(false);

  const close = useCallback(() => setDrawerOpen(false), []);
  const dismiss = useCallback(() => {
    restoreLauncher.current = true;
    close();
  }, [close]);

  // Any route change hands the screen back to the content. Compared during
  // render rather than in an effect (same pattern as SessionViewerPanel's
  // session reset) so the drawer never paints open over the new route.
  const [trackedPathname, setTrackedPathname] = useState(pathname);
  if (trackedPathname !== pathname) {
    setTrackedPathname(pathname);
    setDrawerOpen(false);
  }

  if (!isMobile && drawerOpen) setDrawerOpen(false);

  useLayoutEffect(() => {
    const drawer = drawerRef.current;
    if (isDrawerOpen) {
      closeButtonRef.current?.focus({ preventScroll: true });
    } else if (isMobile) {
      // An explicit dismissal returns focus to its invoker. Rotation can
      // also hide a desktop sidebar that contained the current focus.
      if (restoreLauncher.current || (!wasOpen.current && focusedInSidebar.current)) {
        launcherRef.current?.focus({ preventScroll: true });
      }
      focusedInSidebar.current = false;
    } else if (wasOpen.current && drawer) {
      // The mobile close button disappears at the desktop breakpoint.
      const stops = drawerTabStops(drawer);
      if (!stops.some((element) => element === document.activeElement)) {
        stops[0]?.focus({ preventScroll: true });
      }
    }
    restoreLauncher.current = false;
    wasOpen.current = isDrawerOpen;
  }, [isDrawerOpen, isMobile]);

  useEffect(() => {
    if (!isDrawerOpen) return;
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.defaultPrevented) return;
      if (event.key === "Escape") {
        event.preventDefault();
        dismiss();
        return;
      }
      const drawer = drawerRef.current;
      if (event.key !== "Tab" || !drawer) return;

      const stops = drawerTabStops(drawer);
      const index = stops.findIndex((element) => element === document.activeElement);
      if (index < 0 || (event.shiftKey ? index === 0 : index === stops.length - 1)) {
        event.preventDefault();
        const next = event.shiftKey ? stops.at(-1) : stops[0];
        (next ?? drawer).focus();
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [dismiss, isDrawerOpen]);

  return (
    <SidebarDrawerContext.Provider value={isMobile ? { close } : null}>
      {/* dvh, not vh: iOS Safari's 100vh includes the retracted address bar, so
          a vh-sized shell pushes the composer under it. */}
      <div
        className="flex h-dvh overflow-hidden"
        onFocusCapture={(event) => {
          focusedInSidebar.current = drawerRef.current?.contains(event.target) ?? false;
        }}
      >
        {isDrawerOpen ? (
          <div
            onClick={dismiss}
            aria-hidden
            className="fixed inset-0 z-40 bg-black/40 md:hidden"
          />
        ) : null}

        {/* `inert` (not just translate-x) while closed: a drawer parked
            off-screen still holds ~20 focusable nav items, and without this
            Tab walks the user into a sidebar they cannot see. This is the
            half `max-md:` cannot express, hence useDevice(). */}
        <div
          ref={drawerRef}
          id={drawerId}
          inert={isMobile && !isDrawerOpen ? true : undefined}
          role={isDrawerOpen ? "dialog" : undefined}
          aria-modal={isDrawerOpen || undefined}
          aria-label={isDrawerOpen ? t("Navigation") : undefined}
          tabIndex={isDrawerOpen ? -1 : undefined}
          className={`max-md:fixed max-md:inset-y-0 max-md:left-0 max-md:z-50 max-md:shadow-xl max-md:duration-200 max-md:ease-out max-md:motion-reduce:transition-none ${
            isDrawerOpen
              ? "max-md:visible max-md:transform-none max-md:transition-transform"
              : "max-md:invisible max-md:-translate-x-full max-md:transition-[transform,visibility]"
          }`}
        >
          {isDrawerOpen && (
            <button
              ref={closeButtonRef}
              type="button"
              onClick={dismiss}
              aria-label={t("Close")}
              className="absolute right-1 top-1 z-10 inline-flex h-11 w-11 items-center justify-center rounded-lg text-[var(--muted-foreground)] hover:bg-[var(--muted)] focus-visible:ring-2 focus-visible:ring-[var(--ring)] md:hidden"
            >
              <X size={18} aria-hidden="true" />
            </button>
          )}
          {sidebar}
        </div>

        <main
          inert={isDrawerOpen || undefined}
          className="flex min-w-0 flex-1 flex-col overflow-hidden bg-[var(--background)]"
        >
          <div className="flex h-11 shrink-0 items-center gap-1 border-b border-[var(--border)] px-2 md:hidden">
            <button
              type="button"
              ref={launcherRef}
              onClick={() => setDrawerOpen(true)}
              aria-label={t("Open navigation")}
              aria-haspopup="dialog"
              aria-controls={drawerId}
              aria-expanded={isDrawerOpen}
              className="inline-flex h-9 w-9 items-center justify-center rounded-lg text-[var(--muted-foreground)] transition-colors hover:bg-[var(--muted)]/55 hover:text-[var(--foreground)]"
            >
              <Menu size={18} strokeWidth={1.7} />
            </button>
            <Link href="/" className="flex items-center gap-1.5">
              <Image
                src="/logo-a3.png"
                alt="AVEN"
                width={20}
                height={20}
                className="h-5 w-5 dark:invert"
              />
              <span className="text-sm font-semibold tracking-tight text-[var(--foreground)]">
                The Inevitable
              </span>
            </Link>
          </div>

          <div className="min-h-0 flex-1 overflow-hidden">{children}</div>
          {!isDrawerOpen && floating ? (
            <div className="z-30 flex shrink-0 justify-end px-4 pb-[max(0.5rem,env(safe-area-inset-bottom))] pt-2 empty:hidden">
              {floating}
            </div>
          ) : null}
        </main>
      </div>
    </SidebarDrawerContext.Provider>
  );
}
