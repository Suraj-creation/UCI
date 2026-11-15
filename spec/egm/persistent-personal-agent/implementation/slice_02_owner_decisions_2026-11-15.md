# Slice 2 owner decisions S2-D1 to S2-D4

Date: 2026-11-15. Branch `work`. This receipt records four owner selections made in the working session, in answer to the questions put by [the Slice 2 design, revision 3](slice_02_planner_handoff_design_2026-11-15.md#3-owner-decisions). It approves no plan, file inventory, code, schema, dependency or activation. S2-D5 (fixture limits) is decided with the exact plan.

| Decision | Question as put | Owner selection |
| --- | --- | --- |
| S2-D1 | How should the separately run worker reach the process that owns the ledger? | **Loopback listener**: a second listener on `127.0.0.1` in the owning process, serving only worker commands. |
| S2-D2 | How should a worker prove who it is? | **Registered and signed**: operator registration file pinned to the store; HMAC-signed requests and responses. |
| S2-D3 | When a worker's lease lapses, what allows its work to be handed to another worker? | **By work kind**: owner-mediated work is fenced and re-offered after expiry; work that can act outside the owner will require real stop evidence. |
| S2-D4 | What state should a responsibility show while the synthetic planner works on a plan that will not be adopted or executed? | **Stay waiting**: the parent stays `waiting / execution_unavailable`; the handoff is shown in its own labelled section. |

Consequences recorded with the selections:

- **S2-D3.** The question stated that the owner's programme instruction says "lease age alone cannot authorize takeover" and that in this slice a worker can do nothing except through the owner. With this selection, fixtures FX-AGE-01, FX-AGE-02 and FX-AGE-04 of the [N1 catalogue](../research/2026-11-15/failure-fixture-catalogue.md) are not satisfied by Slice 2. They apply to the first slice whose assignment kind can act outside the owner's mediation.
- **S2-D4.** The selection includes the clarification stated in the question: a synthetic planning exercise whose proposal is never adopted is not forward work on the responsibility, and the parent's blocker remains `execution_unavailable`. This clarification is to be written into the owning contract with the implementation.

Unselected options remain as described in the design and are not rejected for later slices. D01 to D14 and their follow-ups are unchanged.

Next gate: the file-level plan and inventory, written against these selections, independently reviewed, then put to the owner for exact-plan approval together with S2-D5, followed by a separate coding go-ahead.
