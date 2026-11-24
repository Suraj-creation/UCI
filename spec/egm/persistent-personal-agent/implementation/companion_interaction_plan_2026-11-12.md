# Floating coworker implementation plan

> **Review candidate · November 12, 2026.** After the owner's plan review and coding authorization, use the established subagent-driven-development workflow one task at a time. Each task needs RED, GREEN, spec-compliance review, independent code-quality review and re-review of substantive fixes. The boxes below describe future work.

**Goal.** A visible supported-shell avatar can hand off to or interact with the one current workspace conversation using text, editable explicit dictation and manual reply playback.

**Architecture.** Three existing host layouts share a presentation component. Only its workspace child consumes the existing native chat adapter. The server provides a scoped, value-free voice selection validator on an opt-in read and checks it on opt-in native voice POSTs. The adapter owns chat correlation; media hooks own cancellable local resources. Existing SQLite responsibility ownership, transport and authority stay separate.

**Stack.** Current FastAPI/Pydantic, Next.js App Router, React, react-i18next, native MediaRecorder/Audio, current pytest, Vitest, Node tests and Playwright. Use the existing installed dependencies.

**Spec and evidence.** Read the [design](companion_interaction_design_2026-11-12.md), [owner hosting receipt](../research/2026-11-12/avatar-delivery-choice.md), [implementation file inventory](companion_interaction_file_inventory_2026-11-12.json), [OpenMuse analysis](../research/2026-11-12/avatar-voice-openmuse.md) and [backend reference delta](../research/2026-11-12/backend-reference-delta.md). Only the host choice has been selected. Companion C1–C6 are independent of Slice 1 T1–T8. At planning time T7 had real desktop/mobile observations and independent review corrections in progress; T8 is the separate documentation gate.

## Constraints and inspected seams

- The root and auth/admin trees never own the launcher or a chat runtime. Utility/settings have no adapter. Workspace retains one ChatRuntimeProvider. Preserve the keyed WorkspaceRuntimeBoundary, ReadingProvider and TaskBoardRuntime.
- The whole panel is an ordinary-chat surface. No auto-transcribe on discard, auto-send, wake word, timer-triggered provider call, auto-speak for a companion reply, paid fallback or second turn runner. No canonical command/read-repair replay, new feed, badge subscription, worker, planner, provider account, SDK, external message or browser persistence.
- Auth status is a runtime server read. Recovery principal accepts real `single-user` mode for ordinary chat. Canonical availability additionally requires a matching native owner, no learning policy and a current verified evaluation/inspection response. Neither an auth toggle, connected feed, avatar, prompt “yes” nor a configuration field conveys authority.
- `apiFetch` scopes via the URL and includes credentials. Management paths under /api/settings deliberately ignore the content workspace in their middleware, so the companion options projection must explicitly resolve its named workspace. Workspace metadata can be archived. A general workspace may have a real builtin ID which the backend normalizes to the empty scope.
- `ModelCatalogService.load()` can normalize missing IDs to the first entries and save. The ordinary GET /api/settings omits the catalog for non-admins. `get_active_model` can choose the first model. `CapabilityAccessContext.has` is optimistic. None suffices for a positive companion proof.
- `sendMessage` is typed void even though the underlying implementation returns a local dispatch promise. `sendThroughRunner` returns true when the client takes the command. `cancelStreamingTurn` checks sendAwaitingAck but currently returns no public result. A queued start, accepted cancel command, native DONE, observed local audio stop and actual remote provider stop have different evidence.
- `useVoiceRecorder.stop()` fires onstop → transcribe including during current unmount. `PlayAudioButton` owns abort, generation, blob URL and module-level playback exclusivity; a different plain Audio owner would overlap it. The chat list's streaming-to-idle transition can auto-play a response even when the panel did not request speech.
- Update package contracts with their owning task. Re-export HTTP OpenAPI/types only; retain both turn-protocol v2 files byte-for-byte and existing responsibility v1 schemas/operations unchanged. Do not stage/commit/push automatically. No production activation.

## C1. Scope-checked capability read and native voice preconditions

**Files.** Use every C1 row in the inventory. Existing routes are `GET /api/settings/llm-options`, `POST /api/voice/stt` and `POST /api/voice/tts`. All remain under their current auth/learning dependencies. No new route.

**Input and output types.** Extend `async def get_llm_options(companion_workspace: Annotated[str | None, Query(max_length=256)] = None)`.  Missing query runs the current implementation unchanged. Presence including the empty string asks for one scoped projection. Preserve existing active/options shape. Add only:

```ts
type CompanionProjection = {
  principal: string; requestedWorkspace: string; workspace: string;
  writable: boolean; chatAllowed: boolean; learningRestricted: boolean;
  stt: string | null; tts: string | null;
};
type CompanionOptions = LLMOptionsResponse & { companion: CompanionProjection };
```

`stt` and `tts` are independent opaque validators for an explicitly configured target, null if missing/unusable/denied. They are preconditions, never credentials. `principal` is the server-derived owner of this response only. Return Cache-Control: no-store on the optional response (FastAPI JSONResponse). Do not cache this read via the current unscoped client cache. Missing/invalid workspace returns 404 without an options list; policy denied follows native denial. Archived returns writable=false and null voice values. Chat grant and voice configuration are separate checks; current restricted learner paths already decline /api/voice. Respond with null voice values for a learning policy. Never probe an external account.

- [ ] Write tests first. With temp catalog containing a first decoy entry and unset/stale active IDs, assert both validators null and original file bytes unchanged. Use two native principals, two content workspaces, an auth-disabled single-user, a learner with chat allowed, no LLM grant, valid local configuration and separate missing TTS. Match explicit active IDs, grant filter, workspace kind/status and policy; reject unknown service, invalid bindings and unsupported adapters. Inspect the optional response keys for absence of paths, endpoints, provider keys, catalog models outside grants, raw credentials and admin data. Existing bare model-options tests and unguarded POST signatures must still pass.
- [ ] Write a guarded voice route test in the style of existing test_voice_routes.py. Mock only the facade and exact selection read. Send a previously valid validator under the other principal, workspace, service or changed model. Include empty, forged and missing-key remote configurations. Assert refusal or denial and zero calls. Positive case asserts the exact checked catalog object reaches the facade once. Unguarded caller gets the old behavior.

```python
response = client.post("/api/voice/tts", json={"text": "reply"},
                       headers={"X-DeepTutor-Voice-Selection": old_validator})
assert response.status_code == 409
assert provider_calls == []
```

- [ ] Run the focused backend command in the isolated runner below. Expect RED on missing optional shape, validation and no-save behavior, not on environment setup.
- [ ] Add `ModelCatalogService.read_selection_snapshot(self) -> dict[str, Any]`. Under self._lock use _read_existing_catalog() and resolve_connections on its detached result. No load, normalize, save, connection discovery or default creation. Return an empty dict for missing/empty/corrupt catalog; sentinel errors from unreadable files yield unavailable. Add optional keyword-only `catalog: dict[str, Any] | None = None` to `redacted_model_access` and `allowed_llm_options`. When supplied, use it through every nested grant projection, retaining current identity filtering, owner-bound exclusions and own personal-model rows. Use explicit `is None`; an empty snapshot is meaningful. In the companion branch, use this snapshot for ordinary user options and existing list_llm_options(snapshot) for admin. The panel never treats an active or first model as a selection.
- [ ] In selection.py define `configured_voice_selection(catalog: dict[str, Any], kind: Literal["stt","tts"], principal: str, workspace: str) -> str | None`. Index the service's explicit active_profile_id and its own active_model_id, require unique nonempty exact matches, enabled/selectable profile, supported provider binding/alias and nonempty model value. Resolve existing local runtime config from that snapshot only after this check, validate required URL/credentials/recognized adapter using existing service/provider configuration rules. Local services may legitimately require no key. For this first cut admit only recognized configured bindings/aliases with a resolved http(s) endpoint and nonempty credential for hosted bindings; accept keyless only for a recognized local binding explicitly using a loopback address. For custom targets, accept only explicitly configured base URL plus credentials, or explicit loopback keyless service. Reject unresolved provider-only, invalid, ambiguous or missing fields. This bounds eligibility without probing a provider. No adapter request. Hash UTF-8 canonical JSON array of version, principal, normalized workspace, service, active profile/model IDs, resolved provider binding, model name, connection ID and effective endpoint origin/path stripped of userinfo/query/fragment. Reject endpoints containing credential-bearing userinfo/query/fragment for companion rather than hashing secrets. Never hash keys or raw secret headers. Hex SHA256 is a freshness marker for this specific selection, not proof of credentials, price or reachability.
- [ ] Resolve `resolve_workspace_scope(companion_workspace)` in the real authenticated caller's context; compute `chatAllowed` from current learning surface and grant-filtered usable options, even for admin. Return learningRestricted from the current effective server policy. Refuse client effects on disagreement with the auth snapshot (including a policy change under the same principal). A successful access proof includes actual writable workspace and server-derived principal; GET never persists or repairs selections. At guarded POST, compare the submitted validator for equality against a validator recomputed from actual current request principal, installed normalized workspace, positive current chat options, allowed policy and the same fresh snapshot. Treat supplied-but-empty as a mismatch, rejections as 409, authorization failures as native denials. For unguarded requests keep their existing flow. For guarded ones hand the exact checked snapshot to `synthesize_speech(..., catalog=snapshot)` or `transcribe_audio(..., catalog=snapshot)`; do not reload and risk a different paid target. Existing native policy/voice/data controls still run. Preserve raw output contract incl. PCM/WAV conversion. Client errors use stable localized categories rather than raw provider messages.
- [ ] Update docs, export/recheck generated API, run backend GREEN and compare raw SHA256 of the two turn files and structural identity of every responsibility path/schema with the approved baseline. HTTP schema delta must be the one optional query, two optional headers and the two guarded 409 response declarations, retaining existing request bodies and successful responses. Independently review selection, no writes and authorization before C2.

