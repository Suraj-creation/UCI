# Conversational Explainer v1: focused design-readiness review

Date: 2026-10-31. Status: all four focused native reviews completed; root revisions
resolve the five final design findings. This is not a rerun of the original six-lens brainstorm or
a claim to have completed the entire `egm-review` macro.

Target: [implementation design v1](../conversational_explainer_implementation_design_v1.md).
Inputs: [accepted brief](../concepts_brief.md),
[owner amendments](../research/conversational_explainer_owner_amendments.md),
[implementation-design mission](<C:/Users/Govin/.codex/attachments/82d9031c-77ca-4f92-a8d8-a486ac0097a8/Pasted text.txt>).
Protocol and exact source reading lists:
[dispatch](../research/conversational_explainer_design_v1_review_request.md).

## Native reviewer evidence

| Scope / persona | Native task identifier | Actual status | Original return |
| --- | --- | --- | --- |
| Ownership / egm-design | `/root/design_v1_ownership` | completed, first attempt | [ownership](explainer-design-v1-ownership.md) |
| Admission and persistence / egm-codebase-details | `/root/design_v1_turn_protocol` | completed, first attempt | [turn protocol](explainer-design-v1-turn-protocol.md) |
| Narration and voice / egm-design | `/root/design_v1_voice` | completed, first attempt | [voice](explainer-design-v1-voice.md) |
| Final design / egm-implementation-readiness | `/root/design_v1_readiness` | completed, first attempt | [readiness](explainer-design-v1-readiness.md) |

All were launched with `fork_turns: "none"` and absolute persona/standard/input
paths. The first three independently inspected their domains; the fourth sees
the written design and accepted inputs, not their raw conclusions. Reviewers
remained read-only. Each completed report includes actual full-versus-targeted read
receipts and states that no mandatory input remains unread. Native final returns
were received before those reports were saved. No failure or retry has occurred.

## Source-supported conclusions and adjudication

| Issue | Independent evidence / positions | Design disposition |
| --- | --- | --- |
| Shared ownership | Ownership and voice agree a coordinator plus extracted existing playback is sufficient; independent view effects are unsafe. | Pure model, injected bridge and single arbiter. A view handoff does not replace the explanation task. |
| Unknown admission | Transport found reserve/lease/begin windows and SQLite fences; known-turn cancellation alone is insufficient. | Transactional submission retirement and explicit `fenced_unadmitted`, `waiting`, `settled` outcomes; normal admission remains authoritative. S-ADMIT proves races before enablement. |
| Existing narration gap | Ownership and voice independently verified normal and cancelled turns write transcript rows; text-only factory results lose completion metadata. | Explicit derived operation with typed completion receipt, usage scope and durable result; S-NARRATE is a required bounded proof. No hidden ordinary chat request. |
| Exploration identity | Ownership recommends a full selection digest to address bounded-prefix collisions. The accepted concept explicitly preserves existing exploration reuse. | Use exact source/teaching revisions for stale authority, preserve thread/anchor matching in V1, and show unverifiable-selection limits. An identity migration is not silently added. |
| Narration persistence | Reviewers describe an immutable derived sidecar/manifest, not an existing field with guaranteed behavior. | Propose existing turn-result events plus an operation discriminator; no new conversation store. Projection, replay and zero-write invariants remain explicit S-NARRATE tests. |
| Whole narration vs segments | Voice favors a bounded whole concept/answer; segments add ordering/completeness and partial-failure costs. | Strict whole receipt first, prepared-text bound and one rewrite; future segmentation only if evaluated teaching cannot fit. |
| TTS response shape | Voice suggests strict opt-in preparation on current TTS; browser/proxy exposure is not established. | Add a typed receipt-backed narration sibling route returning JSON/base64, retaining ordinary `/tts`. This avoids assuming custom headers are exposed; size and receipt checks are explicit. |
| Return | Owner's automatic close/recap rule is authoritative; voice describes concept-boundary recovery. | Resume unfinished B, never mark recap as whole delivery; pause/failure/restore/source-invalid exceptions are retained. |
| Progress persistence | Transport found shallow preference merge lacks checkpoint CAS. | Add a narrow SQLite CAS for one bounded versioned preference object; stale updates cannot restore old completion. |
| Interactive | Voice finds no established hands-free onset path; a local detection experiment is a proposal. | Separate live S-VOICE gate with candidate environments and proposed measurable budgets. Quiet can progress independently. |

The raw source-advisory hazards total three slice-scoped Blockers and twelve
Major findings before deduplication. These are conditions on proposed
implementation/enablement, not evidence that an implemented feature failed.
Admission and narration proof block their affected slices; they do not block
the pure I1 ownership foundation. No original brainstorm severity was rewritten.

## Final readiness findings and root resolutions

The fourth reviewer explicitly found I1 independently actionable and the wider
design conditionally ready. It read the 680-line draft at SHA-256
`AE69B359E71BCC4BFC6A96CBFF0E67666EBAE6989571E96C9081CC2B96F0081E`,
without reading the other three new reports. Its actual return is preserved,
including all five Major findings and read receipts. The root's subsequent
changes below are design resolutions, not a claim that application behavior is
fixed or that the revised bytes received a second independent review.

