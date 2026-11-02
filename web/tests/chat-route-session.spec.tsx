import { renderHook } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { useChatRouteSession } from "@/features/chat/controllers/useChatRouteSession";

const route = vi.hoisted(() => ({ pathname: "/chat", parameter: undefined as string | undefined }));
vi.mock("next/navigation", () => ({
  useParams: () => ({ sessionId: route.parameter }),
  usePathname: () => route.pathname,
  useRouter: () => ({}),
}));
afterEach(() => { route.pathname = "/chat"; route.parameter = undefined; });

it("follows a session named by native history even while route parameters still describe the draft", () => {
  const view = renderHook(useChatRouteSession);
  expect(view.result.current.sessionId).toBeNull();
  route.pathname = "/chat/session%3Afirst";
  view.rerender();
  expect(view.result.current.sessionId).toBe("session:first");
  route.parameter = "session:first";
  route.pathname = "/chat";
  view.rerender();
  expect(view.result.current.sessionId).toBeNull();
});

it.each([
  ["/chat/session/", "session"], ["/chat/session%2Fpart", "session/part"],
  ["/chat/%", null], ["/chat/session/extra", null], ["/learning/session", null],
] as const)("parses or rejects the bounded chat path %s", (pathname, expected) => {
  route.pathname = pathname;
  const view = renderHook(useChatRouteSession);
  expect(view.result.current.sessionId).toBe(expected);
});