## C2. Eligible shells and explicit handoff

**Files.** C2 rows in inventory. **Consumes** C1 optional projection, existing AuthStatus/recoveryPrincipal/scopedUrl. **Produces** `readCompanionAccess(rawWorkspace: string, signal: AbortSignal): Promise<CompanionOptions>`, `useCompanionAccess(): {auth: AuthStatusState | null; current: CompanionOptions | null; verify: () => Promise<CompanionOptions | null>}`, and `CompanionHost({mode, children}: {mode: "workspace" | "handoff"; children?: ReactNode})`. Workspace children read access using a **local** `useCompanionHost(): {auth: AuthStatusState; access: CompanionOptions; verify: () => Promise<CompanionOptions | null>; open: boolean; minimize: () => void}` context provided only by an eligible mounted host. No root registry or chat provider extraction.

- [ ] RED: render a controlled native and legacy shell, with a delayed grant read. Hidden before resolution, hidden on network failure/zero options, visible only after positive matching owner and requested workspace; stale A's read following B cannot reveal even one frame. Simulate optimistic CapabilityAccessContext default while authoritative GET fails. Denied chat/denied route, public/login/admin, learner policy and archived workspace all withhold data. A change of principal to null invalidates before reading B. Test scoped anonymous handoff URL contains only the workspace and presentation hint. Count zero mic, voice, chat start, canonical POST, EventSource and draft persistence events on mount/focus/open/close.
- [ ] Read grants via `apiFetch(scopedUrl("/api/settings/llm-options?companion_workspace=" + encodeURIComponent(rawWorkspace), rawWorkspace), {signal,cache:"no-store",skipAuthRedirect:true})`. Runtime-decode fields, compare returned requestedWorkspace, resolved principal and options entries; reject invalid hex/null shapes. Read fresh auth on scope entry/focus using existing fetchAuthStatus and principal subscription; require matching returned server principal and poll-free invalidation. Legacy proof requires resolved auth off, not unavailable status. Current policy must allow chat. For learners only mount on /chat, /chat/<id> when chat allowed, or /learning/reading segment when chat **and** reading are allowed; other hosts with no explicit positive learner mapping stay dark. For other accounts restrict to the three host layouts and omit /session-handoff and public/denied routes. Active route capability gates apply as well as chat eligibility. On auth denial/403 drop private data immediately.
- [ ] Build refreshes with distinct captured owner/scope/epoch and abort on supersession. Separate passive focus/navigation refresh (hide while unknown) from in-action verify (keep editor scoped while pending; disable action; deny immediately if proof changes). Surface only accepted current-key results. Keep a monotonically increasing access epoch for owner/policy/eligible-route/workspace/actual selection or grant changes, not every equal re-read. Use useLayoutEffect invalidation plus render-time key comparison and sync event guards; late completions must compare against the live principal and current location. Close focus and discard local media on hidden or denied. A no-longer-eligible closure cannot authorize a click.
- [ ] Add optional `floating?: ReactNode` to AppShell. Supply the workspace/utility hosts via the new slot only while the drawer is closed. Gate the slot using its verified access result and the current route capability. Do not mount a second CapabilityGate that would duplicate the page's locked notice. Settings mounts its handoff host inside its own existing gate; never wrap Settings in another AppShell. Wrap search-param consumers in a local Suspense boundary with null fallback (avoid blanking the page). Initial route handoff uses `router.push(scopedUrl("/chat?companion=open", rawWorkspace))` from an explicit click. At destination remove only the consumed hint through history.replaceState preserving Next history state and other parameters; defer opening until both route and runtime target match. Back, replayed query and focus do not capture/submit/read aloud. Navigation with the hint confers no access.
- [ ] GREEN with component tests and existing topology/learner/sidebar suites. Check no nested provider, root placement or hidden route content leak. Land only launcher/handoff/presentation eligibility in this task; the approved delivery requires C3–C6 too.

## C3. Track one ordinary turn through the existing chat owner

**Files.** C3 rows. **Consumes** C2's grant-checked selection and identity. **Produces** these additional adapter-only interfaces. They do not extend the wire protocol.

```ts
type CompanionTarget = {
  principal: string; rawWorkspace: string; workspace: string;
  sessionKey: string; sessionId: string | null;
};
type CompanionBinding = CompanionTarget & {
  originalKey: string; submissionId: string; turnId: string | null;
  userMessageId: number | null; assistantMessageId: number | null;
  phase: "queued" | "running" | "completed" | "failed" | "cancelled" | "unknown";
};
type CompanionStart = {
  target: CompanionTarget; submissionId: string; text: string;
  selection: LLMSelection; current: () => boolean;
};
type StartDisposition = "blocked" | "locally_queued" | "not_sent" | "unknown";
type CancelDisposition = "unavailable" | "acknowledged" | "refused" | "unknown";
// In the context value exposed by useChatStateAdapter:
companionBinding: CompanionBinding | null;
submitCompanionText(input: CompanionStart): Promise<StartDisposition>;
cancelCompanionTurn(bound: CompanionBinding): Promise<CancelDisposition>;
```

