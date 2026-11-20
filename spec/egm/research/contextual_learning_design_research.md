# Design research: contextual learning controls and semantic content styling

Collected 2026-10-30 for the contextual-learning concepts brief. Three kinds of statement are kept apart: **requirements** (WCAG 2.2 Level AA, binding for this work), **evidence** (published research, with its strength), and **hypotheses** (plausible, untested here; never cited as fact).

## 1. Requirements (WCAG 2.2 AA)

| Criterion | What it requires | What it means here |
|---|---|---|
| 1.4.1 Use of Color (A) | Colour is not the only means of conveying information. | Every semantic role that is coloured also has a text label, icon or structural cue. |
| 1.4.3 Contrast (Minimum) | Text at least 4.5:1 against its background; large text (≥ 24 px, or ≥ 18.66 px bold) at least 3:1. | Every role's foreground on its surface, in all four themes. |
| 1.4.11 Non-text Contrast | UI components and meaningful graphical objects at least 3:1 against adjacent colours. | Menu and chip borders, focus rings, role icons and role borders that carry meaning. |
| 1.4.13 Content on Hover or Focus | Additional content that appears on hover or focus is dismissible (without moving pointer or focus, e.g. Escape), hoverable (the pointer can move onto it), and persistent (stays until dismissed, the trigger is removed, or it is no longer valid). | Applies to the action menu if it appears on keyboard focus or hover; the menu and the explanation surface must not vanish when the pointer moves onto them, and Escape dismisses without moving focus. |
| 2.1.1 Keyboard (A) | All functionality is operable by keyboard. | A keyboard user must be able to make a selection, reach the menu, choose an action, and leave the surface. |
| 2.4.11 Focus Not Obscured (Minimum) | A focused component is not entirely hidden by author-created content. | A floating menu or explanation surface may not fully cover the element that has keyboard focus. |
| 2.5.8 Target Size (Minimum) | Pointer targets at least 24×24 CSS px, or with enough spacing; inline-text targets are excepted. | Action chips and close buttons. |
| 1.4.10 Reflow | Content usable at 320 CSS px width without two-dimensional scrolling. | The explanation surface on narrow screens and at 400% zoom; argues for a bottom sheet on small screens. |
| 4.1.3 Status Messages | Status changes are announced to assistive technology without moving focus. | "Explanation loading", "answer ready", "depth limit reached", errors. |

**Translucent surfaces (glass theme).** WCAG contrast is computed on the colours actually rendered. A semi-transparent surface has no single background colour: the rendered colour is the alpha-composite of the surface over whatever lies behind it. Contrast must therefore be measured on the composited colour, against the worst realistic backdrop (or on rendered screenshots). Checking token values against one assumed background does not establish conformance.

## 2. Evidence

- **Signalling (cueing) helps learning, modestly.** Schneider, Beege, Nebel and Rey (2018), *A meta-analysis of how signaling affects learning with media*, Educational Research Review 23, 1–24: 103 studies, N = 12,201; positive effects on retention and transfer. Alpizar, Adesope and Wong (2020): d = 0.38 overall. Richter, Scheiter and Eitel (2016), text-picture signalling: r = 0.17 (95% CI 0.11–0.22) for comprehension and transfer. These studies test cues that highlight structure or organisation (headings, highlighting, colour coding of corresponding elements), not specific colours. Effects vary with learner prior knowledge and are smaller when cues are overused.
- **Implication:** cues that mark genuinely different kinds of content (a formula, a worked example, a code block) are supported in principle. Cueing that is wrong, or applied to everything, has no support and plausibly harms by adding noise. This supports "colour only what is reliably known; keep prose neutral".
- **Colour psychology is weak evidence.** Elliot and Maier (2014), *Color psychology*, Annual Review of Psychology 65: the field is at an early stage; boundary conditions, moderators and real-world generalisability are not established, and application recommendations are premature. A 2020 meta-analysis in *Psychonomic Bulletin & Review* found no evidential value for the "red impairs intellectual performance" effect after correcting for publication bias. Colour meanings also vary across cultures.
- **Implication:** no design decision in this brief rests on a claim that a particular hue causes a cognitive or emotional effect (for example "yellow aids focus", "blue calms"). Hues are chosen for distinguishability, contrast, fit with the existing brand, and consistency.

## 3. Hypotheses (to test, not to assert)

- A warm, low-saturation surface for formulas and derivations makes them easier to find again when scanning. Untested; a usability check, not a claim.
- An action menu at the selection lowers the effort of asking about a specific phrase compared with typing a question. Measurable as time and steps to the first answer (interaction level), not as learning.
- More explorations per lesson indicate engagement. Equally consistent with confusion; never reported as learning improvement.

## 4. Design-system practice (common, not normative)

- Tokens in layers: raw palette values → semantic tokens named by role (`--content-formula-surface`) → component use. Components never use raw colours. This is how the app's existing `--success-surface` / `--warning-surface` tokens in `web/app/globals.css` already work, per theme class.
- Each active role defines surface, foreground, border and accent, per theme; hover, selected and focus states only where the element is interactive.
- Roles that cannot be identified reliably get no role token: they render with the neutral prose styles.

## Sources

- W3C, Understanding SC 1.4.13 Content on Hover or Focus: https://www.w3.org/WAI/WCAG22/Understanding/content-on-hover-or-focus
- WebAIM, WCAG 2.2 overview (2.4.11, 2.5.8): https://webaim.org/standards/wcag/wcag22 ; Deque, WCAG 2.2 updates: https://dequeuniversity.com/resources/wcag-2.2
- Schneider et al. (2018), via Learn Before summary: https://1cademy.com/node/a-meta-analysis-of-how-signaling-affects-learning-with-media/jhLu2vaVT6WD5leSHwf9
- Alpizar, Adesope and Wong (2020): https://rex.libraries.wsu.edu/esploro/outputs/journalArticle/A-meta-analysis-of-signaling-principle-in/99900601052901842
- Richter, Scheiter and Eitel (2016): https://www.bohrium.com/paper-details/signaling-text-picture-relations-in-multimedia-learning-a-comprehensive-meta-analysis/814569585163370497-11949
- Elliot and Maier (2014): https://cir.nii.ac.jp/crid/1360574095253375360 ; Elliot (2015), Frontiers in Psychology: https://pmc.ncbi.nlm.nih.gov/articles/PMC4383146
- Red-effect meta-analysis (2020), Psychonomic Bulletin & Review: https://link.springer.com/article/10.3758/s13423-020-01772-1

Not verified from full text: the exact Schneider et al. (2018) effect sizes (only the abstract and summaries were available). WCAG criteria 1.4.1, 1.4.3, 1.4.10, 1.4.11, 2.1.1 and 4.1.3 are unchanged from WCAG 2.1 and are stated from the standard's text as published, not re-fetched.
