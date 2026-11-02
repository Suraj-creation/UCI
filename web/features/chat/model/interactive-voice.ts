import type { ExplanationCoordinator, ExplanationTarget } from "./explanation";
import { retentionScopeKey, sameRetentionScope, type RetentionScope } from "./retained-input";
import { normalizeSelectedText, type SelectionTutorContext } from "@/lib/selection-tutor";
import { randomUuid } from "@/lib/random-uuid";
import type { StartTurnMessage } from "./protocol";

export type InteractiveRequestTemplate = Omit<StartTurnMessage,
  "content" | "client_submission_id" | "session_id" | "learning_mode" | "explanation_intent" | "selection_tutor_context">;
function freezeTemplate<T>(value: T): T {
  if (value && typeof value === "object") {
    for (const item of Object.values(value)) freezeTemplate(item);
    Object.freeze(value);
  }
  return value;
}

/** An onset identity is not a submission. It never contains a mutable request. */
export type InteractiveCaptureIntent = Readonly<{
  id: string; epoch: number; experienceId: string; rootSessionId: string;
  scope: RetentionScope; target: ExplanationTarget; selection: Readonly<SelectionTutorContext>; language: string;
  requestTemplate: Readonly<InteractiveRequestTemplate>;
}>;
export type RecognizedVoiceQuestion = Readonly<{
  capture: InteractiveCaptureIntent; text: string; status: "current" | "superseded";
}>;
/** Local I2 responsibility and its new foreground identity, never a server-admission receipt. */
export type VoiceQuestionRetention = { accepted: false }
  | { accepted: true; submissionId: string; isCurrent(): boolean };

export function sameCapturedSelection(original: Readonly<SelectionTutorContext>, prepared?: SelectionTutorContext): boolean {
  return Boolean(prepared && prepared.parentSessionId === original.parentSessionId
    && prepared.sourceMessageId === original.sourceMessageId && prepared.sourceMessageRole === original.sourceMessageRole
    && prepared.unitContract === original.unitContract && prepared.unitId === original.unitId && prepared.unitHash === original.unitHash
    && normalizeSelectedText(prepared.selectedText) === normalizeSelectedText(original.selectedText));
}

export function createInteractiveVoiceIntents(options: {
  coordinator: ExplanationCoordinator; currentScope(): RetentionScope | null;
}) {
  const { coordinator } = options;
  function isCurrent(capture: InteractiveCaptureIntent): boolean {
    const state = coordinator.getSnapshot();
    return sameRetentionScope(options.currentScope(), capture.scope) && state.enabled && !state.modeExited
      && state.experience?.id === capture.experienceId && state.experience.mode === "interactive"
      && state.experience.rootSessionId === capture.rootSessionId && state.epoch === capture.epoch
      && state.intentId === capture.id && state.target?.key === capture.target.key
      && state.target.revision === capture.target.revision;
  }
  return {
    isCurrent,
    begin(input: { selection: SelectionTutorContext; language: string; requestTemplate?: InteractiveRequestTemplate }): InteractiveCaptureIntent | null {
      const state = coordinator.getSnapshot(), scope = options.currentScope(), target = state.target;
      const selection = input.selection;
      if (!scope || !target || !state.enabled || state.modeExited || state.experience?.mode !== "interactive"
        || state.experience.scope !== retentionScopeKey(scope) || selection.sourceMessageRole !== "assistant"
        || selection.parentSessionId !== target.source.sessionId || String(selection.sourceMessageId) !== target.source.messageId
        || selection.unitContract !== "lu1" || selection.unitId !== target.source.unitId
        || selection.unitHash !== target.source.revision || !selection.selectedText.trim()) return null;
      let requestTemplate: InteractiveRequestTemplate;
      try { requestTemplate = freezeTemplate(JSON.parse(JSON.stringify(input.requestTemplate ?? {
        type: "start_turn", tools: [], attachments: [], knowledge_bases: [], capability: "chat", persona: "", llm_selection: null, language: input.language,
      })) as InteractiveRequestTemplate); } catch { return null; }
      const id = randomUuid();
      coordinator.dispatch({ type: "VOICE_ONSET", intentId: id, expectedEpoch: state.epoch,
        targetKey: target.key, targetRevision: target.revision });
      const capture: InteractiveCaptureIntent = Object.freeze({ id, epoch: state.epoch + 1,
        experienceId: state.experience.id, rootSessionId: state.experience.rootSessionId,
        scope: Object.freeze({ ...scope }), target,
        selection: Object.freeze({ ...selection }), language: input.language, requestTemplate });
      return isCurrent(capture) ? capture : null;
    },
    recognize(capture: InteractiveCaptureIntent, text: string): RecognizedVoiceQuestion | null {
      if (!sameRetentionScope(options.currentScope(), capture.scope) || !text.trim()) return null;
      return Object.freeze({ capture, text: text.trim(), status: isCurrent(capture) ? "current" : "superseded" });
    },
  };
}