- [ ] RED with the real adapter mounted once and a controlled UnifiedTurnClient. Send two clicks in one tick, change principal before connect, switch between two keys while a connect retry is pending, receive session BIND before local promise settles, replay DONE twice, deliver late DONE from an old turn, click Cancel while another session is selected, return false/reject/timeout/ack on cancel. Assert one correlated start, exact profile/model on wire, original local draft and chosen branch, one visible native user message, no wrong-turn cancel and no invented ACK. An ordinary Send racing a panel Send cannot overwrite its pending submission key. A blocked second Send must keep the writer's draft. Ordinary ask-user and edit/retry behavior remain covered separately.
- [ ] Reuse existing sendMessage implementation. Introduce a private invocation path sharing its existing arguments/return promise with public callers, with an optional final internal companion argument; public sendMessage retains its compatibility signature. Use companion.submissionId as a **fresh** native client_submission_id, not a retry or replacement, and companion.selection as exact effectiveLLMSelection before snapshot/buildStartTurnInput. Take the active prior key from stateRef.current, never lazily create an unselected draft for a companion click. Reject mismatch of principal, raw workspace, canonical equivalent of state.workspaceId, selected key/server ID, current call generation or route session mismatch. For general scope accept empty/null or the explicitly proved requested general ID, never arbitrary aliases. Authorize only ordinary mode (workspaceMode null and capability null/empty/chat), no pending user card, branch change, failed/recovery tail, active send/stream or unresolved session navigation. Keep runtime-managed ordinary tools, allowed resources, persona/language and backend learner policy. No reading-material/tool/partner/task action is fabricated.
- [ ] Reserve a per-key in-flight submission synchronously **before** dispatch or awaiting a reconnect. Include normal start invocations in the single-key exclusion until native state reflects streaming; keep existing special retry/edit/regenerate paths intact. For companion send, check the operation's current() before each delayed local socket attempt. A now-stale *unsent* attempt retires only its own timer/slot and marks the specific pending native user row unsent if it was already created. Do not silently retry an uncertain effect. Once handed to the transport, minimization does not send cancel. Return "blocked" for pre-admission refusal, "locally_queued" for local transport acceptance, "not_sent" only with proof no send happened and "unknown" for indeterminate outcomes. Existing native failure records and full conversation recovery remain authoritative.
- [ ] Store a transient companion binding on SessionEntry/in provider memory. Seed only the explicit submission. Move binding with the actual BIND_SERVER_SESSION reducer on matching original key and still-pending submission; carry the newly observed IDs. On stream events validate runner instance, account generation, effective key, session/turn and pending submission; no cross-turn alias by text/timestamp/index. Use existing DONE metadata user_message_id, assistant_message_id and event.turn_id to settle. Preserve a persisted companion reply's local `suppressAutoplay?: true` flag on MessageItem through reconciliation and revalidation while this native session is live; initial history never auto-plays. Set the flag on optimistic assistant row generation for this bound submission (also on post-DONE materialization) so a missing server ID does not trigger ordinary autoplay. On unrelated new turn clear the active binding; never drop earlier messages' suppression flags or re-use their IDs. If an older backend omits terminal IDs the text stays visible through native projection but Play remains unavailable until an unambiguous current message/turn match exists.
- [ ] Implement scoped Cancel using bound key, server session, pending submission, expected turn and its runner object. Refuse before a turn ID exists. Use *that* runner's guarded sendAwaitingAck({type:"cancel_turn",turn_id:bound.turnId}, current); classify false as refused, thrown/timeout as unknown. Compare captured runner/binding after await before local stop/disconnect/state changes; never disconnect a replacement. Share the proven cancel/cleanup path with the ordinary action where applicable, preserving pre-ID native handling for ordinary chat. Keep “Cancel requested” pending, “Cancel acknowledged” only on true. Presentation of conversation termination follows the matching runtime outcome; this ACK does not prove a remote provider stopped or refunded usage.
- [ ] Expose only the selected current companionBinding through the adapter value and add one condition to the existing ChatMessageList autoPlayFresh calculation: suppress unconditionally for the marked row. Manual playback still works. Test the actual list with autoplay enabled, including minimization before DONE and first-turn key promotion. Normal-origin fresh replies retain their previous behavior. Run C3 RED/GREEN/regressions and update native chat docs.

## C4. Cancellable media on existing native endpoints

**Files.** C4 rows. **Consumes** C1's individual selection validators. **Produces**:

```ts
type MediaLease = { selection: string; current: () => boolean };
type RecorderOptions = { lease?: () => MediaLease | null; maxMs?: number; maxBytes?: number };
useVoiceRecorder(onTranscript: (text: string) => void, options?: RecorderOptions);
// Existing state/error/toggle/start/stop remain. New: requesting: boolean,
// discard(): void, errorKey: string | null. start(): Promise<void>; stop(): void.
type SpeechOptions = {
  content: string; lease?: () => MediaLease | null;
  onError: (message: string) => void;
};
useSpeechPlayback(options: SpeechOptions): {
  state: "idle" | "loading" | "playing"; play: () => Promise<void>; stop: () => void
};
stopActiveChatPlayback(): void;
```

When a lease supplier **exists** but returns null or stale, refuse. Omission preserves existing unguarded calls. `current()` closes over the individual operation, not the newest anonymous callback. A separate requesting boolean preserves ordinary caller compatibility with RecorderState.

- [ ] RED with a deferred getUserMedia, MediaRecorder double, deferred STT/TTS fetch and fake Audio. Two rapid starts ⇒ one permission prompt; unmount/revoke/discard during permission ⇒ late stream stopped, zero recorder/POST. Constructor/start/stop failure releases tracks. Unmount during capture ⇒ zero uploads; explicit Finish ⇒ exactly one scoped multipart upload, sanitized MIME and a single append callback. Discard while reading json ⇒ zero callbacks; old finally must not clear a new generation. Cover invalid/empty MIME or body, size greater than 8 MiB, 60-second cutoff, permission denial, unsupported browser, 400/403/409/413/502/504, empty transcript and zero provider requests on passive effects. Cover user typing during STT, retaining newer text. No audio/input content goes into test logs.
- [ ] Before async start reserve an operation ID in a ref. Capture its optional lease, verify browser support and acquire media only on explicit start. Support native audio/webm, ogg or mp4 using MediaRecorder.isTypeSupported if available; use the recorder's actual MIME after start and existing stripAudioMimeParameters, reject unexpected output rather than mislabel. Use operation-local stream, chunks, count, recorder, duration timer and AbortController; use chunked start (e.g. 250 ms) and verify final size as well. Only an explicit Finish sets transcribeOnStop for that generation. Timers/limits, visibility loss, supersession and unmount discard. In discard invalidate *first*, detach handlers, abort, stop recorder/tracks, clear timers/chunks, no transcription. Clear tracks even when recorder construction fails. Onstop retires stream and uses snapshot bytes only once. Send exact existing FormData file field plus optional X-DeepTutor-Voice-Selection, no body metadata/identity overrides; every await rechecks lease and generation. Keep existing ordinary toggle and stop-to-transcribe; enforce the 60 s/8 MiB UI caps on companion only.
- [ ] Extract existing chat playback request/play/stop/cleanup and shared active owner, keeping PlayAudioButton's public props and ordinary autoplay preference logic. Hook keeps one owner including pending fetch; re-check after reading error body/blob, creating URL and resolving play(). Abort/pause/release/revoke once; detach ended and error handlers before releasing. Handle play rejection, onerror, stale error, timeout, malformed or zero-length response. Pass fixed localized failure categories to companion, preserve legacy timeout/provider notification contract in ordinary PlayAudioButton. Speech POST remains {text}; guarded manual calls add optional selection header. Disable repeated Play while rechecking access and never auto-retry. Put generation/scope guard on capture *and* manual speech. Stop the active chat speaker before opening a companion mic. Record and playback must not overlap; while recording/transcribing no Play.
- [ ] Verify two speaker instances cannot overlap and long/blank/stale replies cannot synthesize. Confirm no object URLs after denial, rejection, scope switch or teardown. No AudioContext needed for this design. Update hook contract and run C4 suites.

## C5. Workspace conversation UI and qualified tracking link

**Files.** C5 rows. **Consumes** useCompanionHost, submitCompanionText/cancelCompanionTurn, companionBinding and C4 hooks. **Produces** `CompanionConversation(): ReactElement | null` mounted only as workspace children. The workspace child remains under eligible local host for same-scope typed-draft retention on minimize. It mounts the media/availability subviews only while open. Host renders the utility/settings dialog itself and delegates the workspace dialog to this child; there is exactly one dialog/launcher. The same markup uses translated shared Button/IconButton/Dialog/InlineAlert and PartnerAvatar. Workspace group gets the adapter from its existing ancestor regardless of which ordinary workspace page is open.

