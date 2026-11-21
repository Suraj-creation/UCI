# Learning task evidence and fair comparison

Date: 2026-11-03. Status: proposed representative task, not owner-selected, implemented or experimentally evaluated.

## Candidate difficulties

| Candidate | Actual repository evidence | Small useful inspection to investigate | Why text/table may already suffice | Disposition |
| --- | --- | --- | --- | --- |
| Why a decreasing recursive call still never stops | Routing case D09 is labeled `source: owner`; L07/L08 request recursion lessons/exploration. The lesson fixture teaches base case and recursive step, with a selected-passage Example journey. | Focus the aligned “at zero” row in two otherwise matched cases, keeping both visible. | Three rows and a short explanation already expose the missing stopping condition. Focus may add only a redundant control. | Smallest representative candidate; owner priority and incremental value remain unestablished. |
| How a formula transformation follows from its context | Routing L02 requests backpropagation from the chain rule; L06 requests Bayes' theorem. Formula fixtures and the native `derive` action already cover worked steps. | Inspect one transformation and its reason. | The existing numbered derivation action may solve it; linked formula/diagram behavior would broaden the component. | Defer as first component; retain as a future representation-selection case. |
| A simple term distinction, such as model versus token | `r1_bold_pseudo_heading` contains separate language-model/token definitions. | Focus one definition or example. | Very little information needs coordination; short text is the stronger default. | Negative control for declining unnecessary UI. |

This ranks fit to the current implementation and investigation, not educational importance. The dataset's `owner` label is evidence about the authored test case, not proof that the present owner has chosen this task or that learners commonly make the hypothesized error. No user data or learner history was read.

## Source ledger

| Evidence | What was inspected | What it establishes and does not establish |
| --- | --- | --- |
| [Routing dataset](../../../../../tests/evals/lesson_routing/dataset.json) | D09, L07, L08, L02, L06 and related recursion cases | Developer-owned prompts and routing labels. D09 is an ordinary focused question, so the proposal must not silently start or advance a lesson. No prevalence or learning result. |
| [Turn fixture](../../../../../deeptutor/testing/turn_fixture.py) | `_LESSON`, `_CONTINUE`, `SCRIPTS["action-example"]` | Existing scripted teaching content and explicit Continue separation. The fixture's example uses factorial; the matched `count` examples below are newly authored illustrative material, not a quotation from that fixture. |
| [Explainer fixture](../../../../../web/tests/e2e/fixtures/explainer-server.py) | `explainer-two-concepts`, scripted narration | Base-case/smaller-call teaching context. The file explicitly distinguishes transport testing from teaching quality. Not run in this continuation. |
| [Lesson journeys](../../../../../web/tests/e2e/lesson-journeys.audit.ts) | selected base-case passage; Analogy/Example and Little Aven journeys | An existing intended selection-to-explanation/return path. Test presence does not prove a passing browser or learning result. |
| [Lesson unit cases](../../../../../tests/fixtures/lesson_units_cases.json) | `r1_heading_joins_next_block`, formula cases, `cross_ref_html_block` | Raw-text grouping and fallback examples. In particular, arbitrary HTML disclosure is not a free way to preserve lesson-unit identity. |
| [Server selection actions](../../../../../deeptutor/services/session/selection_actions.py) | `SELECTION_ACTIONS`, `validate_selection_action` | Server-owned Explain/Simplify/Example/Analogy/Derive instructions and grounded-source checks. No current Compare action is assumed or added. |
| [Source preparation](../../../../../deeptutor/services/session/turns/request_preparer.py), [exploration anchors](../../../../../deeptutor/services/session/explorations.py) | selected passage resolution; immutable anchor construction and unit checking | Current authoritative source preparation. A future row identifier is not already a recognized lesson target or permission. |
| [Little Aven answer preparation](../../../../../web/features/chat/controllers/LittleAvenExplanation.ts) | persisted completed answer, parent source, content hashes and stale-job checks | An existing answer/source identity boundary. Its narration preparation is not invoked by this proposal. |
| [Markdown selector](../../../../../web/components/common/MarkdownRenderer.tsx), [rich renderer](../../../../../web/components/common/RichMarkdownRenderer.tsx), [simple renderer](../../../../../web/components/common/SimpleMarkdownRenderer.tsx) | content-triggered rendering; native tables; normal versus trace disclosure branches | Current table/disclosure mechanisms. `compact` is not `trace`: normal disclosure remains a real baseline where the source/host supports it. No accessibility qualification was run. |
| [Little Aven rendering](../../../../../web/components/quiz/QuizFollowupTabBody.tsx), [Home rendering](../../../../../web/features/chat/messages/ChatMessageList.tsx) | message/lesson branches and whole-answer lesson guard | The two hosts differ. A shared renderer does not qualify both, and interleaving can affect lesson receipts. |
| [Journal](../../../../../deeptutor/runtime/coordination/journal.py), [tool protocol](../../../../../deeptutor/core/tool_protocol.py), [dispatch](../../../../../deeptutor/runtime/agentic/tool_dispatch.py) | live versus durable publication; public projection; invocation/result boundary | Reuse seams. They do not implement the proposed UI validation or read projection. Store-specific limitations remain documented in the raw findings. |

