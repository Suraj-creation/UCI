# D03 embedded-engine comparison: bounded source evidence

Date: 2026-11-05 (Asia/Calcutta). Context: `work`, HEAD `410c82902c9a7fd5cb5b8da32de0bae2af4b6d51`. Newly authored repository/primary-document analysis; neither engine is selected or runtime-qualified.

## Gap, scope and reading method

D03-B selects a dedicated embedded ledger; the owner has now selected one ledger-owning UCI process and denied direct worker storage access. The engine is still explicitly open. That affects transaction, query/index, dependency, migration and D14 design, so it cannot be silently chosen as a later mechanical detail. This study prepares that owner choice without executing storage code.

Bounded targets were the root/CLI dependency declarations, existing session SQLite seams, and primary Python/SQLite/py-lmdb docs. The question was whether two concrete embedded mechanisms could be developed toward the canonical contracts and what new qualification/dependency work each entails. No package was installed, application imported, database opened, benchmark run, migration/backup performed or provider/account connected. Public documentation was read because the concrete engine comparison was a new evidence gap; old observations were not rerun as experiments.

## Fresh local observations

| Path and read scope | Exact SHA256 | Observation and limit |
| --- | --- | --- |
| [Root project metadata](../../../../pyproject.toml), Python/dependency declarations | `141a789ae6cc1d2de7eafe198b7e41058bd3619d6b6d8a803cc2bfef311fb0a7` | Declares Python `>=3.11,<3.15` and `aiosqlite>=0.19.0`. This is a dependency declaration, not a qualified ledger driver/configuration. |
| [Requirements entry](../../../../requirements.txt), dependency search | `b8fde3a4d98677b6d547141be3001dd43499eabce30062b9dd2a0928adcd964a` | Included in the direct LMDB declaration search; transitive/installed dependency trees were not audited. |
| [CLI project metadata](../../../../packaging/deeptutor-cli/pyproject.toml), Python/dependency declarations | `3d3c716352df2f6bd617e5a0699fefcbbbf186fe7ba48814b0324e8c4b8b87af` | Has the same Python range and declared `aiosqlite` seam. No package/environment was modified. |
| [SQLite session store](../../../../deeptutor/services/session/sqlite_store.py), import, constructor 251-284, runner/connection 1118-1154, submission transaction 1184-1219 and bounded transaction/index search | `ede7c38cbd44cba456a13af27e8519410d8cf60c672ff44f3c1957baca8419a0` | Uses stdlib `sqlite3`, process-local serialization, explicit transactions and SQL constraints. The constructor owns chat-history paths; those paths, timeout/pragma values and conversation lifetimes are not selected for the new ledger. No methods were called. |

`rg -n -i '\blmdb\b' pyproject.toml requirements.txt packaging/deeptutor-cli/pyproject.toml deeptutor` returned no matches (exit 1, the no-match result). This supports absence in that direct declaration/source scope, not a claim about every possible transitive dependency. LMDB would require a new explicitly qualified direct binding/integration, not assumed reuse of an existing canonical adapter.

## Primary documentation observations

These are documented mechanisms, not AVEN runtime findings. Each link supports only its associated bounded statement.