- [ ] RED with integrated fixtures: complete a clip, edit its transcript, wait, press Send, receive matching BIND/DONE and manually Play. Assert STT once, Send zero before click and one after, typed content and selected model exact, native ordinary transcript shows same row, no canonical write ever. Stop audio without Cancelling response; minimize/reopen on same scope retains a typed draft and no audio; account/workspace/other conversation invalidates it. Set voice prefs to autoplay and prove zero TTS until explicit Play. Direct “yes” is an ordinary sent message. Forgotten, changed-branch and not-yet-bound turn IDs do not authorize Play/Cancel. Test a denied current route and teacher/learner policy change while editor visible.
- [ ] Child project current state with `buildVisiblePath(state.messages, state.selectedBranches).messages`. Show the explicit conversation title or “New conversation”, selected model and one current latest visible reply, using escaped text (no injected HTML). On `/chat/<id>` compare decoded route ID with selected server ID before displaying any prior row; on `/chat` during initial route selection wait for its own new selected draft (see mount synchronization below). Unsettled reading/mastery/Partner communication/recovery links use the ordinary native product surface. No learning/partner/task payload extraction. Draft ownership keyed by principal, normalized workspace, raw workspace, local and server conversation key. For same proven BIND move the editor generation once, retain only the tracked submission status and blank sent draft. A route change which is not the proven own /chat → /chat/<id> transition invalidates local async operations and private projection. Unmount or owner change clears local choices, draft, errors and binding UI. Already-admitted chat remains a native runtime concern.
- [ ] Implement `useChatStateAdapter().state` guard against the initial unselected synthesized “draft” returned by ensureSelectedSession. Tie the handoff query to an actual newSession selection in ChatWorkspace before consuming it. Publish a small route-readiness signal **in adapter context**, `registerCompanionRouteReady(route: {pathname: string; rawWorkspace: string; sessionKey: string}): () => void` and matching read-only `companionRouteReady`, from the actual ChatWorkspace entry after /chat fresh-draft selection or successful /chat/<id> cached/load binding. For /chat use the exact local key returned by native newSession(configuration); for /chat/<id> require matching selected key and current navigation/load generation. Register that tuple in a layout effect and keep a unique instance token in the disposer. Clear on unmount using owner-instance cleanup (never clear a newer publisher). Compare live pathname+workspace+key before exposing current /chat content. Off the /chat route accept only a fully selected ordinary runtime and label it, or present an explicit Open conversation fallback. Do not auto-navigate workspace routes after Send; let the actual /chat page own its existing promotion/navigation where it already does.
- [ ] Use a synchronous click latch before verify(), create unique `randomUuid()` from the existing @/lib/random-uuid at explicit Send, bind the specific displayed model, exact draft revision and target. Recheck policy/workspace/selected session and selection after verify and before each actual effect. Pass original captured values to submitCompanionText. Preserve text on pre-admission refusal. If a native unsent row exists on a failed/unknown submission, show Open conversation for its original recovery; do not mint a second start on a retry click. Clear only the matching sent revision, never overwrite edits after dispatch. Indicate selected session is already processing even for ordinary-origin starts, but only show Cancel for the bound current companion turn. Render only a positive-ID completed visible assistant row matching the bound submission/turn. Without this link, text may be read visually, with playback unavailable in the panel. Limit the dedicated voice reply UI to an unambiguous current companion reply; ordinary chat history retains existing speaker controls.
- [ ] During capture keep separate generated lease for recorder vs speaker; starting media first verifies C2 access and keeps an immutable validator. Changing scope cancels them synchronously. Use functional draft append on STT success; explicit Send is always a separate click. Show activity only from actual operation/receipt (design state table). Input model picker starts unset unless the native selected pair is allowed. Never call native setLLMSelection as a side effect of opening the panel. Keep sender clear for recoverable unavailability and generic errors. No raw network exception, audio, content or provider key in toast/diagnostic.
- [ ] Inside a mounted child of the open panel, only for native no-policy access, call existing `useAvailability(auth, rawWorkspace)` with the actual resolved AuthStatusState. Only render link if `qualified.current()`, authenticated owner equality, availableFor and still before applicable inspection/evaluation expiry. Native availability hook owns read abort, expiry and invalidation listeners, its unmount removes them; route owns record reads/SSE on navigation. Use a scoped href and check expiration on click. Cross-check the server-returned principal and normalized workspace. For a raw builtin general alias, call useAvailability with the raw query as its current() guard requires and suppress the link when its native owner does not match; no alias is invented for canonical reads. No additional react subscription to pending/stream data, snapshot polling, badge count, notification, standing grant or permission dialog. Cover off/unknown/expiry, scope revocation and repeated panel toggles. Instrument EventSource constructors and all HTTP verbs: opening a companion never constructs a new canonical stream or POST. The existing sidebar may already request availability; assert **incremental** effects against the real owner, not that the whole app emits zero legitimate reads.
- [ ] All six locales receive literal English-key entries in their existing app.json, translated values for en/zh/fr/de/uk/pl. Use existing keys for Send, Stop, Play aloud and Close when already translated. New minimum copy inventory: “Open coworker”, “Coworker”, “Open conversation”, “Continue in the workspace conversation”, “New conversation”, “Conversation model”, “Choose a model”, “Message draft”, “Record a message”, “Waiting for microphone permission”, “Listening”, “Finish and transcribe”, “Discard recording”, “Transcribing”, “Draft ready”, “Sending message”, “Conversation is responding”, “Cancel response”, “Cancel requested”, “Cancel acknowledged”, “Cancellation could not be confirmed”, “Preparing audio”, “Speaking”, “Stop audio”, “View tracked responsibilities”, “Use the conversation to continue this step”, “Recording is unavailable for this account”, “Speech playback is unavailable for this account”, “Voice configuration changed. Open the coworker again to refresh”, “Microphone permission denied”, “Recording is unavailable in this browser”, “No speech was transcribed”, “Recording exceeded the size or time limit”, “Transcription failed. Your draft is still here”, “Audio could not be played”, “This reply exceeds the playback limit”, “Open the conversation to check this message”, “Ready”. Add no unlocalized placeholder, title, status, tooltip, progress, error or accessible name. Test keys/values for every locale, long strings wrapping and no English fallback through interpolation. Label missing voice configuration separately from browser capability or permission denial. A draft must stay editable even if either speech capability is missing.
- [ ] Scope UI to 44px targets, clear label/focus, no competing mobile controls, safe-area / dvh and reduced-motion checks. Verify Escape during pending permission/STT/TTS ends local operation and returns focus to the launcher. If launcher no longer exists after denial/navigation, focus the remaining route heading/main without restoring a hidden private input. Update host contract, run C5 RED/GREEN and all related existing regressions.

## C6. Controlled verification and results

**Files.** C6 rows. Reuse `scripts/verify_responsibility_slice.py`, its native-account evaluation_app, process-tree cleanup and existing Next/Playwright installation. Supply explicit **opt-in** `--phase companion-browser`. Keep independent test names, report counts and outputs. Baseline behavior of `--phase browser` and its original two-project acceptance must pass unchanged after the ongoing T7 fixes land. Refresh hashes of those sources at execution and compare the same contracts; do not copy an older harness over reviewed work.

- [ ] Add a failing Playwright scenario `web/tests/e2e/companion.audit.ts`. Each project has exactly one full scenario. Add `companion-desktop` (Desktop Chrome) and `companion-mobile` (Pixel 7) with reducedMotion reduce; exclude that file from default ui-audit and retain filters for existing projects. Call installed Playwright CLI with these projects only, one worker, no retries in verification, exactly two expected and zero unexpected/skipped/flaky. Test missing project/fixture is a failing run.
- [ ] In the existing opt-in fixture only, seed a local deterministic LLM model pair and its exact grant for Alice through native account catalog and grant services. Bob lacks access to Alice's content workspace. Leave STT/TTS unset; no provider key or outbound connection. Use an explicitly separate fixture mode passed from runner to bootstrap and serve; default responsibility fixture has no new routes/config/effects. Include real settings (model options), sessions, voice (guarded and never called in the browser), and unified_ws routers using their native route mounts/auth dependencies. Retain actual scoped identity/registration and existing canonical/Task Board ownership.
- [ ] Install a real `TurnApplicationService(StoreProvider(), registry, coordinator)` as the opt-in container's turns; use `MemoryCoordinator` and `RuntimeRegistry(coordinator, "companion-eval", turn_engine=...)`. The test-only engine implements the existing `execute(context)` async iterator and yields one deterministic CONTENT then DONE. Close registry during fixture lifespan. Disable auxiliary title/model work via test-only scoped patches to SessionTitleService and context builder as in tests/app/test_turn_application_service.py; restore patches on teardown. Add outbound socket denial for non-loopback endpoints in this fixture's owned process and count attempts (acceptance requires zero), and block/report external browser requests. Never substitute a fake canonical API, feed, identity, WS turn, provider response marketed as real voice, or map a successful interactive chat turn to a responsibility outcome.
- [ ] Actual browser: probe loopback instance/marker, log in with native temporary account, open Settings and utility, confirm sole button and explicit handoff, actual query scope and route dialog ready. Choose fixture model visibly if required, type/edit/send, inspect one real WS start, one persisted user row/reply at authenticated sessions API and the same text in ordinary chat. Model output is deterministic test evidence only. Verify missing STT/TTS reasons, zero voice POST, no mic permission prompt, scoped responsibility link on open with zero extra canonical stream/command, open/close focused dialog, switch workspace and account/back, inspect login and denied route for private content. Render at 200% equivalent narrow CSS viewport and the actual project sizes; inspect safe area, button overlap, keyboard reachability/focus and translated long labels. Use masked/synthetic screenshots and scoped output paths. Never log credentials or dump real user data. Add actual non-hardware visual viewport resize observations; a Pixel 7 emulation is not physical keyboard/mic qualification.
- [ ] Run existing unit/contract/architecture/browser checks and original Slice 1 browser regressions as below. Write the future companion results only after execution: exact commands, versions, fixtures, RED and GREEN counts, failed/skipped/retries, native receipt vs synthetic leaf, Desktop Chrome and Pixel 7 screenshots, isolation/cleanup, excluded speech hardware/quality/billing and review dispositions. No production status or change to signed Slice 1 results. Stop for owner review at the delivery gate.

