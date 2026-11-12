# Sources

All external sources were fetched or searched on 2026-11-08 by the research workstreams.
Where a workstream saw only a search excerpt or secondary source, the citing claim is
labelled [U] at the point of use.

## Repository evidence [R]

Paths are relative to `DeepTutor/` unless prefixed `DeepTutor-work/`.

| Area | Evidence |
|---|---|
| Stack | FastAPI + Next.js 16 App Router; `pyproject.toml`, `web/package.json` |
| Persistence | Raw `sqlite3`/aiosqlite with ad hoc migrations, e.g. `deeptutor/services/session/sqlite_store.py:592-1114`; no Alembic/SQLAlchemy |
| Identity | `deeptutor/multi_user/identity.py` (users in `data/system/auth/users.json`); `deeptutor/services/auth.py:46` (`AUTH_ENABLED`); JWT HS256 + bcrypt |
| Roles | `deeptutor/multi_user/models.py:9` (`admin|teacher|student|user`; only `admin` elevates) |
| Grants | `deeptutor/multi_user/grants.py:79` (`empty_grant` v2), `:120` (`learning_policy`), `:192` (`learner_grant`), `:316` (`validate_grant`), storage `data/system/grants/<user_id>.json` |
| Grant enforcement | `deeptutor/services/session/turns/request_preparer.py:399` (`apply_learning_policy`), `:464` (material check), `:590` (tool gate); `deeptutor/multi_user/knowledge_access.py` (KB resolution, `admin:kb:<name>`) |
| Book access | `book_permission` on the user record (`identity.py:38`, `:320`); `book_access.resolve_book` (`book_access.py:84`) |
| Guardians | `deeptutor/multi_user/guardians.py` (storage `data/system/guardians.json`; permissions `assign_materials, manage_restrictions, view_reports, reset_credentials`) |
| Learner profile | `deeptutor/multi_user/learner_profile.py`; injected at `services/session/turns/executor.py:603-610` |
| CSV import | `POST /api/auth/users/import` (`api/routers/auth.py:1707`); columns `username,password,preset`; max 500 rows; no audit entry |
| Sessions | `sessions` table has no owner/context column; context-like data lives in `preferences_json` (`course_id`, `workspace_id`) |
| Mastery evidence | `deeptutor/learning/storage.py:398-418` (`mastery.sqlite3` per scope); `mastery_learning_evidence`; `LearningEvidence` (`learning/models.py:172`); knowledge-point ids unique per path only (`objective_relations.py:70`) |
| Courses | `deeptutor/services/courses.py` (`courses.json` per scope; `CourseResource.kind` includes `knowledge_base, book`; `attach_resource` does not verify target existence) |
| Books | `deeptutor/book/models.py` (`Book`, `Spine`, `Chapter`, `ConceptGraph`); storage `book_<id>/` |
| Memory | `deeptutor/services/memory/paths.py` (`trace/`, `L2/`, `L3/` under the scope root); `TraceEvent` has no user/org field (`trace.py:36-64`); `memory_path_service_override` (`paths.py:34-44`) |
| Capabilities | `deeptutor/runtime/capability_catalog.py:25-60`; `runtime/registry/capability_registry.py:57-218`; manifest fields `core/capability_protocol.py:34-43` (no id/version/permissions) |
| Scoped tools | `deeptutor/runtime/registry/scoped_registry.py` ("tenant" = user overlay; allowlist at execute time) |
| Cron | `deeptutor/services/cron/service.py` (single elected leader, sequential `_tick`, owner key `chat:<user_id>`) |
| Coordination | `deeptutor/runtime/coordination/` (Redis leases, journal; no tenant field) |
| Usage ledger | `deeptutor/services/llm/usage_ledger.py:16-61` (`llm_calls`; tokens/timing; no cost, capability or user column; one file per account) |
| Audit | `deeptutor/multi_user/audit.py` (`data/system/audit/usage.jsonl`; write failures swallowed) |
| Nav | `web/components/sidebar/nav-entries.ts` (`PRIMARY_NAV`, `requires` = model capability, `surfaces` = learning policy) |
| Spec rules | `AGENT.md`, `CLAUDE.md`, `spec/README.md` (spec is source of truth); `spec/backend/multi-user.md` |
| Personal agent design | `DeepTutor-work/spec/egm/design_draft.md` L3-7 (not implementation-ready), L113 (hostile-tenant isolation a non-goal), L621/L761 (one deployment-wide canonical SQLite ledger), L645-660 (shared payer allowance), L721 (no per-account restore) |
| UCI research | `the-inevitable-vision-capabilities/REFERENCE_REPOSITORY_ADAPTATION_PLAN.md` (research only; §5.3 layered memory, learner state "forgettable") |

