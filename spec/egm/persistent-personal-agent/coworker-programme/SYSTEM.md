# Coworker screen system

## Direction

Keep AVEN's native Light and Warm Dark themes, workspace shell, serif section headings, body type and Lucide icons. The desktop composition pairs the work or results with its exact next action. On a narrow screen the same action follows the source and summary directly. Use roomy rows on pages and keep high-density lists inside the existing sidebar. Search shows a single highlighted passage instead of a broad transcript preview.

Reference direction is Linear's compact hierarchy and precise action placement, mapped to AVEN's own palette and type. Memotron places a matched passage beneath the originating item. Slite keeps query filters at the input. Appwrite's result count makes it easy to distinguish a result list from an empty or degraded search. Use one clear source line and keep filters beside the query. Keep the native page route and AVEN tokens. [Linear style](https://styles.refero.design/style/90ce5883-bb24-4466-93f7-801cd617b0d1) · [Memotron search journey](https://refero.design/flows/8322) · [Slite search](https://referojohndoe.slite.com/app/filters/catchup/docs) · [Appwrite search journey](https://refero.design/flows/6017)

## Existing roles

| Role | Implementation |
|---|---|
| Canvas and grouping | Existing background, card, border and muted theme variables. Use a divider inside a list and reserve a separate card for a distinct task. |
| Type | Existing serif page headings and body font. Use 15–16 px readable result text and 12–13 px supporting labels. Source excerpt wraps inside the available grid. |
| Action | Existing primary action and focus ring. One primary action in each detail region. Secondary actions remain text or outline. Destructive uses the existing destructive role and confirmation. |
| Match | Use the app's muted surface and foreground ink to mark literal text. Use semantic mark text. Render plain strings and children. |
| Density | Use 4/8/12/16/24 px rhythm with existing radii. Primary touch targets at least 44 px in the task flow. No side-by-side columns that need horizontal scrolling at 360 px or 200% text. |
| Feedback | Announce a completed count, an unavailable source group or a changed decision politely. Use aria-busy for loads and visible focus for keys. Use motion only for purposeful feedback and honor reduced motion. |

## Composition per screen

| Screen | Navigation | First action and hierarchy | Important states |
|---|---|---|---|
| Chat home | Current route | Composer first. Keep existing Continue and offer links. | Loading, no suggestion, relevant item, temporary unavailability |
| Coworker conversation | Existing panel | Current source and scope, compose, link to exact work | Draft, waiting for input, ready, signed-out |
| Chat History | Existing full page | Query and filters, matching conversation title, bounded passage, speaker and workspace. Keep row management and archive restore. | Recent, searching, matching, none, partially unavailable, failed |
| Inbox | Existing tabs | Needs your answer, Needs your approval, Ready, Offers; an item opens its exact record | Read, unread, blocked, expired, unavailable, unknown outcome |
| Work detail | Full page, stable URL | Accepted question and current scope, next action, checkpoints and evidence; narrow screens show next action before timeline | Queued, working, waiting, stopping, result ready, partial, completed |
| Scope and action review | Existing reviewed form | Show exact source, audience, operation and limits above Confirm. Keep draft on correctable error. | Draft, changed, expired, read-only, effect outcome unknown |
| Result and export | Existing work detail subview | Summary, outcome checks and citations before viewing alternatives and downloading exact revision | Checked, partial, older revision, withdrawn, render failed |
| Routine and connection settings | Existing settings/scope routes | Scope and timing, last check, available action and separate pause or disconnect | Test run, quiet, stale, offline, revoked, cap reached |
| Profile and team settings | Settings / admin | Linked surfaces, current roles, effective scope and targeted revocation | Unlinked, pending, revoked, policy blocked |
| Computer supervision | Existing work detail | Job and host identity, proof of control or stop, single handback action | Starting, owner-held, stopping, offline, verified stopped |
| Live voice | Existing panel / covered mobile drawer | Mic permission and connection, transcript, interrupt or end audio | Denied, listening, transcribing, speaking, interrupted, disconnected |

Use the existing native route helpers. Back returns to the originating context through ordinary browser history. Restoring position focuses the intended content. A settings grant, action approval and owner closure are separate focusable actions even when they refer to the same work. If no data is available, explain the recovery action near the affected area.

Show a confirmed test-action refusal near the affected destination or exact review. Stack the action below its reason on narrow screens. Take the learner to permitted destinations, the current permission, the saved action or the saved outcome. Keep quiet-hours holds and original operation uncertainty legible in their existing locations. For an exact test-message review, show the account, approved recipient, audience, full inert subject and body, and attachment status. A text hold takes the learner back to the draft or the authorized saved work.

Link a prepared result notice to its saved action in the same workspace.
Focus the exact review heading after the scoped read. Show unknown and
confirmed outcomes on that same record. Keep original outcome checks as a
separate, explicit action.

In the exact test-message review, place the dispatch deadline, maximum units
and protected recovery above the approval buttons. Use the Work Accounting
section for the selected responsibility's totals. Keep unconfirmed held
amounts visible and label a counted amount as confirmed only after final usage
evidence. A scoped capacity hold explains the blocked approval while leaving
the current Reject action available.