### Guard the actual transport write (C3)

The existing v2 client queues pending commands and can resend them on a new socket generation in flushPending. A guard in a React handler cannot fence that replay. Add `sendIfOpen(message: OutboundTurnCommand, current: () => boolean): boolean` to UnifiedTurnClient. Forward through its command() encoder to `TurnRuntimeClient.sendIfOpen(command: ClientCommand, current: () => boolean): boolean`. Use on companion starts only after the existing bounded initial connection wait. In one synchronous call verify current(), check socket is current/open and write once. Do not append this start to the reconnect queue. A thrown write is unknown. A closed socket before the write is not sent. After local transport acceptance, recovery reads/subscribes to the native session. It never constructs another start or sends it again. Ordinary send()/queued commands keep current behavior.

For `sendAwaitingAck(message, current?: () => boolean)` on both clients, absent guard preserves existing behavior. A guarded cancel keeps its generated command ID and ACK timeout, verifies current before the one physical write, and does not replay on reconnect. If stale before first write, resolve false without dispatch; distinguish that local guard refusal from an accepted cancel. If already written then closed/timed out, return delivery unknown via existing CommandDeliveryError. Settle true only for matching accepted command_ack, false for matching refusal. Cleanup timers/pending entry by identity. If the guard invalidates after the write, ignore late UI results; never disconnect a new runner. Test closure before/after first send, changed session and exact frame counts. Retiring an unsent local timer must settle its caller even on logout/teardown. Keep subscription cursor continuity and both serialized v2 contracts intact.

### Task-level assertions

```ts
// C3 — existing runtime, intercepted outgoing native frames
expect(startFrames.map(f => f.client_submission_id)).toEqual([start.submissionId]);
expect(startFrames[0].llm_selection).toEqual(start.selection);
// C4 — deferred getUserMedia resolves after unmount
expect(track.stop).toHaveBeenCalledTimes(1);
expect(sttPosts).toHaveLength(0);
// C5 — ordinary renderer mounted with autoplay enabled; bound reply completed
expect(ttsPosts).toHaveLength(0);
await user.click(screen.getByRole("button", { name: "Play aloud" }));
expect(ttsPosts).toHaveLength(1);
expect(canonicalCommands).toHaveLength(0);
```

Capture these arrays using scoped request/command doubles in each named suite. The browser fixture instead observes real traffic, retains synthetic minimal counters/IDs and verifies session rows. For denied transitions inspect each render for stale content rather than only the final screen.

## Exact verification commands

Future commands below run from the Windows worktree root. Use the installed qualified interpreter, web dependencies and pinned browser. Each app/test/export/Next child gets its fresh temporary home before imports and an allowlisted environment. These commands were not run in planning.

```powershell
$companionPython = (Resolve-Path '.superpowers/sdd/slice_01_lifecycle_plan/.venv/Scripts/python.exe').Path
$checkDriver = @'
import sys
from scripts import verify_responsibility_slice as v
with v.fresh_home() as task_home:
    env = v.environment(task_home)
    v.reject_dotenv()
    if sys.argv[1] == 'pytest':
        v.tests(sys.executable, env, *sys.argv[2:])
    elif sys.argv[1] == 'npm':
        env['VITEST_MAX_WORKERS'] = '1'
        v.npm(sys.argv[2:], env)
    else:
        raise ValueError('Unrecognized verification program')
'@
function Test-Companion([string[]]$Arguments) {
    & $companionPython -c $checkDriver @Arguments
    if ($LASTEXITCODE -ne 0) { throw "Verification exited $LASTEXITCODE" }
}
# C1 RED/GREEN (RED requires the intended behavioral assertion to fail).
Test-Companion @('pytest','tests/api/test_settings_router.py','tests/api/test_voice_routes.py','tests/multi_user/test_learning_surface_map.py')
& $companionPython scripts/verify_responsibility_slice.py --phase contracts --qualified-python $companionPython
if ($LASTEXITCODE) { throw 'HTTP contract export failed' }
& $companionPython scripts/verify_responsibility_slice.py --phase contracts --qualified-python $companionPython --check
if ($LASTEXITCODE) { throw 'HTTP contract drift' }
# C2, C3, C4, C5: run the matching row before and after each implementation.
Test-Companion @('npm','run','test:unit','--','tests/companion-access.spec.tsx','tests/learner-navigation.spec.tsx','tests/sidebar-defaults.spec.tsx')
Test-Companion @('npm','run','test:unit','--','tests/companion-turn.spec.tsx','tests/chat-workspace-binding.spec.tsx','tests/chat-read-aloud-playback.spec.tsx')
Test-Companion @('npm','run','test:unit','--','tests/companion-media.spec.tsx','tests/chat-read-aloud-playback.spec.tsx','tests/voice-settings.spec.tsx')
Test-Companion @('npm','run','test:unit','--','tests/companion-conversation.spec.tsx','tests/partner-chat-continuity.spec.tsx','tests/partner-continuity.spec.tsx','tests/task-board.spec.tsx','tests/responsibility-api.spec.ts','tests/responsibility-sync.spec.tsx','tests/responsibilities-page.spec.tsx')
Test-Companion @('npm','run','test:node')
Test-Companion @('npm','run','check')
Test-Companion @('pytest','tests/api/test_unified_ws_workspace_binding.py','tests/api/test_unified_ws_protocol.py','tests/api/test_unified_ws_turn_runtime.py','tests/app/test_turn_application_service.py','tests/services/test_voice.py')
# C6 after the opt-in mode has been implemented and reviewed.
& $companionPython scripts/verify_responsibility_slice.py --phase companion-browser --qualified-python $companionPython
if ($LASTEXITCODE) { throw 'Companion browser gate failed' }
& $companionPython scripts/verify_responsibility_slice.py --phase browser --qualified-python $companionPython
if ($LASTEXITCODE) { throw 'Original tracking browser regression failed' }
```

Use the reviewed runner's private Next projection, native teardown and evidence directories. If new frontend files are omitted from its explicit public inputs, extend only that projection. Node's runner executes all Node suites and does not accept file arguments. npm run check includes contracts, architecture, types, Node, Vitest, lint, i18n, production build and performance budgets. Keep genuine environmental failures and skips in results, with the failed assertion/command. No physical voice device, speech-provider request, account access, pricing observation or production deployment forms part of these commands.

## Coverage and source proof

| Contract | Owning tasks | Required qualifying observation |
| --- | --- | --- |
| Eligible hosts, scoped model grants and one native runtime | C1, C2, C5, C6 | No rows before proof; real handoff arrives at the correct selected runtime on desktop/mobile |
| Current model/voice target, no paid fallback | C1, C3 | Raw non-normalizing catalog reads, changed selections rejected, exact pair on native start |
| Explicit editable STT, manual Play, safe disposal | C3–C5 | Doubles and counters for scope changes, late permissions/bodies, one transcript append, one sent message and no auto-speech |
| Stop vs cancel outcome and ordinary flow compatibility | C3, C5, C6 | Matching ACK vs unknown, replay races, normal chat/multi-mode/Partner/manual-task regressions |
| Separate AVEN tracking, zero new monitor/commands | C2, C5, C6 | Actual scoped availability/expiry, zero incremental event streams and zero canonical writes |
| Focus, mobile, reduced motion, translated controls | C2, C4–C6 | Route-level access/keyboard checks, six locale catalogs and both browser projects |
| Scope of acceptance | C6 | Real transport/auth/storage plus deterministic execution leaf, qualified separately from actual speech/device/remote effects |

The appendix pins the inspected sources and intended path existence. The JSON rows contain the full file-by-file future responsibility and task ownership.

### Appendix A. Worktree and exact future files

Recorded branch `work` at `2328e546b7e42ac6e1bfe0099a0272c43da0688f`. Static inspection and raw SHA-256 hashes come from the working files, not an assertion that HEAD contains the concurrent T7 changes. 47 unique prospective paths: 34 modifications, 11 new files, 2 regenerated outputs. Existing files were read by literal path; each creation target was absent. Inventory raw SHA-256 `7fe42fdcfc098af35fe79d058dea0b5fc571239f56f45fab05b3f0f5823baf75`. Only the three dated candidate artifacts were written in this planning workstream. The future results file is intentionally absent. The raw hash identifies the bytes, not completed qualification.

