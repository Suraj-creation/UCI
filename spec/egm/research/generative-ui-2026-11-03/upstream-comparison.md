# Upstream approaches, evidence, and compatibility

All revisions below are inspection snapshots, not recommended upgrade ranges. No packages or example applications were installed or executed. Compatibility statements based on manifests are weaker than a compiled integration test.

## OpenUI: useful as a layer, not a required application

Inspected commit: [`9f01894faedefe9dc1ea6a04d60a174255fcff34`](https://github.com/thesysdev/openui/tree/9f01894faedefe9dc1ea6a04d60a174255fcff34).

### Language, parsing, rendering, and recovery

[The normative language specification](https://github.com/thesysdev/openui/blob/9f01894faedefe9dc1ea6a04d60a174255fcff34/spec/language.md) defines a small expression language with named statements, positional component calls, references, arrays, objects, state bindings, registered functions, and actions. A `root` statement supplies the entry. Composition is a component tree, not arbitrary JSX or browser JavaScript.

For example, a host-defined library could admit a program shaped like `root = LearningCompare(...)`. This notation is illustrative: the schema and positional argument order would come from DeepTutor's library, not from a built-in learning component.

The [parser](https://github.com/thesysdev/openui/blob/9f01894faedefe9dc1ea6a04d60a174255fcff34/packages/lang-core/src/parser/parser.ts), [statement splitter](https://github.com/thesysdev/openui/blob/9f01894faedefe9dc1ea6a04d60a174255fcff34/packages/lang-core/src/parser/statements.ts), and materializer support incomplete output. The splitter temporarily closes unclosed strings and delimiters; completed statements and the current tail have different treatment. Unresolved references and validation errors are reported separately. Some malformed syntax is skipped. Completion therefore must come from the host's stream lifecycle, not from the fact that a provisional tree can render.

The [React Renderer](https://github.com/thesysdev/openui/blob/9f01894faedefe9dc1ea6a04d60a174255fcff34/packages/react-lang/src/Renderer.tsx) accepts a response string, a library, streaming state, callbacks, and optional initial state. It recursively dispatches only registered components. Unknown renderers return no node; an element error boundary can preserve its last successful children. This is useful for continuity, but DeepTutor would still need a visible final failure state and complete textual alternative so an omitted node does not silently remove part of the answer.

The renderer accepts raw language separately from OpenUI's stored-message markers. [message.ts](https://github.com/thesysdev/openui/blob/9f01894faedefe9dc1ea6a04d60a174255fcff34/packages/lang-core/src/message.ts) parses and builds those optional markers and context. DeepTutor does not need to replace its message format with them: a UI part can carry the renderer input inside an existing turn event.

### Schemas and prompts

[defineComponent/createLibrary](https://github.com/thesysdev/openui/blob/9f01894faedefe9dc1ea6a04d60a174255fcff34/packages/lang-core/src/library.ts) bind a name, description, schema, and renderer. Libraries expose prompt and JSON Schema generation, groups, root constraints, and optional functions/actions. The schema implementation uses Zod's v4 surface, including the v4 subpath available in supported newer Zod releases. [Prompt generation](https://github.com/thesysdev/openui/blob/9f01894faedefe9dc1ea6a04d60a174255fcff34/packages/lang-core/src/parser/prompt.ts) supports inline use and switches for bindings and tools. This directly addresses keeping the advertised catalog aligned with component definitions.

However, [validation.ts](https://github.com/thesysdev/openui/blob/9f01894faedefe9dc1ea6a04d60a174255fcff34/packages/lang-core/src/parser/validation.ts) and the [validation tests](https://github.com/thesysdev/openui/blob/9f01894faedefe9dc1ea6a04d60a174255fcff34/packages/lang-core/src/parser/__tests__/materialize.validation.test.ts) show recovery and deliberately unchecked schema cases. Some missing or invalid arguments default, prune, or suppress a component. This is not equivalent to enforcing every application constraint, unknown-property rule, provenance rule, or action permission. Validate DeepTutor payloads independently before accepting a settled UI or action.

### State, actions, and execution boundary

[useOpenUIState](https://github.com/thesysdev/openui/blob/9f01894faedefe9dc1ea6a04d60a174255fcff34/packages/react-lang/src/hooks/useOpenUIState.ts) maintains reactive/form state and reports changes. An embedding host decides what to save and hydrate. State restoration is not a durable DeepTutor learning record by itself.

OpenUI also supports `Query`, `Mutation`, and action plans. Queries can run after generation completes; mutations run through an explicit action. The renderer can receive a function map or an MCP-like tool provider. The inspected parser/runtime interprets its AST; the bounded source search found no `eval()` or `new Function` in lang-core/react-lang. Host-registered components and functions still execute trusted JavaScript, and host-provided tools still perform real operations.

For a future DeepTutor composition trial, provide **no toolProvider**, reject query/mutation statements and unapproved actions in the accepted subset, allow only pure registered helpers, and route any permitted host action through DeepTutor's authorization. Prompt switches are guidance, not enforcement. In particular, restored source must not start network queries or invoke tools merely because a component mounted.

### Package-by-package usefulness

Versions and peer windows were checked against source manifests, workspace catalog, and public npm metadata on 2026-11-03.

| Package | Observed version and fit | DeepTutor use |
| --- | --- | --- |
| `@openuidev/lang-core` | `1.0.2`; framework-independent parser, library/schema/prompt facilities, AST runtime; Zod `^3.25.0 \|\| ^4.0.0`; MCP SDK peer optional. | Useful if adopting the language. Python agents need an exported catalog/prompt artifact or another explicit build boundary; TypeScript prompt generation does not run natively in the Python loop. |
| `@openuidev/react-lang` | `1.0.2`; broad React peer, optional DOM/native/MCP peers; depends on lang-core, devtools, and observability. | The most relevant rendering adapter. React 19 and current TypeScript show no declared major-version conflict, but Next client boundary, output bundle, and strict type compatibility remain untested. |
| `@openuidev/react-ui` | `0.18.1`; React `^18.3.1 \|\| ^19.0.0`, DOM `^18.0.0 \|\| ^19.0.0`, Zustand `^4.5.5`, compatible headless/lang peers; many Radix, table, chart, and markdown dependencies. | Optional prebuilt UI. It carries styling and chat-oriented dependencies that DeepTutor does not need for its native renderer. Reuse selected patterns only after dependency and accessibility review. |
| `@openuidev/react-headless` | `0.18.1`; React 18/19 and Zustand 4 peers; optional AI SDK 6/7 peer; AG-UI dependency. | Provides chat/thread state, storage adapters, and stream processing. Its job overlaps DeepTutor's existing ownership. Not recommended for the proposed integration. |

The OpenUI workspace uses TypeScript `^5.9.3`, matching DeepTutor's resolved compiler version. No actual package resolution, bundling, or compiled integration was attempted. If adopted, declare direct dependencies deliberately; do not depend on the accidental presence of transitive Zod.

The [headless message-format abstraction](https://github.com/thesysdev/openui/blob/9f01894faedefe9dc1ea6a04d60a174255fcff34/packages/react-headless/src/types/messageFormat.ts) converts API/storage messages to and from AG-UI messages. Its [stream processor](https://github.com/thesysdev/openui/blob/9f01894faedefe9dc1ea6a04d60a174255fcff34/packages/react-headless/src/stream/processStreamedMessage.ts) owns assistant segmentation and updates. These adapters are not a reason to adopt its separate store: DeepTutor can feed its existing UI-part content directly to react-lang.

No token-efficiency or speed claim was reproduced. A meaningful comparison requires the same native catalog, learning tasks, models, quality threshold, prompt overhead, retries, and time-to-usable UI. String length is not a substitute for model token usage, and neither establishes learning value.

## CopilotKit: patterns versus runtime adoption

The supplied [generative-ui repository](https://github.com/CopilotKit/generative-ui/tree/12aa81e3deeb9c6c15c7863b67a3f8f63144e383) contains the guide and assets rather than the runnable implementations. It points to the main monorepo. Inspected the [current playground](https://github.com/CopilotKit/CopilotKit/tree/085dfe3fc005db219743548733e7811ae5f0794f/examples/showcases/generative-ui-playground), integration examples, and relevant package source at `085dfe3fc005db219743548733e7811ae5f0794f`; also inspected the separate OpenGenerativeUI showcase.

### A. Controlled tool-driven UI

The [playground provider](https://github.com/CopilotKit/CopilotKit/blob/085dfe3fc005db219743548733e7811ae5f0794f/examples/showcases/generative-ui-playground/src/app/components/CopilotContextProvider.tsx) registers typed tools with handlers, loading/completion rendering, and a human-in-the-loop example. Weather and stock data there are mocked: those examples do not prove production data access or authorization.

The current [useComponent implementation](https://github.com/CopilotKit/CopilotKit/blob/085dfe3fc005db219743548733e7811ae5f0794f/packages/react-core/src/v2/hooks/use-component.tsx) wraps `useFrontendTool`, adds a model-facing description, and spreads arguments into a component. It accepts Standard Schema-compatible definitions in this source revision. [The hook registration](https://github.com/CopilotKit/CopilotKit/blob/085dfe3fc005db219743548733e7811ae5f0794f/packages/react-core/src/v2/hooks/use-frontend-tool.tsx) requires CopilotKit context, handles duplicate names, removes tools at unmount, and retains history renderers.

[The hook documentation](https://docs.copilotkit.ai/reference/hooks/useComponent) explicitly warns that streaming props are partial and are not schema-parsed results with defaults applied. Treating the TypeScript complete-props type as validation would be unsafe. DeepTutor should copy the conceptual contract, with explicit draft/final validation, rather than assume this hook can consume its existing WebSocket messages directly.

### B. Declarative catalogs

A2UI describes surfaces, component identifiers, a separate data model, and client actions. A catalog maps known component schemas to host renderers. [The React catalog builder](https://github.com/CopilotKit/CopilotKit/blob/085dfe3fc005db219743548733e7811ae5f0794f/packages/a2ui-renderer/src/react-renderer/create-catalog.tsx) supports application definitions without automatically including the basic catalog. A standalone catalog renderer is a possible integration seam; adopting it does not inherently require adopting the complete chat UI.

There is important version skew:

- The playground's [Python prompt builder](https://github.com/CopilotKit/CopilotKit/blob/085dfe3fc005db219743548733e7811ae5f0794f/examples/showcases/generative-ui-playground/a2a-agent/agent/prompt_builder.py) still illustrates `surfaceUpdate`, `dataModelUpdate`, and `beginRendering` envelopes associated with the older protocol.
- The inspected [CopilotKit renderer](https://github.com/CopilotKit/CopilotKit/blob/085dfe3fc005db219743548733e7811ae5f0794f/packages/a2ui-renderer/src/react-renderer/core/A2UIRenderer.tsx) identifies its model as v0.9. [Google's v0.9 protocol](https://github.com/google/A2UI/blob/49548878908ecb4265dc59d2d9bf9d43daff6dd0/specification/v0_9/docs/a2ui_protocol.md) instead uses `createSurface`, `updateComponents`, `updateDataModel`, and `deleteSurface`.
- [Google's v1.0 evolution guide](https://github.com/google/A2UI/blob/49548878908ecb4265dc59d2d9bf9d43daff6dd0/specification/v1_0/docs/evolution_guide.md) documents additional breaking catalog and function-message changes. Do not mix these schemas or infer that this inspected CopilotKit renderer supports v1.0.

An A2UI adapter would need version negotiation, unique surface ownership, bounded dependency resolution, allowed catalogs, ordered updates, safe local data bindings, action routing, snapshots/replay, and terminal/error handling. Its portability is useful if other clients become a requirement; it adds little to the initial single comparison.

The guide's Open-JSON-UI object is explicitly illustrative. The supplied [Open-JSON-UI documentation URL](https://docs.copilotkit.ai/learn/generative-ui/specs/open-json-ui) redirected to A2UI during this investigation. No current versioned schema and independently verified production renderer for that named option were established. This is an unresolved reference, not proof that the approach is impossible or a suitable adoption target.

### C. MCP Apps and external UI

The [MCP integration agent](https://github.com/CopilotKit/CopilotKit/blob/085dfe3fc005db219743548733e7811ae5f0794f/examples/integrations/mcp-apps/app/agent.ts) uses middleware; the [Three.js server](https://github.com/CopilotKit/CopilotKit/blob/085dfe3fc005db219743548733e7811ae5f0794f/examples/integrations/mcp-apps/threejs-server/server.ts) registers both app tools and UI resources. This is an external server-supplied application, distinct from a declarative native component.

The [official MCP Apps overview](https://modelcontextprotocol.io/extensions/apps/overview) describes `ui://` resource references, HTML resources, negotiated CSP/permissions, and a JSON-RPC app/host bridge. A host fetches the resource and controls iframe capabilities and tool access. An app is not simply an arbitrary iframe URL from a model.

For DeepTutor this would require preserving structured MCP metadata currently flattened into text, implementing or adopting an app host/bridge, applying authenticated server/tool grants, restricting external origins, and defining expiration and replay for app resources. Consider it later for an approved external editor or specialized simulator, in an explicit viewer. It is excessive for a lesson comparison table.

### D. Model-generated HTML/SVG/Canvas

The guide shows an older `useComponent`-based HTML widget. The inspected [OpenGenerativeUI source](https://github.com/CopilotKit/OpenGenerativeUI/tree/8391a94c1c3939c679e40ddd7bfc08a9ef690e70/apps/app/src/components/generative-ui/open-generative-ui) uses a richer activity payload with separate CSS/HTML/JavaScript completion signals, partial-HTML handling, throttled preview, and a websandbox renderer. Its [frame shell](https://github.com/CopilotKit/OpenGenerativeUI/blob/8391a94c1c3939c679e40ddd7bfc08a9ef690e70/apps/app/src/components/generative-ui/open-generative-ui/frame-content.ts) includes a CSP and specific external resource origins. Its sandbox API can expose host functions, which is another permission boundary to review.

This demonstrates broad visual freedom, including simulation and animation, but does not establish safe unrestricted embedding in DeepTutor. Network policy, generated-program correctness, accessibility, CPU limits, lifecycle, host functions, and persisted interactions all need separate qualification. Reuse the existing visualization workspace for a later bounded experiment; do not make arbitrary HTML the ordinary answer format.

### Runtime and dependency cost

Inspected/public versions: `@copilotkit/react-core`, runtime, shared, and a2ui-renderer `1.83.0`. React-core and the A2UI renderer advertise React 18/19 compatibility. React-core brings AG-UI, CopilotKit core, A2UI/MCP/web components, websandbox, and other dependencies; the Node runtime adds provider SDKs and server infrastructure. The independent OpenGenerativeUI app pins older `1.55.2-next.1` packages. Its dependencies are not the current monorepo's package set.

AG-UI carries agent lifecycle/text/tool/state events. A2UI/OpenUI describe UI. Neither is synonymous with the other. DeepTutor already has sequenced, replayable agent events; it does not need AG-UI to carry a comparison payload. If interoperability later justifies AG-UI, adapt at one boundary with the existing journal remaining authoritative.

## Research contribution and limits

[Google's article](https://research.google/blog/generative-ui-a-rich-custom-visual-interactive-user-experience-for-any-prompt/) explains tailoring an interface to user context using model instructions, tools, and output repair. It is motivation and a system example, not a library integration contract.

[The project site](https://generativeui.github.io/) reports human preference comparisons using 100 sampled LMArena prompts and two raters per pair. Generation speed is excluded from the headline comparison. Its educational examples suggest useful experiments; preference does not measure retained understanding, transfer, or curriculum alignment.

The linked [paper](https://arxiv.org/pdf/2604.09577), especially its limitations section, discusses slow generation and occasional implementation errors. Its released illustrative prompt strongly favors generating applications even for simple queries. DeepTutor should not copy that objective: choose UI only when it helps a specific learning task. Neither the reported preferences nor post-processing prove application security, factual correctness, or accessibility.

## Licensing, services, and telemetry

| Item | Verified evidence | Integration consequence |
| --- | --- | --- |
| OpenUI | [Root MIT license](https://github.com/thesysdev/openui/blob/9f01894faedefe9dc1ea6a04d60a174255fcff34/LICENSE); inspected package manifests also declare MIT. | The license permits commercial copying/modification/distribution subject to its notice requirements and warranty disclaimer. Preserve notices when distributing relevant code. |
| CopilotKit | [Monorepo MIT license](https://github.com/CopilotKit/CopilotKit/blob/085dfe3fc005db219743548733e7811ae5f0794f/LICENSE), shared package license, and [OpenGenerativeUI MIT license](https://github.com/CopilotKit/OpenGenerativeUI/blob/8391a94c1c3939c679e40ddd7bfc08a9ef690e70/LICENSE) were inspected. The separate guide checkout has no root license file. | Use the licensed source/package rather than infer reuse rights from an example snippet or guide repository alone. Hosted services and paid feature terms are separate from these code licenses. |
| OpenUI installation telemetry | [install.ts](https://github.com/thesysdev/openui/blob/9f01894faedefe9dc1ea6a04d60a174255fcff34/packages/lang-core/src/telemetry/install.ts) and npm metadata show a postinstall telemetry path. | Installation can send pseudonymous metadata unless disabled. The documented flags are `OPENUI_TELEMETRY_DISABLED=1` or `DO_NOT_TRACK=1`. No install occurred here. |
| OpenUI runtime telemetry | [shared.ts](https://github.com/thesysdev/openui/blob/9f01894faedefe9dc1ea6a04d60a174255fcff34/packages/lang-core/src/telemetry/shared.ts) and [runtime.ts](https://github.com/thesysdev/openui/blob/9f01894faedefe9dc1ea6a04d60a174255fcff34/packages/lang-core/src/telemetry/runtime.ts) require opt-in; browser and browser-worker telemetry is excluded in the inspected path. | Distinguish runtime opt-in from installation opt-out. Cloud storage, observability exporters, and host-provided tools need their own review; this is not a blanket no-network guarantee. |
| CopilotKit telemetry | [Runtime telemetry client](https://github.com/CopilotKit/CopilotKit/blob/085dfe3fc005db219743548733e7811ae5f0794f/packages/runtime/src/v2/runtime/telemetry/telemetry-client.ts) defaults to sending events and honors `COPILOTKIT_TELEMETRY_DISABLED` or `DO_NOT_TRACK` with `1`/`true`. [Shared sink](https://github.com/CopilotKit/CopilotKit/blob/085dfe3fc005db219743548733e7811ae5f0794f/packages/shared/src/telemetry/lambda-client.ts) posts to a CopilotKit-controlled endpoint. Package manifests also include Scarf dependencies. | Do not claim self-hosting implies zero external telemetry. Evaluate browser, runtime, install-time, and optional intelligence paths separately for the pinned package set. |
| Hosted/paid features | Renderer-only OpenUI usage has no necessary hosted service. CopilotKit supports a local runtime URL; its provider also contains cloud/license and enterprise self-managed-agent paths. | Do not require a hosted service for native UI. Do not infer that all optional managed features or adapters are free or covered by a root code license. |
| Transitive dependencies | Reviewed relevant manifests and peer windows; did not install, resolve a new lockfile, or audit every dependency's license/security status. | Before third-party adoption, inspect the exact distributed dependency graph and notices. Current evidence supports architectural feasibility, not complete supply-chain clearance. The native first slice adds no necessary framework dependency. |

## Comparative decision

| Criterion | Native registry | OpenUI with native catalog | CopilotKit runtime/tools | A2UI adapter | Hybrid now |
| --- | --- | --- | --- | --- | --- |
| Existing architecture disruption | Low, with explicit projection work | Medium: language/parser and catalog boundary | High relative to this task: provider, agent protocol, lifecycle adapter | Medium/high: surfaces, catalogs, data models, actions | Highest combined compatibility burden |
| Agent flexibility | Bounded component/data selection | Bounded tree composition plus language features | Tool-selected native UI; broader features optional | Bounded declarative composition and data bindings | Broad, but two accepted formats |
| Streaming | Reuse question-draft pattern | Purpose-built partial parser | Tool-argument lifecycle; partial props need care | Ordered surface/data updates | Two partial/error lifecycles |
| Native look/accessibility | Owned wrappers, must verify | Owned wrappers, must verify | Possible, default chat styles need integration | Custom catalog, must verify | Shared wrappers still required |
| Security | Small allowlist plus backend validation | Same plus language/action subset enforcement | Same plus tool/provider grants and runtime boundary | Same plus catalog/data-path/surface authority | Union of both attack surfaces |
| Persistence | Extend existing journal/read projection | Save versioned program/state inside same journal | Adapter must reconcile CopilotKit and DeepTutor history | Persist/reduce ordered surface updates or a canonical snapshot | More migrations and replay cases |
| Responsive/performance | Native bounded views; lazy-load heavy viewers | Component quality plus parser/render costs | Broader package graph; measure route impact | Catalog quality plus state/reducer costs | Larger test and bundle burden |
| Token/operational cost | Small task-scoped tool schema; no extra router model | Catalog prompt plus language; savings unproven locally | Tool schemas plus adapter/runtime operation | Catalog/schema plus update envelopes | Two prompt and support paths |
| Maintenance/version coupling | DeepTutor owns a small contract | Pin language, parser, library and program version | Pin coordinated SDK/runtime APIs | Pin protocol/catalog/renderer versions together | Double compatibility obligations |

**Working choice:** native first; keep renderer selection behind the same approved component/data boundary. Revisit OpenUI for demonstrated composition requirements and A2UI for demonstrated interoperability requirements. Do not install all approaches to demonstrate flexibility.
