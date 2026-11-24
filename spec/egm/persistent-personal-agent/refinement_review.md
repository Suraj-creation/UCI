# Focused Step 3 refinement and independent review

Date: 2026-11-03. Previous local concept: `b2de6c123e06118e3df957d71e2d8a374810529d`. Final owner alignment remains pending; the direction is accepted in principle. No RFC, formal-design, implementation or deployment transition occurs here.

## Changes and rationale

| Owner request | What changed | Why it matters |
| --- | --- | --- |
| Parent responsibility lifecycle | Ten named parent states, complete ordinary transition relation plus explicit revision admission, controller authority, scope/record versions, closure guards and in-flight cancellation | Prevents attempt failures, stale commands or artifact production from silently deciding/reopening the outcome |
| Specialist autonomy and inheritance | Versioned envelope for sources/capabilities, identity, time/resources, outputs, delegation, escalation and parent result validation | Lets specialists work autonomously inside defined authority without self-granting privileges or certifying the parent |
| Persistence, recovery and availability | Separate A/B/C guarantees, durable dispatch/claim/fencing/reconciliation and freshness-aware host reporting | Prevents persistent history or a stale running flag from being mistaken for recoverable or continuously available execution |
| Proactive intelligence | Scheduled, authenticated event-driven and existing-goal contextual admission; stable opportunity, attempt and delivery records; budgets/quiet periods/oversight | Prevents new uncontrolled obligations, duplicate briefing generation and unbounded attention or feedback loops |
| Capability-based execution | Narrowest qualified combination of API/service/browser/computer/terminal/file grants with credential, network, workspace and session lifecycle controls | Keeps execution replaceable and proportionate to the assignment without giving every specialist an unrestricted computer |

The five pillars and desktop/phone continuity are explicit in the brief. UCI remains the responsibility authority in all three alternatives. U2 and source-study files are unchanged; new contracts are proposals, not newly observed implementation facts. A-G and all twelve summarized GF obligations remain unpassed/unclosed. Earlier packet/report bytes are preserved in the predecessor commit; all earlier recovery records remain untouched.

## Review method and completed receipts

Two focused fresh-context reviewers receive only explicitly selected frozen files and a parent-authored extraction of the owner's review criteria. One examines lifecycle/recovery correctness; the other examines product, capability/proactive boundaries and traceability. Reviewers may not edit, run application code, research new sources, retrieve thread/memory context or spawn children. Each must report actual input reads/hashes, specific objections and snapshot-specific readiness.

Both native subagents completed with `fork_turns: none`. Frozen inputs are identified in [the evidence manifest](evidence_manifest.json), with each reviewer's actual read paths/hashes. The lifecycle reviewer read five candidate documents plus criteria/manifest (seven receipts); the product reviewer read all nine candidate documents plus criteria/manifest and an auxiliary instruction file (twelve receipts). The parent checked every reported input hash against the frozen file bytes. These receipts attest the reported document inputs, not unseen runtime behavior or source inspection.

Preserved final reports: [lifecycle/recovery review](reviews/refinement-2026-11-03/lifecycle_review.md) and [product/capability review](reviews/refinement-2026-11-03/product_capability_review.md). The lifecycle verdict withheld unqualified alignment of the frozen candidate until two Major ambiguities were resolved; it also raised two Medium and one Low finding. The product verdict found no blocker in its domain and requested two Low clarifications. Preserve those different verdicts as written; they are not unanimous independent approval of the final bytes.

### Author dispositions after independent review

| Finding | Change in the current documents | Evidence location |
| --- | --- | --- |
| LR-01: revision may bypass pause | Scope approval while paused/cancelled also needs explicit resume/reopen authority; otherwise it remains a proposal and preserves the stop state; added race case | Brief lifecycle; execution scope revisions; B |
| LR-02: idempotency/limits may substitute for fencing | Mandatory non-bypassable current-authority boundary for every autonomous mutating dispatch; weaker adapters are unsupported for that effect class; pre-authorized late effects remain uncertain, not new authority | Brief capabilities; execution worker authority; B repeat and fresh-action stale-send cases |
| LR-03: conflicting running definitions | Running consistently requires a current authorized assignment attempt; useful progress and host freshness remain separate; observed lease loss leads to replanning/waiting | Brief lifecycle/assurance; execution lifecycle/availability; B |
| LR-04: terminal unknown-effect reconciliation unclear | Partial/failed closure explicitly retains only bounded authorized maintenance/receipt lookup/containment and authorized delivery; no replacement goal work, silent outcome upgrade or budget extension | Execution completion guards; B late receipt/reserve/revocation cases |
| LR-05 and PR-01: opening ties responsibility to host uptime | Opening now retains responsibility within its persistence boundary and conditions progress on available infrastructure | Brief overview |
| PR-02: universal delivery key could collide | Artifact delivery and action/status notices have purpose/subject/version/audience identities; retries keep identity and distinct pending actions cannot collide | Execution artifact/delivery; E two-action notice and lost-acknowledgement cases |

These are parent-authored corrections and consistency checks after the independent reviews. No second review was run; neither reviewer is represented as approving later fixes. The final brief's hashes differ from the frozen reviewed candidate where these corrections apply, and both versions' hashes are retained. All seven current-review findings have author dispositions; no historical GF finding or runtime acceptance scenario is thereby closed. The parent considers the refined concept ready to return for owner alignment, with formal design and empirical uncertainties retained.

## Evidence and next decisions

Existing [selected source evidence](source_study.md) establishes UCI seams and bounded upstream patterns, not running-agent guarantees. The owner review establishes acceptance in principle and the requested refinement, not final alignment. [Traceability](requirements_traceability.md) maps the five refinements and five pillars; [validation](validation.json) records mechanical and preservation checks actually executed. Independent document review cannot pass runtime scenarios or settle service costs, isolation or deployment availability.

Preservation checks distinguish this isolated change from concurrent work: the original `openui` head/branch/index remain unchanged, but its generative-UI tracked diff and untracked approval-record inventory changed during the task. Those observed differences are recorded in validation and left untouched. This packet does not claim full original-checkout byte identity across concurrent edits.

The native, narrow-computer and bounded-platform alternatives remain hypotheses under UCI authority. The canonical store, durability/dispatch transaction boundary, lease/fence and effect-reconciliation protocol, precise envelopes/credential adapters, event/equivalence policy, session provisioning/cleanup, interface synchronization and retention/restore/deployment guarantees remain formal-stage choices. They are visible obligations, not reasons to restart Step 3 research. Owner review of the refined [concepts brief](concepts_brief.md) is next; no automatic next-stage selection follows.