| Task(s) | Future action | Path | Working source SHA-256 |
| --- | --- | --- | --- |
| C1 | modify | `deeptutor/api/routers/settings.py` | 3e031b083969b31e0d589c3a16719ed71e2f394e936f3b95c16ba52edbf8991e |
| C1 | modify | `deeptutor/services/config/model_catalog.py` | 1f06500e096918d547b69daf74a6eca7fb03609cc55ae60f9034cbefae5df3bd |
| C1 | modify | `deeptutor/multi_user/model_access.py` | 0e01483f05daf9aed87ab5be0376a6bc212fe651369ad271eb34c55a56fcac86 |
| C1 | modify | `spec/backend/services/voice.md` | dee1d58154cabc441390131a0ee4d3d752969cc90e95b9a50796c89c2545a767 |
| C1 | create | `deeptutor/services/voice/selection.py` | absent at planning |
| C1 | modify | `deeptutor/api/routers/voice.py` | 2f2afafeea6b2f3c6915258086cc842b943fedca4c8a8916a81fca7c17228aff |
| C1 | modify | `tests/api/test_voice_routes.py` | 7b00fffd37cb94ff6919b266b0580573d70c83067c6233951b40a4b3cd45ae2f |
| C1 | modify | `tests/api/test_settings_router.py` | 98ea3ae0871298e3311954dd7a63bcb813c0d3e9fbdbaa9428f7936429d371ba |
| C1 | regenerate | `web/contracts/schema/openapi.json` | c09ec3e088c5eb7263c4f124493ae53895ca37bb579eb01d68b180911231c0ef |
| C1 | regenerate | `web/contracts/generated/api.ts` | dad7df0531cedfefc84581f8d5c502c2402f3a965d3026a3c65c6f3a25249b65 |
| C1 | modify | `spec/backend/api-settings.md` | b39a670d394f7b81327a6613dee2ec9d072a436769400ee4c8c64045cfe733b1 |
| C1 | modify | `spec/backend/api-voice.md` | b84d699f5a49a50ce73b8b19abbbfe62ecb60a79c01c3810cf9d6aa4945ef2f6 |
| C2 | create | `web/features/companion/access.ts` | absent at planning |
| C2 C5 | create | `web/features/companion/CompanionHost.tsx` | absent at planning |
| C2 | modify | `web/components/layout/AppShell.tsx` | 271b42dcf120e0ac3c1330e28cff242542ed98bcec7517380e6eacfeae544fe9 |
| C2 C5 | modify | `web/app/(workspace)/layout.tsx` | 75d122f27bc5753a075eba78a449413f25e7fd9182eec8d7777c3e87d2420cda |
| C2 | modify | `web/app/(utility)/layout.tsx` | 45b7835a5eb7effe436eee1a0b635bb2b274ae89ca00ac45040767ac397aa275 |
| C2 | modify | `web/app/(settings)/layout.tsx` | f2d41578154e780068abf333794fff3207e9d9e28a991892544fd3bb9730398c |
| C2 C5 | create | `web/tests/companion-access.spec.tsx` | absent at planning |
| C2 | modify | `web/tests/chat-provider-topology.test.ts` | 21924794daba6a72a27eb0c8e5220712d2bf1d33aa8ed7a3b4a5245dbc2b1ceb |
| C3 C5 | modify | `web/features/chat/ChatStateAdapter.tsx` | a3fbe8ca702975583ad4bf407e42b7e38d835a8b9a45320de2f9b8245a89cec4 |
| C3 C4 | modify | `web/features/chat/messages/ChatMessageList.tsx` | 956e38714de1add3fb1a48975867c16983b5328f8df571409fef7844449ba2a5 |
| C3 | create | `web/tests/companion-turn.spec.tsx` | absent at planning |
| C3 | modify | `spec/web/features-chat.md` | a4194ca4edef82e6141a5d8d00f3f66b5ea9a2ffde7fd1094dba0a3c36f3aeef |
| C4 | modify | `web/hooks/useVoiceRecorder.ts` | b2942be8b28ee729d1459221519b0bb278afafd3709584fbc9e3e1440c535b6b |
| C4 | create | `web/hooks/useSpeechPlayback.ts` | absent at planning |
| C4 | create | `web/tests/companion-media.spec.tsx` | absent at planning |
| C4 | modify | `spec/web/hooks.md` | 9c1a841387c3dba6e9b62ce5c7ad839e2ec36bc46b30069dda309228bebdb97a |
| C5 | create | `web/features/companion/CompanionConversation.tsx` | absent at planning |
| C5 | create | `web/tests/companion-conversation.spec.tsx` | absent at planning |
| C2 C4 C5 | modify | `web/locales/en/app.json` | 6b13775736d0dca3ef9a6d30365c42631685978e4bf5db6b400f3f5b825cdd37 |
| C2 C4 C5 | modify | `web/locales/zh/app.json` | 647e6c89c771a543348bd0a22a8432a9f8d6dce4a6ed32963e4f82e011985457 |
| C2 C4 C5 | modify | `web/locales/fr/app.json` | 6ab7ad3eeceb1c7e6eb54fa29832c197105ecbeb1f3180aec138f83434c1544c |
| C2 C4 C5 | modify | `web/locales/de/app.json` | 7fbe556a8e915a55351f697c69f957c18217d4895b0f1ab983feb01b19f911f7 |
| C2 C4 C5 | modify | `web/locales/uk/app.json` | 94114c83a35f69d75cdc6fe5383ca7fe8f42231840048db8eb6a5154d37a859b |
| C2 C4 C5 | modify | `web/locales/pl/app.json` | ff90af8067332cd5f23c25a431b947886482a285bf22da41e362246a268737a7 |
| C5 | modify | `spec/web/app.md` | c89dca9e63ef18441bdf77ef62b1e874d1ef30ab7f0e75d1b250dfbccff98143 |
| C6 | modify | `scripts/verify_responsibility_slice.py` | 35e6cd7a5c7fd5d0f79d3c76b5989eb072b1d0b04447e61a38a368f4fe2512d5 |
| C6 | modify | `tests/responsibility/evaluation_app.py` | d7d0820872a2157d7ecb8ac187e435e0de24efdc4e659c5eca392990ac8964d6 |
| C6 | modify | `web/playwright.config.ts` | 8c7274e1acdad0d854cfc42455e515fc517b9e3ed190fee134b99617900fe595 |
| C6 | create | `web/tests/e2e/companion.audit.ts` | absent at planning |
| C6 | create | `spec/egm/persistent-personal-agent/implementation/companion_interaction_results.md` | absent at planning |
| C5 | modify | `web/features/chat/components/ChatWorkspace.tsx` | db1ff70cb11173bf258460511979840c72cc5a5d8b74d274e9ff60439a202043 |
| C2 | modify | `spec/web/components-layout.md` | e681fa160c6751b1783cae785ff8f94d21fef502ccf3de633f3cb886b8cd2e44 |
| C3 | modify | `web/features/chat/transport/TurnRuntimeClient.ts` | a6617c729c250339b999e2c5cc3ffd51f184a8ea91e910158f6d3fa7a9bea8f9 |
| C3 | modify | `web/features/chat/transport/UnifiedTurnClient.ts` | 5c5e1d346592a1888c3704f507e91afdb87fa816e254d28fd9df604dc03ad5ed |
| C3 | modify | `web/tests/turn-runtime-client.test.ts` | 9018dec190c293b35ab576487046939c507aba0fc576835f5a600e6bff6bf9a1 |

### Appendix B. Inspected source landmarks and read-only dependencies

