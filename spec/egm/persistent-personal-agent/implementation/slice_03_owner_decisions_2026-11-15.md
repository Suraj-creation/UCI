# Slice 3 (N3 whole-parent accounting) owner decisions

Date: 2026-11-15. Branch `work`. This receipt records three owner selections made in the working session, before the Slice 3 design was written. It approves no design, file inventory, code, schema or activation. D01 to D14 and their follow-ups are unchanged.

| Decision | Question as put | Owner selection |
| --- | --- | --- |
| S3-D1 Ceiling scope | What should define the group that shares one ceiling above individual responsibilities? | **Operator-defined payer.** The operator lists named payers in a pinned accounting file, each with its member accounts and ceilings. Every responsibility charges its account's payer. An account with no payer cannot start work. |
| S3-D2 Schema evolution | Stores are created fresh, pinned and never upgraded; how should the schema evolve as slices add tables? | **Versioned levels, fresh-only.** One ordered registry of additive schema steps and a pinned configuration per level. A store is created at its level and never upgraded. In-place upgrade is built later, together with backup and restore fencing, before any store must outlive an evaluation. |
| S3-D3 Fixture numbers | Accept the proposed evaluation-only numbers? | **Accepted as proposed** (table below). This also confirms the Slice 2 limits already implemented (S2-D5). |

Unselected options as put: for S3-D1, one ceiling per user account, or per account and workspace; for S3-D2, building in-place upgrade now, or adding another hard-coded version; for S3-D3, a looser payer (2 open attempts, 96 fixture units) or owner-supplied numbers.

## Accepted fixture numbers

Evaluation-only values, not production policy.

| Level | Unit | Value |
| --- | --- | --- |
| Per responsibility, across all its scope versions | attempts | 4 |
| | checkpoint bytes | 1 MiB (1,048,576) |
| | fixture units | 40, of which 8 are a protected recovery reserve |
| Per attempt, reserved at claim | attempts | 1 |
| | checkpoint bytes | 278,528 |
| | fixture units | 16 |
| Per payer | open attempts at one time | 1 |
| | fixture units | 48 |

Confirmed Slice 2 limits (S2-D5): 3 attempts per assignment, 16 checkpoints per attempt, 16 KiB per checkpoint, 32 KiB proposal, 30 s lease, 2 registered workers, 1 worker command at a time, 250 ms worker transaction budget, 8 discovery rows, 500 ms discovery interval, 8 MiB handoff storage, 2 s browser read interval, 5 s sweep.

## Facts stated to the owner with the questions

- The ledger owner observes attempts, checkpoints and checkpoint bytes exactly. Unknown usage is exercised through one labelled fixture unit that only the worker reports.
- No tokens, money or provider calls exist. The recovery reserve can only be a protected portion that forward work cannot use, because nothing exists to spend it.
- A budget cannot be changed by revising the scope in this slice; a revision does not refill it.
- No store lives longer than 2.5 hours.

Next: the Slice 3 design and file list in one document, one independent design review, implementation, independent implementation review, results record.
