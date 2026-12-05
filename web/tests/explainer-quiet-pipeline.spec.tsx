import { createHash, webcrypto } from "node:crypto";
import { useLayoutEffect, useState } from "react";
import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { ExplanationProvider } from "@/context/ExplanationContext";
import { LittleAvenExplanationBridge } from "@/features/chat/components/LittleAvenExplanationBridge";
import { QuizFollowupProvider, type QuizFollowupTabContext } from "@/context/QuizFollowupContext";
import SelectionLearningLayer from "@/components/chat/home/SelectionLearningLayer";
import QuizFollowupTabBody from "@/components/quiz/QuizFollowupTabBody";
import type { SessionViewerPanelHandle } from "@/components/chat/home/SessionViewerPanel";
import { verifiedSelectionUnit } from "@/lib/selection-tutor";
import { initI18n } from "@/i18n/init";
import { createExplanationCoordinator } from "@/features/chat/model/explanation";
import { useQuietFoundation } from "@/hooks/useQuietFoundation";
import { InteractiveLessonControls } from "@/features/chat/components/InteractiveLessonControls";
import { openInteractiveVoiceCapture, type InteractiveCaptureOptions } from "@/lib/interactive-voice-capture";
import LessonUnits from "@/components/chat/home/LessonUnits";
import { lessonUnitsMetadata, unitHash } from "@/lib/lesson-units";
const hash = (value: string) => createHash("sha256").update(value).digest("hex");
const script = "The full explanation reaches its final clause.";
const scriptHash = hash(script);
const caps = { reader: true, generation: true, explainer: true, quiet: true, interactive: true, explanation_narration: true, strict_narration: true,
  atomic_retirement: true, guarded_admission: true, checkpoint_cas: true };
const jobs = new Map<string, string>();
const jobSessions = new Map<string, string>();
const commands: Array<Record<string, unknown>> = [];
const dynamicImports = vi.hoisted(() => ({ pending: [] as Promise<unknown>[], display: null as Promise<void> | null }));
const childAnswer = "A focused clarification of the second concept.";
const childQuestion = "Explain this";
let turnSequence = 0;
initI18n("en");
vi.mock("@/lib/recovery-principal", () => ({ recoveryPrincipal: () => "user", RECOVERY_PRINCIPAL_CHANGED: "fixture:principal-changed" }));
vi.mock("@/components/quiz/FollowupChatComposer", () => ({ default: () => null }));
vi.mock("@/lib/interactive-voice-capture", () => ({ openInteractiveVoiceCapture: vi.fn() }));
vi.mock("next/dynamic", async () => {
  const { createElement, lazy, Suspense } = await import("react");
  return { default: (loader: () => Promise<{ default: React.ComponentType<object> }>) => {
    const loading = loader();
    dynamicImports.pending.push(loading);
    const Loaded = lazy(() => {
      return loading.then(async module => { await dynamicImports.display; return module; });
    });
    return (props: object) => createElement(Suspense, { fallback: null }, createElement(Loaded, props));
  } };
});
class FakeSocket {
  readyState = 0;
  listeners: Record<string, Array<(event: { data: string }) => void>> = {};
  constructor() { queueMicrotask(() => { this.readyState = 1; this.emit("open", ""); }); }
  addEventListener(type: string, listener: (event: { data: string }) => void) { (this.listeners[type] ??= []).push(listener); }
  emit(type: string, data: string) { this.listeners[type]?.forEach(listener => listener({ data })); }
  send(raw: string) {
    const command = JSON.parse(raw);
    if (command.type !== "start_turn") return;
    commands.push(command);
    const derived = command.capability === "explanation_narration";
    const sessionId = derived ? command.session_id : "child";
    const turnId = derived ? `derived-${++turnSequence}-${command.explanation_request.unit_id}` : "child-turn";
    jobs.set(command.client_submission_id, turnId);
    jobSessions.set(command.client_submission_id, sessionId);
    const frame = (type: string, seq: number, metadata: Record<string, unknown>) => this.emit("message", JSON.stringify({
      protocol_version: "2.0", type, turn_id: turnId, session_id: sessionId, seq, timestamp: seq, content: "", source: derived ? "explanation_narration" : "chat", stage: "",
      metadata: { execution_kind: derived ? "explanation_narration" : "conversation", ...metadata },
    }));
    queueMicrotask(() => {
      frame("session", 1, { client_submission_id: command.client_submission_id });
      if (!derived) {
        this.emit("message", JSON.stringify({ protocol_version: "2.0", type: "content", turn_id: turnId,
          session_id: sessionId, seq: 2, timestamp: 2, source: "chat", stage: "responding", content: childAnswer, metadata: {} }));
        frame("done", 3, { status: "completed", user_message_id: 3, assistant_message_id: 4 });
        return;
      }
      frame("result", 2, { result: { v: 1, narration_turn_id: turnId,
        target_revision: command.explanation_request.answer_revision || command.explanation_request.unit_hash, narration_revision: scriptHash,
        delivery_role: command.explanation_request.delivery_role, script, script_hash: scriptHash,
        language: command.explanation_request.language, prompt_version: "narration-v1", model_binding: { profile_id: "test", model_id: "fake" }, finish_reason: "stop", usage: {} } });
      frame("done", 3, { status: "completed" });
    });
  }
  close() { this.readyState = 3; }
}
const audios: FakeAudio[] = [];
class FakeAudio {
  currentTime = 0; duration = 3; played = { length: 1, start: () => 0, end: () => 3 } as TimeRanges;
  onended: (() => void) | null = null; onerror: (() => void) | null = null; onseeking: (() => void) | null = null;
  constructor() { audios.push(this); }
  play = vi.fn().mockResolvedValue(undefined); pause = vi.fn();
}
afterEach(() => { vi.unstubAllGlobals(); audios.length = 0; commands.length = 0; jobs.clear(); jobSessions.clear();
  dynamicImports.pending.length = 0; dynamicImports.display = null; });
