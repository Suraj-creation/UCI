import { createHash } from "node:crypto";
import { expect as baseExpect, test, type Page, type Request, type Response } from "@playwright/test";

// F19/T9: real application ownership and native media, scripted external ports.
// Run only with `node scripts/e2e-fixture-stack.mjs --explainer`.
const ENABLED = process.env.DEEPTUTOR_EXPLAINER_E2E === "1"
  && process.env.DEEPTUTOR_TURN_E2E_FIXTURE === "1";
const API = process.env.E2E_API_BASE || "http://127.0.0.1:8011";
const NONCE = process.env.E2E_EXPLAINER_NONCE || "";
const TYPED = "Show one worked example, preserving the base case.";
const expect = baseExpect.configure({ timeout: 30_000 });
const hash = (text: string) => createHash("sha256").update(text, "utf8").digest("hex");
function payloadHash(value: unknown): string {
  const canonical = (item: unknown): unknown => Array.isArray(item) ? item.map(canonical)
    : item && typeof item === "object" ? Object.fromEntries(Object.keys(item).sort()
      .map(key => [key, canonical((item as Record<string, unknown>)[key])])) : item;
  return hash(JSON.stringify(canonical(value)));
}
type Unit = { id: string; kind: string; start: number; end: number };
type StoredMessage = { id: number; role: string; content: string; trace?: { turn_id?: string };
  metadata?: { lesson_units?: { v: string; units: Unit[] }; turn_status?: string } };
type Checkpoint = { batch: { messageId: string }; return_unit: string | null;
  units: Array<{ state: string; target: { key: string; source: { unitId: string } };
    narration?: { deliveryRole: string; wholeDelivery?: { naturalEnd: boolean } } }> };
type Detail = { session_id: string; messages: StoredMessage[]; preferences?: {
  parent_session_id?: string; exploration_anchor?: { source_message_id: number; unit_id: string };
  learning_experience?: Checkpoint } };
type Start = { type: string; client_submission_id: string; session_id?: string; capability?: string;
  content?: string; learning_mode?: string; tools?: string[]; lesson_continue?: { stretch_message_id: number };
  explanation_request?: { target_kind?: string; source_session_id?: string; source_message_id: number;
    source_revision: string; unit_id: string; unit_hash: string; delivery_role: string;
    question_message_id: number; answer_message_id?: number; answer_turn_id?: string;
    answer_revision?: string; answer_branch_leaf_message_id?: number } };
type Result = { script: string; script_hash: string; target_revision: string; finish_reason: string };
type Turn = { id: string; sessionId: string; submissionId?: string; result?: Result;
  done?: { status?: string; execution_kind?: string; assistant_message_id: number; user_message_id: number } };
type MediaEvent = { type: string; id: number; at: number; currentTime: number; duration: number;
  played?: number[][] };
type QuietStatus = { at: number; wall: number; pathname: string; present: boolean; status: string | null;
  resumeDisabled: boolean | null };
type ResourceEvent = { pathname: string; startedAt: number; finishedAt?: number; status?: number; error?: string };
type BoundaryEvent = ResourceEvent & { method: string; request?: unknown; response?: unknown };
type FixtureStatus = { narration_calls: number; pending_narration: number; title_tail_hold_ms: number;
  narration_generations: Array<{ session_id: string | null; turn_id: string | null }>;
  pending_title_tails: number; title_tail_holds: Array<{ session_id: string; turn_id: string;
    started_at_ms: number; released_at_ms: number | null }> };
type WireAttempt = { at: number; sequence: number; clientSubmissionId: string; sessionId?: string;
  executionKind: string; payloadSHA256: string; attempt: number };
declare global { interface Window { __explainerMedia: MediaEvent[]; __explainerMicCalls: number;
  __explainerQuietStatus: QuietStatus[];
  __explainerSubmissions: Array<{ at: number; player: { id: number; paused: boolean; ended: boolean;
    currentTime: number; duration: number } | null }> } }

async function detail(page: Page, sessionId: string): Promise<Detail> {
  const response = await page.request.get(`${API}/api/sessions/${encodeURIComponent(sessionId)}`);
  expect(response.ok(), "actual scoped session read").toBe(true);
  return response.json();
}

