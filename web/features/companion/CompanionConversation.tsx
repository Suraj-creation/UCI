"use client";

import {
  useCallback,
  useEffect,
  useLayoutEffect,
  useMemo,
  useRef,
  useState,
  type Dispatch,
  type ReactElement,
  type SetStateAction,
} from "react";
import Link from "next/link";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { useTranslation } from "react-i18next";
import { ArrowUp, ArrowUpRight, ClipboardPlus, Mic } from "lucide-react";
import PartnerAvatar from "@/components/partners/PartnerAvatar";
import { WorkspaceScopeLabel } from "@/components/workspaces/WorkspaceScopeLabel";
import {
  useChatStateAdapter,
  type CompanionBinding,
} from "@/features/chat/ChatStateAdapter";
import type { LLMSelection } from "@/features/chat/model/protocol";
import KeepPlaceButton from "@/features/continue/KeepPlaceButton";
import { savedMessageId } from "@/features/continue/model";
import LearningOfferPreview from "@/features/learning-offers/LearningOfferPreview";
import { availableFor } from "@/features/responsibilities/model";
import { useAvailability, type Qualified } from "@/features/responsibilities/useAvailability";
import type { AuthStatusState } from "@/hooks/useAuthStatus";
import { useSpeechPlayback, type MediaLease } from "@/hooks/useSpeechPlayback";
import { useVoiceRecorder } from "@/hooks/useVoiceRecorder";
import { buildVisiblePath } from "@/lib/message-branches";
import { randomUuid } from "@/lib/random-uuid";
import { recoveryPrincipal } from "@/lib/recovery-principal";
import { retireResponsibilityDraftSource, stageResponsibilityDraft } from "@/lib/responsibility-draft";
import { displaySessionTitle } from "@/lib/session-title";
import { activeWorkspaceId, scopedUrl } from "@/lib/workspace-scope";
import { Button } from "@/shared/ui/Button";
import { Dialog } from "@/shared/ui/Dialog";
import { InlineAlert } from "@/shared/ui/InlineAlert";
import {
  useCompanionHost,
  type CompanionCarry,
  type CompanionSubmissionStatus,
} from "./CompanionHost";

type Tracked = {
  submissionId: string;
  originalKey: string;
  status: CompanionSubmissionStatus;
};
type CancelState = "requested" | "acknowledged" | "unconfirmed" | null;
/** One in-memory editor per principal, workspace and selected conversation. */
type Editor = {
  generation: number;
  sessionKey: string | null;
  sessionId: string | null;
  draft: string;
  revision: number;
  choice: string | null;
  tracked: Tracked | null;
  notice: string | null;
  cancel: CancelState;
};
type Chat = ReturnType<typeof useChatStateAdapter>;
type Host = ReturnType<typeof useCompanionHost>;

const pairId = (row: { profile_id: string; model_id: string }) =>
  JSON.stringify([row.profile_id, row.model_id]);

function freshEditor(
  generation: number,
  sessionKey: string | null,
  sessionId: string | null,
): Editor {
  return {
    generation,
    sessionKey,
    sessionId,
    draft: "",
    revision: 0,
    choice: null,
    tracked: null,
    notice: null,
    cancel: null,
  };
}
function carriedEditor(carry: CompanionCarry): Editor {
  return {
    ...freshEditor(0, carry.sessionId, carry.sessionId),
    draft: carry.draft,
    revision: carry.draft ? 1 : 0,
    tracked: {
      submissionId: carry.submissionId,
      originalKey: carry.originalKey,
      status: carry.status,
    },
  };
}
/** The adapter's binding is ours only for the exact tracked key and submission. */
function ownBinding(editor: Editor, binding: CompanionBinding | null) {
  return editor.tracked &&
    binding &&
    binding.submissionId === editor.tracked.submissionId &&
    binding.originalKey === editor.tracked.originalKey
    ? binding
    : null;
}
function routedChat(pathname: string): { id: string | null } | null {
  const match = /^\/chat(?:\/([^/]+))?\/?$/.exec(pathname);
  if (!match) return null;
  if (match[1] === undefined) return { id: null };
  try {
    return { id: decodeURIComponent(match[1]) };
  } catch {
    return null;
  }
}
function appendTranscript(draft: string, text: string) {
  const addition = text.trim();
  if (!addition) return draft;
  if (!draft.trim()) return addition;
  return draft + (/\s$/.test(draft) ? "" : " ") + addition;
}
const RECORDER_COPY: Record<string, string> = {
  "Microphone permission denied.": "Microphone permission denied",
  "Recording is not supported in this browser.":
    "Recording is unavailable in this browser",
  "No audio was recorded. Please try again.": "No speech was transcribed",
  "No speech was recognized. Please try again.": "No speech was transcribed",
  "Recording exceeds the size limit. Please record a shorter clip.":
    "Recording exceeded the size or time limit",
  "Recording reached the time limit. Please record a shorter clip.":
    "Recording exceeded the size or time limit",
  "Voice access changed. Please check your selection.":
    "Voice configuration changed. Open the coworker again to refresh",
};
const SPEECH_COPY: Record<string, string> = {
  "This reply exceeds the playback limit.":
    "This reply exceeds the playback limit",
  "Voice access changed. Please check your selection.":
    "Voice configuration changed. Open the coworker again to refresh",
};

