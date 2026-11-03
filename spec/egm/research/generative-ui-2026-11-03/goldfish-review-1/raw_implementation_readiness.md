# Raw reviewer response: implementation_readiness

Native task ID: `/root/genui_goldfish_resume/genui_migration_retry_brainstormer`

Role: Migration & Backward Compatibility Brainstormer. Mode: BRAINSTORM. Completion status: completed on retry 1 of 1; all mandatory documents read. Reported severity count: 0 Blocker, 4 Major, 0 Nit. Original task `/root/genui_goldfish_synthesis/genui_migration_brainstormer` was interrupted/incomplete and returned no report.

The complete native final response follows verbatim.

---

**Native task path:** `/root/genui_goldfish_resume/genui_migration_retry_brainstormer`. No separate opaque task UUID was exposed to this reviewer.

**Role and scope:** Migration & Backward Compatibility Goldfish, `Mode: BRAINSTORM`, fresh context, read-only. This is the authorized replacement review. No unavailable original report was reconstructed or guessed.

The native-first proposal remains a defensible candidate, but versioned component names alone do not establish backward compatibility. Before implementation, the owner must decide what an older client or rolled-back server must still show, which stores and learning modes receive the feature, and how complete text survives without changing lesson-source identities. These decisions apply equally to a later OpenUI or A2UI adapter.

**Read receipt**

Repository identity was verified: branch `explainer`, HEAD `d29ff1789143e4d689b8fcfa301c5bba44b67a3b`, matching the requested baseline.

Every mandatory file below was read completely. Ranges are inclusive physical lines, including blank lines.

| File | Complete range |
|---|---:|
| [Implementation Readiness persona](C:/Users/Govin/.claude/plugins/cache/egm/egm/0.1.0/agents/implementation_readiness.md) | 1–62 |
| [EGM Codex integration](C:/Users/Govin/.claude/plugins/cache/egm/egm/0.1.0/docs/codex.md) | 1–117 |
| [EGM brainstorm skill](C:/Users/Govin/.claude/plugins/cache/egm/egm/0.1.0/skills/egm-brainstorm/SKILL.md) | 1–264 |
| [AGENTS.md](C:/Users/Govin/Desktop/deeptutor/DeepTutor/AGENTS.md) | 1–158 |
| [AGENT.md](C:/Users/Govin/Desktop/deeptutor/DeepTutor/AGENT.md) | 1–32 |
| [CODEX.md](C:/Users/Govin/Desktop/deeptutor/DeepTutor/CODEX.md) | 1–8 |
| [Specification index](C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/README.md) | 1–150 |
| [Generative UI working hypothesis](C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/egm/generative_ui_working_hypothesis.md) | 1–65 |
| [Investigation README](C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/egm/research/generative-ui-2026-11-03/README.md) | 1–48 |
| [Codebase readiness](C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/egm/research/generative-ui-2026-11-03/codebase-readiness.md) | 1–78 |
| [Upstream comparison](C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/egm/research/generative-ui-2026-11-03/upstream-comparison.md) | 1–132 |
| [Architecture proposal](C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/egm/research/generative-ui-2026-11-03/architecture-proposal.md) | 1–155 |
| [Verification and roadmap](C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/egm/research/generative-ui-2026-11-03/verification-and-roadmap.md) | 1–106 |
| [Historical Conversational Explainer brief](C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/egm/concepts_brief.md) | 1–193 |
| [Explainer owner amendments](C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/egm/research/conversational_explainer_owner_amendments.md) | 1–57 |
| [Historical Interactive gap analysis](C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/egm/interactive_20261102_gap_analysis.md) | 1–48 |
| [Mission](<C:/Users/Govin/.codex/attachments/46a87a27-b306-4af8-90a0-697817cf69b9/Pasted text.txt>) | 1–910, in four bounded reads |

The additional [using-superpowers skill](C:/Users/Govin/.agents/skills/using-superpowers/SKILL.md) was read completely, 1–63; its subagent exemption applies.

Focused source reads were deliberately partial:

