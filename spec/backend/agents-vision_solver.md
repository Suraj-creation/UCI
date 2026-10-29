# Image-to-GeoGebra agent

## Overview

VisionSolverAgent translates math-image analysis into the structured geometry/GeoGebra response consumed by the built-in analysis tool. The shipped geogebra prompt is an explicit asset dependency.

## Key files

Every eligible source/resource file in this boundary is listed below; nested prompt and skill assets are intentionally retained.

| File | Role |
| --- | --- |
| [deeptutor/agents/vision_solver/__init__.py](../../deeptutor/agents/vision_solver/__init__.py) | Vision Solver Agent Module. |
| [deeptutor/agents/vision_solver/prompts/geogebra.md](../../deeptutor/agents/vision_solver/prompts/geogebra.md) | Localized prompt or instruction resource. |
| [deeptutor/agents/vision_solver/vision_solver_agent.py](../../deeptutor/agents/vision_solver/vision_solver_agent.py) | Vision Solver Agent — single-call image → GeoGebra command generation. |

## Interface

- `class VisionSolverAgent(BaseAgent)` [deeptutor/agents/vision_solver/vision_solver_agent.py:VisionSolverAgent] — Analyze a math-problem image and produce GeoGebra commands in one shot.
- `async process(self, question_text: str, image_base64: str | None=None, session_id: str='default') -> dict[str, Any]` [deeptutor/agents/vision_solver/vision_solver_agent.py:VisionSolverAgent.process] — Analyze the image and return GeoGebra commands + a geometric summary. Returns a dict with ``has_image``, ``final_ggb_commands`` (list of ``{command, description}``), ``analysis_output`` (the raw model JSON: constraints / geometric_relations / ...), and ``image_is_reference``.

### Supporting local interfaces

- Additional local boundary: [deeptutor/agents/vision_solver/vision_solver_agent.py:VisionSolverAgent.__init__] — `__init__(self, api_key: str | None=None, base_url: str | None=None, model: str | None=None, vision_model: str | None=None, language: str='zh', **kwargs: Any)`.
- Additional local boundary: [deeptutor/agents/vision_solver/vision_solver_agent.py:VisionSolverAgent.format_ggb_block] — `format_ggb_block(self, commands: list[dict[str, Any]], page_id: str='main', title: str='题目图形') -> str`.

### Concrete output/repair boundary

- [deeptutor/agents/vision_solver/vision_solver_agent.py:VisionSolverAgent.process] returns `{has_image:false,final_ggb_commands:[]}` without a model call when no image is supplied; otherwise one vision call and at most one repair call only when no usable commands result.
- [deeptutor/agents/vision_solver/vision_solver_agent.py:VisionSolverAgent.format_ggb_block] wraps accepted commands in the frontend ggbscript fence.
- [deeptutor/agents/vision_solver/vision_solver_agent.py:VisionSolverAgent._extract_json] strips thinking/fences/comments and repairs trailing commas before parsing. It is parsing assistance, not a proof of geometric correctness.

## Depends on / used by

Direct absolute imports outside this boundary (relative imports remain within the owning package):

- `deeptutor.agents.base_agent`: `deeptutor.agents.base_agent`. Import evidence: [deeptutor/agents/vision_solver/vision_solver_agent.py](../../deeptutor/agents/vision_solver/vision_solver_agent.py).

Observed direct importing consumers in the analyzed platform/domain scope: [deeptutor/tools/builtin/__init__.py](../../deeptutor/tools/builtin/__init__.py).

## Invariants

- Agent instances receive the turn language/context; prompt files are explicit package assets and are resolved by the prompt service or package resource loader.

## Side Effects

- Calls configured LLM services and any explicitly selected retrieval/tools; emits stream updates and may publish output artifacts through its pipeline.

## Verification

Static verification: the owned file inventory and cited local definitions were extracted from the current source with standard-library AST parsing; no application imports, credentials/runtime data reads, or application tests were performed. Source selectors and relative links are checked separately from behavioral runtime coverage.

For a later configured application verification run, use the repository runner `python -m pytest` from the repository root (`pyproject.toml` owns runner configuration). A source-only review can repeat `rg -n "class |def " deeptutor/agents/vision_solver`. These commands are documented, not executed here.
