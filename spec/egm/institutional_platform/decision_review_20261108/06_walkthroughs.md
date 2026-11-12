# Deliverable G — B2B and B2B2C Architecture Walkthroughs

These are paper walkthroughs that test whether one substrate serves very different
organisations. They are not implementation commitments. For each, we check what changes
between organisations: only template data and policy, never L1 schema.

---

## 1. Professional training provider onboarding adult learners (B2B2C)

*Example:* Fintech School (see [05_fintech_pilot_mapping.md](05_fintech_pilot_mapping.md)).

| Step | Mechanism | Decision refs |
|---|---|---|
| Operator creates the org and invites the owner | Organization, OrgUnit, owner invite | IP-D16, IP-D26 |
| Owner selects template `professional-programme` | Environment from versioned template | IP-D02 |
| Programme structure configured | Definition v1, phase and session nodes, concept/case/lab slots | IP-D03, IP-D04 |
| Content uploaded with rights attestation | Resource registry, tenant S3, KB under tenant root | IP-D12 |
| Cohort created | Run pinned to v1, Period, schedule | IP-D03 |
| Roster imported | Import job, pending memberships, invites | IP-D26 |
| Learner uses AVEN in cohort context | ContextRef, grounded tutor, Zone 3 evidence | IP-D09, IP-D11 |
| Lead views progress | Evidence views per visibility matrix | IP-D10 |

**L1 changes needed:** none.

---

## 2. University delivering a licensed programme from an external provider (B2B2C, cross-org)

*Example:* a university offers Fintech Launchpad to its final-year BCom students for
credit. Fintech practitioners teach. University faculty coordinate.

| Step | Mechanism | Decision refs |
|---|---|---|
| Fintech (provider tenant) owns Definition "Launchpad" v3 | Definition with owner_org = Fintech | IP-D03 |
| A license is granted to the university for 1 year, 120 seats, content-locked, evidence sharing = aggregates | ProgramLicense (reserved) | IP-D25 |
| The university (host tenant) creates a Run pinned to Fintech v3 under the license | Run.host_org = university, Run.license_id set | IP-D25 |
| Fintech practitioners join as `guest_instructor` memberships in the university, scoped to that Run | Membership + Assignment scoped to Run | IP-D25, IP-D18 |
| University students are members of the university only | Membership in host org | IP-D01 |
| Bindings resolve to Fintech resource versions read-only via the license | ResourceBinding to another tenant's ResourceVersion through the license | IP-D12, IP-D25 |
| Evidence lives in the university tenant (Zone 3); Fintech sees aggregates per Run | Evidence authority with host; provider aggregate projection | IP-D11, IP-D25 |
| University grades credit using its own rules | Formal decision stays with the university | IP-D24 |

**L1 changes needed:** none. The license entity and the cross-tenant read path for
bindings are the only additions, and both are reserved.

**Open risks:**
- RLS policy for license-based cross-tenant reads of resource versions. This needs a
  dedicated, narrowly scoped policy plus tests.
- Contractual evidence sharing.

---

## 3. Company onboarding employees for internal capability development (B2B)

*Example:* a mid-size NBFC trains credit analysts. Employees are members; managers see team
progress.

| Step | Mechanism | Decision refs |
|---|---|---|
| Template `enterprise-learning` | Environment; age policy adult (employment) | IP-D02, IP-D07 |
| Business units and teams | OrgUnit tree (labels "business unit", "team") | IP-D01 |
| Competency framework (credit risk, KYC, RBI regulations) | Framework kind `competency`; internal policy documents as Resources | IP-D05, IP-D12 |
| Training programme "Credit analyst onboarding" | Definition with module nodes; Runs per intake | IP-D03 |
| Employees imported from HRMS CSV (SCIM later) | Import job; external_ids = employee id | IP-D26 |
| Managers see their team | Assignment (relation `manages` → OrgUnit) with evidence visibility per policy | IP-D18, IP-D10 |
| Personal space | Environment policy may disable it (employer-only tool) or keep it; learner notice reflects the choice | IP-D01, IP-D10 |
| Compliance completion | Reserved completion-rule template; employer is the authority | IP-D24 |

**L1 changes needed:** none. The B2B vs B2B2C difference is purely policy: who pays,
whether the personal space is on, and visibility defaults.

**Note:** employment-monitoring law and employee notice are [U] for counsel. Visibility
changes must never be silent.

---

## 4. School onboarding students, including minor-safety and governance requirements (B2B2C, minors)

*Example:* a Class 11–12 school with CBSE and ISC students and JEE/NEET programmes.

| Step | Mechanism | Decision refs |
|---|---|---|
| Template `k12-board` | Environment with age policy `minors` | IP-D02, IP-D07 |
| **Gate** | Publish is blocked until the consent flow exists and counsel signs off (DPDP s.9, Rule 10; Fourth Schedule exemption scope) [S78][S79][S80] | IP-D07 |
| Frameworks | CBSE Class 11/12 syllabus, ISC syllabus, JEE and NEET exam frameworks; cross-framework `exact_match_of` / `part_of` edges for overlapping concepts | IP-D05 |
| Definitions | "Physics 11 (CBSE)", "Physics 11 (ISC)", "JEE Physics" each a Definition; nodes = chapters/topics aligned to framework nodes | IP-D03, IP-D04 |
| Textbooks | Resources (e.g. NCERT, reference books) bound to chapter nodes with rights attestation; textbook ≠ syllabus | IP-D12, IP-D05 |
| Sections per year | Runs: "Physics 11 CBSE – Section A – 2026–27" pinned to the definition version | IP-D03 |
| Students and guardians | Student memberships `age_class` minor; GuardianLink with ConsentRecord (verifiable parental consent) | IP-D07 |
| Feature gating for minors | Environment policy: no behavioural profiling beyond educational exemption scope [U]; memory formation and learner-model inference limited per counsel; LLM routes restricted to ZDR/MAM | IP-D07, IP-D28 |
| Safety | Safety flags with excerpt to teacher and admin under the school's safeguarding policy; break-glass audited | IP-D10 |
| Personal space for minors | Disabled by default until The Inevitable's own fiduciary obligations and consent are resolved [U] | IP-D07 |
| Student moves section (Scenario G) | Enrollment `transferred` + new Enrollment; evidence stays with original Run context | IP-D03, IP-D11 |
| Textbook change (Scenario H) | New ResourceVersion/Binding; old evidence keeps old version refs | IP-D12 |

**L1 changes needed:** none. The school path adds consent tooling (guardian flow) and
stricter policy defaults. It reuses the guardian model from
`deeptutor/multi_user/guardians.py`.

---

## Cross-walkthrough check

| Concern | Training provider | Licensed university | Company | School |
|---|---|---|---|---|
| Template | professional-programme | higher-ed (host) | enterprise-learning | k12-board |
| Age policy | adult | adult (mostly) | adult | minors |
| Personal space | on | on | policy | off by default |
| System of record for enrollment | external LMS | university SIS | HRMS | school SIS or AVEN |
| Evidence authority | provider tenant | host tenant | employer tenant | school tenant |
| Cross-tenant | none | license (reserved) | none | none |
| L1 schema change | none | none | none | none |

The universal foundation holds in all four. Each difference is either template data or
environment policy.