| Source | Ranges read; total file lines |
|---|---|
| [event_preview.py](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/services/session/event_preview.py) | 1–151; 154 |
| [sqlite_store.py](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/services/session/sqlite_store.py) | 2816–2880, 2918–2956; 5039 |
| [pocketbase_store.py](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/services/session/pocketbase_store.py) | 1026–1069; 1798 |
| [AskUserOptions.tsx](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/components/chat/home/AskUserOptions.tsx) | 265–326, 448–530, 625–703; 1604 |
| [ChatMessageList.tsx](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/features/chat/messages/ChatMessageList.tsx) | 930–977, 1191–1274; 2639 |
| [QuizFollowupTabBody.tsx](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/components/quiz/QuizFollowupTabBody.tsx) | 550–634; 634 |
| [turn-event.ts](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/contracts/parse/turn-event.ts) | 1–34, 174–216; 217 |
| [turn_protocol.py](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/api/contracts/turn_protocol.py) | 1–88, 164–193, 261–291; 315 |
| [turn_request.py](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/core/turn_request.py) | 174–251, 250–302; 377 |
| [unified_ws.py](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/api/routers/unified_ws.py) | 199–226; 445 |
| [runtime_settings.py](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/services/config/runtime_settings.py) | 33–82; 1722 |
| [sessions.py](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/api/routers/sessions.py) | 34–91, 83–121; 917 |
| [learning_mode.py](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/services/session/learning_mode.py) | 1–132; 138 |
| [explanation-policy.ts](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/lib/explanation-policy.ts) | 1–18; 91 |
| [ChatWorkspace.tsx](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/features/chat/components/ChatWorkspace.tsx) | 265–298, 382–398, 2360–2400; 3322 |
| [LessonUnits.tsx](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/components/chat/home/LessonUnits.tsx) | 1–85; 237 |

No other reports, reviewer returns, root supplementary research, upstream addendum, or mission-traceability artifact was read.

**Numbered findings — original severities**

1. **Major — Migration & Backward Compatibility: an older client or rollback can preserve the event while losing the substantive comparison.**

   The proposal defines unknown-version fallback and future component migration, but those behaviors require a client containing the new renderer/projection. They do not describe what the currently checked-out client does with future UI metadata.

   Current parsing accepts an arbitrary metadata object inside recognized events, so a `tool_result` containing `ui_part` can remain wire-valid. Nevertheless, the existing segment extractor sends every non-question tool result into trace material; it has no generic UI answer segment. Home folds process content once settled, and Little Aven only has explicit question-card handling. Thus “no wire protocol replacement” is compatible with silent semantic degradation. Evidence: [parser metadata acceptance, lines 183–210](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/contracts/parse/turn-event.ts:183), [non-question result handling, lines 473–482](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/components/chat/home/AskUserOptions.tsx:473), [Home process folding, lines 1217–1230](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/features/chat/messages/ChatMessageList.tsx:1217), and [Little Aven branches, lines 584–625](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/components/quiz/QuizFollowupTabBody.tsx:584).

   “Complete companion text” is necessary but needs a stronger compatibility promise: does ordinary stored answer text include every substantive comparison cell, or can completeness depend on the newly installed text-alternative generator? The proposed generator derives text from props, while the persistence section stores props in canonical events and companion prose in the message. That leaves the older-reader case unresolved. See [architecture lines 54–56](C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/egm/research/generative-ui-2026-11-03/architecture-proposal.md:54) and [70–90](C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/egm/research/generative-ui-2026-11-03/architecture-proposal.md:70).

   **Migration requirement:** choose a durable readability guarantee now. Either supported predecessor readers receive complete substantive content through their existing text path, or the product declares and enforces a minimum reader with an explicit rollback floor. Define reader-first deployment, producer enablement afterward, and independent disabling of new generation while historical readers remain available. Account for open older browser tabs, mixed server versions, and in-flight turns. Optional capability negotiation is one mechanism, not a substitute for server authorization.

   **Stage impact:** concept-level compatibility promise before drafting; exact negotiation, text materialization, deployment ordering, and version-retention mechanics belong in the formal design. This does not block completion of the brainstorm.

   **Opposing argument:** the first component is supplemental and full prose might already make old clients useful. That is justified if completeness is an enforced acceptance condition rather than an expectation about model prose. Native-first still avoids a larger external runtime migration, but does not avoid this application-contract migration.

