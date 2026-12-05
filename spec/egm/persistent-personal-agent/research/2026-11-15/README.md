# AVEN research generation 2026-11-15: failure-fixture catalogue and upstream delta check

Date: 2026-11-15. This generation supplements, and does not replace or edit, the frozen [2026-11-07 research](../2026-11-07/provenance.md), the [2026-11-12 research](../2026-11-12/README.md) and the [2026-11-13 research](../2026-11-13/README.md). Their pins, findings, owner decisions and approval receipts stand. Nothing here is approved, implemented or executed.

## What this generation adds

- A failure-fixture catalogue: candidate N1 of the [2026-11-13 synthesis](../2026-11-13/capability-synthesis.md#7-candidate-next-steps-for-owner-review), written as AVEN acceptance fixtures with AVEN assertions derived from the [acceptance plan](../../acceptance_plan.md), [U2](../../u2_workload_decision.md) and [execution and security](../../execution_and_security.md). No reference code is imported.
- An upstream delta check of the three reference repositories against the pins used on 2026-11-13.

## Pins and current upstream HEADs

| Repository | Pin (unchanged) | Current HEAD at this check | Delta pin to HEAD |
| --- | --- | --- | --- |
| OpenDots | `46eaf96c9e3802adc972ceafd8f20f99bda34e70` | `0e706ab3686fee50e9f26befc6df2aac2c2b1422` | `README.md` only, 4 insertions and 4 deletions; two commits renaming OpenMuse to OpenFuse in README text and links |
| OpenMuse (now OpenFuse) | `a4944f4c471d3dc93b8bfc060b5da309b5216ab2` | `7771e2db03a4b25d8bc8ee32f7a5c0dddafe3bfc` | 120 files, +530 and -376; legacy-name compatibility (see below) |
| OpenDuet | `edb912666beb113ebeba65b2884faa4af26da8c6` | `b32ec102d5ca9a872f09620e30076134c7b99621` | 3 files, 5 insertions and 5 deletions: README, one onboarding route and its test, product name and link text only |

The catalogue stays at the pins. OpenDots and OpenDuet are confirmed text-only changes. OpenDuet's changes touch no server, queue or approval code.

## Upstream delta findings

OpenMuse HEAD is "Ship the product as OpenFuse without breaking existing installs (#224)". It is not a pure rename: it adds compatibility with the old product name. The behavioural changes read in the changed files were:

- `apps/server/src/computer.ts`: a brand function selects `openmuse` or `openfuse`. Container, volume and label names and the files-script path derive from it. Deployment resolution now also reads or creates a `computer-name` file, and keeps legacy names when a signing key exists without it.
- `apps/server/src/computer-backend.ts`: the default image is `openfuse-computer:local`. An existing container is attached if its image is in a list that, for legacy installs with no `COMPUTER_IMAGE`, also includes `openmuse-computer:local` (before: strict equality with one image).
- `apps/server/src/computer-e2b-desktop.ts`: temp-file names and labels renamed; the setup path now derives from the files-script path.
- `apps/server/src/config.ts`: the image default moves to the backend; the data directory falls back to `.openmuse` only if `.openfuse` is absent; the access key is read from `OPENFUSE_ACCESS_KEY` then `OPENMUSE_ACCESS_KEY`; a legacy-names flag is added.
- `apps/worker/src/index.ts`: browser-profile directory renamed with a legacy fallback.
- The credential vault (`packages/integrations/src/vault.ts`) seals with a new additional-authenticated-data string and decrypts with the new then the legacy string; the `[OpenMuse choice]` action prefix becomes `[OpenFuse choice]` with both accepted on parse. Tests were added or changed for each, plus one for legacy installs keeping their computer.

Net: name resolution, path and environment fallbacks, a widened image allow-list for legacy installs, and decrypt and parse fallbacks changed. The worker claim, lease, approval and receipt code (`engine/worker.ts`, `actions.ts`, `db.ts`, the computer lease logic) is untouched apart from name strings. **No claim, lease, approval or receipt semantics changed** (Seen in the diff of the requested files). Inferred: the catalogue's citations at the old pins remain valid at HEAD for those mechanisms. Unknown: whether the compatibility paths are tested beyond the tests named; none was run.

## Files

| File | Content |
| --- | --- |
| [failure-fixture-catalogue.md](failure-fixture-catalogue.md) | 22 failure classes (14 from the references, 8 AVEN-only), 95 fixtures with AVEN setup, assertion, mapping, reference intent and first slice, a coverage-gap section and the fixtures N2 must cover |

## Method

- Static reading of full-history clones at the pinned commits, plus `git diff` of the pins to current HEADs for Part A. Nothing was executed, installed, built or contacted; tests were read, never run, so a test name shows intent, not passing behaviour. Name-only rows stay marked.
- The LeanREA skill's evidence discipline: Seen, Inferred and Unknown labels, inventory before targeted reads, bounded line ranges (end lines approximate).
- The REA skill routes complete-source repository analysis to ordinary repository tools, so no reverse-engineering engine was used.
- Reference tests were de-duplicated from 106 raw rows into the reference-derived fixtures; AVEN assertions come from the AVEN contracts, not from reference behaviour, and conflicts (lease-expiry takeover, blind retry, "skipped" closure) are stated in the catalogue. Not inventoried and left for a second pass are listed in its Coverage gaps section.