function TrackingActions({
  auth,
  principal,
  rawWorkspace,
  createDraft,
  canCarryReply,
}: {
  auth: AuthStatusState;
  principal: string;
  rawWorkspace: string;
  createDraft?: (gate: Qualified, carryReply: boolean) => Promise<boolean>;
  canCarryReply: boolean;
}) {
  const { t } = useTranslation();
  const { qualified } = useAvailability(auth, rawWorkspace);
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);
  const activating = useRef(false);
  if (
    !qualified ||
    !qualified.current() ||
    qualified.owner.principal !== principal ||
    qualified.owner.workspace !== rawWorkspace ||
    !availableFor(qualified.availability, qualified.owner)
  )
    return null;
  const gate = qualified;
  const availability = gate.availability;
  const canDraft = !availability.read_only && !!createDraft;
  const current = () =>
    gate.current() && recoveryPrincipal() === principal && activeWorkspaceId() === rawWorkspace &&
    Date.parse((availability.read_only ? availability.inspection_until : availability.evaluation_expires_at) ?? "") > Date.now();
  async function draft(carryReply: boolean) {
    if (!createDraft || !canDraft || !current() || activating.current) return;
    activating.current = true;
    setFailed(false);
    setBusy(true);
    try {
      if (!(await createDraft(gate, carryReply))) setFailed(true);
    } catch {
      setFailed(true);
    } finally {
      activating.current = false;
      setBusy(false);
    }
  }
  return (
    <div className="space-y-2 border-t border-border pt-3">
      <div className="space-y-0.5">
        <p className="text-sm font-semibold">{t("responsibilities.title")}</p>
        {canDraft && <p className="text-xs leading-5 text-muted-foreground">{t("companion.trackingHint")}</p>}
      </div>
      {failed && <InlineAlert tone="warning">{t("responsibilities.draftUnavailable")}</InlineAlert>}
      <div className="flex flex-wrap items-center gap-1.5">
        {canDraft && (
          <Button variant="secondary" className="h-auto min-h-11 max-w-full whitespace-normal [overflow-wrap:anywhere]" disabled={busy} onClick={() => void draft(false)}>
            <ClipboardPlus aria-hidden className="size-4 shrink-0" />
            {t("responsibilities.draftAction")}
          </Button>
        )}
        {canDraft && canCarryReply && (
          <Button variant="ghost" className="h-auto min-h-11 max-w-full whitespace-normal [overflow-wrap:anywhere]" disabled={busy} onClick={() => void draft(true)}>
            {t("responsibilities.draftFromReply")}
          </Button>
        )}
        <Link
          href={scopedUrl("/responsibilities", rawWorkspace)}
          className="inline-flex min-h-11 min-w-0 items-center gap-1.5 rounded-lg px-2 text-sm font-medium text-primary underline-offset-4 hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
          onClick={(event) => { if (!current()) event.preventDefault(); }}
        >
          {t("View tracked responsibilities")}
          <ArrowUpRight aria-hidden className="size-4 shrink-0" />
        </Link>
      </div>
    </div>
  );
}

