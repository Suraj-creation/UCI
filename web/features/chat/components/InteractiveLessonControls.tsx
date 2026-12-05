"use client";

import { useCallback, useMemo, useRef, useState } from "react";
import { loadFollowupThread, useQuizFollowupController } from "@/context/QuizFollowupContext";
import { useInteractiveVoiceInput, type VoiceQuestion } from "@/hooks/useInteractiveVoiceInput";
import type { useQuietFoundation } from "@/hooks/useQuietFoundation";
import type { ExplanationCoordinator } from "../model/explanation";
import { sameCapturedSelection, type InteractiveRequestTemplate } from "../model/interactive-voice";
import { createInteractiveQuestionRouter } from "../controllers/InteractiveQuestionRouting";
import { recoveryPrincipal } from "@/lib/recovery-principal";
import { activeWorkspaceId } from "@/lib/workspace-scope";
import { sameRetentionScope } from "../model/retained-input";
import type { SessionViewerPanelHandle } from "@/components/chat/home/LazySessionViewerPanel";
import type { ChatDocumentContext } from "@/lib/reading-turn-state";
import { InteractiveVoiceControls } from "./InteractiveVoiceControls";

type Props = {
  coordinator: ExplanationCoordinator;
  foundation: ReturnType<typeof useQuietFoundation>;
  available: boolean;
  viewerPanelRef: React.RefObject<SessionViewerPanelHandle | null>;
  readDocumentContext: () => ChatDocumentContext | undefined;
  canUseDocument?: (materialId: string | null | undefined) => Promise<boolean>;
  requestTemplate: InteractiveRequestTemplate;
};
const currentScope = () => {
  const principal = recoveryPrincipal();
  return principal ? { principal, workspaceId: activeWorkspaceId() } : null;
};

/** Home's explicit microphone owner, using the existing Little Aven history and I2 boundary. */
export function InteractiveLessonControls({ coordinator, foundation, available, viewerPanelRef, readDocumentContext, canUseDocument, requestTemplate }: Props) {
  const controller = useQuizFollowupController();
  const latest = useRef(requestTemplate); latest.current = requestTemplate;
  const { captureVoiceSource, voicePolicy, retainCapturedVoice } = foundation;
  const route = useMemo(() => createInteractiveQuestionRouter({
    prepare: (selection, language) => viewerPanelRef.current?.prepareSelectionTutorTab(selection, language)
      ?? Promise.resolve({ status: "failed" as const }),
    hydrate: (context, current) => context.followupSessionId
      ? loadFollowupThread(controller, context.questionKey, context.followupSessionId, current) : Promise.resolve(),
    canUseDocument,
    retainCaptured: retainCapturedVoice,
    reveal: tabId => viewerPanelRef.current?.revealTab(tabId),
  }), [canUseDocument, controller, retainCapturedVoice, viewerPanelRef]);
  const source = useCallback(() => {
    const captured = captureVoiceSource();
    return captured ? { ...captured, requestTemplate: { ...latest.current, ...readDocumentContext()?.fields } } : null;
  }, [captureVoiceSource, readDocumentContext]);
  const voice = useInteractiveVoiceInput({ enabled: available, coordinator, currentScope, source, policy: voicePolicy, retain: route });
  const [recoveries, setRecoveries] = useState<Record<string, "routing" | "retained" | "unconfirmed">>({});
  const [recoveryFailed, setRecoveryFailed] = useState(false);
  const recoveryClaims = useRef(new Set<string>());
  const handleUseText = async (question: VoiceQuestion) => {
    const id = question.capture.id;
    if (!sameRetentionScope(currentScope(), question.capture.scope) || !question.text.trim()
      || recoveryClaims.current.has(id) || ["routing", "retained", "unconfirmed"].includes(question.status)) return;
    recoveryClaims.current.add(id);
    setRecoveryFailed(false);
    voice.stop();
    setRecoveries(previous => ({ ...previous, [id]: "routing" }));
    const activation = controller.getTutorExplanationObserver()?.begin(question.capture.selection, "panel");
    const current = () => sameRetentionScope(currentScope(), question.capture.scope) && Boolean(activation?.current());
    let handoff = false;
    try {
      const prepared = await viewerPanelRef.current?.prepareSelectionTutorTab(question.capture.selection, question.capture.language);
      if (!prepared || !("context" in prepared) || !current()) throw new Error("Thread unavailable");
      const { context } = prepared;
      if (!sameCapturedSelection(question.capture.selection, context.tutorSelection)) throw new Error("Source changed");
      if (context.followupSessionId) await loadFollowupThread(controller, context.questionKey, context.followupSessionId, current);
      if (canUseDocument && !await canUseDocument(question.capture.requestTemplate.reading_material_id)) {
        throw new Error("Source changed");
      }
      if (!current()) throw new Error("Question superseded");
      activation!.ready(context);
      handoff = true;
      const accepted = foundation.retainRecoveredVoice({ ...question, status: question.status === "superseded" ? "superseded" : "current" }, context,
        { ...question.capture.requestTemplate, type: "start_turn", content: question.text, language: question.capture.language },
        { signal: new AbortController().signal, isCurrent: current });
      if (!accepted.accepted) { handoff = false; throw new Error("Question not retained"); }
      setRecoveries(previous => ({ ...previous, [id]: "retained" }));
      if (accepted.isCurrent()) viewerPanelRef.current?.revealTab(prepared.tabId);
    } catch {
      if (handoff) setRecoveries(previous => ({ ...previous, [id]: "unconfirmed" }));
      else {
        setRecoveryFailed(true);
        activation?.failed(); recoveryClaims.current.delete(id);
        setRecoveries(previous => { const next = { ...previous }; delete next[id]; return next; });
      }
    }
  };
  return <div className="mx-auto w-full max-w-[960px] px-4">
    <InteractiveVoiceControls voice={{ ...voice, error: recoveryFailed ? "question_unretained" : voice.error,
      questions: voice.questions.map(question => recoveries[question.capture.id]
      ? { ...question, status: recoveries[question.capture.id] } : question) }}
      available={available && Boolean(foundation.snapshot.target) && foundation.snapshot.phase !== "stopped"
        && foundation.snapshot.phase !== "paused" && foundation.snapshot.phase !== "failed"}
      onUseText={question => { void handleUseText(question); }} />
  </div>;
}