| Path | Source landmark |
| --- | --- |
| `web/app/(workspace)/layout.tsx` | WorkspaceRuntimeBoundary > ChatRuntimeProvider > ReadingProvider > AppShell |
| `web/app/(utility)/layout.tsx` | AppShell and CapabilityGate, no chat owner |
| `web/app/(settings)/layout.tsx` | CapabilityAccessProvider/CapabilityGate only |
| `web/components/access/CapabilityAccessContext.tsx` | DEFAULT_VALUE.has, refresh and isAdmin || loading |
| `web/features/chat/ChatStateAdapter.tsx` | sendMessage (2803), sendThroughRunner (2341), cancelStreamingTurn (3251), handleRunnerEvent/session and DONE (2025–2207), newSession (3660) |
| `web/features/chat/transport/TurnRuntimeClient.ts` | sendAwaitingAck, handleMessage, flushPending, sendNow |
| `web/features/chat/messages/ChatMessageList.tsx` | activePlayback/PlayAudioButton (1340–1485), buildVisiblePath (2105), freshlyCompletedIndex (2280) |
| `web/hooks/useVoiceRecorder.ts` | stop/onstop and unmount callback |
| `deeptutor/api/routers/auth.py` | _install_request_workspace; _learning_surface_for_path; auth_status |
| `deeptutor/api/routers/settings.py` | get_settings (923), get_llm_options (1715) |
| `deeptutor/services/config/model_catalog.py` | load (269), _read_existing_catalog (291), resolve_connections, get_active_profile (602), get_active_model (628) |
| `deeptutor/services/config/provider_runtime.py` | resolve_tts_runtime_config (1235), resolve_stt_runtime_config (1289) |
| `deeptutor/api/routers/voice.py` | route + upload bound, PCM conversion, 400/502/504 |
| `web/features/responsibilities/useAvailability.ts` | qualified.current(), owner/expiry invalidation; useLifecycle owns watchFeed |
| `scripts/verify_responsibility_slice.py` | fresh_home, environment, browser, contracts; source evolved during independent T7 review |

Additional source, research, fixture and regression identities below are read-only inputs. A listed regression test's bytes establish its identity, not that the test was run. Verify referenced files and refresh the runner's proof after independent Slice 1 reconciliation before execution.

| Read-only input | SHA-256 |
| --- | --- |
| `spec/README.md` | dcf1a90dfab7e800b219b320626a196150ab4e741f3b6c881b710cab74d12c92 |
| `web/app/(settings)/settings/layout.tsx` | 292a4bb4ead0a33ea3c75da6855fda1d94a19532627147b9d82292c4401bcc42 |
| `web/app/layout.tsx` | 955ee1803ba79021f4380f32971e99425e616367cf6861764221e730a7050d45 |
| `web/components/access/CapabilityAccessContext.tsx` | 96e8c8e0aa6cd7053ccbc499e9153aa5a01b60035436d2b7fe0a2c6799620446 |
| `web/components/workspaces/WorkspaceRuntimeBoundary.tsx` | 6ca0350c3961d814cc6eb9c239585f705f4874d84c99104d72d50f87fed1dfaf |
| `web/components/partners/PartnerAvatar.tsx` | 0790e9b8c2a3f4732ef558beb9c759eb9e24584bc2273cd93f9a2de4e6a7f3fd |
| `web/shared/ui/Dialog.tsx` | c7bd25c1baeecc41aa0ca5927b952fdb71ee973aec958aba5108c593b29ca272 |
| `web/lib/auth.ts` | e3de66c29a5240598e82c7fd976cb090a45ba992f2163d4f241389e8334d1561 |
| `web/hooks/useAuthStatus.ts` | 90d6fecbaf67571c831e1d06611262602e1cabd1fed8d270cbc61a92e4235b74 |
| `web/lib/recovery-principal.ts` | c0f9272f5886202ff7e59b8a68fd1bb6e0ec2b310b270f71dce134f7931edcb1 |
| `web/lib/workspace-scope.ts` | a4776e6a609e403e234a6f609e3ab22ddc46afb6f4f5dcfdd20569aa314953aa |
| `web/lib/llm-options.ts` | aac5b4700f4d2ccc3d7348379472bc25df80dcfdaec9b5e8715cc756bb106aa0 |
| `web/shared/api/client.ts` | 756fcbbded95e09d8bb03f4353573fa86a797685ee2a26182275517bf9bbbd07 |
| `web/features/chat/ChatRuntimeProvider.tsx` | 23d7bc309176ce9e598a8af0104c97d368f2d86c1fcad1f6fa5b24494e348a73 |
| `web/features/chat/controllers/buildStartTurnInput.ts` | 6f0a6d3d7bd06eaf311c11e854c9cb1b87309ed6f0ff1d4bb22d317766da6959 |
| `web/lib/voice-mime.ts` | c2ddb9ea7fcaea34ed664b6618aa581076347ceb06b3ef38a12d664109a1b9fe |
| `web/lib/message-branches.ts` | 906e4b127c28e0051b7326b13037daec9bae5cb257de290eeb312dc9c0d5daed |
| `web/lib/ask-user-state.ts` | 281928f8204d1040ad7b331d05ea32adf481112bdbf74eb8e9181c0b986698ed |
| `web/features/responsibilities/useAvailability.ts` | a22b9c0aa1d27819aa8d3566ec8fb731d2a7e5ce9b69ccf5d3c21fb93aec9453 |
| `web/features/responsibilities/useLifecycle.ts` | 3a2ab740a04e50012d1c17fe40af6253d5bdab1e6b907ab3d26ae9bc490635f4 |
| `web/features/responsibilities/model.ts` | 00727335ec8f294cbde51de42841bc11ddce043ebc92177462437f04b27ce4ac |
| `deeptutor/api/routers/auth.py` | 985d5a77731789bffb2197423086e6ec44807b56940df3ec986a997582327cc7 |
| `deeptutor/services/voice/__init__.py` | 520b6b7c17447109d4648d76f989a9f077e67774730c6b8979c44945f5b7181e |
| `deeptutor/services/config/provider_runtime.py` | 751004707bc01727fde66ae8acc2bc9d2b2897bb65117b82f95ee48a2ecb1f13 |
| `deeptutor/services/workspace/context.py` | 37fee0ad7aa315f33dc67114bdedd56ae48e95e94488e3209c35afb5d849f118 |
| `deeptutor/api/routers/unified_ws.py` | a6b7942358aebbf1b7314edb596c6fab9160545a1a701d9ccb50556fcd3ce557 |
| `deeptutor/app/container.py` | 3a409c4cf0b9edbc6e5038ce08822d3265b869c5890b384ec4e7a5c403877753 |
| `deeptutor/app/service.py` | 1bba3ad58e625056ce06bb562a0b86feeeecda0036ff406b324c25f25443f9d6 |
| `web/package.json` | 186febbdee54a14e310b924f7a94bd589b8eb8b0499037311668d6b467f7232e |
| `web/contracts/schema/turn-protocol.json` | ec6e85e64bb1c8d95da033b842c03ef370639433f3fec845d7c589f246b77e02 |
| `web/contracts/generated/turn-protocol.ts` | b88e141e6d56681679ec56364e311039f67e8844b907b59280b5d7f285267a45 |
| `spec/egm/persistent-personal-agent/implementation/slice_01_lifecycle_plan.md` | 65139ee2119a6955f9379e548dd54d8b79b756ddccb71648fea263dd4841bf8d |
| `spec/egm/persistent-personal-agent/research/2026-11-12/avatar-delivery-choice.md` | 10a35007d0f7ce0ab6ff3f0040858a8c9f39c5bcf1cb9412deb45cb8f9a9ddc4 |
| `spec/egm/persistent-personal-agent/research/2026-11-12/avatar-voice-openmuse.md` | f8cec5d8cab0e46ec3b1b1317f2414bc6aa2f78b724d40e3f8e9d37e82b97cb1 |
| `spec/egm/persistent-personal-agent/research/2026-11-12/avatar-voice-evidence.json` | aeeca00ef33ca5d164d4e2c3007206e5ba12696420e5a5f9f6ed237076882410 |
| `spec/egm/persistent-personal-agent/research/2026-11-12/backend-reference-delta.md` | 070c8e2f848119a20af23645054e47711a3a0e771c7e4520a604d5e11d600af3 |
| `spec/egm/persistent-personal-agent/research/2026-11-12/backend-reference-evidence.json` | c1c0482d981f2687e9da49a5ce2d5cee1fd41998d80ad63ff92ab728e06daa4d |
| `web/lib/random-uuid.ts` | 9731b9c16a5d8cad5c1a58e56aa83d1c8fec617679e2004507511ea723baca3f |
| `web/lib/workspaces-api.ts` | 11e3ce7d2fc078cc379115724c3ee200f7080f02897522d4dddf48249b7b0b9b |
| `web/components/chat/home/ChatComposer.tsx` | 1bb811e7e8dba3448458be21fec17021d3d76404baca9241992791b33a8c740b |
| `web/features/chat/controllers/useChatRouteSession.ts` | 457c66b0815fb28adc9fa4924b029ebdbbaebe575712eb3889ba0e91221c3311 |
| `web/components/access/RequireCapability.tsx` | ee9035286273f188dbb1221f36ba6a9f458aebeb3d734d4ba0d3094b3c419941 |
| `web/shared/ui/InlineAlert.tsx` | 0d8f6d4d1d372543d888dc043cdf8ab89dec1d57cc477ce3479319bba81a283a |
| `web/hooks/useVoiceAutoplay.ts` | bd8d0765d93b4d61c47f1e5a890e2c196664eac6bf66c80b7089079735cc0f82 |
| `web/features/responsibilities/api.ts` | 9887c45b094ca5e061ad120d876e820c7c7b90ffbbcc7a08bf6de8c9e330ad91 |
| `tests/app/test_turn_application_service.py` | de99877b5c05c3b0c241e61a56e13a9880e0576973f5af3557eb6c271a7febfc |
| `tests/api/test_unified_ws_turn_runtime.py` | 7c0c7f0fc053c0de65e65a172fc98c52db01b6efa2cbabf39f9dc6c224f93126 |
| `web/tests/chat-read-aloud-playback.spec.tsx` | 0a36c0c5410fddaa3587540c196d906e56b73550ca8dfd06d7917e2b5c692fc3 |
| `web/tests/chat-workspace-binding.spec.tsx` | 7f8c2d08e0e40d0fbe4fca80ce884a6c1cbe5696c7965ab8dce4cf9e06fc7cc6 |
| `tests/multi_user/test_learning_surface_map.py` | 721a94f997436af0e4ed0c535d0d6eb7083aa5e982e4a8cbc3ceb59a4f1aba80 |
| `web/tests/learner-navigation.spec.tsx` | 9f78a26247509f08c2548f40c8b807ae12b22be2fdf27d1ced87169273406f87 |
| `web/tests/sidebar-defaults.spec.tsx` | df69d6af66b3a627d828fdbcb20faf161742654e443b044ec9dac6051821a89f |
| `web/tests/voice-settings.spec.tsx` | 4d2316f808f791e3bc5a7a705af154d7b5844f9b6f9ee2ffcba581fccdee6973 |
| `web/tests/partner-chat-continuity.spec.tsx` | 4d1f20f9ddb4e6fcaa22531446602b6ee541986b28cc22f905841307e9db1ec1 |
| `web/tests/partner-continuity.spec.tsx` | 8ccdd13139ee1ed70248cd45a2e8143d1ac2ce29e6d9a29dd1acb39b90169ac3 |
| `web/tests/task-board.spec.tsx` | a0c50e43cfce75eda3dd891f1660398b34441cce1fc8e9204d817f79e08ef5ec |
| `web/tests/responsibility-api.spec.ts` | c316a32fa63c32f62b611ba3d7120a4fa7bb8e42c0f4368a00cbba7b37edbadb |
| `web/tests/responsibility-sync.spec.tsx` | a15b140b5a20c39d5ef01645b0b879a9881970b8247058e6e8fe98c61628ab4c |
| `web/tests/responsibilities-page.spec.tsx` | 7029492f9a9bb6ce380329fa5cc8f5400ce6531d8cbec07a4180ea0be9be9b36 |
| `web/tests/partner-chat-stop.test.ts` | af205ef28937ab4b55a75348ec9d2cd9aea38951147b87bc2b77e0cd97f9066e |
| `web/tests/voice-mime.test.ts` | 6552b0467baad014d201a4d919875bc77d4b815b7de941f46cde97f15ee0b549 |
| `tests/api/test_unified_ws_workspace_binding.py` | 77124056aaee0995898dd507e8e389770aee55001da91d1a1f323f7c47bd6eae |
| `tests/api/test_unified_ws_protocol.py` | bf59a420011a1913bb16ea621e1a70464df75deefa92699c22f1e89da9f3582c |
| `tests/services/test_voice.py` | 5d379ebad994bc1ec91f1831d550e2da21d72c7519ae2ef3ee7dddb2d03bd973 |
| `scripts/export_frontend_contracts.py` | 94ca05a7311815262ea2146615fc34963063fc9782548ef95db67d54c3e9661a |
| `web/scripts/generate-contracts.mjs` | 145e3086ce3a855101b30fac301f240ba35b6438356aa07ca499a49ad89afb25 |
| `deeptutor/runtime/turn_engine.py` | 727037834dd040a3bfdfea0118d4f431f99b2517d5cc6f66cdc581c571339c9f |
| `AGENTS.md` | 0da27c1d67cc0f2722ad697e9be0552c3c95c8a5394570b436571f9facaf09b2 |
| `AGENT.md` | b242ef14df3291150a7a0e2f0e2766aacf358a79b6ad826990a052cd8f60ae0e |

