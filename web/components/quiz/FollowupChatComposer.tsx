"use client";

/**
 * FollowupChatComposer — the main chat composer, routing its sends into
 * ``QuizFollowupController`` instead of the unified chat context, so the
 * follow-up tab's composer surface (look, controls, @space popup, KB
 * picker, attachments, LLM selector, picker dialogs) matches the main chat
 * composer exactly.
 *
 * The composer machinery itself lives in ``StandaloneComposer``; this file
 * only holds what is specific to a quiz follow-up: the capability label,
 * the follow-up ``config``, and the answer images that ride along with the
 * very first send.
 */

import { memo, useCallback, useMemo, useState } from "react";
import { MessageSquare } from "lucide-react";
import { useTranslation } from "react-i18next";

import StandaloneComposer, {
  type StandaloneComposerSubmission,
} from "@/components/chat/home/StandaloneComposer";
import {
  type QuizFollowupTabContext,
  useFollowupThread,
  useQuizFollowupController,
} from "@/context/QuizFollowupContext";
import { hasPendingAskUser } from "@/lib/ask-user-state";
import { buildQuizFollowupConfig } from "@/lib/quiz-types";
import { buildSelectionTutorConfig } from "@/lib/selection-tutor";

// Single-capability list — the follow-up tab is locked to "chat".
const FOLLOWUP_CAPABILITIES = [
  {
    value: "",
    label: "Chat",
    description: "Flexible conversation with any tool",
    icon: MessageSquare,
    allowedTools: [],
  },
];

interface FollowupChatComposerProps {
  context: QuizFollowupTabContext;
  prefillInputRef?: React.MutableRefObject<((text: string) => void) | null>;
}

function FollowupChatComposerImpl({ context, prefillInputRef }: FollowupChatComposerProps) {
  const { t } = useTranslation();
  const controller = useQuizFollowupController();
  const thread = useFollowupThread(context.questionKey);
  const allowRetainedInput = controller.hasInputRetentionHandler?.() ?? false;
  const [mediaReplyRefusal, setMediaReplyRefusal] = useState<{ questionKey: string } | null>(null);

  const isFirstSend = allowRetainedInput
    ? !thread.messages.some(
        (message) => message.role === "user"
          && typeof message.id === "number" && Number.isInteger(message.id) && message.id > 0,
      )
    : !thread.sessionId && thread.messages.length === 0;

  // A turn paused on an ask_user card is still "streaming", but typing an
  // answer is exactly how it moves forward — the composer stays live.
  const awaitingUserReply = hasPendingAskUser(
    thread.messages[thread.messages.length - 1]?.events,
  );

  const handleSubmit = useCallback(
    (submission: StandaloneComposerSubmission) => {
      const retainsInput = controller.hasInputRetentionHandler?.() ?? false;
      const clearAcceptedRefusal = () => {
        setMediaReplyRefusal((current) => current === mediaReplyRefusal ? null : current);
      };
      // A turn paused on a question: what the user typed is their answer,
      // unless the active experience retains an explicit new question.
      if (awaitingUserReply && !retainsInput) {
        if (submission.attachments.length) {
          setMediaReplyRefusal({ questionKey: context.questionKey });
          return false;
        }
        if (!submission.content.trim()) return false;
        return controller.submitAskUserReply(context.questionKey, {
          text: submission.content,
        }).then((accepted) => {
          if (accepted) clearAcceptedRefusal();
          return accepted;
        });
      }
      if (thread.isStreaming && !retainsInput) return false;

      // The learner's own answer images belong to the question, not to the
      // composer. Retained starts keep them until a persisted user id proves
      // they reached history; an optimistic bubble is not that evidence.
      const answerImageAttachments = isFirstSend
        ? context.answerImages
            .map((image) => {
              if (image.base64) {
                return {
                  type: "image",
                  base64: image.base64,
                  filename: image.filename,
                  mime_type: image.mime,
                } as const;
              }
              if (image.url) {
                return {
                  type: "image",
                  url: image.url,
                  filename: image.filename,
                  mime_type: image.mime,
                } as const;
              }
              return null;
            })
            .filter(
              (entry): entry is NonNullable<typeof entry> => entry !== null,
            )
        : [];

      const baseConfig = context.tutorSelection
        ? buildSelectionTutorConfig(context.tutorSelection)
        : buildQuizFollowupConfig(
            context.question,
            context.userAnswer,
            context.isCorrect,
            context.parentQuizSessionId,
            {
              userAnswerImageFilenames: context.answerImages.map(
                (image) => image.filename,
              ),
              aiJudgment: context.aiJudgment,
            },
          );

      // Memory references ride on ``config`` — same convention as the
      // main chat sendMessage path.
      const config: Record<string, unknown> = { ...submission.config, ...baseConfig };
      if (submission.memoryReferences.length > 0) {
        config.memory_references = submission.memoryReferences;
      }
      if (submission.subagentBudget != null) {
        config.subagent_consult_budget = submission.subagentBudget;
      }

      const accepted = controller.sendMessage({
        questionKey: context.questionKey,
        ...(context.followupSessionId ? { sessionId: context.followupSessionId } : {}),
        content: submission.content,
        attachments: [...answerImageAttachments, ...submission.attachments],
        config,
        language: context.language,
        knowledgeBases: submission.knowledgeBases,
        notebookReferences: submission.notebookReferences,
        historyReferences: submission.historyReferences,
        bookReferences: submission.bookReferences,
        questionNotebookReferences: submission.questionNotebookReferences,
        persona: submission.persona ?? undefined,
        llmSelection: submission.llmSelection,
      });
      if (accepted !== false) clearAcceptedRefusal();
      return accepted !== false;
    },
    [awaitingUserReply, context, controller, isFirstSend, mediaReplyRefusal, thread.isStreaming],
  );

  const handleCancelStreaming = useCallback(() => {
    // The follow-up runner is owned by the controller; we don't expose
    // a hard cancel from the public surface. Treat this as a no-op for
    // now — the user can refresh or close the tab to recover.
  }, []);

  const hasMessages = useMemo(
    () => thread.messages.some((m) => m.role !== "system"),
    [thread.messages],
  );

  return (
    <StandaloneComposer
      prefillInputRef={prefillInputRef}
      capabilities={FOLLOWUP_CAPABILITIES}
      hasMessages={hasMessages}
      isStreaming={thread.isStreaming}
      allowRetainedInput={allowRetainedInput}
      quietMode={allowRetainedInput}
      awaitingUserReply={awaitingUserReply}
      onSubmit={handleSubmit}
      onCancelStreaming={handleCancelStreaming}
      inputHeader={awaitingUserReply && !allowRetainedInput
        && mediaReplyRefusal?.questionKey === context.questionKey ? (
          <p role="alert" className="px-4 pt-3 text-sm text-red-600 dark:text-red-400">
            {t("Attachments cannot be sent as an answer to this question. Your draft is still here.")}
          </p>
        ) : undefined}
      inputPlaceholder={t(
        "Ask anything about this question, your answer, or the AI judgment.",
      )}
    />
  );
}

const FollowupChatComposer = memo(FollowupChatComposerImpl);
export default FollowupChatComposer;

export type { FollowupChatComposerProps };