## External sources [S##]

### Tenancy, data, storage

- [S01] AWS Prescriptive Guidance, RLS for multi-tenant PostgreSQL — https://docs.aws.amazon.com/prescriptive-guidance/latest/saas-multitenant-managed-postgresql/rls.html
- [S02] PostgreSQL docs, Row Security Policies — https://www.postgresql.org/docs/current/ddl-rowsecurity.html
- [S03] PgBouncer features (transaction pooling limits) — https://www.pgbouncer.org/features.html
- [S04] SQLAlchemy 2.0 ORM events (`after_begin`) — https://docs.sqlalchemy.org/en/20/orm/events.html
- [S05] Citus data modeling (schema-per-tenant costs) — https://docs.citusdata.com/en/stable/sharding/data_modeling.html
- [S06] Salesforce multitenant architecture (metadata + flex columns) — https://developer.salesforce.com/page/Multi_Tenant_Architecture
- [S07] Twenty CRM, workspace schema table manager (real DDL per custom object) — https://github.com/twentyhq/twenty
- [S08] Directus collections service (real tables per collection) — https://github.com/directus/directus/blob/main/api/src/services/collections.ts
- [S09] Amazon RDS PostgreSQL extensions (no pg_jsonschema; pgvector 0.8.2) — https://docs.aws.amazon.com/AmazonRDS/latest/PostgreSQLReleaseNotes/postgresql-extensions.html
- [S10] PostgreSQL JSON types and GIN operator classes — https://www.postgresql.org/docs/current/datatype-json.html
- [S11] PostgreSQL NOTIFY — https://www.postgresql.org/docs/current/sql-notify.html
- [S12] Debezium outbox event router — https://debezium.io/documentation/reference/1.7/transformations/outbox-event-router.html
- [S13] Procrastinate queueing locks — https://procrastinate.readthedocs.io/en/stable/howto/advanced/queueing_locks.html
- [S14] Hatchet fairness — https://docs.hatchet.run/sdks/python-sdk/fairness
- [S15] Temporal task-queue fairness — https://docs.temporal.io/develop/task-queue-priority-fairness
- [S16] AWS: SaaS tenant isolation with ABAC and IAM — https://aws.amazon.com/blogs/security/how-to-implement-saas-tenant-isolation-with-abac-and-aws-iam
- [S17] Amazon S3 Bucket Keys — https://docs.aws.amazon.com/AmazonS3/latest/userguide/bucket-key.html
- [S18] pgvector README (filtering, iterative scans) — https://github.com/pgvector/pgvector
- [S19] Qdrant multitenancy guide — https://qdrant.tech/documentation/guides/multiple-partitions/

### Identity, authorization, provisioning

