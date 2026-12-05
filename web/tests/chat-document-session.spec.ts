import { describe, expect, it } from "vitest";
import {
  INITIAL_DOCUMENT_SESSION,
  carryDocumentSession,
  documentSessionReducer,
  dropCarriedDocumentSession,
  resumableDocumentSession,
  hasDocumentTab,
  workspaceLayout,
  MIN_CHAT_COLUMN,
  type DocumentSessionAction,
  type DocumentSessionState,
} from "@/features/chat/model/document-session";
import type { ReaderActionPayload } from "@/lib/reading-reader-action";

const material = { title: "Paper", filename: "paper.pdf", kind: "pdf", unit_count: 20 };

function goto(extra: Partial<ReaderActionPayload> = {}): DocumentSessionAction {
  return {
    type: "agent",
    payload: {
      reader_action: "goto",
      material_id: "abc12345",
      locator: 3,
      quote: "the passage",
      verified: true,
      emphasis: "highlight",
      material,
      ...extra,
    },
  };
}

function run(...actions: DocumentSessionAction[]): DocumentSessionState {
  return actions.reduce(documentSessionReducer, INITIAL_DOCUMENT_SESSION);
}

describe("chat document session", () => {
  it("reopens each tab at its own page and keeps the other tab when closing one", () => {
    const main = "abc12345";
    const other = "def67890";
    const two = run(
      goto({ material_id: main, locator: 2, presentation: "workspace" }),
      goto({ material_id: other, locator: 8, presentation: "focused" }),
    );
    const returned = documentSessionReducer(two, {
      type: "select_source",
      materialId: main,
      position: { material_id: main, locator: 4, revision: 1, presentation: "workspace" },
    });
    expect(returned).toMatchObject({
      materialId: main, target: { locator: 4 }, presentation: "workspace", follow: false,
    });
    expect(documentSessionReducer(returned, { type: "present", presentation: "closed" }))
      .toMatchObject({ materialId: other, target: { locator: 8 }, presentation: "focused" });
  });

  it("a goto with no presentation only peeks: no panel, no reveal", () => {
    const state = run(goto());
    expect(state.presentation).toBe("peek");
    expect(state.reveal).toBe(0);
    expect(hasDocumentTab(state)).toBe(false);
    expect(state.target).toMatchObject({ locator: 3, quote: "the passage", emphasis: "highlight" });
  });

  it("focused and workspace open the panel and are one session", () => {
    const focused = run(goto({ presentation: "focused" }));
    expect(focused.presentation).toBe("focused");
    expect(focused.reveal).toBe(1);
    const wide = documentSessionReducer(focused, { type: "present", presentation: "workspace" });
    // Same document, same target: only the frame changed.
    expect(wide.materialId).toBe(focused.materialId);
    expect(wide.target).toBe(focused.target);
    const back = documentSessionReducer(wide, { type: "present", presentation: "focused" });
    expect(back.target).toBe(focused.target);
    expect(back.presentation).toBe("focused");
  });

  it("a peek goto still updates an already-open panel without re-revealing it", () => {
    const open = run(goto({ presentation: "focused" }));
    const next = documentSessionReducer(open, goto({ locator: 7, presentation: "peek" }));
    expect(next.presentation).toBe("focused");
    expect(next.reveal).toBe(open.reveal);
    expect(next.target?.locator).toBe(7);
  });

  it("present minimises, expands and closes", () => {
    const open = run(goto({ presentation: "focused" }));
    const minimised = documentSessionReducer(open, {
      type: "agent",
      payload: { reader_action: "present", material_id: "abc12345", presentation: "minimized" },
    });
    expect(minimised.presentation).toBe("minimized");
    expect(hasDocumentTab(minimised)).toBe(true);
    const expanded = documentSessionReducer(minimised, {
      type: "agent",
      payload: { reader_action: "present", presentation: "workspace" },
    });
    expect(expanded.presentation).toBe("workspace");
    expect(expanded.reveal).toBe(open.reveal + 1);
    const closed = documentSessionReducer(expanded, {
      type: "agent",
      payload: { reader_action: "present", presentation: "closed" },
    });
    expect(closed.presentation).toBe("closed");
    expect(hasDocumentTab(closed)).toBe(false);
  });

  it("an unverified goto carries no quote to emphasise", () => {
    const state = run(goto({ verified: false, quote: "" }));
    expect(state.target?.verified).toBe(false);
    expect(state.target?.quote).toBeUndefined();
  });

  it("ignores actions from a conversation that is not on screen", () => {
    const state = run(goto({ visible: false, presentation: "focused" }));
    expect(state).toEqual(INITIAL_DOCUMENT_SESSION);
  });

  it("the user opening a peek takes the peek's target and follows from there", () => {
    const state = run({
      type: "open",
      materialId: "abc12345",
      material,
      presentation: "focused",
      target: { locator: 9, emphasis: "outline", quote: "q", verified: true },
    });
    expect(state.presentation).toBe("focused");
    expect(state.follow).toBe(true);
    expect(state.target).toMatchObject({ locator: 9, emphasis: "outline" });
  });

  it("opening a peek with an anchor carries its rectangles; an unverified one does not", () => {
    const anchor = { id: "abc12345:1:9:1-5", rects: [[0.1, 0.2, 0.6, 0.22]], occurrence: 1, occurrences: 1 };
    const open = (verified: boolean): DocumentSessionAction => ({
      type: "open",
      materialId: "abc12345",
      material,
      presentation: "focused",
      anchor,
      target: { locator: 9, emphasis: "outline", verified },
    });
    expect(run(open(true)).target).toMatchObject({
      rects: anchor.rects,
      evidenceId: anchor.id,
    });
    expect(run(open(false)).target).not.toHaveProperty("rects");
  });
});

