# Institutional Platform — Independent Decision Review (2026-11-08)

Status: **research review, not an approved design.** It sits upstream of the Wave 1
specification package (concepts brief → design draft → goldfish review) for the
AVEN institutional platform. Nothing here is implemented. No commit has been made.

Scope: independent evaluation of Q30–Q46 from the owner grilling session, the
cross-cutting gaps those questions missed, and the deliverables A–H requested in
the owner's research prompt of 2026-11-08.

## Reading order

| # | File | Deliverable | What it settles |
|---|---|---|---|
| 1 | [01_decision_review_q30_q46.md](01_decision_review_q30_q46.md) | A | Question-by-question review in the 12-part structure |
| 2 | [02_gaps_and_decision_register.md](02_gaps_and_decision_register.md) | B + C | Missing questions; the consolidated decision register (IP-D01…IP-D33) |
| 3 | [03_domain_model.md](03_domain_model.md) | D | Universal organization/environment model with Education as first environment |
| 4 | [04_adaptive_onboarding.md](04_adaptive_onboarding.md) | E | Discovery → draft → validate → preview → approve → publish → provision |
| 5 | [05_fintech_pilot_mapping.md](05_fintech_pilot_mapping.md) | F | Fintech Launchpad mapped to generic concepts, fact status separated |
| 6 | [06_walkthroughs.md](06_walkthroughs.md) | G | Training provider, licensed university program, company, school with minors |
| 7 | [07_roadmap.md](07_roadmap.md) | H | Reuse/change/isolate inventory, slices, spikes, dependency graph |
| 8 | [08_sources.md](08_sources.md) | — | External sources `[S##]` and repository evidence `[R]` |

The decision register in file 02 is the single list of decisions. Other files cite
decisions by ID (`IP-D##`) instead of restating them.

## Evidence labels

The repo's EGM labels apply.

- **[V] Verified**: supported by a cited external source fetched on 2026-11-08, or by
  repository code read on that date.
- **[P] Proposed**: a recommendation of this review. Not implemented and not validated.
- **[U] Unverified**: needs customer confirmation, legal review, a spike, or more research.

A website statement is never treated as a customer-confirmed operating fact. Every
legal point is [U] until qualified Indian counsel reviews it.

## How this review was produced

- Seven research agents covered nine areas on 2026-11-08: repository architecture, learning-domain
  code, existing specs/capabilities/memory, tenancy and data patterns, identity and
  authorization, education domain standards, DPDP/privacy/LLM data flows, configuration
  engines and agent safety, and Fintech School public sources.
- One synthesizer (this document set) reconciled them into a single architecture, so
  that parallel research could not produce competing domain models.
- External facts carry `[S##]` citations. Repository facts carry file paths.

## Headline changes to the earlier hypotheses

1. **Q35 is inverted.** The institution-context evidence log becomes authoritative in
   Postgres. The learner's local mastery store becomes working state that emits events.
   The learner keeps a frozen copy on departure. This avoids two authoritative stores.
2. **Q40 is revised.** There is one identity schema behind SQLAlchemy: Postgres in hosted
   mode, SQLite allowed for personal self-host. Two permanently divergent identity
   models are rejected.
3. **Q33 is strengthened.** Context is a first-class `ContextRef` record (zone, org,
   membership, run, activity, initiator), not a single string tag. It is server-assigned
   and never model-supplied.
4. **Q30 is reframed.** "Fintech as the first template" becomes "a universal education
   core configured for Fintech through a professional-programme starter template", with
   K-12 and higher-ed templates as must-pass fixtures.
5. **Conflict resolved (IP-D33, owner-accepted with amendments 2026-11-08).** The
   persistent-personal-agent design in `DeepTutor-work/spec/egm/design_draft.md` assumed
   one deployment-wide SQLite ledger. The ledger now keeps one logical model and contract
   with an adapter per profile:
   - SQLite for personal single-user installs.
   - PostgreSQL for hosted and dedicated deployments, with tenant scope, RLS, tenant-aware
     FKs and adapter conformance tests.
   - PostgreSQL recommended for self-hosted multi-user deployments.
   The `work`-branch design must be amended through its own EGM flow.
6. **New compliance facts.** DPDP Rules notified 13–14 Nov 2025. The main obligations
   commence 14 May 2027 [S76][S77]. No researched LLM provider guarantees in-India
   inference by default [S89][S93][S94]. "India residency" therefore means storage
   residency only until proven otherwise.

## Owner ruling and next step

- **Ruling (2026-11-08).** IP-D01–IP-D32 are accepted as proposed. IP-D33 is accepted
  with amendments. [U] items stay open as verification work.
- **Next.** The Wave 1 concepts brief at
  `spec/egm/institutional_platform/concepts_brief_institutional_platform.md`. Then the
  Wave 1 design draft and a fresh goldfish review (IP-D32).
