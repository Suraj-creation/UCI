# Audio Overview

## Overview

A registered four-stage pipeline retrieves grounded KB content, writes a two-voice script, generates voice segments and publishes audio/transcript workspace artifacts.

## Key files

Every eligible source/resource file in this boundary is listed below; nested prompt and skill assets are intentionally retained.

| File | Role |
| --- | --- |
| [deeptutor/capabilities/audio_overview/capability.py](../../deeptutor/capabilities/audio_overview/capability.py) | KB Audio Overview capability. |
| [deeptutor/capabilities/audio_overview/pipeline.py](../../deeptutor/capabilities/audio_overview/pipeline.py) | Grounded two-voice audio overview generation pipeline. |
| [deeptutor/capabilities/audio_overview/request_config.py](../../deeptutor/capabilities/audio_overview/request_config.py) | Validated request config for the KB audio overview capability. |

## Interface

- `class AudioOverviewCapability(TurnCapability)` [deeptutor/capabilities/audio_overview/capability.py:AudioOverviewCapability].
- `async run(self, context: UnifiedContext, protocol_stream: StreamBusProtocol) -> None` [deeptutor/capabilities/audio_overview/capability.py:AudioOverviewCapability.run].
- `class AudioOverviewError(ValueError)` [deeptutor/capabilities/audio_overview/pipeline.py:AudioOverviewError] — A user-readable failure in one of the deterministic pipeline gates.
- `class ScriptSegment(BaseModel)` [deeptutor/capabilities/audio_overview/pipeline.py:ScriptSegment].
- `class AudioOverviewScript(BaseModel)` [deeptutor/capabilities/audio_overview/pipeline.py:AudioOverviewScript].
- `class SourceCitation()` [deeptutor/capabilities/audio_overview/pipeline.py:SourceCitation].
- `class RetrievedContext()` [deeptutor/capabilities/audio_overview/pipeline.py:RetrievedContext].
- `class AudioOverviewArtifacts()` [deeptutor/capabilities/audio_overview/pipeline.py:AudioOverviewArtifacts].
- `parse_script(raw_response: str, citation_ids: set[str]) -> AudioOverviewScript` [deeptutor/capabilities/audio_overview/pipeline.py:parse_script] — Parse and strictly validate the LLM script without repairing citations.
- `normalize_rag_result(result: Mapping[str, Any]) -> RetrievedContext` [deeptutor/capabilities/audio_overview/pipeline.py:normalize_rag_result].
- `class AudioOverviewPipeline()` [deeptutor/capabilities/audio_overview/pipeline.py:AudioOverviewPipeline] — Generate and publish one bounded, KB-grounded overview artifact set.
- `async publish(self, *, turn_id: str, script: AudioOverviewScript, context: RetrievedContext, request_config: AudioOverviewRequestConfig) -> AudioOverviewArtifacts` [deeptutor/capabilities/audio_overview/pipeline.py:AudioOverviewPipeline.publish].
- `class AudioOverviewRequestConfig(BaseModel)` [deeptutor/capabilities/audio_overview/request_config.py:AudioOverviewRequestConfig].

### Registered turn contract

Name `audio_overview`; aliases `audio-overview`, `overview`; declared stages `retrieving` → `script_writing` → `voice_generation` → `publishing`. Concrete implementation [deeptutor/capabilities/audio_overview/capability.py:AudioOverviewCapability].

Declared tools: `rag`. These are manifest metadata; actual mounting uses shared composition and active extensions.

Result shapes, payload-versus-event nesting, actual stage discrepancies and DONE ownership are specified in [capability registration and envelopes](capabilities-shared.md).

## Depends on / used by

Direct absolute imports outside this boundary (relative imports remain within the owning package):

- `deeptutor.agents._shared`: `deeptutor.agents._shared.capability_result`. Import evidence: [deeptutor/capabilities/audio_overview/capability.py](../../deeptutor/capabilities/audio_overview/capability.py).
- `deeptutor.core.capability_protocol`: `deeptutor.core.capability_protocol`. Import evidence: [deeptutor/capabilities/audio_overview/capability.py](../../deeptutor/capabilities/audio_overview/capability.py).
- `deeptutor.core.context`: `deeptutor.core.context`. Import evidence: [deeptutor/capabilities/audio_overview/capability.py](../../deeptutor/capabilities/audio_overview/capability.py).
- `deeptutor.i18n`: `deeptutor.i18n`. Import evidence: [deeptutor/capabilities/audio_overview/capability.py](../../deeptutor/capabilities/audio_overview/capability.py).
- `deeptutor.runtime.request_contracts`: `deeptutor.runtime.request_contracts`. Import evidence: [deeptutor/capabilities/audio_overview/capability.py](../../deeptutor/capabilities/audio_overview/capability.py).
- `deeptutor.runtime.stream_bus`: `deeptutor.runtime.stream_bus`. Import evidence: [deeptutor/capabilities/audio_overview/capability.py](../../deeptutor/capabilities/audio_overview/capability.py).
- `deeptutor.services.config`: `deeptutor.services.config.provider_runtime`. Import evidence: [deeptutor/capabilities/audio_overview/pipeline.py](../../deeptutor/capabilities/audio_overview/pipeline.py).
- `deeptutor.services.llm`: `deeptutor.services.llm`, `deeptutor.services.llm.config`. Import evidence: [deeptutor/capabilities/audio_overview/pipeline.py](../../deeptutor/capabilities/audio_overview/pipeline.py).
- `deeptutor.services.prompt`: `deeptutor.services.prompt`. Import evidence: [deeptutor/capabilities/audio_overview/capability.py](../../deeptutor/capabilities/audio_overview/capability.py).
- `deeptutor.services.voice`: `deeptutor.services.voice`, `deeptutor.services.voice.options`, `deeptutor.services.voice.audio`. Import evidence: [deeptutor/capabilities/audio_overview/pipeline.py](../../deeptutor/capabilities/audio_overview/pipeline.py).
- `deeptutor.services.workspace`: `deeptutor.services.workspace`. Import evidence: [deeptutor/capabilities/audio_overview/pipeline.py](../../deeptutor/capabilities/audio_overview/pipeline.py).
- `deeptutor.tools.rag_tool`: `deeptutor.tools.rag_tool`. Import evidence: [deeptutor/capabilities/audio_overview/pipeline.py](../../deeptutor/capabilities/audio_overview/pipeline.py).
- `deeptutor.utils.json_parser`: `deeptutor.utils.json_parser`. Import evidence: [deeptutor/capabilities/audio_overview/pipeline.py](../../deeptutor/capabilities/audio_overview/pipeline.py).

Observed direct importing consumers in the analyzed platform/domain scope: [deeptutor/runtime/request_contracts.py](../../deeptutor/runtime/request_contracts.py).

## Invariants

- Requires a selected KB (uses the first one) and writable runtime output workspace before generation. It emits citations and workspace item sources.

## Side Effects

- Calls retrieval/model/voice services and writes audio/transcript artifacts. Its result contains response, title, kb_name, selected_kbs, citations, segments, audio_path, transcript_path and workspace_items.

## Verification

Static verification: the owned file inventory and cited local definitions were extracted from the current source with standard-library AST parsing; no application imports, credentials/runtime data reads, or application tests were performed. Source selectors and relative links are checked separately from behavioral runtime coverage.

For a later configured application verification run, use the repository runner `python -m pytest` from the repository root (`pyproject.toml` owns runner configuration). A source-only review can repeat `rg -n "class |def " deeptutor/capabilities/audio_overview`. These commands are documented, not executed here.