describe("annotate results", () => {
  it("a live reader_annotate drives the session like a goto, verified by construction", () => {
    const state = run({
      type: "agent",
      payload: {
        reader_action: "annotate",
        material_id: "abc12345",
        locator: 2,
        quote: "the definition",
        annotation: { annotation_id: "a1" },
        presentation: "focused",
      },
    });
    expect(state.presentation).toBe("focused");
    expect(state.reveal).toBe(1);
    expect(state.target).toMatchObject({
      locator: 2,
      quote: "the definition",
      verified: true,
      emphasis: "highlight",
    });
  });

  it("an annotate without a presentation only peeks", () => {
    const state = run({
      type: "agent",
      payload: { reader_action: "annotate", material_id: "abc12345", locator: 2, quote: "q" },
    });
    expect(state.presentation).toBe("peek");
    expect(hasDocumentTab(state)).toBe(false);
  });
});

describe("manual control", () => {
  it("after the user scrolls or zooms, agent gotos stop moving the viewport", () => {
    const open = run(goto({ presentation: "focused" }));
    const taken = documentSessionReducer(open, { type: "user_navigated" });
    expect(taken.follow).toBe(false);

    const later = documentSessionReducer(taken, goto({ locator: 12 }));
    // The viewer's target (and its nonce) is untouched: nothing moves.
    expect(later.target).toBe(taken.target);
    expect(later.pending?.locator).toBe(12);
  });

  it("Follow resumes guided navigation at the latest agent target", () => {
    const taken = run(
      goto({ presentation: "focused" }),
      { type: "user_navigated" },
      goto({ locator: 12 }),
      goto({ locator: 15, quote: "latest" }),
    );
    const resumed = documentSessionReducer(taken, { type: "resume_follow" });
    expect(resumed.follow).toBe(true);
    expect(resumed.pending).toBeNull();
    expect(resumed.target).toMatchObject({ locator: 15, quote: "latest" });
    expect(resumed.target?.nonce).not.toBe(taken.target?.nonce);
  });

  it("a goto to another document while following switches to it, as before", () => {
    const open = run(goto({ presentation: "focused" }));
    const switched = documentSessionReducer(
      open,
      goto({ material_id: "def67890", locator: 2 }),
    );
    expect(switched.materialId).toBe("def67890");
    expect(switched.follow).toBe(true);
    expect(switched.target?.locator).toBe(2);
    expect(switched.pending).toBeNull();
    expect(switched.pendingSource).toBeNull();
    // The open panel follows the new document; a peek goto does not close it.
    expect(switched.presentation).toBe("focused");
  });

  it("switching sources never forces follow on: the other document is held for Follow", () => {
    const other = { title: "Second", filename: "second.pdf", kind: "pdf", unit_count: 9 };
    const taken = run(goto({ presentation: "focused" }), { type: "user_navigated" });
    const held = documentSessionReducer(
      taken,
      goto({ material_id: "def67890", locator: 2, material: other, presentation: "workspace" }),
    );
    // The document the user is reading stays, with its viewport and size.
    expect(held.follow).toBe(false);
    expect(held.materialId).toBe("abc12345");
    expect(held.material).toEqual(material);
    expect(held.target).toBe(taken.target);
    expect(held.presentation).toBe("focused");
    expect(held.reveal).toBe(taken.reveal);
    expect(held.pending?.locator).toBe(2);
    expect(held.pendingSource).toEqual({ materialId: "def67890", material: other });
    expect(held.pendingPresentation).toBe("workspace");

    // Follow applies the held document, target and size.
    const resumed = documentSessionReducer(held, { type: "resume_follow" });
    expect(resumed.follow).toBe(true);
    expect(resumed.materialId).toBe("def67890");
    expect(resumed.material).toEqual(other);
    expect(resumed.target).toMatchObject({ locator: 2 });
    expect(resumed.target?.nonce).not.toBe(held.pending?.nonce);
    expect(resumed.presentation).toBe("workspace");
    expect(resumed.pending).toBeNull();
    expect(resumed.pendingSource).toBeNull();
  });

  it("a later goto on the open document supersedes one held for another", () => {
    const held = run(
      goto({ presentation: "focused" }),
      { type: "user_navigated" },
      goto({ material_id: "def67890", locator: 2 }),
      goto({ locator: 11 }),
    );
    expect(held.pendingSource).toBeNull();
    const resumed = documentSessionReducer(held, { type: "resume_follow" });
    expect(resumed.materialId).toBe("abc12345");
    expect(resumed.target?.locator).toBe(11);
  });

  it("the first goto, with nothing open, opens its document as before", () => {
    const first = run(goto({ material_id: "def67890", locator: 4, presentation: "focused" }));
    expect(first.materialId).toBe("def67890");
    expect(first.follow).toBe(true);
    expect(first.presentation).toBe("focused");
    expect(first.target?.locator).toBe(4);
    expect(first.pendingSource).toBeNull();
  });

  it("with no document tab left (agent closed it), another document is not held where no Follow pill can release it", () => {
    const closed = run(
      goto({ presentation: "focused" }),
      { type: "user_navigated" },
      {
        type: "agent",
        payload: { reader_action: "present", presentation: "closed" },
      },
    );
    expect(hasDocumentTab(closed)).toBe(false);
    const next = documentSessionReducer(
      closed,
      goto({ material_id: "def67890", locator: 5, presentation: "focused" }),
    );
    expect(next.materialId).toBe("def67890");
    expect(next.follow).toBe(true);
    expect(next.presentation).toBe("focused");
    expect(next.target?.locator).toBe(5);
    expect(next.pending).toBeNull();
  });

  it("opening a peek or closing the document drops a target held for another document", () => {
    const held = run(
      goto({ presentation: "focused" }),
      { type: "user_navigated" },
      goto({ material_id: "def67890", locator: 2 }),
    );
    expect(held.pendingSource).not.toBeNull();
    const opened = documentSessionReducer(held, {
      type: "open",
      materialId: "abc12345",
      material,
      presentation: "focused",
      target: { locator: 9, emphasis: "highlight" },
    });
    expect(opened.pending).toBeNull();
    expect(opened.pendingSource).toBeNull();
    const closed = documentSessionReducer(held, { type: "present", presentation: "closed" });
    expect(closed.pendingSource).toBeNull();
  });

  it("user navigation with nothing open is a no-op", () => {
    expect(run({ type: "user_navigated" })).toEqual(INITIAL_DOCUMENT_SESSION);
  });
});