2. **Major — Migration & Backward Compatibility: the read-projection upgrade must preserve both canonical and legacy histories, with an explicit store support boundary.**

   The packet already recognizes this as G2. Source confirms that it remains a release dependency rather than an incidental frontend task. SQLite selects bounded critical and semantic rows, naming existing question channels; the shared compactor applies event and byte limits. PocketBase initially fetches only the most recent 200 rows, so updating the shared critical-key list cannot recover a UI event omitted before compaction. Evidence: [SQLite lines 2830–2863](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/services/session/sqlite_store.py:2830), [compaction lines 98–137](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/services/session/event_preview.py:98), and [PocketBase lines 1030–1037](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/services/session/pocketbase_store.py:1030).

   Existing SQLite reads also distinguish turn-linked canonical history from legacy message-embedded events. Replacing this read path with a canonical-only assumption could degrade old conversations even though no old generative component exists. Evidence: [SQLite lines 2920–2952](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/services/session/sqlite_store.py:2920).

   **Migration requirement:** keep the new projection additive and deterministically rebuildable from canonical accepted events. Preserve the existing legacy path for messages without a canonical turn link. Do not rewrite historical raw answer text, invent old UI blocks, or delete journal data during a renderer rollback. Decide whether both stores ship together or whether generated UI is explicitly unavailable on an unqualified store. Test disablement and downgrade after new UI histories exist, as well as ordinary reload.

   **Stage impact:** the support promise belongs in the concept; bounded selection/indexing, legacy branching, interrupted-state reduction, and migration procedures belong in the design. G2 blocks qualifying a durable implementation, not accepting native components as a candidate.

   **Opposing argument:** there is no existing generic UI data to migrate initially. That reduces backfill work, but new writes immediately create a compatibility obligation, while the modified shared read path still serves old messages.

3. **Major — Migration & Backward Compatibility: chronological text interleaving and unchanged lesson receipts need an explicit first-slice compromise.**

   The proposal allows explanatory text before and after a comparison while requiring the existing complete companion-text lesson path. Current Home rendering only invokes LessonUnits when a text block equals the complete message. A new segment can split that text and bypass the receipt-producing route. Lesson spans explicitly index raw stored text, and source exploration requires a persisted positive integer message ID. Evidence: [whole-message condition, lines 1243–1260](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/features/chat/messages/ChatMessageList.tsx:1243), [raw text and displayed callback, lines 945–965](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/features/chat/messages/ChatMessageList.tsx:945), and [LessonUnits contract, lines 29–39](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/components/chat/home/LessonUnits.tsx:29).

   This is the acknowledged G3 risk. The unresolved product choice is whether the first release places a comparison beside or after one authoritative whole-text lesson answer, or requires richer chronological interleaving and the corresponding renderer/source mapping work.

   **Migration requirement:** preserve raw text, its revision, existing unit spans, and coordinator receipts across live settlement, refresh, regeneration, and rollback. Do not append fallback content after lesson spans have been established without explicitly recomputing the relevant identity. A component version is not a lesson unit. Saved visual content must not acquire narration or progression authority merely because a newer renderer understands it.

   **Stage impact:** decide the initial presentation constraint at concept stage. Exact offset mapping and receipt mechanics are design work. A learning-enabled release cannot treat a visually successful comparison as proof this gate passed.

   **Opposing argument:** the renderer can be extended to maintain global spans while displaying multiple segments. That is plausible, but it is a larger compatibility change than adding one table renderer. A supplemental first comparison avoids making that refactor a prerequisite.