- SQLite's transaction reference documents concurrent readers and a single concurrent write transaction. Owner-process command serialization must still handle transaction/error/unknown-disposition outcomes. [SQLite transactions](https://www.sqlite.org/lang_transaction.html).
- SQLite atomic-commit documentation explains journal-based atomicity and storage/flush assumptions; journal/sync/host support must be qualified rather than inferred from a successful commit call. Its rollback-mode explanation is not a selected journal configuration. [Atomic commit](https://www.sqlite.org/atomiccommit.html).
- SQLite offers a database backup API. That engine-local primitive is not D14 coordination across artifacts, memory and other participants, and does not select live backup over the approved coordinated direction. [Backup API](https://www.sqlite.org/backup.html).
- Python's versioned 3.11 docs describe the `sqlite3` interface and connection/transaction controls. They support the local reuse seam, not a declaration that all target runtimes or compiled SQLite versions are qualified. [Python 3.11 sqlite3](https://docs.python.org/3.11/library/sqlite3.html).
- The py-lmdb primary docs describe an ordered key/value interface, one concurrent writer and transactions across named databases. They explicitly distinguish this model from a relational query/schema/index model. They also document binding/engine/data-format and configuration differences that require qualification. No throughput or comparative safety claim is adopted. [py-lmdb documentation](https://lmdb.readthedocs.io/en/latest/).

## Architectural implications and strongest objections

| Candidate | Evidence-backed mechanism | Proposed AVEN work and objection; not a measured comparison |
| --- | --- | --- |
| SQLite | Embedded SQL transactions and existing local Python/session usage. | A dedicated responsibility schema/command implementation could use SQL constraints/queries for the accepted bundle, idempotency, claims, polling and accounting. This is a design inference, not implemented reuse. Reusing a familiar engine does not prove the command, durability, performance, cost or complete-mediation contracts. |
| LMDB | Transactional ordered key/value records behind an owner process. | A candidate design would need explicit key/index/read-model, uniqueness and validation mappings maintained with the canonical transaction. This is inference from the data model. No measured AVEN workload need for this new direct dependency is established; support, capacity, format/version, migration and invariant work remain unqualified. |

Neither engine provides trusted actor/workspace roles, parent lifecycle, scope/control fencing, exact-action permission, current-authority handoff, shared-account limits or original-effect reconciliation by itself. These remain UCI command/dispatcher contracts under D01-D14. The owner process is not automatically the effect sender, memory writer or public API. All external mutations still require D06; all integrated backup promises still require D14.

For either candidate, formal design must qualify a declared engine/driver/OS/storage/version boundary; durable acceptance and unknown-commit recovery; atomic parent/grant/account reservations and idempotent settlement; current version/owner fencing; bounded polling; errors/capacity/corruption behavior; schema/format upgrade and downgrade; D12 correction/deletion and D14 consistent capture/restore. No journal mode, sync flag, connection policy, size limit, timeout, schema, index, binding release or file format is selected here.

## Source provenance and limits

| Source actually opened | Observed scope/version and disposition |
| --- | --- |
| [Python versioned sqlite3 page](https://docs.python.org/3.11/library/sqlite3.html) | Displayed Python 3.11.18 docs; selected interface/connection/transaction sections. The initially opened unversioned page displayed 3.15.2, outside the repository's declared range, so it is not used as target compatibility evidence. No runtime version is selected. |
| [SQLite transaction](https://www.sqlite.org/lang_transaction.html), [atomic commit](https://www.sqlite.org/atomiccommit.html), [backup](https://www.sqlite.org/backup.html) | Current public pages; selected mechanism/assumption sections. These are not version-pinned compiled-engine or storage-failure test results. |
| [py-lmdb latest](https://lmdb.readthedocs.io/en/latest/) | Displayed binding docs 3.0.1; selected overview/model/version-compatibility sections. Exact binding/engine/format and target-platform support remain unselected and unqualified. |
| [py-lmdb release alias](https://lmdb.readthedocs.io/en/release/) | Displayed older docs 1.4.0; selected transaction/durability/copy/limit passages were inspected but are not assumed identical to latest or used to qualify a target binary. |
| [Binding repository](https://github.com/jnwatson/py-lmdb) and [build metadata](https://raw.githubusercontent.com/jnwatson/py-lmdb/master/pyproject.toml) | Context/build metadata only; unpinned source, not a full semantic audit, installation or support commitment. |
| `https://www.lmdb.tech/doc/` and `https://lmdb.tech/doc/` | Primary engine-manual attempts timed out/were inaccessible through the browsing tool. No unseen manual content is claimed reviewed. Binding-author docs above support the bounded candidate facts; lower-level/version-specific evidence remains required before qualification. |

Web observations were read through the browsing tool, not saved as byte-identical HTML inputs; no raw-page SHA256 or historical review equivalence is claimed. Local hashes above identify exact repository bytes, not the dynamic pages. Prior source study, frozen manifests/reviews and validation remain unchanged. This new study is author analysis with primary links, not independent/Goldfish review or runtime acceptance.

## Owner gate

The [D03 access receipt](decisions/d03_ledger_owner_access.md#next-consequential-gate-d03-embedded-ledger-engine) presents SQLite versus LMDB as unselected directions. No ranking, default or implicit new dependency adoption is made. Engine selection would not approve the complete specification or Step 5; command/handoff bindings, explicit policy inputs and qualification remain required.
