# Study Suggestions pilot evidence

Capability B1, Slice 02. Implements the first reporting step in the [Coworker programme](IMPLEMENTATION_PLAN.md#slice-02--collect-actual-study-suggestions-evidence). The [product metrics](../../../../research/research/aven/coworker-product-and-ux-spec.md#57-measuring-usefulness) define acceptance, completion, interruption, and learning outcomes. The [pilot authority contract](../../../backend/api-learning-offers.md) defines consent and stable holdout assignment.

## User experience and measurement

Learners continue to see the existing Study Suggestions and preferences. Without explicit visible consent they see no suggestions. A shadow check can answer whether a candidate would be relevant or well timed. It supplies no evidence about a learner opening, dismissing or learning from a shown suggestion. Once the visible phase is approved, a consenting learner can open the exact activity, prepare a private review, snooze, dismiss, correct, or stop suggestions for a source. Those actions keep their existing meaning and give no new permission to retain underlying material.

The pilot owner gets a separate report for each source. Each rate shows its numerator and denominator, including when the sample is empty. A missing measure remains distinguishable from zero successes. The owner can compare completion, dismissals and false interruptions with the documented benchmarks. For recall, show the two assignment arms and their difference in percentage points. Keep the raw values and denominators for a later review of sample quality. The report cannot roll out a feature or qualify an experiment by itself.

## Architecture decision

Use the repository's offline evaluation pattern under `tests/evals`. The pilot owner supplies aggregate counts from an approved, frozen observation window. The report accepts only a fixed schema and reads just the explicit JSON file. Ordinary application startup, workspace stores, learning records, consent screens and scheduling require no changes for this step.

A runtime event collector could reduce manual work but would need approved capture points, data lifetime and reliable measurement of display and learning outcomes. The existing offer sidecar describes evaluated candidates and dispositions with bounded history. A successfully evaluated candidate does not establish that anyone saw it. Existing acceptance and offer-qualification fixtures can supply synthetic examples for both phases. They cannot stand in for a consented study.

## Aggregate contract

The input is one UTF-8 JSON document. Unknown keys, malformed or duplicate keys, strings in place of counts, and booleans in place of counts are invalid. Invalid input produces a nonzero exit with a short generic error. Keep raw pilot exports out of this command.

| Field | Meaning |
|---|---|
| `version` | Integer 1 |
| `origin` | `fixture` or `pilot_aggregate`, declared by the preparer and carried into the output |
| `phase` | `shadow` or `visible`. A visible report can contain both visible and holdout recall counts |
| `window_start`, `window_end` | Timezone-aware ISO 8601 strings, start before end |
| `sources` | Nonempty object of distinct `mastery` and/or `practice` measurements. Do not add person, workspace or record identifiers |

For shadow each source accepts optional `eligibility`, `relevance`, and `timing`, each a tally with integer `count` and `sample`. The sample is the number actually reviewed for that measure. For example, relevance counts relevant candidates among candidates with a relevance label. `suppression` is an optional object with aggregate counts for `quiet`, `cap`, `duplicate`, `stale`, `opt_in_off`, and `access_lost`. Omitted measures have no collected evidence. An explicit zero sample records that the measure was considered and has no usable denominator. Shadow input rejects visible-specific fields.

Visible inputs can contain these fields, all per source:

| Field | Denominator and collection rule |
|---|---|
| `shown` | Distinct offers shown to the visible arm in the window, using the study's approved exposure observation |
| `accepted` | Of shown offers, the number accepted. Exclude replayed actions |
| `completed` | Of accepted offers, the number that met the current study-completion definition of two answers or completing the recap |
| `dismissed` | Of shown offers, the number dismissed |
| `interrupted` | Of shown offers, the number with a dismissal, stop-of-source or not-now decision. Count a shown offer once |
| `false_interruptions` | Of shown offers, the number marked wrong topic or already known. Count a shown offer once |
| `missed_opportunity` | Tally of sampled due objectives with no offer or self-started review within 48 hours |
| `study_completion_before`, `study_completion_after` | Each is a tally of due reviews finished within 24 hours. Each arm has its own due-review denominator |
| `help_dependence` | Tally of correct answers that used a hint or reveal. Individual trends remain part of the approved pilot analysis |
| `median_return_seconds`, `returned` | Optional pair. The median is a whole-second aggregate among `returned` offers, which must be positive when supplying a median |
| `visible_recall`, `holdout_recall` | Separate tallies of correct answers among later independent, unaided checks, attributed to original assignment. Include eligible objectives under a comparable follow-up window. Preserve missing follow-ups in the reviewed analysis |
| `suppression` | Same fixed reasons as shadow |

An outcome count requires its parent count and cannot exceed it. All counts are nonnegative integers. A tally's success count cannot exceed its sample. Rate percentages are rounded for display. Threshold comparisons use the exact fraction. Meaningful completion uses at least 50%, dismissal at most 20%, and false interruption at most 10% from the existing product spec. Learning effect is the visible recall share minus the holdout share when both have samples. No confidence or release decision is inferred. Compare assignment arms in the approved study, including withdrawals, missing follow-ups, possible overlap and actual coverage.

## Implementation and checks

1. Put parser, rate calculations and a CLI entry point in `tests/evals/study_suggestions/report.py`. Compute only from supplied validated counts. Provide a synthetic JSON example and assert that it stays labeled as a fixture.
2. Cover isolated shadow inputs, visible and holdout denominators, exact metric boundaries, absent and zero samples, too-large outcome counts, extra fields and duplicate keys. Exercise the CLI so parse errors stay clear and contain no submitted values.
3. Use the unchanged in-app fixture for desktop and emulated phone behavior. Record older Linux evidence separately from fresh runs. Physical-device coverage needs a physical device. Browser evidence represents product behavior under the supplied fixture.
4. Before supplying real summaries, the pilot owner approves the population, observation window, privacy boundaries and interpretation. **Pending** real sample and rollout evidence.

Run from the repository root with the project environment:

```powershell
python -m tests.evals.study_suggestions.report path-to-approved-counts.json
python -m pytest -q tests/evals/study_suggestions
```

## Implementation evidence

The report and synthetic fixture passed 15 tests each on Windows with Python 3.12.10 and 3.13.15. The checks cover the actual command, missing and zero samples, phase separation, holdout comparisons, invalid counts, duplicate fields, and an exact threshold near a rounding boundary. Real learner measurement remains **Pending**.

## Related product checks on work merge 19a6bd0b4

The Windows production package built and started. The Study Suggestions browser audit reached the scoped Mastery and Practice screens using desktop and a 360 px phone-sized Chromium context. It then failed to show Offer history within 30 seconds when the phone reopened the Inbox after a desktop correction. The phone displayed the read error and Retry. The backend log recorded successful offer reads. This result records the run before the timeout fix. The [earlier Windows and Linux evidence](../../../../research/research/aven/coworker-implementation-plan.md#step-2a-and-2b--study-suggestions) remains tied to its recorded commits.

The merged Chat History passed separate Chromium checks at 1440, 820 and 360 px using fixture data. These covered excerpts, workspace provenance, partial search and retry, and no horizontal overflow. Desktop keyboard navigation requested the exact message route. Physical-device coverage remains **Pending**.

## Offer History timeout follow-up

**✓ Done** for packaged Windows Chromium on a 1280 × 800 desktop and a 360 × 640
phone-sized context. A nine-second controlled response reproduced the previous
read error under the old eight-second limit. Overlapping foreground events also
reproduced a cancelled in-flight read. The Inbox now has a bounded 20-second read
deadline for history, and passive foreground refreshes share the read in flight.

The focused Study Suggestions and review-offer suites passed 23 tests. Packaged
build `mIB1OXHxKLEetqTSus_iq` passed the full `learning-offers-browser` audit
with one pass, zero failures, zero skips and zero retries. The phone received
the deliberately delayed history, saw the desktop correction, and undid it.
The audit also checked scoped learning destinations, history and source
withdrawal. It recorded zero model turns and outbound attempts and cleaned up
its synthetic fixture. Linux verification of this change, physical hardware and
consenting learner results remain **Pending**.

### Linux replay, 2026-11-23

The earlier Linux `learning-offers-browser` pass was at `d372af20d` on Debian 13.7 in QEMU, which predates the timeout fix in `8da1805`. This replay ran the same packaged phase from work branch base `261a657` on Ubuntu 24.04.5 LTS (kernel 6.18.44 x86_64). It used CPython 3.13.18, SQLite 3.53.1 and Node 22.23.5, with `TMPDIR` on writable ext4 at `/dev/vda`. The command was `python scripts/verify_responsibility_slice.py --phase learning-offers-browser`. Chrome for Testing 153.0.8010.12 at `/opt/pw-browsers/chromium` stood in for Playwright 1.57.0's pinned Chromium 143, so qualification on the pinned build remains **Pending**.

Each of three runs reported one expected result with zero skipped, unexpected or flaky results, one worker, zero retries and exit zero. Two of those runs happened after the effect-detail correction recorded in [backend tests](../../../tests/backend-tests.md), and none of the Offer History code changed. The 1280 × 800 desktop and the separately signed-in 360 × 640 phone used the unchanged audit. The phone's first full Offer History read was delayed by nine seconds through a single Playwright route fulfilled with the real backend response. The phone still showed the desktop's `already_know` correction and undid it, after which the desktop list showed the suggestion again. Fixture injection was limited to synthetic Alice and Bob accounts, Mastery and Practice records that `tests/responsibility/learning_offers_fixture.py` seeded into an evaluation workspace, that delayed read, and blocking of off-origin requests and non-app WebSockets. The companion fixture summary reported zero engine turns, zero outbound attempts and restored patches. The runner removed each owned evaluation home. With a fresh `DEEPTUTOR_HOME`, the focused Python store, signal and API suites (`tests/services/test_learning_offer_store.py`, `tests/app/test_learning_offer_signals.py`, `tests/api/test_learning_offers.py`) passed 24 tests.

Still **Pending**: the pinned Chromium build, Firefox and WebKit, physical hardware, and consenting learner results.