/** Observe finite normal setup resources; persistent SSE cannot become idle. */
function initialResources(page: Page) {
  const pending = new Set<Request>(), events: ResourceEvent[] = [];
  const byRequest = new WeakMap<Request, ResourceEvent>();
  let readyAt: number | null = null;
  const requested = (request: Request) => {
    const pathname = new URL(request.url()).pathname;
    if (request.method() !== "GET" || !["fetch", "xhr"].includes(request.resourceType())
      || !pathname.startsWith("/api/") || pathname === "/api/task-board/events") return;
    pending.add(request);
    const event = { pathname, startedAt: Date.now() };
    events.push(event); byRequest.set(request, event);
  };
  const finished = (request: Request) => {
    pending.delete(request);
    const event = byRequest.get(request); if (event) event.finishedAt = Date.now();
  };
  const failed = (request: Request) => {
    finished(request);
    const event = byRequest.get(request); if (event) event.error = request.failure()?.errorText;
  };
  const response = (response: Response) => {
    const event = byRequest.get(response.request()); if (event) event.status = response.status();
  };
  page.on("request", requested); page.on("requestfinished", finished); page.on("requestfailed", failed); page.on("response", response);
  return {
    async wait() {
      let quietSince: number | null = null;
      await expect.poll(() => {
        if (pending.size) { quietSince = null; return false; }
        quietSince ??= Date.now();
        return Date.now() - quietSince >= 500;
      }, { timeout: 30_000, intervals: [100], message: "Initial finite API resources before explicit Quiet start" }).toBe(true);
      await page.evaluate(() => new Promise<void>(resolve => requestAnimationFrame(() => requestAnimationFrame(() => resolve()))));
      readyAt = Date.now();
    },
    packet: () => ({ readyAt, finiteInitialAPIResources: events,
      strategy: "Normal finite GET fetch/XHR completion +500ms quiet +2RAFs; task-board SSE excluded" }),
    dispose() {
      page.off("request", requested); page.off("requestfinished", finished); page.off("requestfailed", failed); page.off("response", response);
    },
  };
}

function checkpointStatus(value: Record<string, unknown> | null | undefined) {
  if (!value) return null;
  const batch = value.batch as { messageId?: string } | null | undefined;
  const units = value.units as Array<{ state?: string; target?: { source?: { messageId?: string; unitId?: string } } }> | undefined;
  return { revision: value.revision, mode: value.mode, batchMessageId: batch?.messageId ?? null,
    units: units?.map(unit => ({ state: unit.state, sourceMessageId: unit.target?.source?.messageId,
      unitId: unit.target?.source?.unitId })) ?? [] };
}

