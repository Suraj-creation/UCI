import { ApiError, type AppError, type AppErrorScope } from "./errors";
import { browserReturnPath, loginHref } from "../auth/return-url";
import { scopedUrl } from "@/lib/workspace-scope";

export interface RequestOptions extends RequestInit {
  scope?: AppErrorScope;
  skipAuthRedirect?: boolean;
}

let runtimeAuthEnabled = false;
let institutionalMode = false;
let refreshInFlight: Promise<boolean> | null = null;

export function apiUrl(path: string): string {
  return scopedUrl(path);
}

export function wsUrl(path: string): string {
  return scopedUrl(path);
}

export function parseAuthEnabled(raw: string | undefined): boolean {
  return /^(1|true|yes|on)$/i.test((raw ?? "").trim());
}

export function setRuntimeAuthEnabled(enabled: boolean): void {
  runtimeAuthEnabled = enabled;
}

/** Institutional deployment (F3): sessions refresh through `/api/inst/auth/refresh`
 * and sign-in lives at `/institution/login`. Never set in personal installs. */
export function setInstitutionalMode(enabled: boolean): void {
  institutionalMode = enabled;
}

export function isInstitutionalMode(): boolean {
  return institutionalMode;
}

export function institutionLoginHref(returnPath: string): string {
  return `/institution/login?next=${encodeURIComponent(returnPath)}`;
}

/**
 * Refresh the institutional session at most once at a time (F3, review B1).
 *
 * Refresh tokens rotate and presenting a spent one revokes the session, so
 * parallel 401s must never each refresh. Within a tab one promise is shared;
 * across tabs a Web Lock serialises refreshes, and the holder first re-probes
 * `/api/inst/me` because another tab may already have refreshed the shared
 * cookie. Returns whether the session is usable afterwards.
 */
export function refreshInstitutionalSession(): Promise<boolean> {
  if (refreshInFlight) return refreshInFlight;
  const run = async (): Promise<boolean> => {
    const probe = await fetch(scopedUrl("/api/inst/me"), { credentials: "include" });
    if (probe.ok) return true;
    const refreshed = await fetch(scopedUrl("/api/inst/auth/refresh"), {
      method: "POST",
      credentials: "include",
    });
    return refreshed.ok;
  };
  const locks = typeof navigator !== "undefined" && "locks" in navigator ? navigator.locks : undefined;
  // The DOM typing omits Awaited<T>; then() flattens the nested promise.
  const viaLock: Promise<boolean> = locks ? locks.request("aven-refresh", run).then((inner) => inner) : run();
  const attempt: Promise<boolean> = viaLock
    .catch(() => false)
    .finally(() => {
      refreshInFlight = null;
    });
  refreshInFlight = attempt;
  return attempt;
}

export async function apiFetch(
  input: RequestInfo | URL,
  init?: RequestInit & { skipAuthRedirect?: boolean },
): Promise<Response> {
  const { skipAuthRedirect, ...fetchInit } = init ?? {};
  const scopedInput = typeof input === "string" ? scopedUrl(input)
    : input instanceof URL ? new URL(scopedUrl(input.toString()))
    : new Request(scopedUrl(input.url), input);
  let response = await fetch(scopedInput, { credentials: "include", ...fetchInit });

  if (
    response.status === 401 &&
    institutionalMode &&
    !(scopedInput instanceof Request) &&
    !String(scopedInput).includes("/api/inst/auth/")
  ) {
    // Access cookies live 15 minutes (A5): refresh once, then retry once.
    if (await refreshInstitutionalSession()) {
      response = await fetch(scopedInput, { credentials: "include", ...fetchInit });
    }
  }

  if (
    response.status === 401 &&
    runtimeAuthEnabled &&
    !skipAuthRedirect &&
    typeof window !== "undefined"
  ) {
    const returnPath = browserReturnPath(window.location);
    window.location.href = institutionalMode ? institutionLoginHref(returnPath) : loginHref(returnPath);
    return new Promise(() => {});
  }

  return response;
}

function correlationId(response: Response): string | undefined {
  return (
    response.headers.get("x-correlation-id") ??
    response.headers.get("x-request-id") ??
    undefined
  );
}

