# The Inevitable logo concepts

The subsequent [21-concept exploration](../logo-exploration-wild/README.md) broadens
this initial round with seven categories, sourced visual research, editable SVGs
and a comparative evaluation. This directory preserves the earlier three concepts.

Three original SVG directions for review, grounded in the platform's vision,
product, memory, and design documents. This is a concept study; a direction has
not been selected or approved as the final identity.

![The three logo concepts](review/concepts-v2.png)

| Direction | Idea | Assessment |
| --- | --- | --- |
| **A — Continuity** | One unbroken ribbon retains its earlier turn while leaving an open end. | Recommended: it expresses intelligence carrying experience forward and suits the wider parent brand. |
| **B — Invariant** | An enduring capital I appears in the negative space between two structures. | Strong at small sizes; some viewers may initially see brackets. |
| **C — Root & Reach** | One foundation supports an open frontier of understanding and contribution. | More directly evokes learning and human development. |

The design assumptions are that **The Inevitable** is the parent brand and
**Universal Cognitive Infrastructure (UCI)** is the platform. The study leaves
the locked product UI and imported DeepTutor branding unchanged. It makes no
claim of trademark clearance or final identity approval.

## Project grounding

The shared idea is **carry understanding forward**: experience becomes useful
memory, memory supports continued cognition, and understanding develops toward
original contribution. The selected reading and concept longlist are recorded in
[design-brief.json](design-brief.json).

The main sources were:

- [Current UCI vision](../../../archit/Universal-Cognitive-Infrastructure.md), especially purpose, continuity, the persistent substrate, education, and human sovereignty.
- [Lifelong memory and harness](../../../archit/Lifelong-Cognitive-Memory-and-Harness.md), especially threads, experience formation, consolidation, and the enduring definition.
- [Historical master vision](../../../spec/vision-application/The_Inevitable_Master_Vision.md) and [product specification](../../../spec/product/Broader-feature-product.md), for the journey from curiosity to independent contribution.
- [Continuity and rehydration](../../../spec/persistence/cognitive-continuity-and-rehydration.md), for the persistence theme.
- [Product visual system](../../../DESIGN.md) and [historical cognitive design scope](../../../spec/design/cognitive-design-language-v3.md), for visual context and the distinction between product UI and brand identity.

The historical specs provide context. The repository constitution and `archit/`
provide the current platform direction. The artwork represents that direction,
without asserting that the described capabilities are already implemented.

## Files

- `concepts/*-v2.svg`: current symbol and exploratory lockup for each direction.
- `concepts/*-v1.svg`: the first geometry pass, retained for comparison.
- `review/concepts-v2.svg` and `.png`: current three-concept overview.
- `review/concepts-v1.svg` and `.png`: first-pass overview.
- `review/v2-*.png`: browser-rendered size, reverse, and context checks of our own artwork.
- `review/audit-v*.txt` and `review/validation.json`: inspection records and SVG hashes.
- `build_concepts.py` and `refine_concepts.py`: deterministic artwork construction.

The symbols use filled vector paths with no live text, embedded raster, filter,
mask, or external resource. The lockup lettering uses optically spaced Geist
SemiBold converted to paths. The overview's captions remain live presentation
text; they are not part of the logo artwork.

The bundled font is from [vercel/geist-font](https://github.com/vercel/geist-font),
licensed under the [SIL Open Font License 1.1](fonts/OFL.txt). Its hash is recorded
in the validation file. The font is bundled to make the outlined exploratory
lockups reproducible.

## Reproduce the artwork

Run from the repository root with Python 3.12 and the dependencies in
[requirements.txt](requirements.txt). Keep the environment under the existing
ignored local build directory:

```bash
uv venv --python 3.12 .build/local/logo-concepts/.venv
uv pip install --python .build/local/logo-concepts/.venv/bin/python \
  -r docs/brand/logo-concepts/requirements.txt
.build/local/logo-concepts/.venv/bin/python docs/brand/logo-concepts/build_concepts.py
.build/local/logo-concepts/.venv/bin/python docs/brand/logo-concepts/refine_concepts.py
```

These commands reproduce the v1 and v2 symbol and lockup SVGs in place. The
overview SVG is a retained presentation snapshot containing the artwork from
that iteration. Render it independently with:

```bash
.build/local/logo-concepts/.venv/bin/python -c \
  "import cairosvg; cairosvg.svg2png(url='docs/brand/logo-concepts/review/concepts-v2.svg', write_to='.build/local/logo-concepts/concepts-v2.png')"
```

## Validation and next decision

Both geometry passes were rendered and inspected. Checks covered 16/32/64 px
use, monochrome and reversed forms, mirroring, 180-degree rotation, and app,
header, and avatar contexts. The requested
[logo-design skill](https://github.com/kaankiziltug/logo-design-skill) supplied
the SVG audit, concept overview, and inspection sheets. Its SVG audits reported
no issues; their readiness scores are heuristics, not design approval.

A reference shelf comparison was also inspected locally using the skill's
library. Third-party reference marks and complete comparison sheets containing
them are excluded from this package.

Choose a direction before preparing the final palette, refined typography,
production lockups, favicon/app-icon exports, and usage guide. The requested
skill places that full kit after the concept-selection checkpoint.