// Keep Vite's cold module transformation in setup, outside timed user actions.
await Promise.all(dynamicImports.pending);
it.each([{ mode: "quiet", recover: false }, { mode: "interactive", recover: false }, { mode: "interactive", recover: true }] as const)(
  "$mode recovery=$recover teaches two concepts, answers through the shared pipeline and returns without another batch", async ({ mode, recover }) => {
  vi.stubGlobal("crypto", webcrypto); vi.stubGlobal("WebSocket", FakeSocket); vi.stubGlobal("Audio", FakeAudio);
  Object.defineProperty(URL, "createObjectURL", { configurable: true, value: () => "blob:verified" });
  Object.defineProperty(URL, "revokeObjectURL", { configurable: true, value: vi.fn() });
  let revision = 0; const narrationBodies: Array<Record<string, string>> = []; const writes: number[] = [];
  const retirementIds = new Map<string, string>();
  const content = "First concept.\n\nSecond concept.";
  const second = lessonUnitsMetadata(content).units[1];
  const selection = { selectedText: "Second concept.", parentSessionId: "home", sourceMessageId: 2,
    sourceMessageText: content, sourceMessageRole: "assistant" as const, unitContract: "lu1", unitId: second.id, unitHash: unitHash("Second concept.") };
  const childContext = { questionKey: "floating-child", followupSessionId: null, language: "de", tutorSelection: selection,
    userAnswer: "", isCorrect: null, answerImages: [], aiJudgment: "", parentQuizSessionId: null, notebookEntryId: null, tabLabel: "Little Aven",
    question: { question_id: "floating-child", question: "Second concept.", question_type: "concept", correct_answer: "", explanation: "" },
    tutorNesting: { depth: 1, crumbs: [], parentTabId: null, root: { messageId: 2, unitId: second.id } } } satisfies QuizFollowupTabContext;
  const fetch = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const path = String(input);
    const pathname = new URL(path, "http://fixture").pathname;
    if (pathname === "/api/voice/stt") return new Response(JSON.stringify({ text: await recognized }));
    if (path.includes("learning-experience")) {
      const body = JSON.parse(init?.body as string); writes.push(body.expected_revision);
      expect(body.expected_revision).toBe(revision); revision++;
      return new Response(JSON.stringify({ ...body.checkpoint, revision }), { status: 200 });
    }
    if (path.includes("submission-settlement")) {
      const body = JSON.parse(init?.body as string);
      const previous = retirementIds.get(body.submission_id);
      if (previous && previous !== body.retirement_id) return new Response(JSON.stringify({ detail: "Already superseded by another retirement" }), { status: 409 });
      retirementIds.set(body.submission_id, body.retirement_id);
      return new Response(JSON.stringify({ disposition: "settled", session_id: jobSessions.get(body.submission_id), turn_id: jobs.get(body.submission_id) }), { status: 200 });
    }
    if (pathname === "/api/sessions/home") return new Response(JSON.stringify({ session_id: "home", messages: [
      { id: 1, role: "user", content: "Teach me" }, { id: 2, role: "assistant", content, metadata: { turn_status: "completed", lesson_units: lessonUnitsMetadata(content) } },
    ] }));
    if (pathname === "/api/sessions/child") return new Response(JSON.stringify({ session_id: "child", preferences: {
      parent_session_id: "home", exploration_anchor: { source_message_id: 2, unit_contract: "lu1", unit_id: second.id, unit_hash: selection.unitHash },
    }, messages: [{ id: 3, role: "user", content: childQuestion }, { id: 4, role: "assistant", content: childAnswer,
      metadata: { turn_id: "child-turn", turn_status: "completed" } }] }));
    if (path.includes("/voice/narration")) {
      const body = JSON.parse(init?.body as string); narrationBodies.push(body);
      const audio = "complete audio";
      return new Response(JSON.stringify({ audio_base64: Buffer.from(audio).toString("base64"), media_type: "audio/mpeg", receipt: {
        v: 1, narration_revision: body.expected_script_revision, target_revision: body.expected_target_revision,
        raw_script_sha256: scriptHash, raw_script_chars: Array.from(script).length,
        prepared_script_sha256: scriptHash, prepared_script_chars: Array.from(script).length,
        preparation_policy: "spoken_prose_v1", preparation_version: 1, effective_budget: 3000,
        coverage: "whole", truncated: false, audio_sha256: hash(audio), media_type: "audio/mpeg",
      } }), { status: 200 });
    }
    throw new Error(`Unexpected route ${path}`);
  });
  vi.stubGlobal("fetch", fetch);
  const coordinator = createExplanationCoordinator();
  let foundation!: ReturnType<typeof useQuietFoundation>;
  const scope = { principal: "user", workspaceId: "" };
  let show!: (intent: NonNullable<Parameters<ReturnType<typeof useQuietFoundation>["onDisplayed"]>[0]["questionIntent"]>) => void;
  let openSelection!: () => void;
  const reveal = vi.fn();
  let captureEvents!: InteractiveCaptureOptions;
  let prepares = 0;
  let finishStt!: (text: string) => void;
  const recognized = new Promise<string>(resolve => { finishStt = resolve; });
  vi.mocked(openInteractiveVoiceCapture).mockClear();
  vi.mocked(openInteractiveVoiceCapture).mockImplementation(async events => { captureEvents = events;
    return { stop: vi.fn(), settings: { sampleRate: 16000, echoCancellation: true, noiseSuppression: true, autoGainControl: true } }; });
  function Host() {
    const [displayIntent, setDisplayIntent] = useState<Parameters<ReturnType<typeof useQuietFoundation>["onDisplayed"]>[0]["questionIntent"]>();
    const [floating, setFloating] = useState(false), [panel, setPanel] = useState(false);
    const panelRef = { current: { prepareSelectionTutorTab: async () => recover && ++prepares === 1
      ? { status: "failed" } : ({ status: "resolved_absent", tabId: "child-tab", context: childContext }),
      revealTab: () => { reveal(); setPanel(true); } } as unknown as SessionViewerPanelHandle };
    const value = useQuietFoundation({ coordinator, sessionId: "home", workspaceId: "", mode, currentScope: () => scope,
      fetchPolicy: async () => caps });
    useLayoutEffect(() => { foundation = value; show = setDisplayIntent; openSelection = () => setFloating(true); }, [value]);
    return <QuizFollowupProvider><ExplanationProvider coordinator={coordinator}><LittleAvenExplanationBridge quiet={value} />
      {mode === "interactive" ? <InteractiveLessonControls coordinator={coordinator} foundation={value} available
        viewerPanelRef={panelRef} readDocumentContext={() => undefined}
        requestTemplate={{ type: "start_turn", capability: "chat", tools: [], attachments: [], language: "de" }} /> : null}
      {displayIntent ? <LessonUnits rawContent={content} content={content} streaming={false}
        lessonUnits={lessonUnitsMetadata(content)} onDisplayed={units => { void value.onDisplayed({ messageId: 2,
          questionMessageId: 1, questionIntent: displayIntent, rawContent: content, units, turnId: "lesson", completed: true, language: "de" }); }} /> : null}
      <SelectionLearningLayer prompt={floating ? { text: selection.selectedText, sourceMessageId: 2, sourceMessageRole: "assistant",
        sourceMessageText: content, unitContract: "lu1", unitId: second.id, unitHash: selection.unitHash,
        rect: { left: 10, top: 10, right: 150, bottom: 30 } } : null}
        sessionId="home" language="de" availableActions={["explain"]} unavailableReason={null}
        viewerPanelRef={panelRef} onAsk={() => {}} onDismissPrompt={() => setFloating(false)} />
      {panel ? <QuizFollowupTabBody context={childContext} /> : null}
    </ExplanationProvider></QuizFollowupProvider>;
  }
  const view = render(<Host />);
  let intent!: NonNullable<Awaited<ReturnType<typeof foundation.prepareStart>>>;
  await act(async () => { intent = (await foundation.prepareStart())!; });
  act(() => { show(intent); });
  await waitFor(() => expect(coordinator.getSnapshot().phase).toBe("playing"));
  expect(audios).toHaveLength(1); expect(narrationBodies).toHaveLength(1);
  expect(coordinator.getSnapshot().homeTargets).toHaveLength(2);
  const first = coordinator.getSnapshot().homeTargets[0].key;
  act(() => { audios[0].currentTime = 3; audios[0].onended?.(); });
  await waitFor(() => expect(audios).toHaveLength(2));
  await waitFor(() => expect(coordinator.getSnapshot().phase).toBe("playing"));
  expect(coordinator.getSnapshot().progress[first].state).toBe("completed");
  const unitHost = document.querySelector<HTMLElement>(`[data-unit-id="${second.id}"]`)!;
  const textHost = unitHost.querySelector("p") ?? unitHost;
  const range = document.createRange(); range.selectNodeContents(textHost);
  expect(verifiedSelectionUnit(range, content, lessonUnitsMetadata(content))).toMatchObject({ unitId: second.id, unitHash: selection.unitHash });
  expect(verifiedSelectionUnit(range, content, undefined)).toEqual({});
  const crossUnit = range.cloneRange();
  crossUnit.setStart(document.querySelector("[data-unit-index='0'] p")!, 0);
  expect(verifiedSelectionUnit(crossUnit, content, lessonUnitsMetadata(content))).toEqual({});
  let audio: FakeAudio;
  if (mode === "interactive") {
    expect(openInteractiveVoiceCapture).not.toHaveBeenCalled();
    await act(async () => { fireEvent.click(screen.getByRole("button", { name: "Enable listening" })); });
    act(() => { expect(captureEvents.onOnset()).toBe(true); });
    expect(audios[1].pause).toHaveBeenCalled();
    expect(coordinator.getSnapshot().phase).toBe("capturing");
    expect(commands.filter(command => command.capability !== "explanation_narration")).toHaveLength(0);
    await act(async () => { captureEvents.onClip(new Blob(["finite speech"])); });
    expect(screen.getByText("Transcribing question")).toBeInTheDocument();
    await act(async () => { finishStt(childQuestion); });
    if (recover) {
      await waitFor(() => expect(screen.getByRole("button", { name: "Use as text" })).toBeEnabled());
      expect(commands.filter(command => command.capability !== "explanation_narration")).toHaveLength(0);
      await act(async () => { fireEvent.click(screen.getByRole("button", { name: "Use as text" })); });
    }
    await waitFor(() => expect(coordinator.getSnapshot().phase).toBe("playing"));
    if (!recover) expect(screen.getByText("Question retained")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Use as text" })).toBeNull();
    expect(coordinator.getSnapshot().view).toBe("panel");
    expect(reveal).toHaveBeenCalledOnce();
    expect(audios).toHaveLength(3);
    audio = audios[2];
  } else {
  let displayFloating!: () => void;
  dynamicImports.display = new Promise(resolve => { displayFloating = resolve; });
  act(() => { openSelection(); });
  fireEvent.click(document.querySelector('[data-selection-action="explain"]')!);
  await waitFor(() => expect(coordinator.getSnapshot().phase).toBe("answering"));
  expect(narrationBodies).toHaveLength(2);
  expect(commands.filter(command => command.capability === "explanation_narration")).toHaveLength(2);
  // The first floating view is a real lazy module. Its cold transform/load is
  // setup, not narration latency; commit it before starting the pipeline wait.
  await act(async () => { displayFloating(); await Promise.all(dynamicImports.pending); });
  await waitFor(() => expect({ phase: coordinator.getSnapshot().phase, persistence: coordinator.getSnapshot().persistence,
    commands: commands.map(command => command.capability), writes }).toMatchObject({ phase: "playing" }), {
    onTimeout: () => new Error(JSON.stringify({ phase: coordinator.getSnapshot().phase, persistence: coordinator.getSnapshot().persistence,
      commands: commands.map(command => [command.capability, (command.explanation_request as Record<string, unknown> | undefined)?.delivery_role]),
      alerts: screen.queryAllByRole("alert").map(element => element.textContent), paths: fetch.mock.calls.map(([url]) => String(url)) })),
  });
  await waitFor(() => expect(audios).toHaveLength(3));
  expect(coordinator.getSnapshot().view).toBe("floating");
  const playing = coordinator.getSnapshot(), writeCount = writes.length;
  audio = audios[2];
  fireEvent.click(await screen.findByRole("button", { name: "Continue in Little Aven" }));
  expect(reveal).toHaveBeenCalledTimes(1);
  expect(coordinator.getSnapshot().view).toBe("panel");
  expect(coordinator.getSnapshot().current).toBe(playing.current);
  expect(coordinator.getSnapshot().narration).toBe(playing.narration);
  expect(audios).toHaveLength(3); expect(audio.play).toHaveBeenCalledTimes(1);
  expect(writes).toHaveLength(writeCount);
  }
  expect(commands.filter(command => command.capability !== "explanation_narration")).toHaveLength(1);
  expect(commands.find(command => command.capability !== "explanation_narration")).toMatchObject({
    learning_mode: mode,
    selection_tutor_context: { parent_session_id: "home", source_message_id: 2, unit_id: second.id, selected_text: "Second concept." },
  });
  act(() => { audio.currentTime = 3; audio.onended?.(); });
  await waitFor(() => expect(audios).toHaveLength(4));
  expect(coordinator.getSnapshot().view).toBe("home");
  expect(coordinator.getSnapshot().progress[first].state).toBe("completed");
  act(() => { audios[3].currentTime = 3; audios[3].onended?.(); });
  await waitFor(() => expect(audios).toHaveLength(5));
  act(() => { audios[4].currentTime = 3; audios[4].onended?.(); });
  await waitFor(() => expect(coordinator.getSnapshot().phase).toBe("completed"));
  expect(Object.values(coordinator.getSnapshot().progress).every(entry => entry.state === "completed")).toBe(true);
  expect(narrationBodies.map(body => body.expected_target_revision)).toEqual([unitHash("First concept."), unitHash("Second concept."),
    hash(childAnswer), unitHash("Second concept."), unitHash("Second concept.")]);
  expect(commands.some(command => command.content === "Continue the lesson.")).toBe(false);
  expect(writes[0]).toBe(0); expect(writes.every((value, index) => value === index)).toBe(true);
  expect(fetch.mock.calls.some(([url]) => String(url).includes("/voice/tts"))).toBe(false);
  view.unmount();
});
