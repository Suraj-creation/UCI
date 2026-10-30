# Unit-strategy spike: C vs B vs A on the configured Azure model

* **Date:** 2026-10-29
* **Brief:** `spec/egm/concepts_brief_slice1.md` (owner decision O8)
* **Harness:** `spec/egm/spike/unit_strategy_spike.py`. Raw outputs: `spec/egm/spike/results/raw.json`.

## What was run

- **Model and path.** `azure_openai` binding, deployment `gpt-4.1-mini`, `api_version` `2025-04-01-preview`. The harness uses the chat loop's own client: `get_llm_config()` → `LLMClientConfig` → `build_openai_client()`. That built an `AsyncAzureOpenAI` client and streamed Chat Completions, which confirms brief Q2 at runtime. No keys, endpoints or headers were printed or stored.
- **Prompts.** 15 in total: 6 deep-learning requests (LLMs, backpropagation, Fourier, entropy, TCP, Bayes), 6 direct requests (arithmetic, translation, a fact, code, a unit conversion, a date) and 3 ambiguous ones (gradient, recursion, why the sky is blue).
- **Arms.** Four, one run each (60 calls, 0 errors), temperature 0.5, max 2400 output tokens. Every arm used the real chat prompt blocks `general` and `runtime_policy` from `agentic_chat.yaml`.
  - **baseline:** today's prompt.
  - **C:** baseline plus a lesson policy: for in-depth teaching requests, give only the first stretch, 4–7 blocks, ending with a line about what comes next. Units come from a deterministic Markdown block splitter (paragraphs, headings, top-level list items, `$$` blocks and code fences).
  - **B:** C plus inline `[[key term]]` marks, checked by a validator.
  - **A:** C's policy plus a `present_lesson_stretch` tool with a strict, nested JSON schema (`strict: true`, `parallel_tool_calls: false`).

## Results

Means over each prompt group. "Stretch" means the answer behaved as a lesson stretch: for A the tool was called; for the other arms the answer ended with a next-stretch line.

| Arm | Group | Stretch | First token (s) | First complete unit (s) | Total (s) | Input tok | Output tok | Units per answer |
|---|---|---|---|---|---|---|---|---|
| baseline | lesson | 1/6 | 4.56 | 4.90 | 11.44 | 193 | 985 | 55 (39–98) |
| C | lesson | 6/6 | 2.60 | 2.75 | 6.10 | 359 | 400 | 18 (10–24) |
| B | lesson | 6/6 | 2.63 | 2.68 | 5.37 | 421 | 322 | 12 (6–19) |
| A | lesson | 6/6 | 2.62 | 3.75 | 7.72 | 525 | 575 | 6 (5–7) |
| baseline | direct | 0/6 | 2.69 | 2.71 | 2.85 | 179 | 31 | 2 |
| C | direct | 0/6 | 2.57 | 2.61 | 2.79 | 345 | 29 | 2 |
| B | direct | 0/6 | 4.10 | 4.12 | 4.77 | 407 | 31 | 2 |
| A | direct | 0/6 | 2.48 | 2.53 | 2.61 | 511 | 30 | 2 |
| C | ambiguous | 0/3 | 3.26 | 3.48 | 4.07 | 341 | 169 | 6 |
| B | ambiguous | 1/3 | 2.89 | 3.31 | 4.35 | 403 | 184 | 5 |
| A | ambiguous | 2/3 | 2.67 | 3.32 | 5.52 | 507 | 323 | 5 |

"First complete unit" for A is when the first unit's JSON object closes inside the streaming tool arguments. Today's app would not show A's units until the whole call finished (column "Total"), because it has no per-unit tool-argument streaming.

### Findings