describe("agent size requests under manual control", () => {
  it("a goto asking for focused does not shrink a workspace the user is reading in", () => {
    const taken = run(
      goto({ presentation: "focused" }),
      { type: "present", presentation: "workspace" },
      { type: "user_navigated" },
    );
    const later = documentSessionReducer(taken, goto({ locator: 8, presentation: "focused" }));
    expect(later.presentation).toBe("workspace");
    expect(later.reveal).toBe(taken.reveal);
    expect(later.pendingPresentation).toBe("focused");
    const resumed = documentSessionReducer(later, { type: "resume_follow" });
    expect(resumed.presentation).toBe("focused");
    expect(resumed.target?.locator).toBe(8);
    expect(resumed.pendingPresentation).toBeNull();
  });

  it("present workspace is held too, but present minimized/closed apply at once", () => {
    const taken = run(goto({ presentation: "focused" }), { type: "user_navigated" });
    const held = documentSessionReducer(taken, {
      type: "agent",
      payload: { reader_action: "present", presentation: "workspace" },
    });
    expect(held.presentation).toBe("focused");
    expect(held.pendingPresentation).toBe("workspace");
    const minimised = documentSessionReducer(held, {
      type: "agent",
      payload: { reader_action: "present", presentation: "minimized" },
    });
    expect(minimised.presentation).toBe("minimized");
  });

  it("the user's own size choice drops a held agent request", () => {
    const held = run(
      goto({ presentation: "focused" }),
      { type: "user_navigated" },
      goto({ presentation: "workspace" }),
    );
    const chosen = documentSessionReducer(held, { type: "present", presentation: "focused" });
    expect(chosen.pendingPresentation).toBeNull();
    expect(documentSessionReducer(chosen, { type: "resume_follow" }).presentation).toBe("focused");
  });
});