function observe(page: Page) {
  const starts = new Map<string, Start>(), turns = new Map<string, Turn>();
  const pendingStarts = new Map<string, { frame: Start; sha256: string; attempts: number;
    admittedTurnId: string | null; fatal: boolean }>();
  const wireAttempts: WireAttempt[] = [], busyAdmissions: Array<WireAttempt & { reason: string; turnId: ""; retryable: true }> = [];
  const admissions: Array<{ at: number; sequence: number; clientSubmissionId: string; turnId: string }> = [];
  let sequence = 0;
  const errors: string[] = [], settlements: Array<{ status: number; request: { submission_id: string; retirement_id: string };
    receipt: { disposition?: string } }> = [];
  const speech: Array<{ status: number; request: { narration_turn_id: string };
    receipt: Record<string, unknown>; decodedAudioSHA256: string }> = [];
  const policy: BoundaryEvent[] = [], checkpoints: BoundaryEvent[] = [];
  const boundaries = new WeakMap<Request, BoundaryEvent>();
  const responseReads = new Set<Promise<void>>();
  page.on("request", request => {
    const pathname = new URL(request.url()).pathname;
    const isPolicy = pathname === "/api/sessions/capabilities";
    const isCheckpoint = pathname.endsWith("/learning-experience");
    if (!isPolicy && !isCheckpoint) return;
    const event: BoundaryEvent = { pathname, method: request.method(), startedAt: Date.now() };
    if (isCheckpoint) {
      const body = request.postDataJSON();
      event.request = { expectedRevision: body?.expected_revision, checkpoint: checkpointStatus(body?.checkpoint) };
    }
    (isPolicy ? policy : checkpoints).push(event); boundaries.set(request, event);
  });
  page.on("requestfinished", request => { const event = boundaries.get(request); if (event) event.finishedAt = Date.now(); });
  page.on("requestfailed", request => {
    const event = boundaries.get(request);
    if (event) { event.finishedAt = Date.now(); event.error = request.failure()?.errorText; }
  });
  page.on("pageerror", error => errors.push(error.message));
  page.on("websocket", socket => {
    let socketSubmissionId: string | null = null;
    socket.on("framesent", ({ payload }) => {
      const frame = JSON.parse(String(payload));
      if (frame.type !== "start_turn") return;
      const id = frame.client_submission_id as string;
      socketSubmissionId = id;
      const sha256 = payloadHash(frame), existing = pendingStarts.get(id);
      const attempt: WireAttempt = { at: Date.now(), sequence: ++sequence, clientSubmissionId: id,
        sessionId: frame.session_id, executionKind: frame.explanation_request ? "explanation_narration" : "conversation",
        payloadSHA256: sha256, attempt: (existing?.attempts ?? 0) + 1 };
      wireAttempts.push(attempt);
      if (existing && existing.sha256 !== sha256) {
        errors.push(`Same submission changed payload: ${id}`); existing.fatal = true;
      } else if (!existing) {
        starts.set(id, frame);
        pendingStarts.set(id, { frame, sha256, attempts: 0, admittedTurnId: null, fatal: false });
      }
      pendingStarts.get(id)!.attempts++;
    });
    socket.on("framereceived", ({ payload }) => {
      const frame = JSON.parse(String(payload));
      if (frame.type === "error" || frame.type === "protocol_error") {
        const id = frame.client_submission_id ?? frame.metadata?.client_submission_id;
        const pending = pendingStarts.get(id);
        // Observe the application's existing retry only. Unknown, post-admit,
        // wrong-scope and non-retryable errors remain fatal to the journey.
        const knownBusy = frame.type === "protocol_error" && frame.protocol_version === "2.0"
          && frame.error_code === "active_turn_conflict" && frame.client_submission_id === id
          && frame.retryable === true && frame.turn_id === "" && typeof id === "string" && id.length > 0
          && id === socketSubmissionId && pending && !pending.admittedTurnId && !pending.fatal
          && pending.frame.capability === "explanation_narration" && pending.frame.explanation_request != null
          && frame.execution_kind === "explanation_narration"
          && typeof pending.frame.session_id === "string" && pending.frame.session_id.length > 0
          && frame.session_id === pending.frame.session_id;
        if (knownBusy) busyAdmissions.push({ at: Date.now(), sequence: ++sequence, clientSubmissionId: id,
          sessionId: frame.session_id, executionKind: frame.execution_kind, payloadSHA256: pending.sha256,
          attempt: pending.attempts, reason: frame.error_code, turnId: frame.turn_id, retryable: frame.retryable });
        else { errors.push(JSON.stringify(frame)); if (pending) pending.fatal = true; }
      }
      if (!frame.turn_id) return;
      const id = frame.metadata?.client_submission_id ?? turns.get(frame.turn_id)?.submissionId ?? socketSubmissionId;
      const pending = pendingStarts.get(id);
      if (pending) {
        if (pending.admittedTurnId && pending.admittedTurnId !== frame.turn_id) errors.push(`Duplicate turn for submission: ${id}`);
        pending.admittedTurnId = frame.turn_id;
      }
      const turn: Turn = turns.get(frame.turn_id) ?? { id: frame.turn_id, sessionId: frame.session_id };
      if (frame.type === "session") {
        turn.submissionId = id;
        admissions.push({ at: Date.now(), sequence: ++sequence, clientSubmissionId: id, turnId: frame.turn_id });
      }
      if (frame.type === "result" && frame.metadata?.result) turn.result = frame.metadata.result;
      if (frame.type === "done") turn.done = frame.metadata;
      turns.set(frame.turn_id, turn);
    });
  });
  page.on("response", response => {
    const read = (async () => {
      const pathname = new URL(response.url()).pathname;
      const event = boundaries.get(response.request());
      if (event) {
        event.status = response.status();
        const body = await response.json().catch(() => null);
        event.response = pathname === "/api/sessions/capabilities"
          ? { lessonExperience: body?.lesson_experience, submissionReplacement: body?.submission_replacement,
            atomicRetirement: body?.atomic_submission_retirement, checkpointCAS: body?.learning_experience_cas,
            explanationNarration: body?.explanation_narration, strictNarration: body?.strict_narration }
          : checkpointStatus(body);
      }
      if (pathname.endsWith("/submission-settlement")) settlements.push({ status: response.status(),
        request: response.request().postDataJSON(), receipt: await response.json() });
      if (pathname.endsWith("/voice/narration")) {
        const body = await response.json();
        speech.push({ status: response.status(), request: response.request().postDataJSON(), receipt: body.receipt,
          decodedAudioSHA256: createHash("sha256").update(Buffer.from(body.audio_base64 ?? "", "base64")).digest("hex") });
      }
      if (pathname.endsWith("/voice/tts") || pathname.endsWith("/voice/stt")) errors.push(`Unexpected ordinary voice route: ${pathname}`);
    })().catch(error => { errors.push(`Response observation: ${String(error)}`); });
    responseReads.add(read); void read.finally(() => responseReads.delete(read));
  });
  return { starts, turns, errors, settlements, speech, wireAttempts, busyAdmissions, admissions,
    ordinary: () => [...turns.values()].filter(turn => turn.done?.status === "completed"
      && turn.done.execution_kind !== "explanation_narration" && !turn.result),
    derived: () => [...starts.values()].filter(start => start.capability === "explanation_narration"),
    async packet() {
      await Promise.allSettled([...responseReads]);
      return { starts: [...starts.values()], logicalStarts: starts.size, wireAttempts, busyAdmissions, admissions,
        turns: [...turns.values()], errors, settlements, speech, policy, checkpoints };
    },
  };
}