**Static review.** Responsibilities chapter C5 only consumes qualified availability and a scoped link; no added EventSource, scheduler or command. Every desired effect maps to an explicit action in C3–C5. C6 names the independent qualification limits. The proposed new methods are local APIs; no provider or turn-v2 protocol extension is specified. Compare JSON manifest paths against this table and against the actual future diff. After any material change update the candidate and review its changed scope before implementation.

**Concurrent-input check.** The independent T7 workstream edited the acceptance runner during drafting. Appendix A is a sampled working-copy inventory. At the final static recheck the two independently owned inputs measured `scripts/verify_responsibility_slice.py` = `3e93687027a84d4465a692cb77b29b3e172a523e8805bbf2be2d0614d93fdb52`, `tests/responsibility/evaluation_app.py` = `d7d0820872a2157d7ecb8ac187e435e0de24efdc4e659c5eca392990ac8964d6`. C6 must rebase its opt-in extension onto the reviewed runner/evaluation app and preserve their original gates. This is not a hash mismatch in the companion artifacts.

### Appendix C. Why the inventory has 47 paths

| Group | Count | Reason |
| --- | ---: | --- |
| Backend source | 5 | Two existing route modules, a read-only catalog method, existing current-user grant projection and one small shared voice-selection helper. The optional query is needed because settings hides the catalog for ordinary users and the management-route middleware ignores the content workspace. Native voice POSTs check the same selection to close the read/send race. |
| Frontend source | 14 | Three genuinely different route layouts and AppShell; three companion files for access, launcher/handoff and actual conversation; native adapter and chat route readiness; two underlying native transport files for final-write fencing; existing message list; recorder and shared speaker. No independent store, socket, root provider or UI system. |
| Locale catalogs | 6 | Every supported language receives the same controls, status, errors and accessible names. |
| Generated HTTP contracts | 2 | OpenAPI JSON and derived TS represent the two existing voice operations and one optional model-options query. No authored/generated turn changes. |
| Verification | 12 | Scoped backend regressions, access/turn/media/conversation components, queue/topology compatibility, actual desktop/mobile test and extensions to the existing runner/config/fixture. No parallel browser harness. |
| Contracts and results | 8 | Seven scoped package descriptions plus a future separate companion execution record. No existing AVEN approval, plan, results or receipt is amended. |

The existing GET without companion_workspace keeps its shape. With the query it returns current grant-filtered active/options plus principal/requestedWorkspace/workspace/writable/chatAllowed/learningRestricted/stt/tts in companion. The two POSTs each accept only the optional X-DeepTutor-Voice-Selection header in addition to their present inputs and preserve existing outputs. These declarations add no new operation/route. The browser access layer decodes the response because the existing GET is untyped in OpenAPI; introducing the projection does not type or constrain the legacy response. The sole added HTTP failure contract is a guarded stale-target 409 in addition to existing policy/transport failures. Declare this opt-in 409 in FastAPI route response metadata and the HTTP exports. No new chat or responsibility wire message. The adapter's local submit/cancel dispositions, transient binding/route registration and conditional transport methods are consumed by C5. Optional guarded sendAwaitingAck applies only to the existing cancel envelope. Its ACK and all v2 events keep their existing wire shape.

**Source-time bound.** Initial inventory sampling and final comparison are separate observations during the November 12 planning session. At 2026-11-12T14:09:15Z, current runner SHA-256 was `3e93687027a84d4465a692cb77b29b3e172a523e8805bbf2be2d0614d93fdb52`, current evaluation app SHA-256 was `d7d0820872a2157d7ecb8ac187e435e0de24efdc4e659c5eca392990ac8964d6`. Public parser currently declares model, storage, http, contracts and browser phases plus --qualified-python and --check. C6's companion-browser is explicitly a future extension. Re-read the parser and reviewed T7 fixture before implementing that task. These are local file checks only.
