# EGM specification verification

Snapshot: 2026-10-29 (Asia/Calcutta), HEAD `a31d82624c27d75f4e771d4fcb78dce16470b383`. [Blueprint](README.md), [all files/change status](FILE_MANIFEST.md), [scoped drift report](DRIFT_REPORT.md).

## Result and scope

The package-level documentation deliverables are complete: component contracts, area indexes, exhaustive transport/command/registry tables, frontend route/library ownership, root flows and source-backed verification evidence. The result is documentation under spec only. Application/provider/deployment tests were deliberately not executed; a static source contract is not a live compatibility or readiness result.

Final check totals are recorded below after the last source/document pass. The checks read every Markdown document in full and resolve its source references without importing application modules.

## Exhaustive inventories reconciled

| Inventory | Result | Evidence / interpretation |
| --- | --- | --- |
| Package component contracts | 207 | Seven required headings, nonempty final Verification; sources/splits are linked through13 area indexes |
| Eligible production code ownership | 2012 files, zero gaps | BFS/Git-ignore-filtered Python/JS/TS/shell/batch sources in deeptutor, deeptutor_cli, deeptutor_web, web, scripts and examples; tests/cache/dependencies/builds excluded |
| Service ownership | 520 Python files plus20 assets, no duplicates | All33 packages/loose modules across41 contracts; production config/test_runner.py is included despite its test-like name |
| Platform/domain/agent ownership | 615 source/resource files | 55 component contracts and4 indexes; shipped prompts/skills retained as explicit scope exceptions |
| Frontend ownership | 1037 source/assets, no duplicates | 54 component contracts and4 indexes; declarations/resources assigned to explicit owners |
| web/lib | 205 files exactly once | Subject sizes18 transport/auth,61 chat/session,63 learning/content,36 settings/workspaces,27 rendering/utilities |
| Backend explicit routes | 686 unique registrations | 677 HTTP +9 WebSocket,54 mounts; index and every router table reconciled to source |
| Saved OpenAPI | 676 HTTP identities | Normalize Starlette path converters; sole additional source HTTP route is the intentionally schema-hidden GET /api/knowledge-bases/list; no unaccounted saved-schema routes |
| Frontend routes | 62 page files +2 handler files /3 method paths | Route-group stripping, dynamic parameters, redirects and wrappers checked; these counts do not count layouts as pages |
| CLI | 76 command paths +1 chat callback | 13 group paths /12 Typer objects; skill/skills aliases both listed; names/options/defaults statically reconstructed |
| Tools | 101 descriptors /8 toggles /25 configurable built-ins | Names/classes and literal tuples compared independently; mount gates documented separately |
| Capability levels | 11 turn descriptors /14 loop extensions | Source table and factory semantics checked; factory invocation does not enforce extension-instance freshness |
| IM adapters | 16 concrete BaseChannel implementations | Helpers excluded; per-adapter credentials/transport/lifecycle/storage table checked |
| API schema validation | 240 class/field rows +16 validator methods | Field/default/inheritance rows and validator branch/normalization/raise/return behavior compared; six router documents include validator sections |
| Python distribution | 20 extras /2 public script entry points | Both full and CLI-only TOML metadata and reading extension entries inspected |
| Infrastructure | 2 Dockerfiles /5 Compose files /4 workflows /11 jobs | Service/build/port/mount/condition/trigger/step fields reconciled;12 raw service entries include overlays |
| Environment template | 4 assignment identifiers | Public template identifiers only; no values copied and no local .env read |
| Backend test layout | 861 tracked Python entries | Metadata/configuration and root conftest infrastructure; individual test bodies are not architecture evidence |

These count domains differ intentionally: resource-inclusive package ownership can include Markdown/YAML/JSON/assets, whereas the2012 production-code census is extension-filtered and excludes root manifests/test infrastructure. The historical preparation inventory used broader metadata roots and excluded the production test_runner file; its counts are not a new source invariant.

## Verification method

