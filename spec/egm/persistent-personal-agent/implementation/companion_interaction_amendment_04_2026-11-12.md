# Companion execution amendment 04 — ordinary editor admission

Date: 2026-11-12. This reviewed C3 correction preserves the original approved artifacts and the existing runtime, protocols and draft store. A native editor must retain its draft when the companion wins the same-session submission slot.

Source inspection found that the keyboard input and parent composer clear immediately, while Workspace waits for language persistence before asking the adapter to send. The existing prefill replaces the newest editor unconditionally. Adapter exclusion alone cannot preserve the ordinary writer's text, attachments or saved draft. The first proposal was independently blocked because asynchronous `saveWorkspaceDraft(empty)` resolves its account later and deletes unconditionally.

The revised design adds an explicitly opted local editor-admission callback under the existing adapter key reservation. It never enters a wire command or saved snapshot. The callback checks the captured editor instance, monotonic edit revision, account/workspace/route/session, attachment/reference/config identities and one submission serial. False, throwing, stale or occupied admission leaves the editor and selections intact. A successful claim consumes that original editor once before native optimistic rows; it is not physical transmission, server admission, a cancellation acknowledgement or delivery evidence. Existing synchronous consumers and public sendMessage arguments/void interface remain compatible. Ask-user ACK/refusal/unknown retain their distinct outcomes; uncertain replies cannot fall through to a second start.

Saved drafts remain in the existing v1 IndexedDB/store. Coordinated nonempty writers stamp a fresh internal UUID revision; public reads expose only existing text/attachments. No read-side patching or schema/store migration occurs. Managed operations capture owner and location before awaits and verify actual auth/current lifetime. Owned reads return a fixed-key record receipt distinguishing absent from unknown/failed/pending. Managed nonempty writes and clears recheck the owner/editor lifetime and compare the expected record in one readwrite get/compare/put-or-delete transaction. Newer revisions, same-content rewrites and delete/recreate survive stale cleanup. Failure or unknown completion does not trigger a blind retry. Legacy records stay readable; mixed older writers/raw external replacement are outside the coordinated revision guarantee.

Six C3 task modifications are authorized:

- `web/features/chat/components/ChatWorkspace.tsx` — already a global C5 path, now also C3.
- `web/components/chat/home/ChatComposer.tsx`
- `web/components/chat/home/ComposerInput.tsx`
- `spec/web/components-chat-home.md`
- `web/lib/workspace-drafts.ts`
- `spec/web/lib-chat-session.md`

Five are new global modification paths. Effective inventory becomes 71: 11 creates, 58 modifications and two regenerations. C3 owns 16 paths. Parent retains the original ten-path baseline and adds current before-bytes for the six paths before release. The unapproved 69-path proposal is superseded, not separately added. Existing companion-turn tests and C6's actual IndexedDB/browser gate cover the correction; no new dependency, database, provider, authority or companion persistence channel is introduced.

Independent pre-edit approval and exact conditions are retained as `composer-admission-v2-review.md` in the execution workspace. Tests must use actual composer/input/adapter and real storage APIs with controlled serial transactions, followed by the critical actual Chromium IndexedDB checks in C6. They cover both start orders, edit-away/back, async language/file/ACK steps, owner/session changes, pending/failed restore, same-content revisions and transaction outcomes.

Ruling: preserve the writer through explicit local admission and owner-bound conditional persistence rather than restoring text after an unconditional clear. Cost: a small callback/receipt API, one internal UUID per nonempty write, conditional transactions and potentially longer draft lifetime or refused stale saves. Conditional cleanup may leave old data when safe ownership cannot be established. Original AVEN decisions and production/provider/device/full-platform gates retain their status.
