**Decision: I1 is ready to authorize; the broader design remains conditionally ready.** The ownership model, dependency placement and injected ports are sufficiently concrete for the isolated foundation task. Five downstream gaps should be resolved before the affected implementation slices proceed. None requires changing the accepted product behavior.

Quiet narration remains conditional on S-ADMIT and S-NARRATE. Interactive release remains independently blocked by live S-VOICE evidence. These are explicitly named experiments, not hidden assumptions or claims that existing dictation proves hands-free interruption.

1. **Major — retirement does not yet fence pre-admission side effects.** Scope: design §3, I2/F5/F8.

   The transactional tombstone prevents a retired submission from beginning execution, but the existing preparer writes preferences before `begin_turn` checks that tombstone. It also links tasks before acquiring ownership. See [preference update before admission](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/services/session/turns/request_preparer.py:833), [task linking](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/services/session/turns/request_preparer.py:637), and [the eventual fence check](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/services/session/sqlite_store.py:1480).

   A delayed A can pass reservation, be retired, then acquire the lease after C finishes, overwrite C’s preferences, and finally fail admission. The proposed protocol prevents A’s generation but does not explicitly prevent those earlier mutations.

   **Remedy:** make retirement-aware preflight read-only. Compute the preference/anchor patch, then atomically verify the submission fence, begin admission and apply that patch in one SQLite transaction. Defer task links and other durable effects until admission succeeds, retaining ownership through them. Extend S-ADMIT/T2 with delayed A → retire A → admit/finish C → release A, asserting unchanged C preferences, anchors and links and no A execution.

2. **Major — checkpoint CAS remains vulnerable to ordinary preference writers.** Scope: design lines 401–408, I3/F5/F17.

   A narrow CAS operation does not protect its object if another writer subsequently replaces `preferences_json` using an earlier snapshot. The existing [generic preference update](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/services/session/sqlite_store.py:3207) reads, merges and writes the whole document without an explicit transaction spanning that sequence. Its [async lock](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/services/session/sqlite_store.py:1119) belongs to one store instance and therefore does not serialize separate workers.

   **Remedy:** reserve `learning_experience` for the CAS API; generic patches must neither accept nor restore a stale copy. Serialize every whole-preference read/modify/write family with `BEGIN IMMEDIATE`, preserving the current protected object. Specify initialization, revision increment and conflict behavior. Add a two-store-instance test where a generic writer reads revision 1, CAS commits revision 2, and the generic writer finishes afterward: revision 2 and both unrelated preference changes must survive.

3. **Major — “nontruncating” preparation does not fully define whole coverage.** Scope: design §4, I4/F10–F12/T6.

   The existing speech normalizer deliberately [deletes fenced code, tables and images](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/services/voice/base.py:219); math processing also [drops unknown commands](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/services/voice/speech_text.py:636). Removing the character cap alone would still allow substantive material to disappear while raw/prepared hashes and natural audio end produce a valid-looking `coverage=whole` receipt.

   **Remedy:** define a strict speech-script format and transformation policy. Require spoken descriptions of code/tables rather than those structures; reject unsupported constructs or unknown mathematical notation before synthesis, using the already-bounded rewrite/recovery path. Enumerate permissible presentation-only transformations. Add fixtures whose essential reasoning occurs in a code block, table and unsupported formula: none may disappear silently or yield completed progress. This preserves the sensible whole-script-first choice without requiring segmentation.

4. **Major — purpose isolation needs an authoritative recovery rule.** Scope: design lines 300–344, I4/F5/F6/F8.

   The document requires derived-output isolation and names SESSION/RESULT/DONE markers, but does not specify how that identity survives terminals synthesized outside the derived executor. [Leader recovery](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/runtime/coordination/recovery.py:45) emits ordinary error/DONE metadata; [application subscription recovery](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/app/service.py:325) can synthesize DONE; [active-turn information](C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/api/contracts/turn_protocol.py:190) currently carries no purpose.

   **Remedy:** designate stored turn identity/capability as authoritative. Specify application-boundary normalization of live, replayed and synthesized derived events, including ERROR, and a purpose-aware active-turn recovery contract. Ordinary reducers must exclude derived turns even when no original SESSION event was observed. Name these paths in S-NARRATE/T5 and assign their implementation explicitly to F5/F6; list additional Modify paths if normalization is placed elsewhere. Test worker loss followed by reconnect directly into recovery.

   The larger no-history problem is already intentionally bounded by S-NARRATE. The design correctly branches before system seeding and excludes success/cancellation assistant writes; this finding closes its crash-path contract.

