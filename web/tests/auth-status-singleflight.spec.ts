import { afterEach, describe, expect, it, vi } from "vitest";

import { fetchAuthStatus, invalidateAuthStatusCache } from "@/lib/auth";
import {
  recoveryPrincipal,
  RECOVERY_PRINCIPAL_CHANGED,
} from "@/lib/recovery-principal";
import * as apiSource from "@/lib/api";

function pendingResponse() {
  let resolve!: (response: Response) => void;
  const promise = new Promise<Response>((r) => {
    resolve = r;
  });
  return { promise, resolve };
}
const account = (id: string) => ({
  enabled: true,
  authenticated: true,
  user_id: id,
});
const response = (id: string) =>
  new Response(JSON.stringify(account(id)), { status: 200 });

describe("fetchAuthStatus single-flight cache", () => {
  afterEach(() => {
    invalidateAuthStatusCache();
    vi.unstubAllGlobals();
  });

  it("shares concurrent and near-term status reads", async () => {
    const fetchMock = vi.fn(
      async () =>
        new Response(
          JSON.stringify({
            enabled: true,
            authenticated: true,
            role: "admin",
          }),
          { status: 200, headers: { "Content-Type": "application/json" } },
        ),
    );
    vi.stubGlobal("fetch", fetchMock);

    const [first, second] = await Promise.all([
      fetchAuthStatus(),
      fetchAuthStatus(),
    ]);
    const cached = await fetchAuthStatus();

    expect(first?.role).toBe("admin");
    expect(second).toEqual(first);
    expect(cached).toEqual(first);
    expect(fetchMock).toHaveBeenCalledTimes(1);
  });

  it("can be invalidated after an auth mutation", async () => {
    const fetchMock = vi.fn(
      async () =>
        new Response(JSON.stringify({ enabled: false, authenticated: false }), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        }),
    );
    vi.stubGlobal("fetch", fetchMock);

    await fetchAuthStatus();
    invalidateAuthStatusCache();
    await fetchAuthStatus();

    expect(fetchMock).toHaveBeenCalledTimes(2);
  });

  it("bypasses only completed cache for force and keeps the owner while pending", async () => {
    const pending = pendingResponse();
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(response("a"))
      .mockReturnValue(pending.promise);
    vi.stubGlobal("fetch", fetchMock);
    await fetchAuthStatus();
    const boundary = vi.fn();
    window.addEventListener(RECOVERY_PRINCIPAL_CHANGED, boundary);
    try {
      expect((await fetchAuthStatus({ force: false }))?.user_id).toBe("a");
      expect((await fetchAuthStatus({}))?.user_id).toBe("a");
      const first = fetchAuthStatus({ force: true });
      const second = fetchAuthStatus({ force: true });
      expect(fetchMock).toHaveBeenCalledTimes(2);
      expect(recoveryPrincipal()).toBe("user:a");
      expect(boundary).not.toHaveBeenCalled();
      expect(first).toBe(second);
      expect((await fetchAuthStatus())?.user_id).toBe("a");
      pending.resolve(response("a"));
      expect((await first)?.user_id).toBe("a");
      expect(boundary).not.toHaveBeenCalled();
    } finally {
      window.removeEventListener(RECOVERY_PRINCIPAL_CHANGED, boundary);
    }
  });

  it("forced callers join a current ordinary request and update owner only at completion", async () => {
    const pending = pendingResponse();
    const fetchMock = vi.fn().mockReturnValue(pending.promise);
    vi.stubGlobal("fetch", fetchMock);
    const first = fetchAuthStatus();
    expect(fetchAuthStatus({ force: true })).toBe(first);
    pending.resolve(response("b"));
    expect((await first)?.user_id).toBe("b");
    expect(recoveryPrincipal()).toBe("user:b");
    expect(fetchMock).toHaveBeenCalledTimes(1);
  });

  it.each(["changed", "denied", "failed"])(
    "forced %s read publishes its actual owner at completion",
    async (kind) => {
      const pending = pendingResponse();
      vi.stubGlobal(
        "fetch",
        vi
          .fn()
          .mockResolvedValueOnce(response("a"))
          .mockReturnValue(pending.promise),
      );
      await fetchAuthStatus();
      const forced = fetchAuthStatus({ force: true });
      expect(recoveryPrincipal()).toBe("user:a");
      pending.resolve(
        kind === "changed"
          ? response("b")
          : kind === "denied"
            ? new Response(
                JSON.stringify({ enabled: true, authenticated: false }),
              )
            : new Response("", { status: 503 }),
      );
      const result = await forced;
      expect(result?.user_id ?? null).toBe(kind === "changed" ? "b" : null);
      expect(recoveryPrincipal()).toBe(kind === "changed" ? "user:b" : null);
    },
  );

  it.each(["before", "after"])(
    "retires an invalidated forced response resolving %s its successor",
    async (order) => {
      const old = pendingResponse();
      const next = pendingResponse();
      const fetchMock = vi
        .fn()
        .mockResolvedValueOnce(response("a"))
        .mockReturnValueOnce(old.promise)
        .mockReturnValue(next.promise);
      vi.stubGlobal("fetch", fetchMock);
      await fetchAuthStatus();
      const runtimeAuth = vi.spyOn(apiSource, "setRuntimeAuthEnabled");
      const retired = fetchAuthStatus({ force: true });
      invalidateAuthStatusCache();
      expect(recoveryPrincipal()).toBeNull();
      const current = fetchAuthStatus({ force: true });
      if (order === "before") {
        old.resolve(
          new Response(
            JSON.stringify({ enabled: false, authenticated: false }),
          ),
        );
        expect(await retired).toBeNull();
        expect(runtimeAuth).not.toHaveBeenCalled();
        expect(fetchAuthStatus({ force: true })).toBe(current);
        expect(recoveryPrincipal()).toBeNull();
      }
      next.resolve(response("b"));
      expect((await current)?.user_id).toBe("b");
      if (order === "after") {
        old.resolve(
          new Response(
            JSON.stringify({ enabled: false, authenticated: false }),
          ),
        );
        expect(await retired).toBeNull();
      }
      expect(recoveryPrincipal()).toBe("user:b");
      expect((await fetchAuthStatus())?.user_id).toBe("b");
      expect(fetchMock).toHaveBeenCalledTimes(3);
      expect(runtimeAuth).toHaveBeenCalledExactlyOnceWith(true);
    },
  );
});