function messageFromBody(body: unknown, fallback: string): string {
  if (!body || typeof body !== "object") return fallback;
  const value = body as Record<string, unknown>;
  if (typeof value.message === "string" && value.message.trim())
    return value.message;
  if (typeof value.detail === "string" && value.detail.trim())
    return value.detail;
  if (value.detail && typeof value.detail === "object") {
    const detail = value.detail as Record<string, unknown>;
    if (typeof detail.message === "string" && detail.message.trim())
      return detail.message;
  }
  return fallback;
}

function normalizedHttpError(
  response: Response,
  body: unknown,
  scope: AppErrorScope,
): AppError {
  const value =
    body && typeof body === "object" ? (body as Record<string, unknown>) : {};
  const detail =
    value.detail && typeof value.detail === "object"
      ? (value.detail as Record<string, unknown>)
      : {};
  let retryable: boolean;
  if (typeof value.retryable === "boolean") {
    retryable = value.retryable;
  } else if (typeof detail.retryable === "boolean") {
    retryable = detail.retryable;
  } else {
    retryable =
      response.status === 408 ||
      response.status === 429 ||
      response.status >= 500;
  }
  return {
    code:
      (typeof value.error_code === "string" && value.error_code) ||
      (typeof detail.error_code === "string" && detail.error_code) ||
      `http_${response.status}`,
    message: messageFromBody(body, response.statusText || "Request failed"),
    retryable,
    scope,
    correlationId:
      (typeof value.correlation_id === "string" && value.correlation_id) ||
      correlationId(response),
    status: response.status,
  };
}

async function responseBody(response: Response): Promise<unknown> {
  const text = await response.text();
  if (!text.trim()) return undefined;
  try {
    return JSON.parse(text) as unknown;
  } catch {
    return text;
  }
}

async function performRequest(
  input: RequestInfo | URL,
  options: RequestOptions = {},
): Promise<{ response: Response; body: unknown }> {
  const { scope = "network", ...init } = options;
  try {
    const response = await apiFetch(input, init);
    const body = await responseBody(response);
    if (!response.ok)
      throw new ApiError(normalizedHttpError(response, body, scope));
    return { response, body };
  } catch (error) {
    if (error instanceof ApiError) throw error;
    const aborted =
      error instanceof DOMException && error.name === "AbortError";
    throw new ApiError(
      {
        code: aborted ? "request_aborted" : "network_error",
        message: aborted
          ? "Request was cancelled"
          : "Unable to reach the server",
        retryable: !aborted,
        scope,
      },
      { cause: error },
    );
  }
}

export async function requestJson<T>(
  input: RequestInfo | URL,
  options: RequestOptions = {},
): Promise<T> {
  const { response, body } = await performRequest(input, options);
  if (body === undefined || typeof body === "string") {
    throw new ApiError({
      code: "invalid_response",
      message: "The server returned an invalid JSON response",
      retryable: true,
      scope: options.scope ?? "network",
      correlationId: correlationId(response),
      status: response.status,
    });
  }
  return body as T;
}

export async function requestVoid(
  input: RequestInfo | URL,
  options: RequestOptions = {},
): Promise<void> {
  await performRequest(input, options);
}

export async function requestBlob(
  input: RequestInfo | URL,
  options: RequestOptions = {},
): Promise<Blob> {
  const { scope = "network", ...init } = options;
  try {
    const response = await apiFetch(input, init);
    if (!response.ok) {
      const body = await responseBody(response);
      throw new ApiError(normalizedHttpError(response, body, scope));
    }
    return await response.blob();
  } catch (error) {
    if (error instanceof ApiError) throw error;
    const aborted =
      error instanceof DOMException && error.name === "AbortError";
    throw new ApiError(
      {
        code: aborted ? "request_aborted" : "network_error",
        message: aborted
          ? "Request was cancelled"
          : "Unable to reach the server",
        retryable: !aborted,
        scope,
      },
      { cause: error },
    );
  }
}

/**
 * Parse a response, throwing FastAPI's ``detail`` as the message on failure.
 *
 * The status line alone ("500 Internal Server Error") tells a reader nothing;
 * the backend's own detail is what names the actual problem. Callers wanting
 * structured refusals (an error code, a log tail) parse the body themselves.
 */
export async function asJsonOrThrow(response: Response): Promise<any> {
  if (!response.ok) {
    let detail = `${response.status} ${response.statusText}`;
    try {
      const body = await response.json();
      if (body?.detail) detail = String(body.detail);
    } catch {
      /* the body was not JSON; the status line is all we have */
    }
    throw new Error(detail);
  }
  return response.json();
}
