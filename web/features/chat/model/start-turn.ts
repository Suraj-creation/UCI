import type {
  BookReference,
  LLMSelection,
  MasteryCardAnswer,
  MasteryCardSkip,
  MemoryReferences,
  NotebookReference,
  OutgoingAttachment,
  ReadingReference,
  ReadingViewport,
  TimedMediaViewport,
  StartTurnCommand,
} from "@/contracts/generated/turn-protocol";

export interface StartTurnInput {
  workspaceId?: string | null;
  content: string;
  clientSubmissionId?: string | null;
  capability?: string | null;
  sessionId?: string | null;
  tools?: string[] | null;
  knowledgeBases?: string[];
  language?: string | null;
  /** Omit to preserve the session's selector; null explicitly clears it. */
  replyLanguageOverride?: string | null;
  capabilityConfig?: Record<string, unknown>;
  allowedCapabilityConfigKeys?: readonly string[];
  attachments?: OutgoingAttachment[];
  notebookReferences?: NotebookReference[];
  historyReferences?: string[];
  partnerGroupReferences?: Array<Record<string, unknown>>;
  questionNotebookReferences?: number[];
  bookReferences?: BookReference[];
  readingReferences?: ReadingReference[];
  memoryReferences?: MemoryReferences;
  skills?: string[];
  mcp?: string[];
  persona?: string | null;
  llmSelection?: LLMSelection | null;
  workspaceMode?: string | null;
  masteryPathId?: string | null;
  masterySessionMode?: string | null;
  masteryPathLeaseManaged?: boolean;
  masteryAnswer?: MasteryCardAnswer | null;
  masterySkip?: MasteryCardSkip | null;
  readingMaterialId?: string | null;
  readingMaterialRevision?: number | null;
  readingWorkspaceId?: string | null;
  readingViewport?: ReadingViewport | null;
  timedMediaId?: string | null;
  timedMediaViewport?: TimedMediaViewport | null;
  parentMessageId?: number | null;
  courseId?: string | null;
  persistUserMessage?: boolean;
  regenerate?: boolean;
  regeneratedFromMessageId?: number | null;
  supersededTurnId?: string | null;
  followupQuestionContext?: Record<string, unknown> | null;
  selectionTutorContext?: Record<string, unknown> | null;
  subagentConsultBudget?: number | null;
  consultPartnerId?: string | null;
  partnerDiscussionGroupId?: string | null;
  autoRoute?: boolean | null;
  /** Run `capability` for this turn only; the session keeps its own mode. */
  capabilityOnce?: boolean;
  /** Continue a lesson stretch; the server builds the summary and ignores it
   *  unless generation is on and the session is in lesson mode. */
  lessonContinue?: { stretchMessageId: number | string };
  /** "Teach me this step by step": the server honours it only for an ordinary
   *  chat turn with generation on, and then puts the conversation in lesson mode. */
  lessonStart?: boolean;
  learningMode?: "quiet" | "interactive";
  explanationIntent?: StartTurnCommand["explanation_intent"];
  explanationRequest?: StartTurnCommand["explanation_request"];
}

export interface LegacySendMessageArguments {
  content: string;
  attachments?: OutgoingAttachment[];
  config?: Record<string, unknown>;
  notebookReferences?: NotebookReference[];
  historyReferences?: string[];
  questionNotebookReferences?: number[];
  persona?: string;
  memoryReferences?: MemoryReferences;
}