1. **Direct answers did not regress.** 0 of 6 direct prompts became a lesson in any arm. The lesson policy added about 165 input tokens per turn (C), with no extra model call. This is a small sample; it is not the D12 eval set.
2. **The lesson policy alone produces bounded stretches.** C and B produced a stretch for 6 of 6 learning requests, against 1 of 6 for baseline. Baseline wrote whole answers averaging 985 output tokens and 11.4 s; a C stretch averaged 400 tokens and 6.1 s. The prompt alone is enough to get multi-turn lessons; no tool is needed.
3. **C streams the first unit fastest.** It took 2.75 s on average, against 3.75 s for A even with ideal per-unit argument streaming, and 7.72 s for A as the app works today.
4. **Formulas held up in every arm.** In all 60 answers, every unit had balanced `$`/`$$` delimiters, and no `$$` block was split across units. The model put display maths on its own lines, as the policy asked.
5. **No LaTeX corruption under A on this model.** All 8 tool calls parsed as valid JSON with 0 control characters, despite heavy LaTeX (Bayes, backprop, Fourier). With strict mode, `gpt-4.1-mini` escaped backslashes correctly. Blocker B5 is real in principle (the harness self-check reproduces `\frac` → form feed), but it was not observed here. Keep the sanitizer as a check, not as a load-bearing fix.
6. **The deployment accepts a strict, nested function schema on Chat Completions with `parallel_tool_calls: false`.** This answers brief Q3: yes.
7. **A's `complete` sentinel is unusable as designed.** The model set `complete: false` in 8 of 8 calls, apparently reading it as "the lesson is complete". A truncation sentinel must not be guessable from meaning; use `finish_reason` or a fixed constant field.
8. **A is more eager to turn ambiguous questions into lessons.** It did so for 2 of 3 ("What is a gradient?", "Explain recursion"); C did so for 0 of 3. The tool-call switch is a looser lesson-versus-direct decision than the prompt policy.
9. **A's key terms are too many to highlight.** It gave 11–24 terms per stretch, 1–4 of them not present in the text, and some were not terms ("rearrangement", "posterior probability calculation"). It needs filtering before any highlighting.
10. **B under-marks.** Asked for 2–5 marks, it gave 0–1 in 4 of 6 lessons. It produced 0 malformed marks and 0 marks inside maths or code, and 1 mark leaked into an ambiguous direct answer. As written, B adds little over C plus free selection.
11. **C's units are finer than "4–7 blocks".** C averaged 18 units per stretch, against A's 6. Each heading, paragraph and `$$` block becomes its own unit, so a lead-in sentence ("The chain rule says:") sits apart from its formula. The design needs a grouping rule: attach a heading to the block that follows it, and attach a formula to the sentence that introduces it.

## Recommendation

- **Keep C as the Slice 1 baseline.** It was fastest to the first unit, kept LaTeX native, had no failure path, and made no ambiguous question into a lesson. Add the grouping rule from finding 11, then measure units per stretch again.
- **Drop B as specified.** Revisit key-term discoverability later with a different trigger, for example a validated "key terms" line at the end of the stretch, measured against free selection.
- **Keep A as the reference for richer units (O7).** Before reconsidering it:
  - fix the sentinel (finding 7);
  - filter the terms (finding 9);
  - build per-unit argument streaming;
  - re-measure the ambiguous-prompt eagerness (finding 8) on the D12 eval set.

## Limits

- One run per prompt and only 15 prompts, so the rates are indicative only.
- No human judged teaching quality. "Stretch" detection is a text heuristic for B and C.
- The harness sends only two prompt blocks, with no tools, memory or knowledge-base context. Real chat turns are larger, so the absolute input-token counts are low. The deltas between arms still hold.
- Latency was measured from one Windows machine over the public network, at concurrency 3.

---

## Addendum (2026-10-29): stretch scope rule and grouping v2

Requested by the owner after TP2.3: re-run the spike with the TP4.2 rule ("at most 3 new concepts per stretch"), report the distribution and how coherent the units are, and do not relax G2 without evidence.

### What was run
- **Prompt variants.** Both run in arm C only, with the same 15 prompts, twice each (2 × 30 calls, 0 errors), on the same deployment and client as above.
  - **P1:** at most 3 new concepts per stretch; each concept led by a heading or bold line; formulas introduced by a sentence ending in ":"; a final `Next:` line for lessons only.
  - **P2:** P1 plus one clarification: "a short question such as 'What is X?' or 'Explain X' is a direct explanation unless the learner asks to be taught, asks for depth, or says they are starting from scratch."
