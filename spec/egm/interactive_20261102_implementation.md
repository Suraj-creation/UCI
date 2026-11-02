# Interactive local implementation and evidence, 2026-11-02

The owner's [local availability amendment](interactive_20261102_local_availability.md)
authorizes visible, default-on local learning choices. This completes the mounted
Home implementation; physical S-VOICE and historical I8 qualification are distinct.

## Resulting behavior

Home offers Chat, Step by step, Quiet and Interactive as labeled native radio
choices. Selecting a choice does not submit a message or request a microphone.
Send/Enter starts the chosen path. All seven lesson features default true;
explicit false/operator settings still apply. Compatible source/store contracts
remain required. The old unconditional frontend suppression and backend predicate
were removed under the owner amendment.

Quiet and Interactive share the coordinator, lesson player, canonical Little Aven
history, immutable I2 ledger, stable settlement identities, CAS, strict narration
and within-batch return. Interactive stops local teaching at onset, captures the
original verified source/settings and sends the completed clip to the configured
STT service. Final text receives a new immutable submission ID. Superseded text
does not submit automatically; explicit edited recovery keeps its original source
and entire frozen settings. An unknown handoff stays locked against duplicate sends.

Listening requires Enable listening after the source is ready. Pause, Stop, Exit,
mode/capability changes, backgrounding, disconnect and unmount revoke it. Restored
checkpoints, mount, reconnect and policy refresh do not acquire a microphone or
resume playback. Ordinary dictation is available outside the effective audio mode.
Initial start cancellation also covers the period before a pending experience
has been armed. Voice code loads in a deferred chunk when the mode is used.

The two bounded mounted source reviews found and resolved start/unmount races,
hidden-choice recorder suppression, incomplete text-recovery templates, duplicate
responsibility and a post-commit projection/admission gap. Final returns and read
receipts are in `goldfish_raw/interactive-20261102-home-mode-final.md` and
`goldfish_raw/interactive-20261102-home-voice-final.md`. This was scoped Goldfish
review, not execution of the complete EGM macro. Historical I1–I8 records and the
approved design were preserved; its SHA-256 remains
`AFD830FE3628BE8F593AF974EE3A9BA8D3877FD8CADF168F2F6A53C8CDBCF8A1`.

## Provider and browser evidence

Two bounded synthetic-clip STT calls were made. Configured OpenAI returned 429;
the existing Gemini credential returned the equivalent question in 3180 ms.
The tested Gemini transcription profile is selected in both local runtime homes.
No learner microphone recording was collected.

A real new Interactive lesson on equivalent fractions was created in the original
preview runtime. Development-server browser attempts encountered recoverable
policy deadlines during memory pressure. The 2 s poll/2 s deadline contract was
preserved. The frontend was built and served as production on port 3782 to remove
development compilation overhead. Warm capability probes returned 200 in 36/27 ms
through that frontend (171 ms direct backend in that measurement).

The production attempt completed derived narration and strict synthesis:

- Root: `unified_1793624221899_2e189075`; source message 46, question 45.
- Source unit: `1-9ba0cec1`; mode Interactive; checkpoint revision 7.
- Narration: `turn_b9cb9350447b4a45bc149759f680f81d`, 770 raw/prepared characters.
- Script SHA-256: `74649bd35e803ab116472d1ea2e838fade8cd707319ee2adcfbc7155d5f43ec2`.
- WAV SHA-256: `c87299adeb433d8907bdb85c4bdbd536c90c7e3ecd94a25162f1a584c8c20ee5`.
- Preparation: `spoken_prose_v1`, whole coverage, no truncation.
- Persisted unit state: completed. Whole-delivery proof: `playback-4`, started from
  zero, natural end, unskipped, whole coverage.

The external browser probe attached media listeners to `document`; detached
`new Audio()` elements do not send those events to document. Its media-wait
assertion timed out despite successful delivery, and its raw JSON remains a
failure record. The application-owned persisted whole-delivery proof above was
then read through the session API. This establishes application media completion,
not audible output or physical interruption latency. No independent acoustic
pass or provider latency distribution is claimed.

## Final verification

| Check | Result |
| --- | --- |
| Isolated backend regression | 260 passed, plus 21 subtests |
| Focused frontend regression | 125 passed in 14 files; 30 affected tests rerun after deferred loading |
| Node suites on final locale content | 1449 passed; no failures/skips/cancellations |
| Final production build and TypeScript | Passed |
| Production route budgets | All passed; both chat routes 1020 KB / 1020 KB, root shell 292 KB / 390 KB; budgets unchanged |
| Frontend contracts and architecture | Passed, including final source after deferred loading |
| Backend architecture and scoped Ruff | Passed |
| Frontend ESLint | No errors; 52 existing warnings |
| Locale parity/audit | Passed on all six updated locales |
| Whitespace | Passed |

The final production browser reload check passed: all four Home choices enabled,
zero microphone calls, zero native play calls, zero learning start commands and
zero speech requests during selection/restoration. The saved lesson restored
Paused with Microphone off and preserved its completed unit/whole-delivery proof.
Home and lesson controls fit the 390 px viewport after responsive transitions
settled. Eight scoped component captures cover cream/dark/snow/glass at desktop
and mobile widths; no horizontal overflow or microphone/provider calls. Actual
Home/mobile and representative dark controls were visually inspected. The static
captures use system font fallbacks and make no font-fidelity claim.

The Impeccable detector ran once on the changed UI targets: one existing
ChatComposer max-width-transition warning, no new issue in the mode/voice controls.
No global visual redesign or unrelated warnings were folded into this work.

Final HTTP checks: backend live/ready/docs and frontend `/chat` all 200; the
frontend-proxied capabilities response advertises all seven lesson flags true.
Backend remains on 8001 with the original preview runtime home; the final
production frontend remains on 3782. Their stdout/stderr logs are in the sibling
`.tmp/interactive-20261102` directory.

## Remaining qualification

The detector is an energy candidate, not a qualified human/echo discriminator.
The foreground wired-headset human microphone/cutoff matrix remains deferred by
the owner. The original S-VOICE sample counts and p95/max thresholds, and the
historical I8 topic quality/acoustic gates, have not been passed by these tests.
See `interactive_20261102_s_voice_experiment.md`. Local availability does not
silently convert those open gates into production release evidence.

All current non-secret logs are under the sibling `.tmp/interactive-20261102`
directory. Credentials, provider catalogs, raw user audio and settings files are
excluded from repository evidence. No commit, push or deployment was performed.