## Educational sources and limits

[Stanford's CS106B recursion lecture](https://web.stanford.edu/class/archive/cs/cs106b/cs106b.1262/lectures/08-recursion1/) distinguishes direct base cases from recursive reduction and requires progress toward the base case for its terminating examples. This supports the content relationship below. It is instructional material, not a study of DeepTutor learners or evidence that a row-focus control helps.

[Rittle-Johnson and Star's 2007 study](https://citeseerx.ist.psu.edu/document?doi=1591c94ea47a603ca35cae9e01e656305931cb88&repid=rep1&type=pdf) compared alternative equation-solving methods with studying methods separately in 70 seventh-grade students. It reported stronger procedural knowledge/flexibility gains, with comparable conceptual gains. The abstract, matched-exposure methods and discussion/limitations excerpts were inspected. The study did not compare interactive software with an aligned static table, and it did not study recursion. It motivates a comparison hypothesis; it provides no estimate of this control's benefit. Prior knowledge and generalization remain explicit concerns.

The earlier [learning-strategy research](../goldfish-review-1/learning-strategy-research.md) supplies additional primary-source context and accessibility guidance. It remains supplementary, not a reviewed result. The inference made here is deliberately limited: aligned contrasts are worth considering; the incremental value of clicking/focusing must be established separately.

## Proposed task in ten parts

1. **Starting knowledge and exact confusion.** The candidate learner can read a function call, `if`, `return`, and subtraction over integers. They ask why D09 keeps calling itself despite reducing `n`. That confusion is a task hypothesis, not an observed learner diagnosis. If prerequisites are missing, use an ordinary explanation first.
2. **Relationship.** For the stated domain of non-negative integer inputs, reducing the input and having an applicable stopping condition are distinct. Reaching zero has no special effect unless the function returns there.
3. **Authoritative material and identity.** A future task starts from a finished, saved, access-checked passage/answer in the current branch of the conversation. Keep parent session/message, original `lu1` unit when genuinely present, exact source revision, originating turn, accepted block and final answer identity distinct. The repository fixture supplies context only; it is not a runtime source ID. The new matched example must first be explicit teaching content in the accepted companion answer, not silently attributed to the selected passage.
4. **Current explanation.** The existing lesson defines recursion, base case and recursive step, and offers an Example through the existing selected-passage path. A normal focused debugging question remains an ordinary turn; D09 must not trigger lesson creation. These alternatives need no new component.
5. **Possible baseline limitation.** A learner may need to coordinate the same point in the two cases, especially at zero on a narrow screen. The present evidence does not establish that this is difficult in a three-row table. That is the main uncertainty to test.
6. **Local operation.** One explicit control focuses an aligned row, such as “At zero,” in both subjects. All rows, both cases, domain restrictions and qualifications remain available; focus does not remove evidence. Reset returns to the full view. No parameter editor, animation, code execution, model request or stored filter history is needed.
7. **Intended outcome.** The learner explains why the original proceeds below zero, why the guarded case stops for the stated inputs, and which change establishes the stopping condition. A later transfer item can ask what happens if a guard exists but the recursive call fails to progress. This is an evaluation outcome, not automatic grading by the component.
8. **Prohibited inferences or changes.** Focus is not comprehension, mastery, an answer submission, a narration target or Continue. No microphone/audio activation, grading, domain write, tool permission, new source grant or lesson advancement follows from viewing the comparison.
9. **Follow-up context.** At explicit Send, retain the learner's text plus a visible, bounded description of the focused row/subjects and immutable block/revision. Resolve against the stored accepted part and existing conversation/source owners. A row is contextual data, not a fabricated `lu1` unit. Stale, deleted, unsupported or cross-branch context must be explained without silently submitting into another thread. Ordinary typing remains available.
10. **Retention decision.** Compare against the strongest valid native text/table/disclosure treatment with identical facts and prompts. Retain interaction only if it adds meaningful inspection or understanding value at acceptable overhead. Owner-agreed practical significance, study design and resource tolerances remain unset. If the table suffices, stop component expansion. No benchmark result or numeric benefit threshold is supplied here.

## Identical content for both treatments

The following is an authored **paper specification**, not executable test code, component code, a saved learner session or a benchmark. These examples have not been run. They illustrate the D09 question with the input domain restricted to non-negative integers; the fixed starting input for comparison is `3`.

Given case, matching the structure in D09:

```text
def count(n):
    print(n)
    return count(n - 1)
```

Matched case with an explicit stopping condition:

```text
def count(n):
    if n == 0:
        return
    print(n)
    return count(n - 1)
```

| Inspection point | Given case | Matched case with stop |
| --- | --- | --- |
| At `n = 3` | Prints `3`, then calls with `2`. | Guard is false; prints `3`, then calls with `2`. |
| At `n = 0` | Prints `0`, then calls with `-1`. There is no zero check. | Guard is true; returns without printing `0` or making another recursive call. |
| After that point | Calls continue below zero; there is no normal terminating return in this definition. A real runtime eventually reaches a resource limit. | No negative input is reached from `3`; pending calls return. |

The explanation in both treatments says that zero is not an implicit stopping rule. The guarded case stops for non-negative inputs because decrementing eventually reaches the explicit guard. No claim is made for arbitrary inputs, all recursive programs, execution time, stack capacity or correctness of arbitrary user code.

**Treatment A:** the same code, explanation and aligned Markdown table, with native disclosure for optional detail where the existing host/source route supports it. All essential cells and caveats stay discoverable.

**Treatment B:** the same code, explanation and aligned content in one approved native comparison, plus row focus and Reset. Focus changes presentation only. It supplies no additional hints, worked steps, evidence, example or scoring feedback.

Keep substantive content complete in the ordinary saved answer for predecessor clients. Do not show prose, a Markdown table, the same native table and another linear alternative simultaneously. The accessible native table itself conveys the cells; any optional equivalent view is explicitly selected. Exactly how the host avoids redundant copies while preserving complete raw answer text and lesson identities is a draft requirement, not an implemented capability. The first slice must not hide that trade-off behind a layout promise.

## Future evaluation rubric

No evaluation, model call or browser experiment was run. The following defines what a later authorized comparison should examine; it invents no latency, success-rate, sample-size or learning-gain threshold.

| Dimension | Evidence to collect later | Interpretation |
| --- | --- | --- |
| Correctness and source meaning | Expert check of every shared claim, zero/output behavior, input domain, code/trace alignment and qualifications | A false or changed teaching claim invalidates the treatment; a schema pass is insufficient. |
| Identify the relationship | Learner explanation of the zero step and stopping condition, using a common rubric | Score the reasoning, not whether the learner clicked the named row. |
| Comprehension and task completion | Same immediate explanation task; a separately planned transfer item; delayed evaluation only if retention is claimed | Keep exposure, prompts, prior knowledge and assistance comparable. No inference from preference or click count. |
| Cognitive overhead and usefulness | Lost place, rereading, controls used without benefit, assistance requests and perceived effort | Record harms as well as useful focus. A sufficient static table is a valid outcome. |
| Accessibility | Complete keyboard and screen-reader journey, labels, table relationships, focus preservation, reset and text recovery | No information or action depends on color, hover, pointer precision or animation. |
| Narrow reading | Locate the same paired difference and caveat at narrow widths and zoom | Preserve paired rows instead of separating all facts for one subject from the other. |
| History and recovery | Live/final equality, saved answer completeness, reload, version downgrade, source deletion and historical access | Engineering correctness is a prerequisite, not evidence of learning. |
| Latency and usage | Request-to-useful-text, accepted-event-to-view, reload-to-readable-content; extra model rounds, attempts, provider-reported versus estimated tokens | Local focus requires no model call. Report incremental costs; do not inherit the old proposal's numeric thresholds. |
| Maintenance | Contract/renderer/store/surface changes and version-support burden for the same task | Count native ownership cost as well as dependency cost; a framework logo is not a decision criterion. |

For a later learner comparison, match content/model/settings and teaching prompts, account for prior knowledge and order/carryover, and agree the rubric and meaningful differences before collecting outcomes. Fixed-content presentation checks and model selection-quality checks are different experiments. Both require later authorization; neither is performed here.

## Recommendation and strongest counterargument

Use recursion termination as the proposed representative task because it is already present as a focused owner-labeled question and as a supported lesson/exploration context. Prefer the existing table until evidence justifies the extra row-focus operation. The strongest counterargument is that this task is so small that the table already exposes the entire contrast; interaction may add navigation and maintenance rather than understanding.

Repository evidence cannot establish which learner difficulty matters most to the present owner. The owner must select or replace this task and supply any actual learner context. This uncertainty remains open rather than being converted into a claim of product validation.
