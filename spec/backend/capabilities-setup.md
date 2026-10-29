# Setup assistant extension

## Overview

A loop extension contributes setup inspection, allowlisted settings application, credential requests and bounded setup jobs. Access/binding/apply/job modules separate policy from execution.

## Key files

Every eligible source/resource file in this boundary is listed below; nested prompt and skill assets are intentionally retained.

| File | Role |
| --- | --- |
| [deeptutor/capabilities/setup/__init__.py](../../deeptutor/capabilities/setup/__init__.py) | Setup loop capability — DeepTutor inspecting and changing its own configuration. |
| [deeptutor/capabilities/setup/access.py](../../deeptutor/capabilities/setup/access.py) | Who may let the setup agent change what. |
| [deeptutor/capabilities/setup/apply.py](../../deeptutor/capabilities/setup/apply.py) | Commit one configuration change, or refuse to. |
| [deeptutor/capabilities/setup/binding.py](../../deeptutor/capabilities/setup/binding.py) | Decide whether a turn is a setup turn, and what is missing from the install. |
| [deeptutor/capabilities/setup/capability.py](../../deeptutor/capabilities/setup/capability.py) | Setup loop capability — DeepTutor configuring its own install. |
| [deeptutor/capabilities/setup/jobs.py](../../deeptutor/capabilities/setup/jobs.py) | Long-running setup work: installing a parsing engine, fetching its weights. |
| [deeptutor/capabilities/setup/prompts/en/system.md](../../deeptutor/capabilities/setup/prompts/en/system.md) | Localized prompt or instruction resource. |
| [deeptutor/capabilities/setup/prompts/zh/system.md](../../deeptutor/capabilities/setup/prompts/zh/system.md) | Localized prompt or instruction resource. |
| [deeptutor/capabilities/setup/tools.py](../../deeptutor/capabilities/setup/tools.py) | The four tools through which DeepTutor configures itself. |

## Interface

- `class AccessDecision()` [deeptutor/capabilities/setup/access.py:AccessDecision] — Whether a write may proceed, and what to tell the model when it may not. ``reason`` is written for the model to relay to the user, so it names the human remedy ("ask an administrator") rather than the internal rule.
- `can_write(scope: Scope) -> AccessDecision` [deeptutor/capabilities/setup/access.py:can_write] — Decide whether the current turn may write a row of the given scope.
- `writable_scopes() -> tuple[Scope, ...]` [deeptutor/capabilities/setup/access.py:writable_scopes] — Scopes the current turn may write — used to describe the surface up front.
- `class SideEffect()` [deeptutor/capabilities/setup/apply.py:SideEffect] — Another setting that moved as a consequence of the one that was written.
- `class ApplyOutcome()` [deeptutor/capabilities/setup/apply.py:ApplyOutcome] — Result of one apply attempt, shaped for both the model and the UI.
- `async apply_setting(key: str, value: str) -> ApplyOutcome` [deeptutor/capabilities/setup/apply.py:apply_setting] — Validate, probe and commit ``value`` for the row named ``key``.
- `class SetupGap()` [deeptutor/capabilities/setup/binding.py:SetupGap] — One thing the install cannot currently do, and the row that fixes it.
- `setup_gaps() -> tuple[SetupGap, ...]` [deeptutor/capabilities/setup/binding.py:setup_gaps] — Capabilities the current configuration cannot deliver. Failures are swallowed: a gap report is advisory, and a settings file that cannot be read should not take down the turn that was going to help fix it.
- `cached_gaps(context: UnifiedContext) -> tuple[SetupGap, ...]` [deeptutor/capabilities/setup/binding.py:cached_gaps].
- `message_signals_setup(message: str) -> bool` [deeptutor/capabilities/setup/binding.py:message_signals_setup].
- `mark_intro_shown() -> None` [deeptutor/capabilities/setup/binding.py:mark_intro_shown] — Record that the first-run offer has been made, so it is not repeated.
- `setup_activation(context: UnifiedContext) -> str` [deeptutor/capabilities/setup/binding.py:setup_activation] — Why this turn is a setup turn: ``explicit`` / ``intent`` / ``intro`` / ``""``. The reason is carried, not just the boolean, because the three cases are not interchangeable. Only ``intro`` may spend the once-ever first-run offer: an earlier version marked it spent from ``system_block``, which mean...
- `is_setup_turn(context: UnifiedContext) -> bool` [deeptutor/capabilities/setup/binding.py:is_setup_turn] — Whether the setup capability takes part in this turn.
- `class SetupCapability()` [deeptutor/capabilities/setup/capability.py:SetupCapability] — Turn-scoped ability to inspect and change DeepTutor's own configuration.
- `is_active(self, context: UnifiedContext) -> bool` [deeptutor/capabilities/setup/capability.py:SetupCapability.is_active].
- `augment_kwargs(self, tool_name: str, kwargs: dict[str, Any], context: UnifiedContext) -> dict[str, Any]` [deeptutor/capabilities/setup/capability.py:SetupCapability.augment_kwargs].
- `class JobOutcome()` [deeptutor/capabilities/setup/jobs.py:JobOutcome].
- `available_jobs() -> list[dict[str, Any]]` [deeptutor/capabilities/setup/jobs.py:available_jobs] — Describe every setup job that could be started right now. Availability is computed from the engine registry, so an engine that is already installed does not offer an install, and an engine with no downloader does not offer a download.
- `async run_job(action: str, engine: str, *, on_line: Callable[[str], Awaitable[None]] | None=None) -> JobOutcome` [deeptutor/capabilities/setup/jobs.py:run_job] — Start a setup job and follow its log until it ends. ``on_line`` receives each new log line as it appears so the caller can relay it live. Returns once the job reaches a terminal state, or once the follow budget runs out — in which case ``still_running`` is True and the job continues in the backgr...
- `class InspectSetupTool(BaseTool)` [deeptutor/capabilities/setup/tools.py:InspectSetupTool] — Report what the install is configured to do, and what it cannot.
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/capabilities/setup/tools.py:InspectSetupTool.execute].
- `class ApplySettingTool(BaseTool)` [deeptutor/capabilities/setup/tools.py:ApplySettingTool] — Commit one setting after validating and probing it.
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/capabilities/setup/tools.py:ApplySettingTool.execute].
- `class RequestCredentialTool(BaseTool)` [deeptutor/capabilities/setup/tools.py:RequestCredentialTool] — Hand a credential-entering step back to the user's own settings page.
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/capabilities/setup/tools.py:RequestCredentialTool.execute].
- `class RunSetupJobTool(BaseTool)` [deeptutor/capabilities/setup/tools.py:RunSetupJobTool] — Install a parsing engine or download its model weights.
- `async execute(self, **kwargs: Any) -> ToolResult` [deeptutor/capabilities/setup/tools.py:RunSetupJobTool.execute].

