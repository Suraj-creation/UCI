# Conversational Explainer: owner amendments after Goldfish review

Date: 2026-10-31
Source: [user recommendations attachment](<C:/Users/Govin/.codex/attachments/6d48b66a-2b2a-41da-8f44-7de9610dc05d/Pasted text.txt>).
Instruction: incorporate the recommendations into the concept brief.
Status: adopted in the concept brief; implementation design and verification remain pending.

The [current brief](../concepts_brief.md) incorporates these amendments. The
[six-review synthesis](../goldfish_raw/explainer_brainstorm_synthesis.md) and its
original reviewer returns remain unchanged as historical evidence. Their earlier
recommendations are not a later review of these amendments.

## Product scope retained

Keep small incremental batches, Continue as the only next-batch request, concise
visual concepts with deeper spoken teaching, shared Quiet/Interactive teaching,
automatic cap expansion, newest-input priority, existing explorations/floating
actions, and ordinary chat behavior. Default-mode cap expansion remains textual.

## Incorporated refinements

| Attachment section | Adopted requirement |
| --- | --- |
| 2. Shared ownership | One small coordinator tracks active surface/view, precise target and source context, current task, playback state, supersession identity and confirmed progress. Extend current protections; do not create another player or autonomous framework. |
| 3. Preserve questions | Accept responsibility locally and retain the complete input immediately. Stop speech, cancel obsolete generation where supported, and process the newest question when transport reuse is safe. Preserve superseded submissions visibly and recoverably; do not add a complex FIFO queue by default. Local acceptance and server admission are distinct. |
| 4. Honest progress | Use not-started, started, completed and uncertain concept states. Sentence-level resumption is not a first-release prerequisite. Complete means all required narration coverage actually played, not that the learner understood it. |
| 4. Panel close | Continue automatically within the current batch from the first unfinished concept when Home progress is known. When position is uncertain, briefly recap the last verifiable concept and continue from a supported boundary without replaying the whole batch or silently skipping unfinished material. Continue alone obtains another batch. |
| 5. Speech authorization | Explicitly started learning modes teach automatically when audio is available, independently of unchanged ordinary autoplay preferences. Honor pause/stop, retain visible content through failures, and restore mode/context without unexpected speech or microphone activation. Quiet Mode never requires a microphone. |
| 6. Interactive gate | Require real end-to-end evidence for audible cutoff within a declared latency budget, capture/STT, correct exploration routing, concise answer, richer speech, subsequent interruptions and failure recovery. Text remains available. Quiet Mode may release first while Interactive remains feature-gated. |
| 7. Teaching quality | Evaluate appropriate starting point, necessary prerequisites, intuition-to-precision progression, terminology, concept relationships, responsive depth and continuity through exploration/return. Successful TTS or listening time does not establish comprehension. |
| 8. Dependency order | Shared ownership; cancellation/input priority; progress/return; Quiet Mode; Little Aven; floating integration; Interactive; evaluation/rollout. Repository planning may adjust dependencies, but each releasable slice must execute its complete intended journey. |
| 9A. New target | Stop old speech immediately; show preparation while the new target becomes ready; avoid unnecessary transition narration. Delayed old work cannot reclaim control. |
| 9B. Mid-concept audio failure | Preserve content and confirmed progress; offer unobtrusive retry or text continuation; do not restart the whole lesson or mark failed delivery complete. |
| 9C. Evaluation | Measure input-to-audible-stop, question-to-visible-answer, stale-control frequency, sequencing/advancement, unnecessary repetition, failure recovery, and learner-reported clarity/control/continuity. Declare budgets and criteria before evaluating; no results are implied. |

## Return-policy precedence

The panel-close default above supersedes the original synthesis recommendation
to pause and require Resume/Replay on every close. Automatic return applies to
an active audio-led experience. It does not override an explicit learner pause
or stop, restart speech after restoration, treat an audio failure as completion,
or fabricate a recap when no source concept can be verified. Those conditions
retain a clear recovery action. A recap is teaching support, not proof that an
unfinished concept's full narration was delivered.

## Implementation boundaries

- Keep the original six reports and synthesis unchanged; do not report new
  review findings or passing tests for these amendments.
- Detailed state schemas, transport ordering, cancellation/admission adapters,
  checkpoint persistence, narration coverage, supported environments and latency
  budgets belong in the implementation design.
- Quiet Mode's foundation stage remains internal until its required Little Aven
  and floating flows and applicable rollout gates pass. Hands-free Interactive
  verification is a separate release dependency.
- This update changes documentation only. It does not implement the feature,
  approve a final engineering design, or establish any release gate as passed.
