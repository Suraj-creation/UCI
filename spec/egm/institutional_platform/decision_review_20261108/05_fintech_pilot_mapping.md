# Deliverable F — Fintech School Pilot Mapping

Fintech School is the first customer, not the product definition. Every row below is
either a generic platform concept or tenant configuration. None is a schema element.

Fact labels:
- **[V-pub]**: published on fintechschool.in on 2026-11-08 [S95]–[S100]. Not
  customer-confirmed.
- **[U-cust]**: needs customer confirmation.
- **[P]**: platform design.

## 1. Facts

### Published facts [V-pub]

| Fact | Source |
|---|---|
| Programme: "Professional Certificate in FinTech" (Fintech Launchpad). 15 weekends, 30 live hours (2 h/weekend). | [S95] |
| Structure: 3 phases. Phase 1 "Foundations" (weekends 1–3), Phase 2 "Payments, lending and insurance" (4–8), Phase 3 "Wealth, data, regulation and new tech" (9–14). Weekend 15 is Demo Day. | [S95] |
| Each session pairs one concept, one Indian case and one hands-on lab. Sessions are tagged Finance, Technology or Regulation. | [S95] |
| Delivery: live online on Zoom. Recordings shared within 24 h. A learner community handles questions between sessions. | [S95][S96] |
| Cohorts exist, with limited seats allotted first-paid and one free transfer to the next cohort before session 1. | [S96][S97] |
| Learners must be 18+, with one account per person. Target groups: final-year BCom/BBA/MBA/PGDM/engineering students, graduates up to 3 years into work, BFSI staff, IT/analytics professionals. | [S95][S96] |
| Tools: Excel, Python (Colab), Figma, Power BI, Postman, AI assistants. 15 labs with templates and datasets. | [S95] |
| Certificate: attend the required share of live sessions and submit the labs. Unique verifiable ID. Completion certificate; no placement guarantee. | [S95][S96] |
| Demo Day: small teams deliver a Figma prototype, an Excel model and a Python insight. | [S95] |
| Own "Fintech School LMS" with login and registration. Payments via Razorpay. Fee ₹4,000. | [S99] |
| Named lead: Kiran Kumar K V (Founder/CEO, programme lead). Other teaching by unnamed practitioners. | [S98] |
| Announced specialist programmes (Digital Lending, Payments, RegTech, WealthTech, AI in FS), academic partnerships with universities, and custom team programmes. | [S100] |
| Operated by Manvantara Ventures Private Limited, Devanahalli, Bengaluru. | [S97] |

### Customer confirmation checklist [U-cust]

These answers fill the readiness facts (IP-D08). Each is marked mandatory or optional for
the go-live gate.

| # | Question | Gate |
|---|---|---|
| C1 | Which cohorts will use AVEN, when do they start, and how many learners and instructors per cohort? | provision |
| C2 | Does every cohort follow the published 15-session plan, or do sessions vary per cohort? | publish |
| C3 | Will you provide a roster export per cohort (columns, external user id, email)? | provision |
| C4 | Are all pilot learners 18+, including any university or corporate partner cohorts? | publish |
| C5 | Which content may AVEN ingest (reading notes, case studies, lab templates, datasets, recordings), and do you hold rights to it? | provision |
| C6 | Where are labs submitted today (LMS, Colab, email)? Should AVEN hold lab submissions or only give formative feedback? | publish |
| C7 | What should AVEN return to you: aggregate progress, learner-level evidence, a CSV cadence? | go_live |
| C8 | Who in your team is the programme lead / advisor, and who are the instructors per cohort? | provision |
| C9 | What does pilot success mean (e.g. learner usage, lab completion, Demo Day quality, instructor time saved)? | go_live |
| C10 | Any data-residency, retention or contractual requirements from your partners? | go_live |
| C11 | Will learners access AVEN from your LMS (link) or directly? | provision |
| C12 | Should the tutor see recordings or transcripts of live sessions? | optional |

## 2. Mapping to the generic domain model