1. Fresh package authors analyzed complete file declarations/imports/ASTs, built exact file inventories and wrote observed boundary behavior. Long source files were read selectively around definitions/lifecycle/validation/control branches rather than being treated as verified from filenames.
2. All spec documents were read sequentially by the offline verifier. Checks cover titles, seven component headings, nonempty sections, final Verification placement, balanced fences, table widths and relative-target existence. The rag-indexing contract is checked as a component, not mistaken for an index.
3. Canonical Python selectors are resolved to AST-defined names/qualified class or nested methods/import aliases; frontend selectors are additionally checked with the installed TypeScript parser and re-export resolution. Configuration/asset selectors resolve to real declarations/markers. Ordinary lexical presence is distinguished from a behavioral proof.
4. Independent read-only reviewers rebuilt all route/CLI identities and checked signatures, fields, tuples, workflow/Compose declarations and targeted semantics. The API/infra/platform review compared946 explicit Python signatures and4148 Python selector occurrences across199 source files. The service reviewer independently checked five local Interface symbols in every one of41 contracts and520-source ownership. The frontend reviewer independently checked267 sample AST selectors across54 contracts, all62 page modules/two handlers and responsive/native-search evidence.
5. Review corrections were applied only to docs: schema disclosure versus execution authorization; factory invocation versus enforced freshness; DTO acceptance rules; SDK streaming/metadata/scoping; actual routes/redirects; per-process locks; parser selection versus readiness; memory failure/empty ambiguity; local subscriber DONE branch; provider deletion/content filtering; OAuth/microphone/progress/playback resource lifetimes. The corrected implementation behavior is documented rather than changing source to fit prose.
6. Final preservation checks compare non-spec tracked file hashes and Git status/index/HEAD with the execution baseline. Temporary analysis scripts/reviewer artifacts live outside the repository and are not product source.

## Source preservation

3873 eligible tracked non-spec files were hashed at execution start and checked again: zero changed files, zero missing files, zero tracked-diff bytes and zero staged-diff bytes. HEAD remains the recorded snapshot. Git status retains only the pre-existing unrelated untracked azure-openai-setup.json and untracked spec directory. The unrelated setup file was not opened or modified. Environment files, runtime data and the secret baseline were excluded from hashing/content analysis; public .env.example was processed only to extract its four names.

No git add/commit, application import, test/build, dependency install, CLI help invocation, Docker/Compose execution, provider request or publication was performed. Documentation-check scripts use standard-library AST/text/filesystem analysis and the already-installed TypeScript parser, not application modules.

## Behavioral verification limits

This verifies architectural package contracts and the specified exhaustive declarations against local source. It combines complete-file static parsing with focused raw implementation reads and independent boundary review. It is **not** a manual line-by-line semantic proof of all hundreds of thousands of implementation lines, a guarantee every internal branch is documented, or an executable provider/integration result. Large secondary implementation bodies and every book/research/learning/UI branch were not exhaustively manually reread. These limits are preserved in the per-contract Verification sections rather than converting unknowns into None or claiming tests passed.

The optional drift result is correspondingly scoped: known source/prose inconsistencies and detected contract errors were reconciled, while runtime/provider behavior remains unexecuted. A future configured runtime pass can use the genuine commands in the blueprint without mistaking names, test-file presence or static schema matches for passing execution.

## Final documentation check

Final complete verifier pass: **228 documents read, 207 component contracts, 2102 relative links, 13334 source-selector occurrences / 9341 unique selectors, 1795 cited source files read, zero errors and zero warnings**. Python selectors resolve through AST definitions; the author/reviewer TypeScript AST checks described above supplement the generic text-marker pass. The ownership/route/CLI reconciliation separately reports2012/2012 eligible code files owned, all205 lib files owned exactly once,686/686 backend route rows and77/77 CLI command/callback rows, with no missing or extra identities. Only the intentional schema-hidden KB/list alias differs from saved OpenAPI.

The manifest records207 created,18 updated and3 preserved Markdown documents. All new/modified files are under spec; the final source-preservation check still reports3873 unchanged tracked files, no missing source file, no tracked diff and no staged diff. Source selectors, links and Markdown are checked again after report creation. See the manifest for every created/updated/preserved document.
