# Home-chat local teaching preview

Date: 2026-11-01. Scope: the owner's requested local development preview.
This does not change the failed I8 release verdict or qualify Interactive.

Follow-up 2026-11-02: the owner's default-availability request supersedes the
original default-off preview setup below. Six implemented lesson capabilities
now default on in source and are saved in both local runtime homes; Interactive
remains disabled. Temporary policy failures are recoverable through explicit
Retry, with fresh authorization still required. See
`quiet_audio_verification_20261102.md` for current configuration and evidence.

The checkout is `explainer` at
`bcb8d7236da64d21aa65c1e60f6b303a1ec68913`, including its existing uncommitted
implementation. Frontend port 3000 serves this checkout's `web` directory;
backend port 8001 runs this checkout's API. No branch switch was needed.

The running instance used the earlier I7 runtime home:
`C:\Users\Govin\AppData\Local\Temp\explainer-i7-1aa9619ae0e7480f9a6d81725aa1a41a\runtime`.
Its lesson flags were all false, hiding the existing composer controls.
Only `lesson_experience` in that home's `data/user/settings/system.json` was
changed: explorations, reader, generation, selection_actions, explainer and
quiet are true; interactive remains false. All unrelated settings were
preserved. The backend was restarted from the checkout so its effective flags
match the file. The frontend was restored with its normal development command.
No model/provider configuration or history was changed.

Fresh direct and frontend-proxied capability requests both confirm those flags.
A real Chromium visibility check on `/chat` confirms the graduation-cap
“Teach me this step by step” button and speaker “Quiet lesson” button. Both
are disabled while the composer is empty; enter a topic to use them. The check
submitted zero chat turns. Auxiliary suggestions were excluded only in that
verification browser; the live app was not mocked.

Interactive remains disabled on client/server pending the required voice tests.
Quiet is a local preview with the known [I8 blockers](conversational_explainer_i8_results.md).
Runtime flags belong to this home, so a different runtime home has separate
settings. No feature defaults, source code or production release gates changed.
