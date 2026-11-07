# Recursion termination: task validation

Date: 2026-11-03 (Asia/Calcutta). Branch: `openui`, source/research snapshot `7addfd359c540fe82609612c9ca025414ced974a`. Research and documentation only.

## Recommendation

**Available evidence is insufficient to qualify row focus as the first Generative UI learning intervention.** Retain recursion termination as the owner's selected illustrative candidate and keep the static explanation/table as the preferred treatment. No better-supported replacement was established by this bounded investigation. A real educational difficulty and a need for this particular interaction are different claims.

The owner has now selected the question and narrowed Little Aven scope for investigation. That decision is preserved; it does not establish learner prevalence, failure of the baseline, an interaction benefit or implementation authorization.

## Evidence versus assumptions

| Question | Verified evidence | Limit |
| --- | --- | --- |
| What is D09? | [Dataset](../../../../../tests/evals/lesson_routing/dataset.json), lines 3/40, and [design](../../../../../spec/egm/design_draft.md), lines 630–644, identify a non-held-out ordinary routing probe. Introduction commit `b01fb362d41bc44ea2ee82593b9f1ffaea6f5538` explicitly attributes owner probes. | Attribution is genuine; it is not a participant record. D09 does not contain the learner's zero-stopping prediction, prior knowledge or response after teaching. |
| Is the confusion only invented for this repository? | [Haberman & Averbuch (2002), §3.1 P0/S0.d](https://demo.openeclass.org/modules/document/file.php/DEMO-A2052/The_case_of_base_cases_Why_are_they_so_difficult_t.pdf) documents a close analogue. | Plausibility, not local need or UI benefit; method limits are in the learning-evidence return. |
| Is this necessarily hard for novices? | [Lewis (2012), methods and pp74–86](https://escholarship.org/content/qt5r8257tw/qt5r8257tw.pdf) reports successful termination reasoning alongside uneven tracing performance. | A different guarded task; neither universal ease nor universal difficulty follows. See the [learning-evidence return](learning-evidence.txt) for population and method distinctions. |
| What explanations already exist? | The [lesson fixture](../../../../../deeptutor/testing/turn_fixture.py) teaches base cases and smaller calls. Four archived D09 answers in [E1 explicit-start rows](../../../../../spec/egm/baselines/e1_explicit_start.rows.jsonl), lines 28/79, and [PR3 rows](../../../../../spec/egm/baselines/e1_pr3_full.rows.jsonl), lines 27/77, explain the missing stopping condition and provide guarded code. | These are previous automated outputs, not learner outcomes. Their guard/print placement varies; they are not the exact newly authored matched table. No experiment was rerun. |
| Are teaching captures learner observations? | [I8 evaluation status](../../../../../spec/egm/research/i8-2026-11-01/teaching/evaluation-status.json), line 7, labels the content synthetic and fixed. | A real capture or model output is not an observed learner's difficulty. Seeded test questions do not provide independent corroboration. |
| Does the current renderer lack useful inspection? | [Little Aven](../../../../../web/components/quiz/QuizFollowupTabBody.tsx) uses compact Markdown; the [normal table branch](../../../../../web/components/common/RichMarkdownRenderer.tsx) includes aligned headers/cells, overflow and row hover, plus native disclosure. | Persistent paired keyboard/touch emphasis could differ from hover, but its benefit and baseline accessibility are untested. |

## Baseline and incremental interaction

The matched paper table already states the decisive difference at zero. Its information covers the assumed missing-guard question: reaching a value does not execute a stop unless the code does so. That is an assessment of explanatory coverage, **not proof that a learner understands it**.

Row focus adds persistent emphasis and Reset, not another causal fact. Existing passage questions already provide local explanation paths. Whole rendered-row selection is not proved to ground correctly: the [server check](../../../../../deeptutor/services/session/_turn_runtime_shared.py), lines 1307–1322, normalizes whitespace but does not generally remove Markdown delimiters. Stable row/subject context is therefore a plausible separate capability, with a new validation contract; its effect must not be attributed entirely to highlighting.

Keep the exact code and input fixed. In the authored zero-guard example, `3` is a starting input; the original proceeds below zero, while the guarded version returns before printing zero. Runtime failure is not a normal return. The learner's wording alone does not establish which control-flow error is present in arbitrary code. The [existing matched content](../concept-refinement-1/learning-task-analysis.md) remains illustrative and was not executed.

The literature pass found no experiment isolating this same-content, three-row focus control against the aligned table. That is a bounded search result, not proof no such study exists. Broader tracing, animation or comparison findings cannot establish this control's incremental benefit. No examined alternative established a stronger unmet Little Aven comparison need; replacing the topic now would substitute another hypothesis.

## Owner decision before proceeding

The owner need not choose the topic again. The unresolved choice is the **purpose and evidence standard of the first case**:

- Retain it as an illustrative controlled-UI/architecture case, explicitly without a demonstrated learner advantage; or
- Require a permitted, deidentified learner example showing the code/input, predicted zero behavior and remaining difficulty after the existing explanation/table before qualifying the first product learning task.

Neither choice authorizes implementation or experiments. Any later content-matched evaluation still needs a declared outcome and separate authorization. U1/Z1's interaction-value concerns remain open; task selection alone does not resolve them. All 27 original findings, severities, dispositions and ownership constraints are retained unchanged.

## Process and preservation

Three fresh-context, read-only research passes completed: [repository provenance](repository-evidence.txt), [external learning evidence](learning-evidence.txt), and [baseline assessment](baseline-assessment.txt). They are not another six-persona Goldfish review. Their distinct recommendations and limitations are preserved. The root independently checked material source/provenance claims, archived D09 responses, and relevant primary-paper methods/results.

Bounded connected GitHub searches for `recursion` and `"base case"` in UCI/upstream returned no directly applicable learner observation in the inspected results; some results were unrelated feature requests. This is not a census of issues or learner sessions. Runtime/private learner stores, `.env`, credentials and unrelated untracked files were excluded.

Only the [active concepts brief](../concept-refinement-1/concepts_brief.md) is updated among prior tracked documents. Earlier task analysis, the 27-finding ledger, all original raw reports, frozen inputs, historical verification records and the separate Explainer brief remain unchanged. [Current verification](verification-results.json) records this intentional active-brief revision and evidence integrity. No application code, dependency, flag or runtime behavior was changed; no experiment, installation, RFC, commit or push was performed.
