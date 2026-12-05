# Alternatives Considered: explicit owner approval

Date: 2026-11-04 (Asia/Calcutta). Branch: `work`.

## Owner message and approved version

The owner explicitly instructed:

> Approve the **Alternatives Considered** section of `spec/egm/design_draft.md` at commit `bc852c5f3` on branch `work`, and continue through the next steps prescribed by the installed EGM `egm-draft` workflow.

The same message specifies:

> Approval is **not** a selection or ranking.

This is the current conversation's owner decision, not a reviewer verdict, native-plugin receipt or reconstructed historical record. The approved commit is `bc852c5f3732ece97c522bac6397c145ccd9e561`. The [draft](../../design_draft.md) retains the approved content exactly; only pre-body approval/status metadata is updated.

| Approved body span at that commit | SHA256 | Span definition |
| --- | --- | --- |
| Overview & Goals | `50b51fb752ccb14c09a0667a39bc538fbe01b959f16b3c10714107b25a47771c` | From `## Overview` through the separator before the Technical Plan heading |
| Q1-Q3 Technical Plan | `b12777d2c2b9fc33dbf760aa8c25e75d73866b8de6149028b0516bd5d4d4c0de` | From `## Technical Plan (Architecture)` through the separator before Alternatives Considered |
| Alternatives Considered | `71e5ac3890d643a90a1f434b832981b232574f9cd9df89bd1adb674fc58bc80e` | From `## Alternatives Considered` to the end of the approved draft |

The entire body beginning with Overview has SHA256 `5b221d7c4ea6f8cba963fd73ac2c911febea50268a33070cd5235d10376dd209`. These span hashes name the exact approved commit, including its separators, rather than replacing earlier checkpoint-specific hashes. The concept at `5f8616af0faa0cd411be270742f2790b50ab01e6`, SHA256 `44ade9029745456288caf520554370363ed189086795a773eb6867589cf303db`, is also preserved.

## Approval scope and retained state

Alternatives Considered is approved for continued EGM drafting as a truthful alternatives/decision record. E-A/E-B/E-C and S-A/S-B/S-C remain unselected, unranked and not rejected. No engine, store placement, execution platform, worker location, transport, enforcing protocol, deployment topology or provider is selected. Missing qualification is still missing evidence, not a rejection.

All five pillars, UCI's single responsibility authority, CAP-01 through CAP-10, U2/LOCAL-W01 through LOCAL-W20, A-G and GF-01 through GF-12 retain their existing status. The prior source reports, bounded abstract traces, verification records and formatting-exception disclosure are unchanged. No runtime qualification, acceptance pass, historical finding closure or new independent review is implied.

The owner authorizes approval recording and the next decision/review gates only. Detailed Implementation needs separate explicit authorization after relevant decisions/gates. Application coding, migrations, infrastructure/provider effects and deployment remain unauthorized.

## Installed procedure and next gate

The actual installed `egm-draft` Step 4 receives Alternatives section approval. Its next named section is Step 5, but Step 5 says the plan must be sufficient to implement "without having to make any impactful decisions." Rule 13 says that where multiple defensible answers exist, "present up to three options, each with its mechanism, trade-offs, and the conditions under which it fails" and ask the owner to choose without ranking/defaults. Shared execution instructions require explicit consensus and one question at a time.

These instructions do not supply a dedicated approval-receipt filename or a packaged approval-record test. This receipt and [verification record](owner_gate_validation.json) implement the owner's requested evidence/preservation recording; they are not represented as plugin-provided artifacts or native workflow qualification. Current scope requires stopping before Step 5 drafting.

[The decision register](owner_decisions.md) identifies the remaining material choices and presents D01 as the single active owner gate. The installed skill mandates owner choice, not the ordering of these particular questions. D01's order is a documented dependency choice for this design; no architectural option is favored by it.