| Finding | Revised design contract | Required future falsification |
| --- | --- | --- |
| Pre-admission mutations escape a retirement fence | Read-only retirement-aware preflight; fence check, admission and computed preference/anchor patch in one SQLite transaction; task links deferred until admitted. | Delay A before writes, retire it, admit/finish C, then release A. C's preferences/anchor/links survive and A cannot run. S-ADMIT/T2. |
| Generic writers can undo checkpoint CAS | Dedicated protected namespace, revision 0→1 initialization, transactional current-read/merge across generic, migration and import writers; no stale incoming learning object accepted. | Two store instances interleave generic and CAS updates; preserve revision 2 and unrelated fields. T7/F5/F17. |
| TTS cleanup can lose reasoning despite no truncation | `spoken_prose_v1` validation, spoken descriptions for technical structures, only enumerated whitespace/NFC preparation, bypass lossy Markdown/math cleanup and reject unsupported syntax. | Essential code/table/image/raw-formula content cannot silently disappear and yield whole coverage. T6/F10–F12. |
| Derived purpose can disappear on crash/recovery | Stored capability marker authoritative; application boundary normalizes live/replayed/synthesized ERROR/DONE and purpose-aware active-turn recovery; ordinary projections exclude derived output. | Worker loss and reconnect with no original SESSION cannot leak narration or alter a canonical answer. S-NARRATE/T5/F5–F6. |
| Flag disable has no mounted-client notification | Uncached active polling every 2 seconds with 2-second deadline, fresh authorization checks and declared 4-second foreground revocation bound; stop/disarm on false/unknown/failed refresh, keep settlement drain. | Disable flags during preparation, playback and capture; observe bounded cutoff and retained input. T8/I8/F13. |

The root also made I1's event/effect boundary explicit, repaired Markdown table
pipe syntax and clarified that ordinary/legacy behavior stays on its existing
path outside explicit audio experiences, except the agreed default cap upgrade.
The source-advisory tally above remains historical; the readiness review adds
five Major design findings, not five implemented regressions.

## Accepted-brief gate coverage

| Accepted stage / requirement | Design location | Falsifiable gates / tasks |
| --- | --- | --- |
| 1. Ownership foundation | Technical Plan 1–2; dependency and identity contracts | T1, I1 |
| 2. Cancellation / newest input | Technical Plan 3; retention, retirement, receipt and retry contracts | T2–T3, S-ADMIT, I2 |
| 3. Progress and automatic return | Technical Plan 5; CAS, coverage, recap and explicit control rules | T6–T8, I3 |
| 4. Quiet foundation | Technical Plan 4 and 6; derived generation, strict TTS and rendering readiness | T5–T9, S-NARRATE, I4 |
| 5. Little Aven | Technical Plan 7; source-preserving lookup, cap, nested/typed interactions | T3–T4, T9, I5 |
| 6. Floating integration | Lifecycle table; Technical Plan 7 | T1/T4/T9, I6 |
| 7. Interactive | Technical Plan 8; live candidate matrix and declared budgets | T10, S-VOICE, I7 |
| 8. Evaluation / rollout | Non-Functional Requirements; flag/store and rollback contracts | T1–T10 as applicable, quality sample and I8 |
| Ordinary behavior / legacy mode | Goals, concise gates and compatibility section | T8; default-off flags; optional new fields |
| Grounding, depth and unchanged reuse | Identity contract and Technical Plan 7 | T4; preserve immutable anchors and depth three |
| Teaching quality independent of media | Evaluation protocol and experience measures | Six-topic/two-reviewer quality sample; no mastery claim |

## Mission package coverage

All 15 requested package items have explicit locations: executive readiness and
baseline in Overview; ownership/state/lifecycle in Technical Plan 1–2;
cancellation/admission in 3; narration completeness in 4; progress/persistence
and return in 5; Quiet slice in 6; exploration/floating boundaries in 7;
Interactive feasibility in 8; tests/metrics/observability and rollout/rollback in
Non-Functional Requirements; exact Create/Modify/Regenerate inventory and
dependencies/definitions of done in Detailed Implementation Plan; open decisions,
spike owners and authorization in Open Questions and final Verification section.

## Validation and limits

All four native final returns have been received and saved. Final document and
preservation check results are recorded below after execution. This
phase performs document/reference/inventory checks only, with no app imports,
builds, application tests, provider calls, microphone or acoustic experiment.
All budgets and release checks are future proposed gates.

### Executed documentation and preservation checks

- Eight package Markdown artifacts exist, including all four actual reviewer returns.
- All 219 local links and source-line targets resolve; tables, heading hierarchy
  and code fences pass structural checks.
- The 94-path inventory distinguishes 26 future Create paths from 64 existing
  Modify and four existing Regenerate paths. All action/existence checks pass.
- Eight task definitions and ten test gates are present, alongside accepted-brief
  stage coverage and all 15 requested package areas.
- All 92 recorded source/input/historical snapshots are unchanged, including the
  accepted concept, owner amendments, original six reports/synthesis, Slice 2
  archive and existing design draft. No source implementation was written.
- Branch/HEAD and the five pre-existing tracked specification modifications
  remain as recorded; historical contract link edits are unchanged and
  `git diff --check` passes.
- An initial documentation-check attempt hit Python's Windows-default decoding
  of `git show`; the complete check was rerun successfully with explicit UTF-8.
  This was a checker issue, not an application test result.

The decision is **I1 independently actionable; wider design conditionally ready**.
Admission/narration proof remains required for the affected implementation slices;
hands-free Interactive release remains separately gated. The owner still decides
whether to approve the proposed design and authorize I1. This mission did not
authorize implementing the feature inside the design review.

Final implementation-design SHA-256 after the recorded root resolutions and
validation note: `AFD830FE3628BE8F593AF974EE3A9BA8D3877FD8CADF168F2F6A53C8CDBCF8A1`.