async function control(page: Page, delay?: number) {
  const response = delay === undefined
    ? await page.request.get(`${API}/__e2e_explainer__/status`, { headers: { "X-Explainer-Fixture": NONCE } })
    : await page.request.post(`${API}/__e2e_explainer__/timing`, {
      headers: { "X-Explainer-Fixture": NONCE }, data: { next_narration_delay_ms: delay },
    });
  expect(response.ok(), "isolated fixture status/timing").toBe(true);
  const state = await response.json();
  expect(state).toMatchObject({ isolated: true, scripted: true, interactive: false, transport: "silent-pcm-native-audio" });
  expect(state.excluded_background_tasks).toEqual(["chat_starters", "chat_ask_hint"]);
  expect(state.title_tail_hold_ms).toBe(1800);
  return state as FixtureStatus;
}

async function selectUnit(page: Page, unitId: string) {
  // A real DOM selection/mouseup; never invoke React callbacks or fabricate a
  // renderer/completion/delivery receipt.
  await page.locator(`[data-unit-id="${unitId}"]`).evaluate(host => {
    const paragraph = host.querySelector("p") ?? host;
    const range = document.createRange(); range.selectNodeContents(paragraph);
    const selection = window.getSelection()!; selection.removeAllRanges(); selection.addRange(range);
    host.dispatchEvent(new MouseEvent("mouseup", { bubbles: true }));
  });
}