| Fintech reality | Generic concept | Tenant configuration (not schema) | Status |
|---|---|---|---|
| Fintech School | Organization (category: training provider) | name, region `ap-south-1`, data region India | [P] |
| Single programme team | OrgUnit (one, label "school") | — | [P] |
| Education environment | Environment from template `professional-programme@1` | adult-only age policy; personal space enabled; default visibility matrix | [P] |
| Fintech Launchpad | Definition (`kind_label` programme) | title, owner org | [V-pub] structure |
| Programme as published | DefinitionVersion v1 | — | [U-cust] C2 |
| 3 phases | DefinitionNode, `node_label` "phase" | titles from [S95] | [V-pub] |
| 15 weekend sessions | DefinitionNode, `node_label` "session" | titles; facet Finance / Technology / Regulation from a tenant vocabulary | [V-pub] |
| Concept + case + lab per session | ActivitySlot ×3 per session node (concept, case, lab) | lab slot carries template/dataset bindings | [V-pub] |
| Demo Day | DefinitionNode "session 15" with a `project` slot (team) | team grouping via Group | [V-pub] |
| Six programme outcomes | Framework (internal competency, kind `competency`) with nodes; session nodes `align_node` to them | outcome texts | [V-pub] |
| A cohort | Run (`display_label` "cohort") pinned to v1 | period, schedule (dated sessions), Zoom links as RunSchedule `external_link` | [U-cust] C1 |
| Weekends | Period tree (cohort period → weeks) | dates per cohort | [U-cust] |
| Recordings | Resource (kind recording or link) bound to session node per Run | link only unless C12 | [U-cust] C12 |
| Reading notes, cases, lab templates, datasets | Resource + ResourceVersion + ResourceBinding to nodes | rights attestation per upload | [U-cust] C5 |
| Learners | Person + Membership (`learner`, `age_class` adult) + Enrollment in Run | via roster import + invites | [U-cust] C3 |
| Programme lead | Membership `advisor` (display label "Programme lead") | — | [V-pub] person; [U-cust] role |
| Practitioner instructors | Membership `instructor` + Assignment (instructs → Run) | — | [U-cust] C8 |
| Learner community | external; not modelled in pilot | — | [P] defer |
| Certificate | external; reserved Award / CompletionRule | — | [P] reserve (IP-D24) |
| Attendance | external (Zoom/LMS) | — | [P] |
| Payment, refunds, transfers | external (Razorpay/LMS) | transfer = Enrollment `transferred` + new Enrollment, driven by roster | [P] |
| University partnerships / team programmes | ProgramLicense (reserved) or separate host tenant | — | [P] reserve (IP-D25) |

## 3. What is generic vs Fintech-specific

| Generic platform (built once) | Fintech-specific configuration (data) | Pilot-only integration | Future capability |
|---|---|---|---|
| Organization, OrgUnit, Environment, Membership, roles | org profile, unit name, role display labels | roster CSV import from Fintech LMS export | LTI 1.3 launch from their LMS |
| Definition/Version/Node/ActivitySlot/Run/Period/Enrollment | 3 phases × 15 sessions, concept/case/lab slots, facet vocabulary | evidence summary CSV export | xAPI/CLR export |
| Framework/NodeEdge | six outcomes as an internal framework | Zoom links as resources | recording ingestion |
| Resource registry, tenant S3, KB under tenant root | uploaded notes, cases, labs, datasets | — | shared licensed catalog |
| ContextRef, Zone 3 evidence log, visibility matrix | adult-only policy | — | safety classifier (for minors) |
| Changeset engine, reconciler, readiness model | readiness answers C1–C12 | operator-assisted configuration | onboarding agent (S6) |
| Invites, claim flow | email templates with Fintech display name | — | SSO/SCIM |
| Completion/award reserved | certificate rule recorded as text only | — | completion-rule engine, Open Badges 3.0 |

## 4. Pilot learner experience (target)

1. The learner receives an invite from "Fintech School on AVEN", proves inbox control and
   sets a password.
2. The learner opens AVEN. The context switcher shows **Fintech School · Launchpad cohort
   <n>**, and the personal space is also available.
3. In the cohort context, the tutor:
   - is grounded in that session's bound resources (concept notes, case, lab template);
   - knows the schedule (current session);
   - gives lab help and formative feedback;
   - records evidence events as advisory.
4. Personal questions asked in the personal context stay private. The learner can choose
   "use my personal memory here" inside the cohort context.
5. The learner can see what Fintech School can see: progress evidence, not chats.

## 5. Pilot instructor and lead experience (target)

- **Programme lead:**
  - configures the programme with operator help;
  - imports rosters;
  - binds resources;
  - views cohort-level progress and evidence by session and outcome;
  - exports a CSV.
- **Instructor:** sees evidence for their assigned cohort only, and learner-shared
  conversations. They cannot see transcripts otherwise.

## 6. Pilot success measures (proposed, confirm with C9)

- Configured programme published and provisioned with all conditions `Ready`.
- At least 80 % of invited learners claim their accounts [U — the hypothesis must be
  confirmed].
- Weekly active learners per cohort and sessions with tutor use.
- Instructor-reported usefulness of evidence views.
- Zero cross-tenant or cross-zone access findings in tests and audit.
- Measured cost per active learner per week (IP-D29), reported, not targeted.