5. **Major — flag rollback lacks client revocation delivery.** Scope: design lines 588–596, I8/F13/F19.

   “Disable flags to stop narration/capture” needs a detection mechanism. Existing [workspace capability loading](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/features/chat/components/ChatWorkspace.tsx:325) runs on mount. The [capability cache](C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/lib/client-cache.ts:16) expires cached values but does not notify mounted consumers or initiate refresh. Rejecting later server requests cannot itself stop an already-playing audio object or active capture.

   **Remedy:** define active-experience capability revalidation with a declared revocation bound, bypassing cached results, plus rechecks before new generation, synthesis, playback and capture authorization. On revocation, invalidate intent and stop local media while preserving retained input/history and allowing settlement drain. Add tests disabling each flag during preparation, playback and capture, and verify the declared cutoff and continued reconciliation.

The acceptance matrix otherwise represents all eight concept stages: ownership, retained-input admission, truthful return, Quiet, Little Aven, floating handoff, Interactive and evaluation/rollout. Explicit pause, failure and restoration remain distinct; Continue alone advances batches. Ordinary presentation and autoplay compatibility are expressly protected.

All **67 Modify/Regenerate inventory paths exist**. Future Create paths were treated as proposals. Regenerated contracts and matching documentation should accompany each schema-changing slice. No runtime result is established by this review.

**Actual read receipts**

Reviewer: `/root/design_v1_readiness`. Independent review; none of the three other new reports was read. No mandatory read is missing.

Full reads:

- `C:/Users/Govin/.claude/plugins/cache/egm/egm/0.1.0/agents/implementation_readiness.md` — 62 lines.
- `C:/Users/Govin/.claude/plugins/cache/egm/egm/0.1.0/resources/document_standards/feature-spec-standard.md` — 36.
- `C:/Users/Govin/.claude/plugins/cache/egm/egm/0.1.0/resources/document_standards/implementation-readiness-standard.md` — 34.
- `C:/Users/Govin/.claude/plugins/cache/egm/egm/0.1.0/docs/codex.md` — 117.
- `C:/Users/Govin/Desktop/deeptutor/DeepTutor/AGENTS.md` — 158; `C:/Users/Govin/Desktop/deeptutor/DeepTutor/AGENT.md` — 32; `C:/Users/Govin/Desktop/deeptutor/DeepTutor/CODEX.md` — 8.
- `C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/README.md` — 150.
- `C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/egm/research/conversational_explainer_design_v1_review_request.md` — 154.
- `C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/egm/concepts_brief.md` — 193.
- `C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/egm/research/conversational_explainer_owner_amendments.md` — 57.
- `C:/Users/Govin/.codex/attachments/82d9031c-77ca-4f92-a8d8-a486ac0097a8/Pasted text.txt` — 289.
- `C:/Users/Govin/Desktop/deeptutor/DeepTutor/spec/egm/conversational_explainer_implementation_design_v1.md` — 680; SHA-256 `ae69b359e71bcc4bfc6a96cbff0e67666ebae6989571e96c9081cc2b96f0081e`.

Targeted source reads/searches:

- `C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/app/service.py` — 1–211, 252–435, 458–576.
- `C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/services/session/sqlite_store.py` — 246–274, 343–367, 1110–1240, 1450–1590, 3200–3240; reservation/migration/preference selectors.
- `C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/services/session/turns/request_preparer.py` — 142–265, 585–735, 794–1019.
- `C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/services/session/turns/executor.py` — 225–310, 510–605, 1198–1255, 1348–1441; lifecycle/write selectors.
- `C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/context/QuizFollowupContext.tsx` — 1–155, 295–650.
- `C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/features/chat/components/ChatWorkspace.tsx` — 318–342, 2450–2545; integration selectors.
- `C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/.dependency-cruiser.cjs` — full 55 lines.
- `C:/Users/Govin/Desktop/deeptutor/DeepTutor/deeptutor/services/voice/base.py` — full 273 lines.
- `C:/Users/Govin/Desktop/deeptutor/DeepTutor/web/package.json` — full 92 lines.
- Additional focused reads: session/API/wire contracts, session client capabilities, playback, voice facade/router/math preparation, runtime flag overrides, client cache and leader recovery.

Read-only Git checks confirmed `explainer` at `bcb8d7236da64d21aa65c1e60f6b303a1ec68913`, with five tracked specification modifications. Initial sandbox launches failed before reads; subsequent narrowly scoped escalated reads succeeded. No files were written; no application imports, builds, tests, providers, stored conversations, memory, user data or secrets were accessed.