test.describe("F19 complete Quiet journey", () => {
  test.skip(!ENABLED, "explicit isolated explainer fixture required");
  test.describe.configure({ mode: "serial" });

  for (const interruption of ["generation", "audio"] as const) test(`retains typed input during ${interruption}, promotes, returns to unfinished B and explicitly continues`, async ({ page, context }, testInfo) => {
    test.setTimeout(180_000);
    expect(["127.0.0.1", "localhost", "[::1]"]).toContain(new URL(API).hostname);
    expect(["127.0.0.1", "localhost", "[::1]"]).toContain(new URL(testInfo.project.use.baseURL!).hostname);
    expect(NONCE).not.toBe("");
    await context.addInitScript(() => {
      localStorage.setItem("deeptutor-language", "en");
      window.__explainerMedia = []; window.__explainerMicCalls = 0; window.__explainerSubmissions = [];
      window.__explainerQuietStatus = [];
      let previousStatus = "";
      const sampleStatus = () => {
        const group = document.querySelector('[role="group"][aria-label="Quiet lesson"]');
        const resume = group && [...group.querySelectorAll("button")].find(button => button.textContent === "Resume");
        const value = { pathname: location.pathname, present: Boolean(group),
          status: group?.querySelector('[role="status"]')?.textContent ?? null,
          resumeDisabled: resume?.disabled ?? null };
        const key = JSON.stringify(value);
        if (key !== previousStatus) {
          previousStatus = key;
          window.__explainerQuietStatus.push({ at: performance.now(), wall: Date.now(), ...value });
        }
      };
      // Public DOM observation only; no coordinator reads/callbacks or receipts.
      new MutationObserver(sampleStatus).observe(document, { childList: true, subtree: true, attributes: true, characterData: true });
      sampleStatus();
      let nextId = 0;
      let latest: HTMLMediaElement | null = null;
      const play = HTMLMediaElement.prototype.play, pause = HTMLMediaElement.prototype.pause;
      const ids = new WeakMap<HTMLMediaElement, number>();
      document.addEventListener("keydown", event => {
        if (event.key !== "Enter" || (event.target as HTMLElement)?.getAttribute("placeholder")
          !== "Ask anything about this question, your answer, or the AI judgment.") return;
        window.__explainerSubmissions.push({ at: performance.now(), player: latest ? {
          id: ids.get(latest)!, paused: latest.paused, ended: latest.ended,
          currentTime: latest.currentTime, duration: latest.duration,
        } : null });
      }, true);
      HTMLMediaElement.prototype.play = function () {
        latest = this;
        this.playbackRate = 4;
        if (!ids.has(this)) {
          ids.set(this, ++nextId);
          for (const type of ["ended", "seeking", "error"]) this.addEventListener(type, () => {
            window.__explainerMedia.push({ type, id: ids.get(this)!, at: performance.now(),
              currentTime: this.currentTime, duration: this.duration,
              played: Array.from({ length: this.played.length }, (_, index) => [this.played.start(index), this.played.end(index)]) });
          });
        }
        window.__explainerMedia.push({ type: "play", id: ids.get(this)!, at: performance.now(), currentTime: this.currentTime, duration: this.duration });
        return play.call(this);
      };
      HTMLMediaElement.prototype.pause = function () {
        window.__explainerMedia.push({ type: "pause", id: ids.get(this) ?? 0, at: performance.now(), currentTime: this.currentTime, duration: this.duration });
        return pause.call(this);
      };
      if (navigator.mediaDevices?.getUserMedia) navigator.mediaDevices.getUserMedia = async () => {
        window.__explainerMicCalls++; throw new Error("Quiet must not request a microphone");
      };
    });
    const evidence = observe(page);
    const setupResources = initialResources(page);
    const plays = () => page.evaluate(() => window.__explainerMedia.filter(event => event.type === "play"));
    const checkpoint = async () => (await detail(page, rootId)).preferences?.learning_experience;
    let rootId = "";
    const fixtureStates: { before?: FixtureStatus; afterInitialAB?: FixtureStatus; afterTeaching?: FixtureStatus } = {};
    let beforeReload: { media: MediaEvent[]; submissions: Window["__explainerSubmissions"];
      micCalls: number; quietStatus: QuietStatus[] } | null = null;
    try {
      fixtureStates.before = await control(page, 0);
      const tools = await page.request.put(`${API}/api/settings/enabled-tools`, { data: { enabled_tools: [] } });
      expect(tools.ok()).toBe(true);
      const loaded = page.waitForResponse(response => new URL(response.url()).pathname.endsWith("/api/tools"));
      void loaded.catch(() => {});
      await page.goto("/chat", { waitUntil: "domcontentloaded" });
      expect((await (await loaded).json()).enabled_optional_tools).toEqual([]);
      const composer = page.getByRole("textbox").last();
      await expect(composer).toBeVisible();
      // Observe finite normal setup rather than networkidle: task-board SSE
      // intentionally stays open. Live policy deadlines remain unchanged.
      await setupResources.wait();
      setupResources.dispose();
      await composer.fill("Teach me recursion. [[e2e:explainer-two-concepts]]");
      const quietMode = page.getByRole("radio", { name: "Quiet", exact: true });
      await page.locator("label").filter({ has: quietMode }).click();
      await expect(quietMode).toBeChecked();
      await composer.press("Enter");
      await expect.poll(() => evidence.ordinary().length).toBe(1);
      const rootTurn = evidence.ordinary()[0]; rootId = rootTurn.sessionId;
      await expect(page).toHaveURL(url => url.pathname === `/chat/${rootId}`);
      const root = await detail(page, rootId);
      const source = root.messages.find(message => message.id === rootTurn.done!.assistant_message_id)!;
      const units = source.metadata?.lesson_units?.units.filter(unit => unit.kind !== "next") ?? [];
      expect(units).toHaveLength(2);
      const [a, b] = units;
      await expect.poll(async () => (await plays()).length).toBe(2);
      // No interruption/cancellation has occurred: this is the exact busy
      // retry budget proof, before later jobs may legitimately retire unsent.
      fixtureStates.afterInitialAB = await control(page);
      expect(evidence.derived()).toHaveLength(2);
      expect(evidence.derived().map(start => start.explanation_request?.unit_id)).toEqual([a.id, b.id]);
      expect(fixtureStates.afterInitialAB.narration_calls - fixtureStates.before.narration_calls).toBe(2);
      const initialCalls = fixtureStates.afterInitialAB.narration_generations.slice(fixtureStates.before.narration_generations.length);
      expect(initialCalls).toHaveLength(2);
      for (const start of evidence.derived()) {
        const turnIds = new Set(evidence.admissions.filter(item => item.clientSubmissionId === start.client_submission_id).map(item => item.turnId));
        expect(turnIds.size).toBe(1);
        expect(initialCalls.filter(call => call.session_id === rootId && turnIds.has(call.turn_id!))).toHaveLength(1);
      }
      const firstStart = evidence.derived().find(start => start.explanation_request?.unit_id === a.id)!;
      expect(firstStart, "first Home narration was requested").toBeDefined();
      const firstBusy = evidence.busyAdmissions.filter(item => item.clientSubmissionId === firstStart.client_submission_id);
      expect(firstBusy.length, "actual WS busy while root title tail retains its lease").toBeGreaterThan(0);
      const firstAttempts = evidence.wireAttempts.filter(item => item.clientSubmissionId === firstStart.client_submission_id);
      expect(firstAttempts.length).toBeGreaterThan(1);
      expect(new Set(firstAttempts.map(item => item.payloadSHA256)).size).toBe(1);
      const firstAdmissions = evidence.admissions.filter(item => item.clientSubmissionId === firstStart.client_submission_id);
      expect(new Set(firstAdmissions.map(item => item.turnId)).size).toBe(1);
      expect(firstAdmissions.every(item => item.sequence > firstBusy.at(-1)!.sequence)).toBe(true);
      expect(firstBusy.every(busy => firstAttempts.some(attempt => attempt.sequence > busy.sequence
        && attempt.payloadSHA256 === busy.payloadSHA256))).toBe(true);
      await expect.poll(async () => (await checkpoint())?.units.map(unit => unit.state)).toEqual(["completed", "started"]);
      const interruptedB = (await plays())[1];
      expect(await page.evaluate(id => window.__explainerMedia.some(event => event.id === id && event.type === "ended"), interruptedB.id)).toBe(false);

      await control(page, interruption === "generation" ? 10000 : 0);
      await selectUnit(page, b.id);
      await page.getByRole("toolbar", { name: "Learning actions" }).getByRole("button", { name: "Analogy", exact: true }).click();
      const floating = page.getByRole("dialog", { name: "Analogy", exact: true });
      await expect(floating).toBeVisible();
      await expect.poll(() => evidence.ordinary().length).toBe(2);
      if (interruption === "generation") await expect.poll(async () => (await control(page)).pending_narration).toBe(1);
      else await expect.poll(async () => (await plays()).length).toBe(3);
      const beforePromotion = await plays();
      const startsBeforePromotion = evidence.starts.size;
      await floating.getByRole("button", { name: "Continue in Little Aven" }).click();
      const tutor = page.getByPlaceholder("Ask anything about this question, your answer, or the AI judgment.");
      await expect(tutor).toBeVisible();
      expect(evidence.starts.size, "promotion reuses the existing request").toBe(startsBeforePromotion);
      expect(await plays(), "promotion reuses the existing player").toEqual(beforePromotion);
      await tutor.fill(TYPED);
      // Assert the named boundary after all promotion/fill work, immediately
      // before submission. Audio is also sampled by a capture-phase Enter
      // listener, before the application's interruption handler can pause it.
      if (interruption === "generation") expect((await control(page)).pending_narration).toBe(1);
      await tutor.press("Enter");
      if (interruption === "audio") {
        const submission = await page.evaluate(() => window.__explainerSubmissions.at(-1));
        expect(submission?.player).toMatchObject({ id: beforePromotion.at(-1)!.id, paused: false, ended: false });
        expect(submission!.player!.currentTime).toBeLessThan(submission!.player!.duration);
      }
      await expect.poll(() => evidence.ordinary().length).toBe(3);
      const childId = evidence.ordinary()[1].sessionId;
      expect(evidence.ordinary()[2].sessionId).toBe(childId);
      await expect.poll(async () => (await plays()).length).toBe(beforePromotion.length + 1);
      expect(evidence.errors).toEqual([]);
      const beforeClose = evidence.derived().length;
      await page.getByRole("button", { name: "Close viewer", exact: true }).click();
      await expect(tutor).toBeHidden();

      // Close returns to the same batch: recap may orient the learner, but only
      // the subsequent full natural playback can complete unfinished B.
      await expect.poll(() => evidence.derived().slice(beforeClose).map(start => start.explanation_request?.delivery_role)).toEqual(["recap"]);
      expect((await checkpoint())?.units.find(unit => unit.target.source.unitId === b.id)?.state).not.toBe("completed");
      await expect.poll(() => evidence.derived().slice(beforeClose).map(start => start.explanation_request?.delivery_role), { timeout: 30000 }).toEqual(["recap", "full"]);
      await expect.poll(async () => (await checkpoint())?.units.map(unit => unit.state), { timeout: 30000 }).toEqual(["completed", "completed"]);
      const returned = (await checkpoint())!;
      expect(returned.batch.messageId).toBe(String(source.id));
      expect(returned.return_unit).toBeNull();
      expect(returned.units[1].narration).toMatchObject({ deliveryRole: "full", wholeDelivery: { naturalEnd: true } });
      const returnedPlays = await plays();
      expect(returnedPlays).toHaveLength(beforePromotion.length + 3); // typed, recap B, full B
      const fullB = returnedPlays.at(-1)!;
      const media = await page.evaluate(() => window.__explainerMedia);
      const fullBEnd = media.find(event => event.id === fullB.id && event.type === "ended");
      expect(fullB.currentTime, "full B begins from zero").toBeLessThanOrEqual(0.05);
      expect(fullBEnd, "native full B ended before completion").toBeDefined();
      expect(fullBEnd!.currentTime).toBeGreaterThanOrEqual(fullBEnd!.duration - 0.05);
      expect(fullBEnd!.played).toHaveLength(1);
      expect(fullBEnd!.played![0][0]).toBeLessThanOrEqual(0.05);
      expect(fullBEnd!.played![0][1]).toBeGreaterThanOrEqual(fullBEnd!.duration - 0.05);
      expect(media.filter(event => event.id === fullB.id && ["seeking", "error"].includes(event.type))).toEqual([]);
      expect(evidence.ordinary()).toHaveLength(3);
      expect((await detail(page, rootId)).messages).toHaveLength(2);

      const child = await detail(page, childId);
      expect(child.preferences).toMatchObject({ parent_session_id: rootId,
        exploration_anchor: { source_message_id: source.id, unit_id: b.id } });
      expect(child.messages.filter(message => message.role === "user")).toHaveLength(2);
      expect(child.messages.filter(message => message.role === "user")[1].content).toBe(TYPED);
      expect([...evidence.starts.values()].filter(start => start.capability !== "explanation_narration")[2].content).toBe(TYPED);
      for (const start of evidence.derived()) {
        const request = start.explanation_request!;
        const unit = units.find(unit => unit.id === request.unit_id)!;
        const raw = Array.from(source.content).slice(unit.start, unit.end).join("");
        expect(request).toMatchObject({ source_message_id: source.id,
          source_revision: hash(source.content), unit_hash: hash(raw.normalize("NFC").replace(/\s/g, "")) });
        if (request.target_kind === "exploration_answer") {
          const answer = child.messages.find(message => message.id === request.answer_message_id)!;
          expect(start.session_id).toBe(childId);
          expect(request).toMatchObject({ source_session_id: rootId, answer_revision: hash(answer.content), answer_turn_id: answer.trace?.turn_id,
            answer_branch_leaf_message_id: answer.id });
          expect(child.messages.find(message => message.id === request.question_message_id)?.role).toBe("user");
        } else {
          expect(start.session_id).toBe(rootId);
          expect(request.question_message_id).toBe(rootTurn.done!.user_message_id);
        }
      }
      expect(evidence.derived().slice(beforeClose).map(start => start.explanation_request?.unit_id)).toEqual([b.id, b.id]);
      expect(evidence.derived().filter(start => start.explanation_request?.unit_id === a.id)).toHaveLength(1);
      expect([...evidence.starts.values()].every(start => Array.isArray(start.tools) && !start.tools.length)).toBe(true);
      const retirementIds = new Map<string, string>();
      expect(evidence.settlements.length).toBeGreaterThan(0);
      for (const settlement of evidence.settlements) {
        expect(settlement.status).toBe(200);
        const previous = retirementIds.get(settlement.request.submission_id);
        if (previous) expect(settlement.request.retirement_id).toBe(previous);
        retirementIds.set(settlement.request.submission_id, settlement.request.retirement_id);
      }
      for (const speech of evidence.speech) {
        expect(speech.status).toBe(200);
        const result = evidence.turns.get(speech.request.narration_turn_id)?.result;
        expect(result).toBeDefined();
        expect(result).toMatchObject({ finish_reason: "stop", script_hash: hash(result!.script) });
        expect(speech.receipt).toMatchObject({ coverage: "whole", truncated: false, preparation_policy: "spoken_prose_v1",
          target_revision: result!.target_revision, narration_revision: result!.script_hash,
          raw_script_sha256: result!.script_hash, audio_sha256: speech.decodedAudioSHA256 });
      }
      // Later input may cancel before admission or the completion port. Keep
      // per-admitted identity exact without equating all sends to generations.
      fixtureStates.afterTeaching = await control(page);
      const teachingCalls = fixtureStates.afterTeaching.narration_generations.slice(fixtureStates.before.narration_generations.length);
      for (const start of evidence.starts.values()) {
        const attempts = evidence.wireAttempts.filter(item => item.clientSubmissionId === start.client_submission_id);
        expect(new Set(attempts.map(item => item.payloadSHA256)).size).toBe(1);
      }
      for (const start of evidence.derived()) {
        const admitted = evidence.admissions.filter(item => item.clientSubmissionId === start.client_submission_id);
        const turnIds = new Set(admitted.map(item => item.turnId));
        expect(turnIds.size).toBeLessThanOrEqual(1);
        for (const turnId of turnIds) {
          const calls = teachingCalls.filter(call => call.turn_id === turnId && call.session_id === start.session_id);
          expect(calls.length).toBeLessThanOrEqual(1);
          const turn = evidence.turns.get(turnId);
          if (turn?.result && turn.done?.status === "completed") expect(calls).toHaveLength(1);
        }
      }
      const titleHolds = fixtureStates.afterTeaching.title_tail_holds.filter(item => item.session_id === rootId);
      expect(titleHolds).toHaveLength(1);
      expect(titleHolds[0]).toMatchObject({ turn_id: rootTurn.id, released_at_ms: expect.any(Number) });
      await page.getByRole("button", { name: "Continue", exact: true }).click();
      await expect.poll(() => evidence.ordinary().length).toBe(4);
      const continuation = [...evidence.starts.values()].filter(start => start.capability !== "explanation_narration").at(-1)!;
      expect(continuation).toMatchObject({ session_id: rootId, content: "Continue the lesson.",
        lesson_continue: { stretch_message_id: source.id } });
      expect((await detail(page, rootId)).messages.at(-1)?.content).toContain("The fixture saw the exploration summary.");
      expect(await page.evaluate(() => window.__explainerMicCalls)).toBe(0);
      await page.getByRole("group", { name: "Quiet lesson", exact: true }).getByRole("button", { name: "Stop", exact: true }).click();
      beforeReload = await page.evaluate(() => ({ media: window.__explainerMedia,
        submissions: window.__explainerSubmissions, micCalls: window.__explainerMicCalls,
        quietStatus: window.__explainerQuietStatus }));
      const startsBeforeReload = evidence.starts.size;
      await page.reload({ waitUntil: "domcontentloaded" });
      await expect(page.locator(`[data-chat-message-id="${source.id}"]`)).toBeVisible();
      // A restored checkpoint never authorizes speech, even after a normal
      // explicit continuation. Observe through two normal policy poll intervals.
      await page.waitForTimeout(4200);
      expect(evidence.starts.size).toBe(startsBeforeReload);
      expect(await plays()).toHaveLength(0);
      expect(await page.evaluate(() => window.__explainerMicCalls)).toBe(0);
      expect(evidence.errors).toEqual([]);
    } finally {
      setupResources.dispose();
      await testInfo.attach("quiet-journey-evidence", { contentType: "application/json", body: Buffer.from(JSON.stringify({
        content: "SCRIPTED", media: "silent PCM/native Audio at 4x; no acoustic claim", ...await evidence.packet(),
        excludedBackgroundTasks: ["chat_starters", "chat_ask_hint"],
        fixtureStates,
        initialResources: setupResources.packet(),
        beforeReload,
        currentDocument: await page.evaluate(() => ({ media: window.__explainerMedia,
          submissions: window.__explainerSubmissions, micCalls: window.__explainerMicCalls,
          quietStatus: window.__explainerQuietStatus })).catch(() => null),
      }, null, 2)) });
    }
  });
});