### Loop-extension binding

Registry name `setup`; [deeptutor/capabilities/setup/capability.py:SetupCapability]. Activation is implemented by [deeptutor/capabilities/setup/capability.py:SetupCapability.is_active]. Return expressions in that implementation: `is_setup_turn(context)`.

Owned tool surface: `inspect_setup`, `apply_setting`, `request_credential`, `run_setup_job`. The loop extension has no independent stage/result lifecycle; it participates in its host’s stream and final result unless its hooks explicitly publish a structured output.

## Depends on / used by

Direct absolute imports outside this boundary (relative imports remain within the owning package):

- `deeptutor.capabilities.protocol`: `deeptutor.capabilities.protocol`. Import evidence: [deeptutor/capabilities/setup/capability.py](../../deeptutor/capabilities/setup/capability.py).
- `deeptutor.core.context`: `deeptutor.core.context`. Import evidence: [deeptutor/capabilities/setup/binding.py](../../deeptutor/capabilities/setup/binding.py).
- `deeptutor.core.tool_protocol`: `deeptutor.core.tool_protocol`. Import evidence: [deeptutor/capabilities/setup/tools.py](../../deeptutor/capabilities/setup/tools.py).
- `deeptutor.multi_user.context`: `deeptutor.multi_user.context`. Import evidence: [deeptutor/capabilities/setup/access.py](../../deeptutor/capabilities/setup/access.py).
- `deeptutor.services.config`: `deeptutor.services.config.settings_spec`, `deeptutor.services.config.runtime_settings`. Import evidence: [deeptutor/capabilities/setup/access.py](../../deeptutor/capabilities/setup/access.py).
- `deeptutor.services.parsing`: `deeptutor.services.parsing.engines._install`, `deeptutor.services.parsing.engines.factory`, `deeptutor.services.parsing.engines.mineru.models`. Import evidence: [deeptutor/capabilities/setup/jobs.py](../../deeptutor/capabilities/setup/jobs.py).
- `deeptutor.services.partners`: `deeptutor.services.partners.scope`. Import evidence: [deeptutor/capabilities/setup/access.py](../../deeptutor/capabilities/setup/access.py).
- `deeptutor.services.prompt`: `deeptutor.services.prompt.lookup`. Import evidence: [deeptutor/capabilities/setup/capability.py](../../deeptutor/capabilities/setup/capability.py).
- `deeptutor.services.settings`: `deeptutor.services.settings.interface_settings`. Import evidence: [deeptutor/capabilities/setup/binding.py](../../deeptutor/capabilities/setup/binding.py).

Consumers enter through the exported definitions/resource loaders described above; API/CLI/service consumers are cross-boundary owners in the area indexes.

## Invariants

- Credential requests use the dedicated interaction path; model-visible configuration changes pass explicit apply/access allowlists. SetupCapability.augment_kwargs intentionally injects nothing: tools address settings by key and resolve the caller’s identity themselves. [deeptutor/capabilities/setup/capability.py:SetupCapability.augment_kwargs]

## Side Effects

- Inspects configuration; applies permitted settings, requests user-supplied credentials and runs the supported setup jobs. It can cause provider/network/installation effects through those jobs.

## Verification

Static verification: the owned file inventory and cited local definitions were extracted from the current source with standard-library AST parsing; no application imports, credentials/runtime data reads, or application tests were performed. Source selectors and relative links are checked separately from behavioral runtime coverage.

For a later configured application verification run, use the repository runner `python -m pytest` from the repository root (`pyproject.toml` owns runner configuration). A source-only review can repeat `rg -n "class |def " deeptutor/capabilities/setup`. These commands are documented, not executed here.