4. **Major — Migration & Backward Compatibility: the launch matrix must use current policy availability, rather than historical mode labels or assumed universal store support.**

   The historical Interactive gap analysis says server and client advertise Interactive false. Current source differs: default lesson settings enable both Quiet and Interactive, and policy explicitly records that an owner availability amendment permits explicit use while S-VOICE remains unmeasured. Both modes are still conditional on store functionality. The capabilities endpoint further checks narration and grounded-anchor support, and Home uses those results to expose modes. Evidence: [defaults, lines 41–51](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/services/config/runtime_settings.py:41), [current policy, lines 12–29](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/services/session/learning_mode.py:12), [capability derivation, lines 83–107](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/api/routers/sessions.py:83), and [Home gating, lines 387–392](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/features/chat/components/ChatWorkspace.tsx:387). The old contrary comment in [TurnRequest lines 225–226](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/core/turn_request.py:225) is not stronger evidence than the current executable policy.

   This does **not** demonstrate acoustic qualification, passed S-VOICE evidence, or Generative UI support in either audio mode. It does mean the review must not assume Interactive is absent from the current user journey.

   The packet proposes Home/Little Aven and discusses Guided/Quiet/Interactive compatibility, but leaves the exact initial mode/store boundary open. Existing capabilities already distinguish grounded exploration support, explicitly identifying PocketBase limitations. See [sessions capability model, lines 57–69](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/api/routers/sessions.py:57).

   **Migration requirement:** declare generated-UI eligibility separately by surface, mode, capability, and store. Existing audio availability must not automatically enable the new presentation tool; disabling generated UI must preserve current mode authorization, checkpoints, ordinary autoplay behavior, and silent restoration. Initially unsupported routes—including specialized result branches, Partners, background work, external subagent transcripts, CLI, and SDK consumers—need complete existing-format output rather than assumed React support.

   **Stage impact:** owner selection of the first supported matrix is concept work. Eligibility plumbing and per-cell acceptance cases are design work. No previous Explainer approval or release evidence transfers.

   **Opposing argument:** one shared renderer can reduce implementation divergence across Home and Little Aven. That survives scrutiny, but shared rendering does not equal shared admission, source anchoring, history, or audio authority.

**Owner choices needed before a formal design**

- Choose the historical readability and rollback guarantee, including the minimum supported reader and how long v1 content remains supported.
- Choose whether the first release preserves one whole-text lesson answer with a supplemental comparison, or includes the larger interleaving/receipt change.
- Declare the initial surface × mode × store support matrix; distinguish current mode availability from qualification of this new feature.
- Decide whether both stores qualify before launch or receive explicit independent gating.
- Retain a reader-first, additive rollout with producer disablement that leaves historical content readable. Detailed migration commands and schemas can wait for the design.

**Surviving strengths and alternatives**

The immutable accepted first revision, disposable local filter state, absence of initial backend actions, and reuse of the existing journal substantially reduce migration scope. Native-first avoids simultaneously migrating thread ownership, transport, and a new UI language.

OpenUI, A2UI, or a staged hybrid would still need the same application-owned history, fallback, source binding, and downgrade guarantees. Their composition features could justify later adoption, but they do not close these compatibility gaps automatically. Conversely, a plain Markdown comparison remains a meaningful alternative if local inspection does not justify maintaining another persistent content contract.

The prior Conversational Explainer brief and amendments remain historical authority for their settled product decisions; this review neither overwrites them nor treats their earlier status statements as current implementation evidence.

**Uncertainty and failures**

All findings are static source conclusions. No application imports, app execution, dependency changes, learner experiments, tests, builds, commits, pushes, or filesystem writes occurred. Runtime settings, user data, credentials, and live deployment versions were not inspected.

An early combined document output was truncated; all affected mandatory documents were reread completely in bounded calls. One broad source-search output was also truncated, and Windows rejected two wildcard path arguments; relevant claims were subsequently checked through explicit file windows. These failures leave no mandatory document unread, but this was deliberately not an exhaustive whole-app audit.

Stale pending-readiness language in the frozen packet was treated as superseded by the explicit review authorization. This report completes the migration lens only; it does not establish owner design approval or authorize implementation.
