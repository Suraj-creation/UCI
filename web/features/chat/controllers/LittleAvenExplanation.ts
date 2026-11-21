import type { QuizFollowupController, QuizFollowupTabContext, TutorExplanationObserver, FollowupMessage } from "@/context/QuizFollowupContext";
import type { ExplanationPorts } from "../components/ExplanationBridge";
import { isCurrentExplanationJob, type ExplanationCoordinator, type ExplanationTarget } from "../model/explanation";
import { createRetainedInputLedger, sameRetentionScope, retentionScopeKey, type RetentionScope } from "../model/retained-input";
import { createSubmissionAdmissionPump, SubmissionSettlementClient } from "../transport/SubmissionSettlementClient";
import type { NarrationRequest } from "../transport/ExplanationNarrationClient";
import type { StartTurnMessage } from "../model/protocol";
import { getSession } from "@/lib/session-api";
import { sessionMessageTurnId } from "@/lib/session-message-turn";
import { buildSelectionTutorConfig, normalizeSelectedText, selectionTutorKey, type SelectionTutorContext } from "@/lib/selection-tutor";
import { sameCapturedSelection, type RecognizedVoiceQuestion, type VoiceQuestionRetention } from "../model/interactive-voice";
import { unitHash } from "@/lib/lesson-units";
import { sha256 } from "@/lib/narration-audio";
import { randomUuid } from "@/lib/random-uuid";

type AnswerTarget = Extract<ExplanationTarget, { kind: "exploration_answer" }>;
function pendingTarget(selection: SelectionTutorContext): AnswerTarget {
  const key = selectionTutorKey(selection.selectedText, selection.parentSessionId, selection.sourceMessageId, selection.unitId);
  const revision = selection.unitHash || unitHash(selection.selectedText);
  return { kind: "exploration_answer", key, revision,
    source: { sessionId: selection.parentSessionId || "", messageId: String(selection.sourceMessageId || ""),
      unitId: selection.unitId || "", revision }, answer: { sessionId: "", messageId: "", turnId: "" } };
}

