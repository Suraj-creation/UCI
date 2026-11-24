# Companion execution amendment 02 — personal model inspection

Date: 2026-11-12. This reviewed C1 correctness correction preserves the original approved design/plan/47-file inventory and prior native-connection amendment. It supplies the read-only traversal needed to retain the caller's eligible personal model rows.

The existing personal catalog traversal calls `load()` on an existing file, which can normalize and save it. Its managed Codex filter also constructs the OAuth service, which can migrate credentials/create directories, and uses a credential read that creates/chmods storage and opens a writable auth lock. Switching only the shared catalog read cannot meet the approved companion inspection discipline. The first two-path proposal was rejected by independent review for leaving those effects intact.

The revised seven-path correction was independently approved before editing. It adds a no-ensure owner-path inspection using the existing owner decision; an opt-in personal selection snapshot; and a write-free credential/account-binding inspection that shares the existing parser/predicate. It validates lexical paths before redirect resolution, samples state before/after credentials and accepts only matching stable generations, including existing generation-zero semantics. Protected storage takes precedence, including empty/revoked stores. Safe legacy-only inspection never migrates and must recheck protected installation/settlement before accepting its result. Missing, unsafe, unreadable or unstable data fails conservatively. It creates no auth lock/client/cache, repairs no permissions, and calls no provider. Normal omitted-option and OAuth behavior stay unchanged; current eligible rows remain available and stale/other-owner rows remain excluded.

Add these seven C1 modification paths:

- `deeptutor/multi_user/paths.py`
- `deeptutor/multi_user/personal_models.py`
- `deeptutor/services/codex_auth/storage.py`
- `deeptutor/services/codex_auth/service.py`
- `spec/backend/multi-user.md`
- `spec/backend/services/codex_auth.md`
- `tests/services/codex_auth/test_storage.py`

Tests in the already planned settings-router file cover actual projection/guard traversal, owner eligibility, protected/legacy precedence and absence of writes. Existing credential-location tests run unchanged. New storage tests cover stable/missing/mismatching/interleaved generations, unsafe paths and unchanged trees. The independent candidate and review remain in the companion execution workspace as `catalog-read-amendment-v2-candidate.md` and `catalog-read-amendment-v2-review.md`.

Effective inventory is 57 paths: 11 creates, 44 modifications and two regenerations. C1 owns 19 paths. The seven additions supersede the unreleased two-path proposal; they are not added on top of it. Parent preserves the original 12-path task baseline and records pre-edit bytes of the seven additions before release. No route, provider, credential authority, serialized protocol, dependency or canonical store is added.

Ruling: use this sampled, write-free inspection under the existing auth writer protocol. Cost: concurrent/unsafe/unreadable state can temporarily withhold a personal model and require a fresh explicit inspection. This is not a new cross-process transaction or proof against arbitrary external filesystem replacement. Native request/workspace setup keeps its existing governed behavior; the new selection/catalog/account-binding traversal does not persist.

A separate C1 eligibility ruling excludes the existing automatic cross-endpoint OpenRouter TTS fallback from companion use. Its native adapter can POST `/audio/speech` then automatically POST `/chat/completions` after certain HTTP errors. Companion TTS therefore reports unavailable for that fallback adapter and refuses a guarded call. STT eligibility is independent, and existing unguarded callers retain their current behavior. Cost: that TTS target needs a separately reviewed single-attempt path and qualification before companion support; opening or refreshing the companion never chooses a replacement provider or changes preferences.

## Owning configuration contract supplement

A3 independently approved one additional existing C1 documentation path: spec/backend/services/config.md, the actual ModelCatalogService owner. A dated append documents read_selection_snapshot and default-preserving exact connection resolution; consumer API/voice contracts alone do not own that interface. Parent preserved the original document before release. No further production/API/schema behavior is added. Effective inventory is58=11creates45modifications2regenerations; C1owns20paths. The original47andpreviousA1/A2receipts remain historical. Cost: one necessary owning-contract update; all prior source-snapshot/history bytes remain intact. Review: model-catalog-owner-amendment-review.md in the companion execution workspace.


## Single native grant and policy cut

C1 review found that separate policy/options grant reads could write permissions and combine different revisions. A4 independently approves two further existing C1 source paths: deeptutor/multi_user/grants.py and deeptutor/multi_user/learning_access.py. A non-ensuring read shares native parsing/validation; one nonblocking G inspection captures the ordinary account's grant and native learner-preset basis for both model options and policy. Missing, disabled, unsafe or unverifiable ordinary identity withholds access. Existing pure identity reading supplies preset fallback without migration/repair; legacy request/writer behavior remains unchanged. Nonblocking acquisition avoids waiting on G while native voice can hold workspace activity. Existing C1 tests and multi-user contract cover the change. No new HTTP, provider or canonical authority is introduced.

Parent preserved both new before files in initial and fix1 baselines before release. Effective inventory is60=11creates47modifications2regenerations; C1owns22paths. Cost: busy or unverifiable native state temporarily withholds companion access until a fresh explicit check. This is a current permission cut under existing native writers, with no new blocking lock order. Pre-edit review: fix1-grant-inspection-review.md in the companion execution workspace. The original47andallpriorapprovalbytes stay frozen.