function Panel({
  host,
  chat,
  editor,
  setEditor,
  ready,
  ordinary,
  chatPath,
  editorLive,
  sourceGeneration,
  savedMessage,
}: {
  host: Host;
  chat: Chat;
  editor: Editor;
  setEditor: Dispatch<SetStateAction<Editor>>;
  ready: boolean;
  ordinary: boolean;
  /** The live pathname when it is a chat route, otherwise null. */
  chatPath: string | null;
  /** Host mounted, same editor generation, same principal and workspace. */
  editorLive: (generation: number) => boolean;
  sourceGeneration: symbol;
  savedMessage?: number;
}) {
  const { t } = useTranslation();
  const router = useRouter();
  const { access, auth, verify, minimize, dialogOwner } = host;
  const { principal, requestedWorkspace: rawWorkspace, workspace } =
    access.companion;
  const account = auth.userId && principal === "user:" + auth.userId
    ? auth.username?.trim() || auth.userId
    : null;
  const state = chat.state;
  const binding = ownBinding(editor, chat.companionBinding);
  const visible = ready
    ? buildVisiblePath(state.messages, state.selectedBranches).messages
    : [];
  const tail = visible.at(-1);
  const latest = visible.findLast(
    (row) => row.role === "assistant" && row.content.trim(),
  );
  const shownReply = (savedMessage ? visible.find(row => row.id === savedMessage) : undefined) ?? latest;
  const firstMessageTitle = editor.sessionId
    ? visible.find(row => row.role === "user")?.content.trim().replace(/\s+/g, " ").slice(0, 80)
    : undefined;
  const conversationTitle = displaySessionTitle(state.sessionTitle, firstMessageTitle ||
    t(editor.sessionId ? "Untitled conversation" : "New conversation"));
  const scheduledTaskSaved = !!binding?.turnId && visible.some(row =>
    row.role === "assistant" && row.events?.some(event => {
      if (event.type !== "tool_result" || event.turn_id !== binding.turnId || event.metadata.tool !== "cron") return false;
      const result = event.metadata.tool_metadata;
      return typeof result === "object" && result !== null && "job_id" in result &&
        typeof result.job_id === "string" && result.job_id.trim().length > 0;
    })
  );
  // Only the positively identified, completed, still visible reply of the
  // tracked submission may be spoken from here.
  const reply =
    binding &&
    binding.phase === "completed" &&
    binding.turnId &&
    binding.assistantMessageId !== null &&
    binding.assistantMessageId > 0 &&
    latest &&
    latest.id === binding.assistantMessageId &&
    !state.isStreaming
      ? latest
      : null;
  const draftContext = useRef({ reply, sessionId: editor.sessionId, title: conversationTitle, sourceGeneration });
  useLayoutEffect(() => {
    draftContext.current = { reply, sessionId: editor.sessionId, title: conversationTitle, sourceGeneration };
  }, [reply, editor.sessionId, conversationTitle, sourceGeneration]);
  async function createDraft(gate: Qualified, carryReply: boolean) {
    const chosen = draftContext.current;
    const checked = await verify();
    const proof = gate.owner.reviewedContext;
    if (
      !alive.current || !checked || !proof || !gate.current() || gate.availability.read_only ||
      Date.parse(gate.availability.evaluation_expires_at ?? "") <= Date.now() ||
      !editorLive(editor.generation) || window.location.pathname !== chatPath ||
      chosen.sourceGeneration !== draftContext.current.sourceGeneration ||
      chosen.sessionId !== draftContext.current.sessionId ||
      (carryReply && (!chosen.sessionId || !chosen.reply || chosen.reply !== draftContext.current.reply))
    ) return false;
    const href = stageResponsibilityDraft(
      { principal, workspace: rawWorkspace, proof },
      chosen.sessionId ? {
        sessionId: chosen.sessionId, title: chosen.title || t("Untitled conversation"),
        reply: carryReply ? chosen.reply?.content : undefined,
      } : { sessionId: null },
      chosen.sourceGeneration,
    );
    if (!href) return false;
    minimize();
    router.push(href);
    return true;
  }
  const needsNative =
    state.submissionFailed ||
    state.lastTurnFailed ||
    !!tail?.failedSubmission ||
    editor.tracked?.status === "unknown";
  const native = state.llmSelection;
  const nativeChoice =
    native && access.options.some((row) => pairId(row) === pairId(native))
      ? pairId(native)
      : null;
  const choice =
    editor.choice && access.options.some((row) => pairId(row) === editor.choice)
      ? editor.choice
      : editor.choice === null
        ? nativeChoice
        : null;
  const selection: LLMSelection | null =
    choice === null
      ? null
      : native && nativeChoice === choice
        ? native
        : (() => {
            const row = access.options.find((item) => pairId(item) === choice)!;
            return { profile_id: row.profile_id, model_id: row.model_id };
          })();

  const alive = useRef(true);
  useLayoutEffect(() => {
    alive.current = true;
    return () => {
      alive.current = false;
      // The launcher may be gone after denial or navigation. Never leave
      // focus on a removed private input; hand it to the route's main region.
      queueMicrotask(() => {
        const active = document.activeElement;
        if (active && active !== document.body && active.isConnected) return;
        if (document.querySelector('[aria-modal="true"]')) return;
        const main = document.querySelector<HTMLElement>("main");
        if (!main) return;
        if (!main.hasAttribute("tabindex")) {
          main.setAttribute("tabindex", "-1");
          main.addEventListener(
            "blur",
            () => main.removeAttribute("tabindex"),
            { once: true },
          );
        }
        main.focus({ preventScroll: true });
      });
    };
  }, []);
  /** Media and pre-dispatch checks also need this open panel instance. */
  const scopeLive = useCallback(
    (captured: number) => alive.current && editorLive(captured),
    [editorLive],
  );
  // What the person sees right now, for rechecks after an await.
  const shown = useRef({ draft: editor.draft, revision: editor.revision, choice });
  useLayoutEffect(() => {
    shown.current = { draft: editor.draft, revision: editor.revision, choice };
  });

  const [mediaError, setMediaError] = useState<string | null>(null);
  const recorderLease = useRef<MediaLease | null>(null);
  const speakerLease = useRef<MediaLease | null>(null);
  const recorderSupplier = useCallback(() => recorderLease.current, []);
  const speakerSupplier = useCallback(() => speakerLease.current, []);
  const onTranscript = useCallback(
    (text: string) => {
      setEditor((prev) => {
        const draft = appendTranscript(prev.draft, text);
        return draft === prev.draft
          ? prev
          : { ...prev, draft, revision: prev.revision + 1 };
      });
    },
    [setEditor],
  );
  const recorder = useVoiceRecorder(onTranscript, { lease: recorderSupplier });
  const onSpeechError = useCallback((message: string) => {
    setMediaError(SPEECH_COPY[message] ?? "Audio could not be played");
  }, []);
  const speech = useSpeechPlayback({
    content: reply?.content ?? "",
    lease: speakerSupplier,
    onError: onSpeechError,
  });
  const recorderSupported =
    typeof MediaRecorder !== "undefined" &&
    typeof navigator !== "undefined" &&
    !!navigator.mediaDevices?.getUserMedia;
  const recorderError = recorder.errorKey
    ? (RECORDER_COPY[recorder.errorKey] ??
      "Transcription failed. Your draft is still here")
    : null;

  const capturing = recorder.requesting || recorder.state !== "idle";
  // A cancel outcome describes the running bound turn only.
  const cancelState = binding?.phase === "running" ? editor.cancel : null;
  const latch = useRef(false);
  const [busy, setBusy] = useState<"send" | "media" | "cancel" | null>(null);
  /** One explicit click → one verified effect; rapid clicks share the latch. */
  const guarded = async (
    kind: "send" | "media" | "cancel",
    effect: (captured: number) => Promise<void>,
  ) => {
    if (latch.current) return;
    latch.current = true;
    setBusy(kind);
    const captured = editor.generation;
    try {
      await effect(captured);
    } finally {
      latch.current = false;
      if (alive.current) setBusy(null);
    }
  };

  const record = () =>
    guarded("media", async (captured) => {
      setMediaError(null);
      const checked = await verify();
      const validator = checked?.companion.stt;
      if (!checked || !validator || !scopeLive(captured)) return;
      recorderLease.current = {
        selection: validator,
        current: () => scopeLive(captured),
      };
      await recorder.start();
    });
  const play = () =>
    guarded("media", async (captured) => {
      setMediaError(null);
      const spoken = reply;
      const checked = await verify();
      const validator = checked?.companion.tts;
      if (!checked || !validator || !spoken || !scopeLive(captured)) return;
      speakerLease.current = {
        selection: validator,
        current: () => scopeLive(captured),
      };
      await speech.play();
    });
  const cancel = () =>
    guarded("cancel", async (captured) => {
      const bound = binding;
      if (!bound || bound.phase !== "running" || !bound.turnId) return;
      setEditor((prev) => ({ ...prev, cancel: "requested" }));
      const checked = await verify();
      const outcome =
        checked && scopeLive(captured)
          ? await chat.cancelCompanionTurn(bound)
          : "unknown";
      // The editor outlives a minimized panel: always settle "requested".
      setEditor((prev) =>
        prev.generation === captured &&
        prev.tracked?.submissionId === bound.submissionId
          ? {
              ...prev,
              cancel: outcome === "acknowledged" ? "acknowledged" : "unconfirmed",
            }
          : prev,
      );
    });
  const send = () =>
    guarded("send", async (captured) => {
      const text = editor.draft;
      const revision = editor.revision;
      const picked = selection;
      const pickedChoice = choice;
      const sessionKey = chat.selectedSessionKey;
      if (
        !text.trim() ||
        !picked ||
        !sessionKey ||
        !ready ||
        !ordinary ||
        needsNative ||
        capturing ||
        state.isStreaming
      )
        return;
      const target = {
        principal,
        rawWorkspace,
        workspace,
        sessionKey,
        sessionId: state.sessionId,
      };
      const submissionId = randomUuid();
      const checked = await verify();
      // Dispatch only what is still displayed: same open panel, same draft
      // revision and same model as at the click. Otherwise nothing is sent
      // and the editor keeps whatever the person now sees.
      if (
        !checked ||
        !scopeLive(captured) ||
        shown.current.revision !== revision ||
        shown.current.draft !== text ||
        shown.current.choice !== pickedChoice ||
        !checked.options.some((row) => pairId(row) === pickedChoice)
      )
        return;
      // Admission: the sent revision leaves the editor now, so anything typed
      // from here on is unambiguously new text.
      setEditor((prev) =>
        prev.generation === captured
          ? {
              ...prev,
              draft: "",
              revision: prev.revision + 1,
              notice: null,
              cancel: null,
              tracked: { submissionId, originalKey: sessionKey, status: "sending" },
            }
          : prev,
      );
      const disposition = await chat.submitCompanionText({
        target,
        submissionId,
        text,
        selection: picked,
        // An admitted Send survives minimize; it does not survive a changed
        // account, workspace, conversation or a retired host.
        current: () => editorLive(captured),
      });
      setEditor((prev) => {
        if (
          prev.generation !== captured ||
          prev.tracked?.submissionId !== submissionId
        )
          return prev;
        if (disposition === "locally_queued")
          return { ...prev, tracked: { ...prev.tracked, status: "queued" } };
        // A write that may have happened stays tracked; its text is in the
        // native transcript. One that never left gives the text back, ahead
        // of anything typed meanwhile.
        if (disposition === "unknown")
          return { ...prev, tracked: { ...prev.tracked, status: "unknown" } };
        return {
          ...prev,
          tracked: null,
          draft: prev.draft.trim() ? text + "\n" + prev.draft : text,
          revision: prev.revision + 1,
          notice:
            disposition === "blocked"
              ? "Use the conversation to continue this step"
              : null,
        };
      });
    });

  const conversationHref = scopedUrl(
    state.sessionId && ready
      ? "/chat/" + encodeURIComponent(state.sessionId)
      : (chatPath ?? "/chat"),
    rawWorkspace,
  );
  const openConversation = (
    <Link
      href={conversationHref}
      onClick={minimize}
      className="inline-flex min-h-11 max-w-full items-center justify-center gap-1.5 rounded-lg px-2.5 text-sm font-medium text-primary hover:bg-muted focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
    >
      {t("Open conversation")}
      <ArrowUpRight aria-hidden className="size-4 shrink-0" />
    </Link>
  );
  const status = recorder.requesting
    ? "Waiting for microphone permission"
    : recorder.state === "recording"
      ? "Listening"
      : recorder.state === "transcribing"
        ? "Transcribing"
        : busy === "send" || editor.tracked?.status === "sending"
          ? "Sending message"
          : cancelState === "requested"
            ? "Cancel requested"
            : cancelState === "acknowledged"
              ? "Cancel acknowledged"
              : speech.state === "loading"
                ? "Preparing audio"
                : speech.state === "playing"
                  ? "Speaking"
                  : state.isStreaming
                    ? "Conversation is responding"
                    : editor.draft.trim()
                      ? "Draft ready"
                      : "Ready";
  const model = access.options.find((row) => pairId(row) === choice);
  const error =
    recorderError ??
    mediaError ??
    (cancelState === "unconfirmed"
      ? "Cancellation could not be confirmed"
      : null);

  return (
    <div data-companion-dialog-owner={dialogOwner}>
      <Dialog
        open
        title={t("companion.name")}
        description={ready ? t("companion.sharedChat") : undefined}
        closeLabel={t("companion.close")}
        onClose={minimize}
        size="md"
        className="max-h-[calc(100dvh-2rem)] self-end pb-[env(safe-area-inset-bottom)] sm:ml-auto sm:max-w-[28rem] [&>header]:items-center [&>header]:px-4 [&>header]:py-2.5 [&>header_button]:min-h-11 [&>header_button]:min-w-11 [&>header+div]:px-4"
      >
        {!ready ? (
          <div className="flex flex-col gap-4">
            <p className="text-sm leading-6 text-muted-foreground">
              {t("Continue in the workspace conversation")}
            </p>
            <div className="flex flex-wrap justify-end gap-2">
              {openConversation}
            </div>
          </div>
        ) : (
          <div className="flex min-w-0 flex-col gap-3.5">
            <div className="flex min-w-0 flex-col gap-1 sm:flex-row sm:flex-wrap sm:items-center sm:justify-between sm:gap-x-2">
              <div className="flex min-w-0 items-center gap-2.5 sm:flex-1">
              <PartnerAvatar
                name={t("companion.name")}
                color="var(--primary)"
                size={30}
              />
              <div className="min-w-0">
                <p className="break-words text-sm font-semibold leading-5 [overflow-wrap:anywhere]">
                  {conversationTitle}
                </p>
                <p className="break-words text-xs text-muted-foreground [overflow-wrap:anywhere]">
                  <WorkspaceScopeLabel workspace={rawWorkspace} />
                </p>
                {account && <p className="break-words text-xs text-muted-foreground [overflow-wrap:anywhere]">
                  {t("responsibilities.ownerAccount", { name: account })}
                </p>}
                {chatPath === null ? (
                  <p className="break-words text-xs leading-5 text-muted-foreground">
                    {t("Continue in the workspace conversation")}
                  </p>
                ) : null}
              </div>
              </div>
              {editor.sessionId && ordinary && !needsNative && !editor.notice && (
                <div className="ps-8 sm:ps-0">{openConversation}</div>
              )}
            </div>
            {!ordinary ? (
              <InlineAlert tone="info" action={openConversation}>
                {t("Use the conversation to continue this step")}
              </InlineAlert>
            ) : (
              <>
                {shownReply ? (
                  <div className="max-h-36 min-w-0 overflow-y-auto rounded-lg bg-muted/60 px-3 py-2.5">
                    <p className="whitespace-pre-wrap break-words text-sm leading-6 [overflow-wrap:anywhere]">
                      {shownReply.content}
                    </p>
                  </div>
                ) : null}
                {scheduledTaskSaved && (
                  <InlineAlert tone="success" title={t("companion.scheduleSaved")}>
                    {t("companion.scheduleLocation")}
                  </InlineAlert>
                )}
                {editor.sessionId && chatPath && shownReply?.id && shownReply.id > 0 && (
                  <KeepPlaceButton key={shownReply.id} workspace={rawWorkspace} place={{
                    kind: "conversation", id: editor.sessionId, message_id: shownReply.id,
                    branch_id: tail?.id && tail.id > 0 ? tail.id : undefined, view: "companion",
                  }} />
                )}
                {reply ? (
                  access.companion.tts ? (
                    <div className="flex flex-wrap gap-2">
                      {speech.state === "idle" ? (
                        <Button
                          variant="secondary"
                          className="min-h-11"
                          disabled={busy !== null || capturing}
                          onClick={() => void play()}
                        >
                          {t("Play aloud")}
                        </Button>
                      ) : (
                        <Button
                          variant="secondary"
                          className="min-h-11"
                          onClick={speech.stop}
                        >
                          {t("Stop audio")}
                        </Button>
                      )}
                    </div>
                  ) : (
                    <p className="text-xs leading-5 text-muted-foreground">
                      {t("Speech playback is unavailable for this account")}
                    </p>
                  )
                ) : null}
                <label className="flex min-w-0 flex-col gap-1.5 text-sm font-medium">
                  {t("Message draft")}
                  <textarea
                    data-autofocus
                    rows={2}
                    className="min-h-16 w-full min-w-0 resize-y rounded-xl border border-input bg-background px-3 py-2 text-base leading-6 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring sm:text-sm"
                    value={editor.draft}
                    onChange={(event) => {
                      const draft = event.target.value;
                      setEditor((prev) => ({
                        ...prev,
                        draft,
                        revision: prev.revision + 1,
                      }));
                    }}
                  />
                </label>
                <label className="flex min-w-0 flex-col gap-1 text-sm font-medium">
                  {t("Conversation model")}
                  <select
                    className="min-h-11 w-full min-w-0 rounded-lg border border-input bg-background px-3 text-base focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring sm:text-sm"
                    value={choice ?? ""}
                    onChange={(event) =>
                      setEditor((prev) => ({
                        ...prev,
                        choice: event.target.value,
                      }))
                    }
                  >
                    <option value="">{t("Choose a model")}</option>
                    {access.options.map((row) => (
                      <option key={pairId(row)} value={pairId(row)}>
                        {row.model_name + " · " + row.profile_name}
                      </option>
                    ))}
                  </select>
                </label>
                {!access.companion.stt ? (
                  <p className="text-xs leading-5 text-muted-foreground">
                    {t("Recording is unavailable for this account")}
                  </p>
                ) : !recorderSupported ? (
                  <p className="text-xs leading-5 text-muted-foreground">
                    {t("Recording is unavailable in this browser")}
                  </p>
                ) : null}
                {needsNative ? (
                  <InlineAlert tone="warning" action={openConversation}>
                    {t("Open the conversation to check this message")}
                  </InlineAlert>
                ) : editor.notice ? (
                  <InlineAlert tone="info" action={openConversation}>
                    {t(editor.notice)}
                  </InlineAlert>
                ) : null}
                {error ? <InlineAlert tone="danger">{t(error)}</InlineAlert> : null}
                <div className="flex flex-wrap items-center justify-end gap-2">
                  {access.companion.stt && recorderSupported ? (
                    capturing ? (
                      <>
                        <Button
                          variant="ghost"
                          className="min-h-11"
                          onClick={recorder.discard}
                        >
                          {t("Discard recording")}
                        </Button>
                        {recorder.state === "recording" ? (
                          <Button
                            variant="secondary"
                            className="min-h-11"
                            onClick={recorder.stop}
                          >
                            {t("Finish and transcribe")}
                          </Button>
                        ) : null}
                      </>
                    ) : (
                      <Button
                        variant="secondary"
                        className="min-h-11"
                        disabled={busy !== null}
                        onClick={() => void record()}
                      >
                        <Mic aria-hidden className="size-4 shrink-0" />
                        {t("Record a message")}
                      </Button>
                    )
                  ) : null}
                  {binding?.phase === "running" && binding.turnId ? (
                    <Button
                      variant="secondary"
                      className="min-h-11"
                      disabled={
                        busy !== null ||
                        cancelState === "requested" ||
                        cancelState === "acknowledged"
                      }
                      onClick={() => void cancel()}
                    >
                      {t("Cancel response")}
                    </Button>
                  ) : null}
                  <Button
                    className="min-h-11"
                    disabled={
                      busy !== null ||
                      !editor.draft.trim() ||
                      !selection ||
                      needsNative ||
                      capturing ||
                      state.isStreaming ||
                      editor.tracked?.status === "sending"
                    }
                    onClick={() => void send()}
                  >
                    {t("Send")}
                    <ArrowUp aria-hidden className="size-4 shrink-0" />
                  </Button>
                </div>
              </>
            )}
            <div className="flex min-w-0 flex-wrap items-center justify-between gap-2">
              <p
                role="status"
                aria-live="polite"
                className="break-words text-xs leading-5 text-muted-foreground"
              >
                {t(status)}
                {model ? " · " + model.model_name : ""}
              </p>
              {editor.draft.trim() && <p className="text-xs leading-5 text-muted-foreground">{t("companion.draftLocal")}</p>}
            </div>
            {principal.startsWith("user:") && !auth.learningPolicy && !access.companion.learningRestricted ? (
              <>
                <TrackingActions
                  auth={auth}
                  principal={principal}
                  rawWorkspace={rawWorkspace}
                  createDraft={ordinary && chatPath && !state.isStreaming ? createDraft : undefined}
                  canCarryReply={!!(reply && editor.sessionId)}
                />
                <LearningOfferPreview compact workspace={rawWorkspace} principal={principal}
                  key={principal + "\0" + rawWorkspace} />
              </>
            ) : null}
          </div>
        )}
      </Dialog>
    </div>
  );
}