/** One adapter over I2 admission and I4 speech. It owns neither history nor playback. */
export function createLittleAvenExplanation(options: {
  coordinator: ExplanationCoordinator;
  controller: QuizFollowupController;
  home: ExplanationPorts;
  currentScope(): RetentionScope | null;
  registerAnswer(target: ExplanationTarget, request: NarrationRequest): void;
  retireNarration(signal: AbortSignal): Promise<boolean>;
  readSession?: typeof getSession;
  settle?: SubmissionSettlementClient["settle"];
  translate?(key: string): string;
  beforeTarget?(): void;
}) {
  const { coordinator, controller } = options;
  const read: typeof getSession = (...args) => (options.readSession ?? getSession)(...args);
  let t = options.translate ?? (key => key);
  let disposed = false, sequence = 0;
  let navigation = 0;
  let selectedView: "panel" | "floating" = "panel";
  let selected: QuizFollowupTabContext | null = null;
  const retainedCaptures = new Set<string>();
  const displayedMessages = new Map<string, FollowupMessage>();
  const observedTurns = new Map<string, { scope: RetentionScope; questionKey: string; sessionId: string; turnId: string; submissionId: string | null; retirementId: string }>();
  let runtime: ReturnType<typeof makeRuntime> | null = null;
  let drain: { runtime: NonNullable<ReturnType<typeof makeRuntime>>; key: string; promise: Promise<boolean> } | null = null;
  const active = () => {
    const state = coordinator.getSnapshot(), scope = options.currentScope();
    return !disposed && state.enabled && !state.modeExited && state.experience && scope
      && state.experience.scope === retentionScopeKey(scope) ? { state, scope } : null;
  };
  function makeRuntime() {
    const current = active();
    if (!current) return null;
    const { scope } = current;
    const abort = new AbortController();
    const ledger = createRetainedInputLedger({ scope, currentScope: options.currentScope });
    const keys = new Map<string, string>();
    const settlement = new SubmissionSettlementClient({ currentScope: options.currentScope });
    const settle = options.settle ?? settlement.settle.bind(settlement);
    const pump = createSubmissionAdmissionPump({ ledger, currentScope: options.currentScope,
      settle,
      async start(attempt, context) {
        if (!await retireObserved(scope, settle, context.signal, ledger)) return { outcome: "unconfirmed" };
        if (!await options.retireNarration(context.signal) || !await options.home.authorize?.(context.signal)) return { outcome: "unconfirmed" };
        if (!active() || context.signal.aborted || !sameRetentionScope(options.currentScope(), scope)) return { outcome: "unconfirmed" };
        const key = keys.get(attempt.submissionId);
        if (!key || attempt.payload.type !== "start_turn") return { outcome: "failed" };
        try {
          const receipt = await controller.startRetainedMessage(key, attempt.payload, { signal: context.signal, workspaceId: scope.workspaceId });
          return { outcome: "accepted", submissionId: attempt.submissionId, ...receipt };
        } catch (error) {
          return error instanceof Error && "code" in error && error.code === "active_turn_conflict"
            ? { outcome: "busy", code: "active_turn_conflict" } : { outcome: "unconfirmed" };
        }
      },
      // Unknown dispatch remains retained; it is never blindly resent.
      reconcile: async () => ({ outcome: "unconfirmed" }),
    });
    return { experienceId: current.state.experience!.id, scope, abort, ledger, keys, pump, settle };
  }
  async function retireObserved(scope: RetentionScope, settle: SubmissionSettlementClient["settle"], signal?: AbortSignal,
    ledger?: ReturnType<typeof createRetainedInputLedger>): Promise<boolean> {
    const abort = new AbortController();
    const cancel = () => abort.abort();
    signal?.addEventListener("abort", cancel, { once: true });
    if (signal?.aborted) cancel();
    const deadline = setTimeout(cancel, 15000);
    let rejectAbort!: () => void;
    const cancelled = new Promise<never>((_, reject) => { rejectAbort = () => reject(new DOMException("Retirement cancelled", "AbortError")); });
    void cancelled.catch(() => undefined);
    abort.signal.addEventListener("abort", rejectAbort, { once: true });
    try {
      // This invocation can retire only the observations it captured. A newer
      // cap may adopt another running answer while an older settlement waits.
      for (const [key, observed] of [...observedTurns]) {
        if (!sameRetentionScope(observed.scope, scope)) continue;
        while (true) {
          if (abort.signal.aborted || !sameRetentionScope(options.currentScope(), scope)) return false;
          if (!observed.submissionId) {
            const thread = controller.getThread(observed.questionKey);
            observed.submissionId = thread.messages.find(message => message.role === "user" && message.turnId === observed.turnId)?.submissionId ?? null;
            if (observed.submissionId) continue;
            const completed = thread.messages.some(message => message.turnId === observed.turnId
              && ["completed", "cancelled", "failed"].includes(message.turnStatus || ""));
            if (completed) { observedTurns.delete(key); break; }
            if (!thread.isStreaming || thread.activeTurnId !== observed.turnId) return false;
            await Promise.race([new Promise(resolve => setTimeout(resolve, 100)), cancelled]);
            continue;
          }
          const owned = ledger?.get(observed.submissionId);
          if (owned && (!owned.sessionId || owned.sessionId === observed.sessionId) && (!owned.turnId || owned.turnId === observed.turnId)) {
            // I2 is the sole retirement owner of its own submissions, including
            // uncertain admission. A separate observation must not mint R2.
            observedTurns.delete(key); break;
          }
          const receipt = await Promise.race([settle({ scope, submissionId: observed.submissionId,
            retirementId: observed.retirementId, sessionId: observed.sessionId }, { signal: abort.signal }), cancelled]);
          if (abort.signal.aborted || !sameRetentionScope(options.currentScope(), scope) || receipt.session_id !== observed.sessionId
            || receipt.turn_id !== observed.turnId || receipt.disposition === "fenced_unadmitted") return false;
          if (receipt.disposition === "settled") { observedTurns.delete(key); break; }
          await Promise.race([new Promise(resolve => setTimeout(resolve, 100)), cancelled]);
        }
      }
      return !abort.signal.aborted;
    } catch { return false; }
    finally { clearTimeout(deadline); signal?.removeEventListener("abort", cancel); abort.signal.removeEventListener("abort", rejectAbort); }
  }
  function currentRuntime() {
    const current = active();
    if (!current) return null;
    if (!runtime || runtime.experienceId !== current.state.experience!.id || !sameRetentionScope(current.scope, runtime.scope)) {
      runtime?.abort.abort(); runtime = makeRuntime();
    }
    return runtime;
  }
  async function retireQuestions(signal?: AbortSignal): Promise<boolean> {
    const current = runtime;
    if (!current) return true;
    current.ledger.supersede();
    const key = JSON.stringify([current.ledger.getSnapshot().records.map(record => [record.submissionId, record.retirementId]), [...observedTurns.keys()]]);
    let pending = drain;
    if (!pending || pending.runtime !== current || pending.key !== key) {
      pending = { runtime: current, key, promise: retireObserved(current.scope, current.settle, undefined, current.ledger).then(async confirmed => confirmed
        && await current.pump.run().then(result => result.outcome === "idle"
        && current.ledger.getSnapshot().records.every(record => !record.dispatchPayload
          || record.retirement && record.retirement.disposition !== "waiting"))) };
      drain = pending;
      const owning = pending;
      void pending.promise.finally(() => { if (drain === owning) drain = null; });
    }
    return await pending.promise && !signal?.aborted;
  }
  const failCurrent = () => {
    const state = coordinator.getSnapshot();
    if (state.current) coordinator.dispatch({ type: "WORK_FAILED", token: state.current, code: "port_failed" });
  };
  const observer: TutorExplanationObserver = {
    begin(selection, view = "panel", reuseRequest) {
      const current = active(), previous = selected;
      const previousSource = previous?.tutorSelection;
      const previousQuestion = previous && controller.getThread(previous.questionKey).messages.findLast(message => message.role === "user");
      const reuse = Boolean(reuseRequest && previousQuestion?.content === reuseRequest && current && previousSource && current.state.target?.kind === "exploration_answer"
        && !["stopped", "failed"].includes(current.state.phase)
        && previousSource.parentSessionId === selection.parentSessionId && previousSource.sourceMessageId === selection.sourceMessageId
        && (previousSource.unitId ?? null) === (selection.unitId ?? null) && (previousSource.unitHash ?? null) === (selection.unitHash ?? null)
        && normalizeSelectedText(previousSource.selectedText) === normalizeSelectedText(selection.selectedText));
      if (!reuse) options.beforeTarget?.();
      const id = reuse ? sequence : ++sequence;
      const navigationId = ++navigation, scope = options.currentScope();
      if (!reuse) selected = null;
      selectedView = view;
      let prepared: QuizFollowupTabContext | null = reuse ? previous : null;
      const intentId = reuse ? current!.state.intentId : randomUuid();
      if (current) {
        if (reuse) coordinator.dispatch({ type: "VIEW_HANDOFF", targetKey: current.state.target!.key, targetRevision: current.state.target!.revision, view });
        else {
          coordinator.dispatch({ type: "SELECT_TARGET", target: pendingTarget(selection), intentId, view });
          void retireQuestions();
        }
      }
      let epoch = coordinator.getSnapshot().epoch;
      const initialExperience = coordinator.getSnapshot().experience?.id ?? null;
      const sameScope = () => scope ? sameRetentionScope(options.currentScope(), scope) : options.currentScope() === null;
      const inactiveOwner = () => coordinator.getSnapshot().epoch === epoch && (coordinator.getSnapshot().experience?.id ?? null) === initialExperience;
      const owns = () => !disposed && id === sequence && sameScope() && (!current ? inactiveOwner() : Boolean(active()
        && coordinator.getSnapshot().experience?.id === current.state.experience?.id
        && (coordinator.getSnapshot().epoch === epoch || reuse && coordinator.getSnapshot().intentId === intentId
          && !["paused", "stopped", "failed"].includes(coordinator.getSnapshot().phase))));
      const ownsNavigation = () => !disposed && navigationId === navigation && selectedView === view
        && sameScope()
        && (!current ? inactiveOwner() : Boolean(active() && coordinator.getSnapshot().experience?.id === current.state.experience?.id
          && coordinator.getSnapshot().view === view && coordinator.getSnapshot().phase !== "stopped"
          && coordinator.getSnapshot().target?.kind === "exploration_answer"));
      return {
        current: owns,
        ownsView: ownsNavigation,
        ready(context) {
          if (!owns()) return;
          selected = context;
          prepared = context;
          const thread = controller.getThread(context.questionKey);
          if (current && thread.isStreaming && thread.activeTurnId && thread.sessionId) {
            currentRuntime();
            const key = `${retentionScopeKey(current.scope)}:${thread.sessionId}:${thread.activeTurnId}`;
            if (!observedTurns.has(key)) observedTurns.set(key, { scope: current.scope, questionKey: context.questionKey, sessionId: thread.sessionId,
              turnId: thread.activeTurnId, submissionId: thread.messages.findLast(message => message.role === "user" && message.turnId === thread.activeTurnId)?.submissionId ?? null,
              retirementId: randomUuid() });
          }
          if (current && context.tutorSelection) {
            const target = pendingTarget(context.tutorSelection);
            if (JSON.stringify(target.source) !== JSON.stringify(coordinator.getSnapshot().target?.source)) {
              coordinator.dispatch({ type: "SELECT_TARGET", target, intentId, view });
              epoch = coordinator.getSnapshot().epoch;
            }
          }
          const rendered = displayedMessages.get(context.questionKey);
          const latest = controller.getThread(context.questionKey).messages.findLast(message => message.role === "assistant");
          if (rendered && latest && latest.id === rendered.id && latest.content === rendered.content) observer.displayed(context, rendered);
        },
        failed() { if (owns() && current) failCurrent(); },
        handoff(destination) {
          if (!ownsNavigation() || !prepared || selected?.questionKey !== prepared.questionKey) return false;
          const state = coordinator.getSnapshot();
          if (current && state.target) coordinator.dispatch({ type: "VIEW_HANDOFF", targetKey: state.target.key,
            targetRevision: state.target.revision, view: destination });
          selectedView = destination;
          return true;
        },
        dismiss() { if (ownsNavigation()) observer.navigate(null); },
      };
    },
    navigate(context, fromView) {
      if (fromView && (active() ? coordinator.getSnapshot().view : selectedView) !== fromView) return;
      if (!active()) { sequence++; navigation++; selected = null; return; }
      if (!context && !selected && coordinator.getSnapshot().target?.kind !== "exploration_answer") return;
      if (context?.questionKey === selected?.questionKey && coordinator.getSnapshot().target?.kind === "exploration_answer") {
        const target = coordinator.getSnapshot().target!;
        selectedView = "panel";
        coordinator.dispatch({ type: "VIEW_HANDOFF", targetKey: target.key, targetRevision: target.revision, view: "panel" });
        return;
      }
      if (context?.tutorSelection) observer.begin(context.tutorSelection).ready(context);
      else {
        sequence++; navigation++; selected = null; void retireQuestions();
        coordinator.dispatch({ type: "RETURN_HOME", intentId: randomUuid() });
      }
    },
    displayed(context, message) {
      displayedMessages.set(context.questionKey, message);
      void displayed(context, message).catch(() => { /* handled against captured ownership below */ });
    },
  };
  async function displayed(context: QuizFollowupTabContext, message: FollowupMessage) {
    const state = coordinator.getSnapshot(), token = state.current, id = sequence;
    if (!active() || selected?.questionKey !== context.questionKey || !token || !message.id || !message.turnId
      || message.turnStatus !== "completed" || controller.getThread(context.questionKey).isStreaming) return;
    const reuse = state.pending === "PREPARE_TARGET" && state.target?.kind === "exploration_answer" && !state.target.answer.messageId;
    const matchingAnswer = state.phase === "answering" && state.admittedTurn?.turnId === message.turnId
      && state.retainedInput?.submissionId === message.submissionId;
    if (!reuse && !matchingAnswer) return;
    const owns = () => id === sequence && selected?.questionKey === context.questionKey && Boolean(active())
      && isCurrentExplanationJob(coordinator.getSnapshot(), token);
    try {
      const childId = controller.getThread(context.questionKey).sessionId ?? context.followupSessionId;
      if (!childId) throw new Error("Answer unavailable");
      const child = await read(childId);
      if (!owns()) return;
      const anchor = child?.preferences?.exploration_anchor;
      if (!child || !anchor || anchor.unit_contract !== "lu1" || !anchor.unit_id || !anchor.unit_hash
        || !anchor.source_message_id || !child.preferences?.parent_session_id) throw new Error("Source unavailable");
      const answer = child.messages.findLast(item => item.role === "assistant");
      const question = child.messages.findLast(item => item.role === "user");
      if (!answer || answer.id !== message.id || answer.content !== message.content || answer.metadata?.turn_status !== "completed"
        || sessionMessageTurnId(answer) !== message.turnId || !question) throw new Error("Answer changed");
      const parentId = child.preferences.parent_session_id;
      const parent = await read(parentId);
      if (!owns()) return;
      const source = parent?.messages.find(item => item.id === anchor.source_message_id);
      if (!source || source.metadata?.turn_status !== "completed") throw new Error("Source unavailable");
      const [sourceRevision, answerRevision] = await Promise.all([sha256(source.content), sha256(answer.content)]);
      if (!owns()) return;
      const target: AnswerTarget = { kind: "exploration_answer", key: `${context.questionKey}:${answer.id}`, revision: answerRevision,
        source: { sessionId: parentId, messageId: String(source.id), unitId: anchor.unit_id, revision: anchor.unit_hash },
        answer: { sessionId: childId, messageId: String(answer.id), turnId: message.turnId } };
      const request: NarrationRequest = { v: 1, target_kind: "exploration_answer", source_session_id: parentId,
        source_message_id: source.id, source_revision: sourceRevision, unit_id: anchor.unit_id, unit_hash: anchor.unit_hash,
        branch_leaf_message_id: parent!.messages.at(-1)!.id, question_message_id: question.id,
        answer_message_id: answer.id, answer_turn_id: message.turnId, answer_revision: answerRevision,
        answer_branch_leaf_message_id: answer.id, language: context.language, prompt_version: "narration-v1", delivery_role: "clarification" };
      options.registerAnswer(target, request);
      if (state.phase === "answering" && message.submissionId === state.retainedInput?.submissionId) {
        coordinator.dispatch({ type: "ANSWER_READY", token, submissionId: message.submissionId!, turnId: message.turnId,
          receipt: { outcome: "completed", persisted: true, displayed: true, target } });
      } else if (state.pending === "PREPARE_TARGET") {
        coordinator.dispatch({ type: "SELECT_TARGET", target, intentId: state.intentId, view: coordinator.getSnapshot().view });
      }
    } catch {
      if (owns()) {
        controller.updateThread(context.questionKey, previous => ({ ...previous,
          error: t("This answer remains available as text. Its source could not be verified for narration.") }));
        coordinator.dispatch({ type: "WORK_FAILED", token, code: "port_failed" });
      }
    }
  }
  const retain = (questionKey: string, request: StartTurnMessage, view: "panel" | "floating" = "panel") => {
    const current = currentRuntime(), state = coordinator.getSnapshot();
    if (!current || !selected || selected.questionKey !== questionKey || !selected.tutorSelection) {
      controller.updateThread(questionKey, previous => ({ ...previous,
        error: t("Open this passage in Little Aven or exit Quiet Mode before sending here. Your draft is still available.") }));
      return false;
    }
    const intentId = randomUuid();
    const retained = current.ledger.retain({ intentId, kind: "new_question", target: pendingTarget(selected.tutorSelection),
      storageKey: `explainer:${current.experienceId}:${questionKey}`,
      payload: { ...request, learning_mode: state.experience!.mode, explanation_intent: {
        experience_id: current.experienceId, intent_id: intentId, epoch: state.epoch + 1 } } });
    if (!retained.accepted) return false;
    sequence++;
    selectedView = view;
    current.keys.set(retained.input.submissionId, questionKey);
    // Commit runnable ownership before projecting the optimistic bubble. A
    // projection failure must not strand an I2 record; reentrant newer input
    // must also supersede this intent without a later dispatch reviving it.
    coordinator.dispatch({ type: "INPUT_RETAINED", input: retained.input, intentId, view });
    // All inputs remain visible, including a newer question which supersedes unsent work.
    controller.updateThread(questionKey, previous => ({ ...previous, messages: [...previous.messages,
      { role: "user", content: request.content, submissionId: retained.input.submissionId }] }));
    return coordinator.getSnapshot().retainedInput?.submissionId === retained.input.submissionId;
  };
  /** Isolated F21 seam; the capture token is never reused as a final submission. */
  function retainCaptured(question: RecognizedVoiceQuestion, context: QuizFollowupTabContext, request: StartTurnMessage,
    guard: { signal: AbortSignal; isCurrent(): boolean }): VoiceQuestionRetention {
    const current = active(), capture = question.capture, source = context.tutorSelection;
    if (!current || current.state.experience?.mode !== "interactive" || guard.signal.aborted || !guard.isCurrent()
      || question.status !== "current" || request.content !== question.text || retainedCaptures.has(capture.id)
      || !sameRetentionScope(current.scope, capture.scope) || current.state.experience.id !== capture.experienceId
      || current.state.epoch !== capture.epoch || current.state.intentId !== capture.id
      || !sameCapturedSelection(capture.selection, source)) return { accepted: false };
    const lane = currentRuntime();
    if (!lane) return { accepted: false };
    // Freeze original selection into the existing conversation owner, without
    // cap activation, speculative expansion or a second conversation/history.
    selected = { ...context, tutorSelection: { ...capture.selection } };
    selectedView = "panel";
    retainedCaptures.add(capture.id);
    const thread = controller.getThread(context.questionKey);
    if (thread.isStreaming && thread.activeTurnId && thread.sessionId) {
      const key = `${retentionScopeKey(current.scope)}:${thread.sessionId}:${thread.activeTurnId}`;
      const activeSubmission = thread.messages.findLast(message => message.role === "user" && message.turnId === thread.activeTurnId)?.submissionId ?? null;
      if (activeSubmission && lane.ledger.get(activeSubmission)) observedTurns.delete(key);
      else if (!observedTurns.has(key)) observedTurns.set(key, { scope: current.scope, questionKey: context.questionKey,
        sessionId: thread.sessionId, turnId: thread.activeTurnId,
        submissionId: activeSubmission,
        retirementId: randomUuid() });
    }
    const submissionId = randomUuid();
    const accepted = retain(context.questionKey, { ...request,
      client_submission_id: submissionId,
      session_id: thread.sessionId ?? context.followupSessionId ?? null,
      selection_tutor_context: buildSelectionTutorConfig(capture.selection).selection_tutor_context as Record<string, unknown>,
    });
    // A reentrant newer intent may already supersede this request, but I2 still
    // owns the immutable record. That is local acceptance, never permission to resend.
    const record = lane.ledger.get(submissionId);
    return accepted || record ? { accepted: true, submissionId, isCurrent: () => {
      const owner = active();
      return Boolean(owner && owner.state.experience?.id === capture.experienceId
        && owner.state.retainedInput?.submissionId === submissionId && owner.state.intentId === record?.intentId);
    } } : { accepted: false };
  }
  /** Explicit edited-text recovery creates a new typed intent, never revives onset authority. */
  function retainRecovered(question: RecognizedVoiceQuestion, context: QuizFollowupTabContext, request: StartTurnMessage,
    guard: { signal: AbortSignal; isCurrent(): boolean }): VoiceQuestionRetention {
    const owner = active(), capture = question.capture;
    if (!owner || owner.state.experience?.mode !== "interactive" || guard.signal.aborted || !guard.isCurrent()
      || !sameRetentionScope(owner.scope, capture.scope) || owner.state.experience.id !== capture.experienceId
      || owner.state.experience.rootSessionId !== capture.rootSessionId || selected?.questionKey !== context.questionKey
      || retainedCaptures.has(capture.id) || !sameCapturedSelection(capture.selection, context.tutorSelection)
      || request.content !== question.text || !question.text.trim()) return { accepted: false };
    const lane = currentRuntime();
    if (!lane) return { accepted: false };
    const submissionId = randomUuid(), thread = controller.getThread(context.questionKey);
    let accepted = false;
    try {
      accepted = retain(context.questionKey, { ...request, client_submission_id: submissionId,
        session_id: thread.sessionId ?? context.followupSessionId ?? null,
        selection_tutor_context: buildSelectionTutorConfig(capture.selection).selection_tutor_context as Record<string, unknown>,
      });
    } catch (error) {
      // A projection can throw after the immutable record commits. Its identity
      // still owns responsibility; do not turn a UI failure into a second send.
      if (!lane.ledger.get(submissionId)) throw error;
    }
    const record = lane.ledger.get(submissionId);
    if (!accepted && !record) return { accepted: false };
    retainedCaptures.add(capture.id);
    return { accepted: true, submissionId, isCurrent: () => {
      const current = active();
      return Boolean(current && current.state.experience?.id === capture.experienceId
        && current.state.retainedInput?.submissionId === submissionId && current.state.intentId === record?.intentId);
    } };
  }
  const ports: ExplanationPorts = { ...options.home,
    async execute(work, context) {
      if (work.type === "PREPARE_TARGET" && work.target.kind === "exploration_answer" && !work.target.answer.messageId) return;
      if (work.type === "REQUEST_NARRATION" && work.target.kind === "exploration_answer") {
        const current = currentRuntime();
        if (!current) throw new Error("Experience unavailable");
        if (!await retireObserved(current.scope, current.settle, context.signal, current.ledger)) throw new Error("Retirement unconfirmed");
        const drained = await current.pump.run({ signal: context.signal });
        if (context.signal.aborted || !isCurrentExplanationJob(coordinator.getSnapshot(), work.token)) return;
        if (drained.outcome === "retained" || drained.outcome === "stale") throw new Error("Retirement unconfirmed");
      }
      if (work.type === "REQUEST_NARRATION" && work.target.kind === "home_unit" && !await retireQuestions(context.signal)) throw new Error("Retirement unconfirmed");
      if (work.type !== "ADMIT_INPUT") return options.home.execute(work, context);
      const current = currentRuntime();
      if (!current || !await options.retireNarration(context.signal)) { context.emit({ type: "WORK_FAILED", code: "port_failed" }); return; }
      const result = await current.pump.run({ signal: context.signal });
      if (context.signal.aborted || !isCurrentExplanationJob(coordinator.getSnapshot(), work.token)) return;
      if (result.outcome === "admitted") context.emit({ type: "ADMISSION_RESULT", submissionId: result.submissionId,
        outcome: "accepted", sessionId: result.sessionId, turnId: result.turnId });
      else {
        const key = current.keys.get(work.input.submissionId);
        if (key) controller.updateThread(key, previous => ({ ...previous,
          error: t("Your question is retained. Delivery could not be confirmed. Reopen this thread before trying again.") }));
        context.emit({ type: "ADMISSION_RESULT", submissionId: work.input.submissionId, outcome: "blocked" });
      }
    },
  };
  let retiredEpoch = -1;
  const observe = () => {
    const state = coordinator.getSnapshot();
    if (runtime && retiredEpoch !== state.epoch && (!state.enabled || state.modeExited || state.phase === "stopped"
      || state.phase === "paused" || state.phase === "failed" || state.phase === "capturing" || state.view === "home"
      || state.experience?.id !== runtime.experienceId)) {
      retiredEpoch = state.epoch;
      void retireQuestions();
    }
  };
  let unsubscribe: (() => void) | null = null;
  let mounts = 0;
  const dispose = () => { if (disposed) return; disposed = true; sequence++; unsubscribe?.(); unsubscribe = null;
    // Local cancellation happens immediately; settlement remains permitted for
    // already-dispatched work after activation policy is revoked.
    void retireQuestions(); runtime?.abort.abort(); };
  return { observer, retain, retainCaptured, retainRecovered, ports, retireQuestions, dispose,
    captureSource() { return active() && selected?.tutorSelection ? { selection: { ...selected.tutorSelection }, language: selected.language } : null; },
    setTranslation(translate: (key: string) => string) { t = translate; },
    mount() { if (!mounts++) unsubscribe = coordinator.subscribe(observe);
      return () => { mounts--; queueMicrotask(() => { if (!mounts) dispose(); }); }; },
  };
}
