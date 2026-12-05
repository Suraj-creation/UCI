# Claude Duet | Product and technical specification

**Reviewed 21 November 2026.** Anthropic opened this US research preview on 21 October. Access requires an invitation, a personal Pro, Max or Ultra plan, and a matching account. Team and Enterprise access remains prospective. The product spans standalone iOS and Android apps and claude.ai. This review inspected public product, safety, support and wallet documentation and an independent trial. It did not use an invited account. **OFF** denotes official documentation, **3P** an attributed external observation, **INF** interpretation and **GAP** an unresolved question. [Launch](https://claude.com/resources/articles/claude-duet) · [Eligibility and help](https://support.claude.com/en/articles/17631495-get-started-with-claude-duet)

## 1. Product and relationship

Duet is a persistent assistant for people running a business or managing work across multiple apps. Its morning brief and occasional request for a decision give the owner a reason to return. The owner can talk to it between those interruptions, delegate a larger task, and review an editable result. Anthropic describes three distinct places to return to: the main conversation for decisions, Tasks for work in progress, and Make for completed files. Topic channels let people separate conversations while retaining account memory. [OFF · Product](https://claude.com/product/claude-duet) · [OFF · Navigation](https://support.claude.com/en/articles/17631495-get-started-with-claude-duet)

## 2. Product journeys and capability inventory

| Moment | Owner’s action | What comes back and what can block it |
|---|---|---|
| First contact | Join the waitlist, submit email, plan and phone platform, then open an invitation on the phone and sign in. An existing user can also invite someone. | The Apple or Google account used on the phone must match the submitted email. Even after accepting an invitation, access can take a few minutes. Existing Claude connectors, skills and memory provide starting context. [OFF · Setup](https://support.claude.com/en/articles/17631495-get-started-with-claude-duet) |
| First morning | Connect email/calendar, then ask for the information worth acting on today. Tell Duet which topics warrant interruption and how often to surface them. | A brief prioritizes relevant threads and events. A prepared reply gives the owner something to edit. Connected-account checks are periodic, so urgent mail can arrive after a check. [OFF · Daily use](https://claude.com/resources/articles/claude-duet) |
| Delegate receivables | Ask which invoices are overdue and request reminders for review. Duet obtains figures from connected Stripe or QuickBooks and prepares the next step. | Examine the cited source, recipient and draft. The owner can defer review while other parts proceed. Open Tasks for decisions still waiting. Sending requires review under the documented action policy. [OFF · Workflow](https://claude.com/resources/articles/claude-duet) · [OFF · Review](https://support.claude.com/en/articles/17631495-get-started-with-claude-duet) |
| Return to a larger deliverable | Request a pre-meeting company brief, deck or financial model, leave the app and return when notified. | Review and edit the resulting file from Make. Check Tasks for outstanding requests, ask for revisions in conversation, then mark the task complete. Duet may propose closure. The user records completion. [OFF · Help](https://support.claude.com/en/articles/17631495-get-started-with-claude-duet) |
| Reorder supplies | Connect Link in Duet’s payment settings, specify the item, inspect Duet’s selection, and approve a maximum spend in Link. | Link issues a merchant- and amount-scoped one-time card. A merchant may still decline. A temporary authorization can remain visible after failure. The store handles order fulfilment/refunds, Link handles payment disputes, and Duet support handles a wrong selection. No recurring Link payments. [OFF · Link workflow](https://support.claude.com/en/articles/17666484-how-to-use-link-by-stripe-with-claude-duet) |

### What the public product demonstration actually shows

Anthropic publishes a scripted phone mockup for a fictional business called Marlo. In its fundraising conversation, the owner reviews a deck and points to one crowded slide. She asks Duet to split revenue and margin into separate slides. When she asks to send the updated deck, a draft card identifies the recipient, subject, message and data-room link. The mockup shows **Not now** and **Send** controls followed by a sent state. In the separate store-opening scenario, 41 checklist items collapse into 33 on track, seven being watched and one needing the owner. A county fee card illustrates an eight-minute countdown. That timer belongs to the illustrated transaction. The source establishes no universal approval expiry. **DEMO** here means a vendor-authored interface sequence observed in public page markup. No click or real transaction took place in this review. [DEMO · Marlo phone mockups](https://claude.com/product/claude-duet)

## 3. Intelligence and orchestration

Opus 5.5 chooses apps, execution steps and effort. A typed or recorded voice request can lead to several model turns and external operations. Simple briefings, check-ins and larger jobs draw on the same plan limits as Claude chat. During the preview, the service offers manual limit resets in Settings → Usage that expire unused on 15 December 2026. **GAP** covers the internal task graph, model-call budget, tool retry rules, checkpoint durability and subagent topology. A cloud computer and a quiet thread describe observable product behavior. Queue implementation remains undisclosed. [OFF · Limits](https://support.claude.com/en/articles/17631495-get-started-with-claude-duet) · [OFF · Model and task scope](https://claude.com/resources/articles/claude-duet)

## 4. Memory and personalization

Topic channels share memory. Past-chat search covers Duet and ordinary Claude conversations outside projects. Deleting a chat removes it from that search. Users can turn off Search and reference chats in Claude settings. Disconnecting an app ends subsequent connector access while information already retained in memory can persist. **GAP** covers storage schema, retrieval ranking, per-fact provenance and guarantees about when a disconnected source’s derivatives expire. In AIMultiple’s account, investigators could not limit Duet to one mailbox among the account’s connections. This is a scoping issue observed in that setup. [OFF · Chat and connector controls](https://support.claude.com/en/articles/17631495-get-started-with-claude-duet) · [3P · Test setup](https://aimultiple.com/always-on-agents)

## 5. Initiative and attention

The morning brief can lead with an email and the affected meeting, then present a draft. Later, quiet threads can trigger follow-up. Anthropic describes checks roughly every few hours and explains the cost of more frequent polling. The owner can give frequency and topic preferences in conversation. **GAP** covers deterministic quiet hours, per-source cadence and delivery guarantees. In a nine-weekday external trial, Duet told the owner it would suspend check-ins after six days without a response. Two scheduled jobs missed the test’s delivery window on 11 November, and the researchers messaged it to continue. The observed coincidence does not establish a standard account timeout. [OFF · Check-ins](https://claude.com/resources/articles/claude-duet) · [3P · Trial and intervention](https://aimultiple.com/always-on-agents)

## 6. Execution and review

Reading and preparing work can proceed while a consequential step waits. Approval is attached to a proposed action and its destination, content and recipients. Tasks collects pending decisions between visits. **GAP** covers expiry of ordinary approval requests, replay protection and recovery across worker failure. For a wallet-backed purchase, the wallet’s approval and the merchant’s final outcome are separately observable. Shop Pay exposes its own review step. An approved purchase may still need the owner to finish on a merchant’s site. [OFF · Safety design](https://claude.com/resources/articles/claude-duet-safety-privacy-and-security) · [OFF · Shop Pay](https://support.claude.com/en/articles/17666489-how-to-use-shop-pay-with-claude-duet)

## 7. Computer and browser

The hosted browser handles websites without connectors and can keep working when the device is closed. The preview does not offer live viewing or takeover. For authentication, the owner enters a password into a form presented in the app during a requested sign-in. A single-use key on the separate browser machine protects transit, and the browser fills the credential. Page text and downloads remain visible to the agent so it can perform the work. Browser uploads pass through sensitive-information checks. The October publication presented 1Password integration as forthcoming. Access to the owner’s local filesystem is outside the documented Duet path. [OFF · Credential boundary](https://claude.com/resources/articles/claude-duet-safety-privacy-and-security) · [OFF · Browser limits](https://support.claude.com/en/articles/17631495-get-started-with-claude-duet)

## 8. Integrations and channels

Gmail and Calendar support the daily brief. Drive supplies files. Anthropic also lists QuickBooks, HubSpot, Docusign, Calendly and a limited Slack connector. The owner starts each connection in account settings and can disconnect it. Catalog size or a partner logo cannot establish the actions an individual connector exposes to Duet. Stripe’s account connector supports receivables work. Link and Shop Pay are separate wallet connections established inside Duet. A Slack connector is evidence for access to Slack content. A Duet bot users can DM in Slack or Teams remains **GAP**. [OFF · Connectors](https://support.claude.com/en/articles/17631495-get-started-with-claude-duet) · [OFF · Wallet scope](https://support.claude.com/en/articles/17666484-how-to-use-link-by-stripe-with-claude-duet)

## 9. Voice and multimodal

Recording a voice message is a supported entry into the ongoing conversation. The preview does not call or text third parties. Owner-approved email is supported. Duet-specific live video, camera streaming and cross-modal retention policies remain **GAP**. A recorded instruction and an outbound voice call require different permissions and delivery infrastructure. [OFF · Channels](https://support.claude.com/en/articles/17631495-get-started-with-claude-duet)

## 10. Artifacts and provenance

A dashboard, spreadsheet model, deck or brief can return as an editable file in Make. Duet cites an underlying email, spreadsheet or file for figures and summaries. In an invoice workflow the business outcome has three inspectable pieces: a source invoice, a drafted reminder and a proposed external send. Version history, cross-user co-editing and a complete immutable source-to-action audit are **GAP**. [OFF · Result types](https://claude.com/product/claude-duet) · [OFF · Make and source references](https://support.claude.com/en/articles/17631495-get-started-with-claude-duet)

## 11. Authority, safety and failure

Anthropic describes two independent checks. An action classifier compares the proposed operation with the owner’s intent. A separate outbound-content classifier screens drafts for sensitive information. Some information such as full card numbers and government identifiers is blocked. Health and financial context needs explicit consent. A blocked draft can be rewritten and offered for review. The service acknowledges misses and false positives. Securities trades, certain banking operations and accessing someone else’s account remain outside permitted activity even with assent. Certain actions always require fresh confirmation. The same safeguards apply to unattended routines. [OFF · Security design and evaluation](https://claude.com/resources/articles/claude-duet-safety-privacy-and-security)

## 12. Architecture and evidence boundary

The publicly described path is account context → Duet’s model → connector or hosted browser → independent action review → owner or wallet decision where required → result in chat, Tasks or Make. Passwords, cookies and sign-in tokens cross infrastructure separated from the model. Anthropic describes red-team testing and an external penetration test. **INF** describes how these components compose at the product level. The storage engines, deployment topology, service-level guarantees, model classifier error rates and availability of an end-user audit export remain **GAP**. [OFF · Technical design](https://claude.com/resources/articles/claude-duet-safety-privacy-and-security)

## 13. Strengths and observed failure

Source-linked decisions and an explicit owner completion step help a person tell when work is ready to use. Research coverage still depends on execution quality. AIMultiple gave each agent its own mailbox, counted a run as missed after four hours without a saved draft and checked six sites against a combined crawl and manual shortlist. Duet identified 12 of 47 eligible new items and listed 22 items in all. Its refusal to trust instructions sent by email also impeded the researchers’ initial setup. Those figures describe one account, workload and nine weekdays. They do not measure general agent accuracy or durability. [3P · Method and observations](https://aimultiple.com/always-on-agents)

## 14. Implications and acceptance checks for AVEN

These are proposed qualification cases for Companion, Partner, the durable turn service and the existing responsibility ledger. [AVEN capability analysis](../aven/agent-capability-gap-analysis.md)

**AVEN status.** Each row tracks the full acceptance case. The [AVEN gap register](../aven/agent-capability-gap-analysis.md#46-build-status-by-gap) records implemented parts, their limits and supporting evidence.

| AVEN status | Existing seam | Acceptance check and reason |
| --- | ---|---|
| Pending · GAP-01, GAP-04, GAP-25 | Responsibility occurrences, effects and Partner review | Start a brief and two independent drafts. Withhold approval for one recipient. The other work finishes, the pending action survives reopening, and reopening alone never sends it. Changing the recipient invalidates the earlier approval. This measures continuity across a delayed decision. |
| Pending · GAP-13, GAP-33, GAP-40 | Companion brief and /responsibilities | Simulate a low-activity week, a quiet interval and a missed check. Show the last check, next check, data freshness and reason for any pause. Resume explicitly and deliver one catch-up summary within the configured budget. This prevents a quiet inbox from concealing a stalled monitor. |
| Pending · GAP-09, GAP-19, GAP-53 | Evidence and memory controls | Scope a fixture to mailbox A with a distractor in B. Revoke A after the first run. The next run cannot read A, cannot silently substitute B, and explains how the owner can correct retained memory or remove the earlier artifact. |
| Pending · GAP-02, GAP-24, GAP-37 | Effect execution and artifact review | An external service accepts authorization and then rejects fulfilment. Show the reviewed amount, status and receipt or failure. A retry cannot duplicate a successful effect. Keep the file ready for review distinct from external delivery and from owner-confirmed closure. |