describe("workspace layout", () => {
  it("leaves the chat shell a usable column (1837px window, 185px sidebar)", () => {
    const available = 1837 - 185;
    const { width, sheet } = workspaceLayout(available, 8);
    expect(sheet).toBe(false);
    expect(available - width - 8).toBeGreaterThanOrEqual(MIN_CHAT_COLUMN);
  });

  it("falls back to a sheet when both cannot fit", () => {
    expect(workspaceLayout(900, 8)).toEqual({ width: 884, sheet: true });
  });
});

describe("evidence anchors on a target", () => {
  const rects = [[0.1, 0.2, 0.6, 0.22]];
  const anchor = { id: "abc12345:1:3:40-90", rects, occurrence: 1, occurrences: 2 };

  it("a verified goto carries the server's rectangles to the reader", () => {
    const state = documentSessionReducer(
      INITIAL_DOCUMENT_SESSION,
      goto({ anchor }),
    );
    expect(state.target).toMatchObject({
      locator: 3,
      rects,
      evidenceId: "abc12345:1:3:40-90",
    });
  });

  it("a passage that runs on to the next page keeps its continuation", () => {
    const state = documentSessionReducer(
      INITIAL_DOCUMENT_SESSION,
      goto({ anchor: { ...anchor, continuation: { locator: 4, rects } } }),
    );
    expect(state.target?.continuation).toEqual({ locator: 4, rects });
  });

  it("an unverified goto never carries geometry, whatever the payload says", () => {
    const state = documentSessionReducer(
      INITIAL_DOCUMENT_SESSION,
      goto({ verified: false, anchor }),
    );
    expect(state.target?.rects).toBeUndefined();
    expect(state.target?.quote).toBeUndefined();
  });

  it("an older event without an anchor still targets the page and quote", () => {
    const state = documentSessionReducer(INITIAL_DOCUMENT_SESSION, goto());
    expect(state.target).toMatchObject({ locator: 3, quote: "the passage" });
    expect(state.target?.rects).toBeUndefined();
  });

  it("the held target of a user in control keeps its rectangles for Follow", () => {
    let state = documentSessionReducer(
      INITIAL_DOCUMENT_SESSION,
      goto({ presentation: "focused" }),
    );
    state = documentSessionReducer(state, { type: "user_navigated" });
    state = documentSessionReducer(state, goto({ locator: 7, anchor }));
    expect(state.target?.locator).toBe(3);
    expect(state.pending).toMatchObject({ locator: 7, rects });
    state = documentSessionReducer(state, { type: "resume_follow" });
    expect(state.target).toMatchObject({ locator: 7, rects });
  });
});

