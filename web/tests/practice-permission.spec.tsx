import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { PracticePermission } from "@/features/settings/sections/PracticePermission";

const apiFetch = vi.hoisted(() => vi.fn());
const translate = (key: string) => key;
vi.mock("react-i18next", () => ({ useTranslation: () => ({ t: translate }) }));
vi.mock("@/lib/api", () => ({ apiFetch, apiUrl: (url: string) => url }));

it("discards a private suggestion when a returning learner's permission has ended", async () => {
  const permission = { entitlement_id: "ent_test", version: 2, state: "accepted",
    expires_at: 1000, last_checked: 10, granted_by: "test guardian" };
  let revoked = false;
  apiFetch.mockImplementation(async (url: string) => {
    if (url.includes("/result?")) return Response.json([{ id: "item", title: "Private practice item", source_title: "Lesson" }]);
    return Response.json({ reason: revoked ? "permission_ended" : "available", last_request_id: "request1",
      permission: revoked ? { ...permission, state: "revoked", version: 3 } : permission });
  });
  render(<PracticePermission />);
  expect(await screen.findByText(/Private practice item/)).toBeTruthy();
  revoked = true;
  fireEvent(window, new Event("pageshow"));
  await screen.findByText("Revoked by the guardian");
  expect(screen.queryByText(/Private practice item/)).toBeNull();
  expect(screen.queryByRole("button", { name: "Check due Practice items" })).toBeNull();
});

it("binds the learner's decision to the displayed version", async () => {
  const permission = { entitlement_id: "ent_original", version: 7, state: "proposed",
    expires_at: 1000, last_checked: null, granted_by: "test guardian" };
  apiFetch.mockImplementation(async () => Response.json({ reason: "available", permission }));
  render(<PracticePermission />);
  fireEvent.click(await screen.findByRole("button", { name: "Decline" }));
  await waitFor(() => expect(apiFetch).toHaveBeenCalledWith("/api/study-permissions/me/choice?dt_workspace=",
    expect.objectContaining({ body: JSON.stringify({ permission_id:"ent_original", version:7, action:"decline" }) })));
});
