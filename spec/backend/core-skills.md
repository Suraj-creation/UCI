# Bundled skills

## Overview

The shipped builtin skill resources are playbooks for progressive disclosure. Their Markdown instructions and references are retained as explicit EGM handoff assets; skill discovery, layering, visibility and safe reading are implemented by `services/skill` and `read_skill`.

## Key files

Every eligible source/resource file in this boundary is listed below; nested prompt and skill assets are intentionally retained.

| File | Role |
| --- | --- |
| [deeptutor/skills/builtin/docx/SKILL.md](../../deeptutor/skills/builtin/docx/SKILL.md) | Localized prompt or instruction resource. |
| [deeptutor/skills/builtin/pdf/SKILL.md](../../deeptutor/skills/builtin/pdf/SKILL.md) | Localized prompt or instruction resource. |
| [deeptutor/skills/builtin/pptx/SKILL.md](../../deeptutor/skills/builtin/pptx/SKILL.md) | Localized prompt or instruction resource. |
| [deeptutor/skills/builtin/skill-creator/SKILL.md](../../deeptutor/skills/builtin/skill-creator/SKILL.md) | Localized prompt or instruction resource. |
| [deeptutor/skills/builtin/xlsx/SKILL.md](../../deeptutor/skills/builtin/xlsx/SKILL.md) | Localized prompt or instruction resource. |

## Interface

No callable Python interface is declared in this asset-only boundary. Consumers read the real resources linked above.

### Loader and callable boundary (implementation owned by services/tools)

- [deeptutor/services/skill/runtime.py:skill_sources] resolves workspace → account → assigned admin → builtin, with earlier names shadowing later ones.
- [deeptutor/services/skill/runtime.py:runtime_skills] intersects workspace-selected names and assigned grants before exposing services.
- [deeptutor/services/skill/runtime.py:skill_manifest] renders summaries plus available always-on instruction bodies.
- [deeptutor/services/skill/service.py:SkillService.read_skill_file] owns package-relative safe file reads.
- [deeptutor/tools/builtin/__init__.py:ReadSkillTool.execute] calls the service selected by runtime_skills and reports missing files/names with bounded alternatives.

The five packaged names are docx, pdf, pptx, xlsx and skill-creator. The four Office/PDF skills declare `requires.sandbox: shell` and use exec for preinstalled authoring libraries; skill-creator documents frontmatter, progressive disclosure and references. These are instruction contracts, not proof that every optional dependency is installed. No nested README/reference files are present in this shipped boundary.

## Depends on / used by

No absolute `deeptutor.*` import outside this boundary is declared by the owned Python files; resource consumers are described in the overview.

Consumers enter through the exported definitions/resource loaders described above; API/CLI/service consumers are cross-boundary owners in the area indexes.

## Invariants

- A shipped instruction asset is not automatically a tool registration. `read_skill` resolves the runtime-visible skill name and a package-relative file; the service owns name/path validation.

## Side Effects

- Reading these assets performs resource/file reads. Executing their instructions is the responsibility of the consuming turn and its authorized tools.

## Verification

Static verification: the owned file inventory and cited local definitions were extracted from the current source with standard-library AST parsing; no application imports, credentials/runtime data reads, or application tests were performed. Source selectors and relative links are checked separately from behavioral runtime coverage.

For a later configured application verification run, use the repository runner `python -m pytest` from the repository root (`pyproject.toml` owns runner configuration). A source-only review can repeat `rg -n "class |def " deeptutor/skills/builtin`. These commands are documented, not executed here.