describe("carried across the first-session remount", () => {
  const scope = JSON.stringify(["session-1", "single-user", ""]);

  it("a panel mounted again with the same scope within a moment resumes the session", () => {
    const session = run(goto({ presentation: "focused" }));
    carryDocumentSession({ scope, session, shown: true }, 1_000);
    const carried = resumableDocumentSession(scope, 1_050);
    expect(carried).toMatchObject({ scope, shown: true });
    const resumed = documentSessionReducer(INITIAL_DOCUMENT_SESSION, {
      type: "resume_carried",
      session: carried!.session,
    });
    // Resumed as it was, except that it is not brought forward a second time.
    expect(resumed).toEqual({ ...session, reveal: 0 });
    expect(session.reveal).toBe(1);
    expect(resumed.target).toBe(session.target);
    dropCarriedDocumentSession();
    expect(resumableDocumentSession(scope, 1_050)).toBeUndefined();
  });

  it("is not resumed for another scope or after the moment has passed", () => {
    const session = run(goto({ presentation: "focused" }));
    carryDocumentSession({ scope, session, shown: true }, 1_000);
    expect(resumableDocumentSession(JSON.stringify(["session-2", "single-user", ""]), 1_050)).toBeUndefined();
    expect(resumableDocumentSession(scope, 3_000)).toBeUndefined();
    dropCarriedDocumentSession();
  });

  it("a target held for a user in control stays held: follow is carried, not re-applied", () => {
    const held = run(
      goto({ presentation: "focused" }),
      { type: "user_navigated" },
      goto({ locator: 9, presentation: "workspace" }),
    );
    expect(held.follow).toBe(false);
    carryDocumentSession({ scope, session: held, shown: true }, 1_000);
    const resumed = documentSessionReducer(INITIAL_DOCUMENT_SESSION, {
      type: "resume_carried",
      session: resumableDocumentSession(scope, 1_010)!.session,
    });
    dropCarriedDocumentSession();
    expect(resumed.follow).toBe(false);
    expect(resumed.target).toMatchObject({ locator: 3 });
    expect(resumed.pending).toMatchObject({ locator: 9 });
    expect(resumed.presentation).toBe("focused");
    expect(resumed.pendingPresentation).toBe("workspace");
  });

  it("never overwrites a session that has already been acted on", () => {
    const live = run(goto({ locator: 5, presentation: "focused" }));
    const older = run(goto({ locator: 2, presentation: "focused" }));
    expect(documentSessionReducer(live, { type: "resume_carried", session: older })).toBe(live);
  });
});

