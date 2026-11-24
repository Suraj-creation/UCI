# AVEN research generation 2026-11-13: capability maps and synthesis

Date: 2026-11-13. This generation supplements, and does not replace or edit, the frozen [2026-11-07 research](../2026-11-07/provenance.md) and the [2026-11-12 research](../2026-11-12/README.md). Their pins, findings, owner decisions and approval receipts stand. Nothing here is approved, implemented or executed.

## Pins and upstream delta

| Repository | Pin | Delta to the pin used by the November 12 work | Delta to the November 7 dossier pin |
| --- | --- | --- | --- |
| OpenDots | `46eaf96c9e3802adc972ceafd8f20f99bda34e70` | None | 5 commits, 3 files (README, screenshot, `package-lock.json`); no application source change |
| OpenMuse | `a4944f4c471d3dc93b8bfc060b5da309b5216ab2` | None | None (same commit) |
| OpenDuet | `edb912666beb113ebeba65b2884faa4af26da8c6` | None | 8 commits, 7 files: README, screenshot, five test files; no production source change |

Production behaviour of all three is unchanged since the earlier research. The READMEs now describe OpenDots and OpenDuet (and, on unmerged branches, OpenMuse) as community-maintained starters with OpenBot as the maintained line. Direct OpenBot and current OpenBot `main` were not re-read.

## Files

| File | Content |
| --- | --- |
| [capability-synthesis.md](capability-synthesis.md) | Unified capability map, cross-repository synthesis, per-reference lessons, traceability to AVEN requirements and decisions, tensions with D01 to D14, ranked candidate next steps (none approved), unknowns |
| [opendots/capability-map.md](opendots/capability-map.md), [opendots/evidence.json](opendots/evidence.json) | OpenDots capability table with file and line evidence |
| [openmuse/capability-map.md](openmuse/capability-map.md), [openmuse/evidence.json](openmuse/evidence.json) | OpenMuse capability table with file and line evidence |
| [openduet/capability-map.md](openduet/capability-map.md), [openduet/evidence.json](openduet/evidence.json) | OpenDuet capability table, with origin tags separating the bundled OpenBot copy from OpenDuet's own code |

## Method

- Static source reading of full-history clones at the pinned commits. Nothing was executed, installed, built or contacted; tests were read, never run.
- The LeanREA skill's evidence discipline was applied: Seen, Inferred and Unknown labels, inventory before targeted reads, bounded line ranges.
- The REA skill routes ordinary complete-source repository analysis to normal repository tools, so no reverse-engineering engine was used.
- The synthesis was checked against the AVEN governing documents (concept brief, requirements traceability, acceptance plan, U2, execution and security contract, readiness register, owner decisions D01 to D14 and follow-ups, Slice 1 results, companion design). Seven decision-relevant claims were also spot-checked against the local clones; all matched.

## Citation discrepancies

Four citations failed verification during evidence checking. They are recorded as "unknown" in the evidence files, the maps were not edited, and the synthesis treats them as Unknown.

| ID | Issue |
| --- | --- |
| OpenDots E04b | Branch-state claim wrong for `jerel/readme-point-to-openbot` (adds a screenshot) and for two branches outside the stated ranges |
| OpenDots E69 | "70 test files" is not supported; the tree lists 59 under `tests/` |
| OpenDuet E118b | Cited lines 520 to 521; the comment sits at 519 to 520 |
| OpenDuet E122b | Cited lines 15 to 16; the sentence sits at 14 to 15 |