- [S20] Google Zanzibar (USENIX ATC '19) — https://research.google/pubs/zanzibar-googles-consistent-global-authorization-system/
- [S21] OpenFGA, CNCF project page — https://www.cncf.io/projects/openfga/
- [S22] Oso OSS repository (library deprecated 2023-12-18) — https://github.com/osohq/oso
- [S23] Aserto (Topaz backer) notice — https://www.aserto.com/contact-engineer
- [S24] OWASP Forgot Password Cheat Sheet (token rules) — https://cheatsheetseries.owasp.org/cheatsheets/Forgot_Password_Cheat_Sheet.html
- [S25] GitHub organization invitations — https://docs.github.com/en/organizations/managing-membership-in-your-organization/inviting-users-to-join-your-organization
- [S26] WorkOS invitations and identity linking — https://workos.com/docs/authkit/invitations ; https://workos.com/docs/authkit/identity-linking
- [S27] Microsoft MSRC, account pre-hijacking — https://msrc.microsoft.com/blog/2022/05/pre-hijacking-attacks
- [S28] Keycloak 26.0 release (Organizations) — https://www.keycloak.org/2024/10/keycloak-2600-released.html
- [S29] WorkOS pricing — https://workos.com/pricing.md
- [S30] Microsoft Entra claims validation (`tid`+`oid`, never email) — https://learn.microsoft.com/en-us/entra/identity-platform/claims-validation
- [S31] Entra SCIM compatibility — https://learn.microsoft.com/en-us/entra/identity/app-provisioning/application-provisioning-config-problem-scim-compatibility
- [S32] Google Workspace custom SCIM (beta) — https://knowledge.workspace.google.com/admin/users/advanced/automated-user-provisioning-with-custom-scim-profiles
- [S33] 1EdTech OneRoster 1.2 rostering information model — https://www.imsglobal.org/spec/oneroster/v1p2/rostering/info
- [S34] 1EdTech LTI Advantage — https://www.imsglobal.org/node/177591
- [S35] Google Access Transparency / Access Approval — https://cloud.google.com/security/products/access-transparency
- [S36] Zendesk, assuming end users — https://support.zendesk.com/hc/en-us/articles/4408894200474-Assuming-end-users
- [S37] AWS, control planes in multi-tenant environments — https://docs.aws.amazon.com/prescriptive-guidance/latest/agentic-ai-multitenant/employing-control-planes-in-agentic-environments.html
- [S38] OWASP draft: JWT revocation via `jti` denylist (PR, not final) — https://github.com/OWASP/CheatSheetSeries/pull/2101

### Education domain standards and platforms

- [S39] Canvas Blueprint courses — https://community.canvaslms.com/docs/DOC-11513-canvas-release-blueprint-courses-2017-06-24
- [S40] Open edX opaque keys (course runs) — https://pythonhosted.org/edx-opaque-keys/opaque_keys.edx.html
- [S41] Open edX ADR 0020, upstream/downstream content links — https://github.com/openedx/edx-platform/blob/master/docs/decisions/0020-upstream-downstream.rst
- [S42] Open edX CCX — https://docs.openedx.org/en/latest/educators/how-tos/enable_ccx.html
- [S43] Moodle cohorts and course restore — https://docs.moodle.org/en/Cohorts ; https://docs.moodle.org/en/Course_restore
- [S44] Google Classroom API structure — https://developers.google.com/workspace/classroom/guides/key-concepts/api-structure
- [S45] 1EdTech CASE 1.1 information model — https://www.imsglobal.org/sites/default/files/spec/case/v1p1/information_model/caseservicev1p1_infomodelv1p0.html
- [S46] Sunbird Knowlg framework service — https://knowlg.sunbird.org/learn/product-and-developer-guide/taxonomy-and-tagging/framework-service/faqs/create-framework
- [S47] xAPI specification overview — https://github.com/adlnet/xAPI-Spec/blob/master/xAPI-About.md
- [S48] cmi5 specification — https://github.com/AICC/CMI-5_Spec_Current/blob/quartz/cmi5_spec.md
- [S49] 1EdTech Caliper 1.2 — https://www.imsglobal.org/spec/caliper/v1p2
- [S50] Open Badges 3.0 — https://www.imsglobal.org/spec/ob/v3p0/
- [S51] Comprehensive Learner Record 2.0 — https://www.imsglobal.org/spec/clr/v2p0/
- [S52] W3C Verifiable Credentials Data Model 2.0 — https://www.w3.org/TR/vc-data-model-2.0/
- [S53] Ed-Fi teaching-and-learning domain (Course / CourseOffering / Section) — https://docs.ed-fi.org/reference/data-exchange/data-standard/model-reference/teaching-and-learning-domain/overview
- [S54] Ed-Fi education organization domain — https://docs.ed-fi.org/reference/data-exchange/data-standard/model-reference/education-organization-domain/overview
- [S55] EdSurge on Coursera for Campus (2019, likely dated) — https://edsurge.com/news/2019-10-04-mooc-pioneer-coursera-tries-a-new-push-selling-courseware-to-colleges

### Configuration engines and agent safety

- [S56] Terraform plan — https://developer.hashicorp.com/terraform/cli/commands/plan
- [S57] Kubernetes API conventions (spec/status, conditions, observedGeneration) — https://github.com/kubernetes/community/blob/master/contributors/devel/sig-architecture/api-conventions.md
- [S58] Kubernetes finalizers — https://kubernetes.io/docs/concepts/overview/working-with-objects/finalizers/
- [S59] Confluent Schema Registry compatibility modes — https://docs.confluent.io/platform/current/schema-registry/fundamentals/schema-evolution.html
- [S60] Salesforce Metadata API deploy (`checkOnly`) — https://developer.salesforce.com/docs/atlas.en-us.224.0.api_meta.meta/api_meta/meta_deploy.htm
- [S61] ServiceNow update set preview/collisions — https://www.servicenow.com/docs/r/application-development/system-update-sets/t_CompareLocalUpdateSets.html
- [S62] react-jsonschema-form releases (v6.11.1, 2026-11-05) — https://github.com/rjsf-team/react-jsonschema-form/releases
- [S63] JSON Forms releases (v3.8.0, React 19 peer) — https://github.com/eclipsesource/jsonforms/releases
- [S64] SurveyJS licensing (Creator is paid) — https://surveyjs.io/Licenses
- [S65] Airtable AI-generated elements (propose, then build) — https://support.airtable.com/articles/6845086569-ai-generated-interface-elements-in-airtable
- [S66] OWASP LLM06:2025 Excessive Agency — https://genai.owasp.org/llmrisk/llm062025-excessive-agency/
- [S67] MCP authorization specification — https://modelcontextprotocol.io/specification/2025-06-18/basic/authorization
- [S68] OpenAI Agents SDK human-in-the-loop — https://openai.github.io/openai-agents-python/human_in_the_loop/
- [S69] Anthropic, Building effective agents — https://www.anthropic.com/engineering/building-effective-agents
- [S70] Anthropic, multi-agent research system — https://www.anthropic.com/engineering/multi-agent-research-system
- [S71] Cognition, Don't build multi-agents — https://cognition.com/blog/dont-build-multi-agents
- [S72] IaC-Eval (NeurIPS 2024) — https://proceedings.neurips.cc/paper_files/paper/2024/hash/f26b29298ae8acd94bd7e839688e329b-Abstract.html
- [S73] arXiv 2512.14792 (IaC technical vs intent validation) — https://arxiv.org/html/2512.14792v1
- [S74] τ-bench (pass^k) — https://arxiv.org/abs/2406.12045
- [S75] AgentDojo (prompt injection via tool data) — https://arxiv.org/abs/2406.13352

### Privacy, regulation, LLM data handling (all legal points need counsel)

- [S76] PIB release, DPDP Rules notified — https://www.pib.gov.in/PressReleasePage.aspx?PRID=2190014
- [S77] AMS Shardul, DPDP enforcement phasing — https://www.amsshardul.com/insight/enforcement-of-the-dpdp-act-and-notification-of-the-dpdp-rules/
- [S78] DPDP Act s.9 (children) — https://dpdpa.com/dpdpa2023/chapter-2/section9.html
- [S79] DPDP Rule 10 (verifiable parental consent) — https://dpdpa.com/dpdparules/rule10.html
- [S80] DPDP Fourth Schedule (educational institution exemption) — https://www.dpdpa.com/schedule/schedule4.html
- [S81] DPDP Rule 7 (breach intimation, 72 h report) — https://dpdpa.com/dpdparules/rule7.html
- [S82] DPDP Rule 15 (cross-border) — https://dpdpa.com/dpdparules/rule15.html
- [S83] DPDP Rule 13 (Significant Data Fiduciary) — https://dpdpa.com/dpdparules/rule13.html
- [S84] King Stubb & Kasiva, DPDP compliance for SaaS — https://ksandk.com/data-protection-and-data-privacy/dpdp-compliance-saas/
- [S85] Nishith Desai, CERT-In FAQs (6 h reporting, 180-day logs) — https://nishithdesai.com/research-and-articles/hotline/technology-law-analysis/cert-in-releases-faqs-explaining-the-direction-on-cybersecurity-6139
- [S86] Khan Academy, Khanmigo chat history for teachers — https://support.khanacademy.org/hc/en-us/articles/15127248640525-How-do-I-view-my-students-Khanmigo-chat-history
- [S87] MagicSchool student safety flags — https://help.magicschool.ai/en/articles/9940070-how-does-magicschool-ai-ensure-student-safety-by-flagging-inappropriate-chats
- [S88] Google Workspace Updates, Gemini and NotebookLM for Education — https://workspaceupdates.googleblog.com/2025/04/notebookLM-and-gemini-app-core-services-for-education-customers.html
- [S89] OpenAI API, your data (retention, ZDR, India region) — https://developers.openai.com/api/docs/guides/your-data
- [S90] Azure AI Foundry deployment types — https://learn.microsoft.com/en-us/azure/foundry/foundry-models/concepts/deployment-types
- [S91] Azure OpenAI abuse monitoring — https://learn.microsoft.com/en-us/azure/foundry/openai/concepts/abuse-monitoring
- [S92] Anthropic, organization data retention — https://privacy.claude.com/en/articles/7996866-how-long-do-you-store-my-organization-s-data
- [S93] AWS Bedrock model region compatibility — https://docs.aws.amazon.com/bedrock/latest/userguide/models-region-compatibility.html
- [S94] Google Vertex AI generative AI locations — https://docs.cloud.google.com/vertex-ai/generative-ai/docs/learn/locations

### First customer public sources (published claims, not customer-confirmed)

- [S95] Fintech School, Fintech Launchpad programme page — https://fintechschool.in/programs/fintech-launchpad
- [S96] Fintech School terms and conditions (18+, Zoom, certificate rules) — https://fintechschool.in/terms-and-conditions
- [S97] Fintech School refund policy (cohort transfer) — https://fintechschool.in/refund-policy
- [S98] Fintech School about page — https://fintechschool.in/about-us
- [S99] Fintech School course list — https://fintechschool.in/courses/all
- [S100] Fintech School home page (partnerships, team programmes) — https://fintechschool.in/