describe("the user put the document away (F2 rule 5)", () => {
  const present = (presentation: DocumentSessionState["presentation"]): DocumentSessionAction => ({
    type: "present",
    presentation,
  });
  const agentPresent = (presentation: DocumentSessionState["presentation"]): DocumentSessionAction => ({
    type: "agent",
    payload: { reader_action: "present", material_id: "abc12345", presentation },
  });

  it("a user minimise takes control: follow off, nothing revealed", () => {
    const open = run(goto({ presentation: "focused" }));
    const minimised = documentSessionReducer(open, present("minimized"));
    expect(minimised.presentation).toBe("minimized");
    expect(minimised.follow).toBe(false);
    expect(minimised.userHidden).toBe(true);
    expect(minimised.reveal).toBe(open.reveal);
    expect(minimised.target).toBe(open.target);
  });

  it("an agent goto asking for the panel is held under a minimised panel: the reader does not move, nothing reopens", () => {
    const minimised = run(goto({ presentation: "focused" }), present("minimized"));
    const later = documentSessionReducer(minimised, goto({ locator: 12, presentation: "focused" }));
    expect(later.presentation).toBe("minimized");
    expect(later.reveal).toBe(minimised.reveal);
    expect(later.target).toBe(minimised.target);
    expect(later.pending).toMatchObject({ locator: 12 });
    expect(later.pendingPresentation).toBe("focused");
    expect(later.heldCount).toBe(1);
    expect(later.userHidden).toBe(true);
  });

  it("an agent present focused or workspace is held too; tidying (minimise, close) still applies", () => {
    const minimised = run(goto({ presentation: "focused" }), present("minimized"));
    for (const size of ["focused", "workspace"] as const) {
      const held = documentSessionReducer(minimised, agentPresent(size));
      expect(held.presentation).toBe("minimized");
      expect(held.reveal).toBe(minimised.reveal);
      expect(held.pendingPresentation).toBe(size);
    }
    expect(documentSessionReducer(minimised, agentPresent("closed")).presentation).toBe("closed");
    const open = run(goto({ presentation: "focused" }), { type: "user_navigated" });
    expect(documentSessionReducer(open, agentPresent("minimized")).presentation).toBe("minimized");
  });

  it("a user close takes control and keeps it across the reset", () => {
    const open = run(goto({ presentation: "focused" }));
    const closed = documentSessionReducer(open, present("closed"));
    expect(hasDocumentTab(closed)).toBe(false);
    expect(closed.materialId).toBeNull();
    expect(closed.follow).toBe(false);
    expect(closed.userHidden).toBe(true);
    expect(closed.seq).toBe(open.seq);
    expect(closed.reveal).toBe(open.reveal);
    // Acted on: a session carried across the first-visit remount never overwrites it.
    expect(closed).not.toEqual(INITIAL_DOCUMENT_SESSION);
    expect(documentSessionReducer(closed, { type: "resume_carried", session: open })).toBe(closed);
  });

  it("after a close, an agent goto asking for the panel is the inline card only", () => {
    const closed = run(goto({ presentation: "focused" }), present("closed"));
    for (const presentation of ["focused", "workspace", "minimized", "peek", undefined] as const) {
      const next = documentSessionReducer(closed, goto({ locator: 3, presentation }));
      expect(next.presentation).toBe("peek");
      expect(hasDocumentTab(next)).toBe(false);
      expect(next.reveal).toBe(closed.reveal);
      expect(next.follow).toBe(false);
      expect(next.userHidden).toBe(true);
      expect(next.pending).toBeNull();
      expect(next.heldCount).toBe(0);
    }
  });

  it("after a close, a peek goto does not turn follow back on for the next focused one", () => {
    const state = run(
      goto({ presentation: "focused" }),
      present("closed"),
      goto({ locator: 2 }),
      goto({ locator: 3, presentation: "focused" }),
      agentPresent("focused"),
      agentPresent("workspace"),
      goto({ material_id: "def67890", locator: 4, presentation: "workspace" }),
    );
    expect(state.presentation).toBe("peek");
    expect(hasDocumentTab(state)).toBe(false);
    expect(state.follow).toBe(false);
    expect(state.userHidden).toBe(true);
    expect(state.reveal).toBe(1);
  });

  it("no agent action brings the document forward while the user has it put away (the reopen effect's guard)", () => {
    // The panel's reopen effect turns a reveal-opened panel over a minimised
    // document into a user `present focused`, which clears `userHidden`. The
    // agent can reach it only by bumping `reveal`: it never does here.
    const actions: DocumentSessionAction[] = [
      goto({ presentation: "focused" }),
      goto({ presentation: "workspace" }),
      goto({ presentation: "minimized" }),
      goto({ presentation: "peek" }),
      goto({}),
      goto({ material_id: "def67890", presentation: "focused" }),
      goto({ material_id: "def67890", presentation: "workspace" }),
      {
        type: "agent",
        payload: { reader_action: "annotate", material_id: "abc12345", locator: 4, quote: "q", presentation: "focused" },
      },
      agentPresent("focused"),
      agentPresent("workspace"),
      agentPresent("minimized"),
      agentPresent("peek"),
    ];
    const hidden = [
      run(goto({ presentation: "focused" }), present("minimized")),
      run(goto({ presentation: "workspace" }), { type: "user_navigated" }, present("minimized")),
      run(goto({ presentation: "focused" }), present("closed")),
      run(goto({ presentation: "focused" }), present("closed"), goto({ locator: 2 })),
    ];
    for (const start of hidden) {
      const closed = !hasDocumentTab(start);
      let state = start;
      for (const action of actions) {
        state = documentSessionReducer(state, action);
        expect(state.reveal).toBe(start.reveal);
        expect(state.userHidden).toBe(true);
        expect(state.follow).toBe(false);
        expect(isPanel(state.presentation)).toBe(false);
        // After a close the agent does not bring a tab back, not even a minimised one.
        if (closed) expect(hasDocumentTab(state)).toBe(false);
      }
    }
  });

  it("the user's own size choice (the reopen) shows the document and offers what was held", () => {
    // S2d: minimise on page 2, the agent points at page 7, the user reopens.
    const opened = run(goto({ locator: 2, presentation: "focused" }));
    const held = run(
      goto({ locator: 2, presentation: "focused" }),
      present("minimized"),
      goto({ locator: 7, presentation: "focused" }),
    );
    const reopened = documentSessionReducer(held, present("focused"));
    expect(reopened.presentation).toBe("focused");
    expect(reopened.reveal).toBe(held.reveal + 1);
    expect(reopened.userHidden).toBe(false);
    // Still where the user left it: same target, same nonce.
    expect(reopened.target).toEqual(opened.target);
    expect(reopened.follow).toBe(false);
    expect(reopened.pending).toMatchObject({ locator: 7 });
    expect(reopened.heldCount).toBe(1);
    // The wide/narrow button is the same act.
    const wide = documentSessionReducer(held, present("workspace"));
    expect(wide.userHidden).toBe(false);
    expect(wide.pendingPresentation).toBeNull();
    expect(wide.heldCount).toBe(1);
  });

  it("a reopen with nothing held restores following as it was before the minimise (owner decision)", () => {
    const followed = run(goto({ locator: 2, presentation: "focused" }), present("minimized"));
    expect(followed.follow).toBe(false);
    const reopened = documentSessionReducer(followed, present("focused"));
    expect(reopened).toMatchObject({ userHidden: false, follow: true, pending: null, heldCount: 0 });
    // So the agent's next target moves the view again.
    const next = documentSessionReducer(reopened, goto({ locator: 9 }));
    expect(next.target).toMatchObject({ locator: 9 });
    expect(next.pending).toBeNull();
  });

  it("a reopen never overrides a scroll the user made before minimising", () => {
    const scrolled = run(
      goto({ locator: 2, presentation: "focused" }),
      { type: "user_navigated" },
      present("minimized"),
    );
    const reopened = documentSessionReducer(scrolled, present("focused"));
    expect(reopened.follow).toBe(false);
    expect(reopened.userHidden).toBe(false);
  });

  it("a second minimise keeps what the first one saw", () => {
    const twice = run(
      goto({ locator: 2, presentation: "focused" }),
      present("minimized"),
      present("minimized"),
    );
    expect(documentSessionReducer(twice, present("focused")).follow).toBe(true);
  });

  it("Open document and Show hand the view back and clear the count", () => {
    const held = run(goto({ presentation: "focused" }), present("minimized"), goto({ locator: 7 }));
    const opened = documentSessionReducer(held, {
      type: "open",
      materialId: "abc12345",
      material,
      presentation: "focused",
      target: { locator: 9, emphasis: "highlight" },
    });
    expect(opened).toMatchObject({ userHidden: false, follow: true, heldCount: 0, pending: null });
    const closed = run(goto({ presentation: "focused" }), present("closed"), goto({ locator: 2 }));
    expect(
      documentSessionReducer(closed, {
        type: "open",
        materialId: "abc12345",
        material,
        presentation: "focused",
        target: { locator: 2, emphasis: "highlight" },
      }),
    ).toMatchObject({ userHidden: false, follow: true, presentation: "focused" });
    const shown = documentSessionReducer(documentSessionReducer(held, present("focused")), { type: "resume_follow" });
    expect(shown).toMatchObject({ userHidden: false, follow: true, heldCount: 0, pending: null });
    expect(shown.target).toMatchObject({ locator: 7 });
  });

  it("the count is of targets held since the user took control", () => {
    let state = run(goto({ presentation: "focused" }), { type: "user_navigated" });
    expect(state.heldCount).toBe(0);
    state = documentSessionReducer(state, goto({ locator: 7 }));
    state = documentSessionReducer(state, goto({ locator: 9, material_id: "def67890" }));
    expect(state.heldCount).toBe(2);
    state = documentSessionReducer(state, { type: "resume_follow" });
    expect(state.heldCount).toBe(0);
    // Following again: applied, not held, not counted.
    state = documentSessionReducer(state, goto({ locator: 4, material_id: "def67890" }));
    expect(state.heldCount).toBe(0);
    state = documentSessionReducer(state, { type: "user_navigated" });
    state = documentSessionReducer(state, goto({ locator: 5, material_id: "def67890" }));
    expect(state.heldCount).toBe(1);
    expect(documentSessionReducer(state, present("closed")).heldCount).toBe(0);
    expect(documentSessionReducer(state, { type: "reset" }).heldCount).toBe(0);
  });

  it("a session carried across the first-visit remount keeps the user's control", () => {
    const scope = JSON.stringify(["session-hidden", "single-user", ""]);
    const held = run(goto({ presentation: "focused" }), present("minimized"), goto({ locator: 7 }));
    carryDocumentSession({ scope, session: held, shown: true }, 1_000);
    const resumed = documentSessionReducer(INITIAL_DOCUMENT_SESSION, {
      type: "resume_carried",
      session: resumableDocumentSession(scope, 1_010)!.session,
    });
    dropCarriedDocumentSession();
    expect(resumed).toMatchObject({ userHidden: true, follow: false, heldCount: 1, presentation: "minimized" });
    const later = documentSessionReducer(resumed, goto({ locator: 9, presentation: "focused" }));
    expect(later.presentation).toBe("minimized");
    expect(later.reveal).toBe(0);
  });
});

function isPanel(presentation: DocumentSessionState["presentation"]): boolean {
  return presentation === "focused" || presentation === "workspace";
}