/**
 * The workspace child of the eligible companion host. It projects the one
 * selected native conversation and owns only an in-memory editor; the native
 * chat adapter keeps the transport, transcript and recovery.
 */
export function CompanionConversation(): ReactElement | null {
  const host = useCompanionHost();
  const chat = useChatStateAdapter();
  const pathname = usePathname() ?? "";
  const search = useSearchParams();
  const { requestedWorkspace: rawWorkspace, workspace } = host.access.companion;
  const state = chat.state;
  const selectedKey = chat.selectedSessionKey;
  const sessionId = selectedKey ? state.sessionId : null;
  const [editor, setEditor] = useState<Editor>(() =>
    host.handoff
      ? carriedEditor(host.handoff)
      : freshEditor(0, selectedKey, sessionId),
  );
  // Only the adapter's own matching BIND moves this editor to its server
  // session. Every other selection change drops the private projection now.
  const bound = ownBinding(editor, chat.companionBinding);
  const current: Editor =
    editor.sessionKey === selectedKey && editor.sessionId === sessionId
      ? editor
      : bound &&
          editor.sessionId === null &&
          editor.sessionKey === bound.originalKey &&
          bound.sessionKey === selectedKey &&
          bound.sessionId === sessionId &&
          sessionId !== null
        ? {
            ...editor,
            sessionKey: selectedKey,
            sessionId,
            choice: null,
            notice: null,
          }
        : freshEditor(editor.generation + 1, selectedKey, sessionId);
  if (current !== editor) setEditor(current);
  const own = ownBinding(current, chat.companionBinding);
  const promoted =
    !!own &&
    own.sessionId !== null &&
    own.sessionKey === selectedKey &&
    own.sessionId === sessionId;
  const routed = routedChat(pathname);
  const published = chat.companionRouteReady;
  const destination =
    !!selectedKey &&
    state.sessionKey === selectedKey &&
    ((state.workspaceId ?? "") === workspace ||
      (workspace === "" && state.workspaceId === rawWorkspace));
  const routeReady =
    !!routed &&
    !!published &&
    published.pathname === pathname &&
    published.rawWorkspace === rawWorkspace &&
    published.sessionKey === selectedKey &&
    routed.id === sessionId;
  const ready =
    destination &&
    (routed
      ? routeReady || (pathname === "/chat" && promoted)
      : pathname !== "/chat" && !pathname.startsWith("/chat/"));
  const ordinary =
    !state.workspaceMode &&
    (!state.activeCapability || state.activeCapability === "chat");
  const sourceGeneration = useMemo(
    () => Symbol(),
    // A new editor, branch selection or eligibility cut retires the previous offer.
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [current.generation, current.sessionKey, state.selectedBranches, ordinary, ready],
  );
  useLayoutEffect(() => () => retireResponsibilityDraftSource(sourceGeneration), [sourceGeneration]);

  const { open, requestOpen, stageHandoff, settleHandoff, handoff } = host;
  const principal = host.access.companion.principal;
  const liveGeneration = useRef(current.generation);
  const mounted = useRef(true);
  useLayoutEffect(() => {
    liveGeneration.current = current.generation;
  });
  useLayoutEffect(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
    };
  }, []);
  const editorLive = useCallback(
    (captured: number) =>
      mounted.current &&
      liveGeneration.current === captured &&
      recoveryPrincipal() === principal &&
      activeWorkspaceId() === rawWorkspace,
    [principal, rawWorkspace],
  );
  // A handoff can reopen either this route's fresh draft or a saved conversation.
  const hinted = !!routed && search.get("companion") === "open";
  const consumedHint = useRef(false);
  const [hintAttempt, setHintAttempt] = useState(0);
  useEffect(() => {
    if (!hinted || !routeReady || !destination || consumedHint.current) return;
    const consume = () => {
      const { pathname: livePath, search: liveSearch, hash } = window.location;
      const params = new URLSearchParams(liveSearch);
      if (livePath !== pathname || params.get("companion") !== "open") return;
      consumedHint.current = true;
      params.delete("companion");
      const query = params.toString();
      window.history.replaceState(null, "", livePath + (query ? "?" + query : "") + hash);
    };
    if (open) { consume(); return; }
    let retired = false;
    let retry: ReturnType<typeof setTimeout> | undefined;
    void requestOpen().then(opened => {
      if (retired) return;
      if (opened) consume();
      else if (hintAttempt < 2) retry = setTimeout(() => setHintAttempt(hintAttempt + 1), 500);
    });
    return () => { retired = true; clearTimeout(retry); };
  }, [hinted, routeReady, destination, open, requestOpen, pathname, hintAttempt]);

  // Own-BIND promotion: stage the exact original key, submission and editor
  // for the host that /chat/<id> will mount; adopt it there after reverifying.
  const carriedDraft = current.draft;
  const carriedStatus = current.tracked?.status ?? "queued";
  const carriedKey = current.tracked?.originalKey ?? "";
  const carriedSubmission = current.tracked?.submissionId ?? "";
  useEffect(() => {
    if (!open || pathname !== "/chat" || !promoted || !sessionId) return;
    stageHandoff({
      originalKey: carriedKey,
      submissionId: carriedSubmission,
      sessionId,
      draft: carriedDraft,
      status: carriedStatus,
    });
  }, [
    open,
    pathname,
    promoted,
    sessionId,
    carriedKey,
    carriedSubmission,
    carriedDraft,
    carriedStatus,
    stageHandoff,
  ]);
  const matchesHandoff =
    !!handoff &&
    promoted &&
    sessionId === handoff.sessionId &&
    carriedSubmission === handoff.submissionId &&
    carriedKey === handoff.originalKey;
  // The editor starts from a received handoff but stays unverified until this
  // host reopens. A withdrawn or mismatching handoff drops it during render.
  const [carried, setCarried] = useState(() => !!handoff);
  if (
    carried &&
    (!handoff ||
      selectedKey !== handoff.sessionId ||
      (routeReady && !matchesHandoff))
  ) {
    setCarried(false);
    setEditor(freshEditor(current.generation + 1, selectedKey, sessionId));
  }
  const adopting = useRef(false);
  const adoptable = carried && !!handoff && routeReady && destination;
  useEffect(() => {
    if (!adoptable || adopting.current) return;
    adopting.current = true;
    void requestOpen().then((opened) => {
      if (!opened)
        setEditor((prev) =>
          freshEditor(prev.generation + 1, prev.sessionKey, prev.sessionId),
        );
      setCarried(false);
    });
  }, [adoptable, requestOpen]);
  useEffect(() => {
    // Adopted or refused: the single record is spent either way.
    if (handoff && !carried) settleHandoff();
  }, [handoff, carried, settleHandoff]);

  if (!open) return null;
  return (
    <Panel
      key={current.generation}
      host={host}
      chat={chat}
      editor={current}
      setEditor={setEditor}
      ready={ready}
      ordinary={ordinary}
      chatPath={routed ? pathname : null}
      editorLive={editorLive}
      sourceGeneration={sourceGeneration}
      savedMessage={savedMessageId(search.get("message"))}
    />
  );
}