- **Raw outputs.** `spike/results/rerun_3concepts.json` (P1) and `spike/results/rerun_3concepts_v2prompt.json` (P2).
- **Analysis scripts.** They were kept in the session scratchpad, outside the project tree, under the drafting rule. They import the unchanged harness. The rules they apply are written out in full below so the analysis can be rebuilt.
- **Grouping v1 (TP2.1 as first drafted).** R1 heading or bold line joins the next block; R2 a formula joins a lead-in ending in ":", and a following "where…" paragraph joins the formula; R3 list runs of up to 6 items.
- **Grouping v2 (proposed).** v1, plus three changes:
  - **R2c:** a formula also joins a lead-in that ends with "where", "gives" or "which gives", and a short connective line ("Then,", "So,", "Thus", "This is …", "Rearranging", …).
  - **R6:** a section that starts at a heading or a bold lead line keeps absorbing the following non-heading blocks, while the whole unit stays within 1,200 characters.
  - **R0:** the final `Next:` line is always its own unit, not explorable, and not counted. v2 below shows that without R0 the `Next:` line was absorbed into the last section, which is wrong.

### Results

| Prompt | Group | Stretch marker (`Next:` line) | v1 units: median (range), over 8 | v2 units: median (range), over 8 | v2 units over 1,200 chars |
|---|---|---|---|---|---|
| Original C | lesson (n=6) | n/a | 9 (8–10), 4 of 6 | 5 (4–10), 1 of 6 | 0 |
| P1 | lesson (n=12) | 12/12 | 6.5 (4–16), 3 of 12 | 4 (3–6), 0 of 12 | 0 |
| P2 | lesson (n=12) | 12/12 | 7 (5–13), 3 of 12 | 4 (4–6), 0 of 12 | 0 |
| P1 | direct (n=12) | **0/12** | — | — | — |
| P2 | direct (n=12) | **0/12** | — | — | — |
| P1 | ambiguous (n=6) | **4/6** (gradient ×2, recursion ×2) | — | — | — |
| P2 | ambiguous (n=6) | **2/6** (recursion ×2) | — | — | — |

The v2 counts include the `Next:` line absorbed into the last unit. With R0 the line is separate and uncounted, so the counted totals stay the same.

### Coherence (qualitative, read by the Elephant)
- **Why v1 over-fragments.** Worked derivations and examples split into "Then," / "So," / "This is Bayes' theorem." lines, each one a unit (P1 L2 and L6: 10 and 16 units). These pieces are not instructional units, and a learner would not explore them separately.
- **v2 units match the concepts the stretch announces.** For example, Bayes P1 rep 1 gives:
  1. intro;
  2. conditional probability;
  3. joint probability symmetry;
  4. derivation;
  5. term glossary (list);
  6. worked medical-test example (968 chars).

  LLM P1 rep 2 gives: intro; language modelling; tokens; probability and prediction. No unit joined two unrelated concepts in the 24 lesson outputs checked; every R6 merge stayed inside one heading-led section.
- **The over-grouping risk is a long worked example becoming one unit.** In these outputs it peaked at 968 characters, under the 1,200 cap. The learner can still select any sentence inside it, so free selection is the fallback for finer exploration.
- **The model's numbered bold lines** (`**1. …**`) are why R1 and R6 work. This relies on the TP4.2 prompt being followed. Without them (original C), v2 still left one stretch at 10.

### Conclusions and limits
- **G2 (3–8 units, median) is met in this sample with P1 or P2 plus grouping v2.** 24 of 24 lesson stretches fell in 3–6, against 15 of 24 with v1. The sample is small (6 prompts × 2 runs) and was tuned on the same prompts. E1 must confirm it on held-out prompts before G2 is considered satisfied.
- **The scope rule raised the ambiguous-lesson rate.** It went from 0 of 3 (original C) to 4 of 6 (P1) and 2 of 6 (P2). The P2 clarification was tuned on these same 3 ambiguous prompts, so its effect is unproven on held-out prompts. This is a G6 risk and needs an owner threshold.
- **Direct prompts: 0 of 24 carried a stretch marker** across P1 and P2.
- **Median time to first token** was 2.4 s for lessons in both variants. Median total time was 5.3–5.6 s. Median output was 265–329 tokens.
