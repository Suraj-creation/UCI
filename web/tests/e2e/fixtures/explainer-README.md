# Isolated F19 browser fixture

The default fixture command retains the existing legacy lesson project. Opt in
to the two Quiet cases with `node scripts/e2e-fixture-stack.mjs --explainer`
from `web/`. It owns both processes, temporary settings/build state, and cleanup.
It refuses occupied ports. This is SCRIPTED content with native playback of
silent PCM at 4x; it establishes neither teaching quality nor acoustic delivery.
Interactive remains disabled.

The fixture explicitly excludes the unrelated `CHAT_STARTERS` and
`CHAT_ASK_HINT` background UI tasks. It tags the existing `task_llm_scope` with a
context-local token and intercepts `llm.complete` only in those two scopes,
returning an empty suggestions array or empty hint. Every other completion
delegates unchanged, including titles; ordinary turns retain ScriptedClient
and derived narration retains its declared typed-completion fixture. Status
and the attached packet declare the exclusions. No production factory or task
scope implementation is changed.

The backend uses the application's existing HTTP keep-alive timeout, including
when launched standalone; it does not inherit Uvicorn's shorter default.

The marked two-concept root holds the existing post-DONE title hook for 1,800 ms,
then delegates to the ordinary fixture title fallback. Each runtime is wrapped
once; title calls for other content are unchanged. The fixture never releases
the owner lease early or fabricates a busy response. This forces actual derived
admission to encounter the still-owned ordinary turn. Status records hold
counters/times and actual scripted narration-completion call counts.

The watcher records logical starts separately from wire attempts and hashes the
canonical payload for every send. Only the exact correlated, retryable,
pre-admission `active_turn_conflict` for `explanation_narration` is busy evidence;
all other errors remain fatal. Before any interruption, the first Home A/B
snapshot requires exactly two logical derived starts, two completion-port calls
and one admitted turn per start, including actual busy/same-ID/same-payload
retry for A. Later canceled jobs may be unadmitted or never reach completion:
each admitted ID has at most one turn and one completion call, and completed
derived turns require their matching call. Provider identities come from the
existing per-turn usage context. Continue/Stop is outside the exact A/B budget.
The harness never resends a command. This strengthened
held-title integration requires its own actual run; earlier unheld passes do not
establish it.

To reuse an already running **local production web artifact** at port 3011,
start only the test backend. Its owner must first stop its previous owned
backend at 8011. Do not replace or kill an unrelated listener. Set these values
in the backend child process (PowerShell shown from the repository root):

```powershell
$fixtureHome = Join-Path ([IO.Path]::GetTempPath()) ("deeptutor-f19-" + [guid]::NewGuid().ToString("N"))
$fixtureNonce = [guid]::NewGuid().ToString("N")
$env:DEEPTUTOR_HOME = $fixtureHome
$env:DEEPTUTOR_WORKSPACE_ROOT = Join-Path $fixtureHome "workspace"
$env:DEEPTUTOR_TURN_E2E_FIXTURE = "1"
$env:DEEPTUTOR_EXPLAINER_E2E = "1"
$env:DEEPTUTOR_LESSON_INTERACTIVE = "0"
foreach ($flag in @("EXPLORATIONS", "READER", "GENERATION", "SELECTION_ACTIONS", "EXPLAINER", "QUIET")) {
  Set-Item "Env:DEEPTUTOR_LESSON_$flag" "1"
}
$env:E2E_BACKEND_PORT = "8011"
$env:E2E_EXPLAINER_NONCE = $fixtureNonce
.\.venv\Scripts\python.exe web/tests/e2e/fixtures/explainer-server.py --seed
```

`--seed` refuses an existing settings directory. It copies only the checked-in
synthetic CI model catalog, adds a dummy loopback TTS selection, and writes a
minimal English `main.yaml` under that fresh temporary home. It reads no
operator catalog or credential. The test server installs the existing typed
completion and TTS adapter ports before serving on loopback. The only fixture
HTTP endpoints expose counters and a bounded next-completion delay, require the
nonce, and never manufacture application display/completion/delivery receipts.

With that backend ready and the existing production web server still pointing
to `http://127.0.0.1:8011`, pass the **same nonce** in the Playwright child:

```powershell
$env:WEB_BASE_URL = "http://127.0.0.1:3011"
$env:E2E_API_BASE = "http://127.0.0.1:8011"
$env:DEEPTUTOR_TURN_E2E_FIXTURE = "1"
$env:DEEPTUTOR_EXPLAINER_E2E = "1"
$env:E2E_EXPLAINER_NONCE = $fixtureNonce
Set-Location web
node node_modules/@playwright/test/cli.js test --project=explainer-journeys --workers=1 --max-failures=1 --trace=on
```

This standalone recipe does not own the existing web process. The caller owns
the new backend PID and temporary home and must clean up only those resources.
Keep stdout/stderr drained into temporary logs. No web rebuild is required for
these test-only modules. The result includes `quiet-journey-evidence` JSON with
wire admissions, actual settlement requests/receipts, source hashes and native
media/typed-boundary samples. A default-off discovery run is not acceptance.

The browser waits for finite initial GET fetch/XHR API requests (task-board SSE
excluded), a 500 ms quiet window and two animation frames before the real Quiet
click, with a 30-second readiness bound. Live policy deadlines stay unchanged.
The attached packet includes policy/checkpoint timing, completion/failure and
bounded public status fields, together with DOM Quiet/Resume transitions. A
later successful policy response never causes the test to auto-resume a lesson.
