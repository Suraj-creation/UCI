# Web types

## Overview

Ambient browser File System Access declarations used by directory-based chat history import; these extend the global browser TypeScript interface.

## Key files

This contract owns 1 eligible files, including nested modules/assets listed below. Test implementations and ignored build/dependency output are excluded.

| Source file | Declared boundary |
| --- | --- |
| `web/types/file-system-access.d.ts` | Ambient FileSystemHandle, FileSystemDirectoryHandle and Window extensions; empty module marker |

## Interface

- Consumers: `[web/lib/chat-import/index.ts:pickAndScan]` and `[web/lib/chat-import/agent-store.ts:ensureReadPermission]` use the optional directory-picker/permission surface; ambient types do not implement it.

- `[web/types/file-system-access.d.ts:FileSystemHandle]` adds optional query/request permission methods; `[web/types/file-system-access.d.ts:FileSystemDirectoryHandle]` adds async `values`/`entries`; `[web/types/file-system-access.d.ts:Window]` adds optional `showDirectoryPicker`. These are ambient global interfaces, not module runtime exports.

- `web/types/file-system-access.d.ts` uses `export {};` to make the ambient declaration file a module; it forwards no runtime binding.

## Depends on / used by

External imports: None declared.
Cross-contract implementation dependencies: None declared by import statements.
Observed direct importers: No direct importer found in the eligible JS/TS inventory; framework discovery, dynamic import and asset use are separate mechanisms.

## Invariants

- The declaration file extends only the File System Access surface used by import; directory picking remains optional because browser support is runtime-dependent. The file has no emitted runtime behavior.


## Side Effects

None. This ambient declaration file emits no runtime code.

## Verification

- Static evidence: complete files were parsed without importing the application; declarations/import relationships and explicit call/failure sites above were extracted from source. Behavioral paragraphs are grounded in the named implementations. This mechanical scan is not equivalent to line-by-line review or a runtime test.
- Proposed, **not executed** (working directory `web/`): `npm run typecheck`, `npm run lint`, `npm run architecture:check`. Script names were checked in `web/package.json`.
- No application import/build/test, dependency installation, runtime user-data or secret read was performed. Test filenames elsewhere establish layout only, not behavioral coverage.
