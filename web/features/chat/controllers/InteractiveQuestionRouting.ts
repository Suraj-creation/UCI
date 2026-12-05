import type { QuizFollowupTabContext } from "@/context/QuizFollowupContext";
import type { SelectionTutorContext } from "@/lib/selection-tutor";
import type { RecognizedVoiceQuestion, VoiceQuestionRetention } from "../model/interactive-voice";
import type { StartTurnMessage } from "../model/protocol";

type Guard = { signal: AbortSignal; isCurrent(): boolean };
type PreparedVoiceThread = { status: "resolved_existing" | "resolved_absent"; tabId: string; context: QuizFollowupTabContext }
  | { status: "failed" | "unsupported" };

/** Adapts the existing strict prepare/hydrate/reveal ports; it never opens an expansion turn. */
export function createInteractiveQuestionRouter(options: {
  prepare(selection: SelectionTutorContext, language: string): Promise<PreparedVoiceThread>;
  hydrate(context: QuizFollowupTabContext, current: () => boolean): Promise<void>;
  canUseDocument?(materialId: string | null | undefined): Promise<boolean>;
  retainCaptured(question: RecognizedVoiceQuestion, context: QuizFollowupTabContext, request: StartTurnMessage, guard: Guard): VoiceQuestionRetention;
  reveal(tabId: string): void;
}) {
  return async (question: RecognizedVoiceQuestion, guard: Guard): Promise<VoiceQuestionRetention> => {
    const current = () => !guard.signal.aborted && guard.isCurrent();
    if (question.status !== "current" || !current()) return { accepted: false };
    let prepared: Extract<PreparedVoiceThread, { context: QuizFollowupTabContext }>;
    try {
      const result = await options.prepare(question.capture.selection, question.capture.language);
      if (!current() || !("context" in result)) return { accepted: false };
      prepared = result;
      if (prepared.status === "resolved_existing") await options.hydrate(prepared.context, current);
      if (!current()) return { accepted: false };
      if (options.canUseDocument && !await options.canUseDocument(question.capture.requestTemplate.reading_material_id)) {
        return { accepted: false };
      }
      if (!current()) return { accepted: false };
    } catch { return { accepted: false }; }
    const request: StartTurnMessage = { ...question.capture.requestTemplate, type: "start_turn", content: question.text,
      session_id: prepared.context.followupSessionId, learning_mode: "interactive" };
    // Exceptions here are unknown handoffs. The caller retains text without offering a resend.
    const accepted = options.retainCaptured(question, prepared.context, request, guard);
    if (accepted.accepted && accepted.isCurrent()) { try { options.reveal(prepared.tabId); } catch { /* Retained input stays recoverable. */ } }
    return accepted;
  };
}
