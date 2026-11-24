"""Private original-charge accounting inside the canonical ledger transaction.

This component only uses injected owner-thread SQL/counting callbacks. It never
opens, begins or commits a database and never copies an allowance into N4.
"""

from __future__ import annotations

import json

from .effects import (
    EvidenceState,
    canonical_json,
    lookup_bytes,
    reduce_recorded_evidence,
)
from .effects_models import CombinedAccountingView, CombinedAttribution, CombinedUnit, ProviderFact
from .models import MAX_INTEGER

AMOUNTS = tuple(
    "reserved_attempts reserved_bytes reserved_fixture_units reserved_slots bytes_consumed bytes_reserved bytes_unknown bytes_released fixture_consumed fixture_reserved fixture_unknown fixture_released slots_held".split()
)
MUTABLE = AMOUNTS[4:]
CHARGE_COLUMNS = (
    "charge_id",
    "account_id",
    "workspace_id",
    "responsibility_id",
    "payer_id",
    "permission_id",
    "source_id",
    "kind",
    "partition",
    *AMOUNTS,
    "revision",
    "created_at",
)
PARENT_COLUMNS = (
    "attempts_allowance",
    "checkpoint_bytes_allowance",
    "fixture_units_allowance",
    "fixture_units_recovery_reserve",
    "attempts_used",
    "bytes_consumed",
    "bytes_reserved",
    "bytes_unknown",
    "fixture_consumed",
    "fixture_reserved",
    "fixture_unknown",
    "fixture_forward",
    "fixture_recovery",
    "slots_held",
    "quarantined",
    "overrun_count",
)
PAYER_COLUMNS = (
    "open_attempts_ceiling",
    "fixture_units_ceiling",
    "fixture_consumed",
    "fixture_reserved",
    "fixture_unknown",
    "fixture_forward",
    "fixture_recovery",
    "slots_held",
    "quarantined",
    "recovery_reserve",
)


class EffectAccounting:
    def __init__(
        self,
        *,
        run,
        insert,
        error,
        binding,
        terms,
        range_limit=MAX_INTEGER,
        u2=False,
        computer=False,
    ):
        self._run, self._insert, self._error = run, insert, error
        self.binding, self.terms, self.range_limit = binding, terms, range_limit
        self._u2 = u2
        self._computer = computer

    def _one(self, table, columns, where, args):
        rows = self._run(f"SELECT {','.join(columns)} FROM {table} WHERE {where}", args)
        if len(rows) != 1:
            raise self._error("incompatible_stored_context")
        return dict(zip(columns, rows[0]))

    def charge(self, charge_id):
        return self._one("effect_charges", CHARGE_COLUMNS, "charge_id=?", (charge_id,))

    def parent(self, key):
        return self._one(
            "effect_combined_parents",
            PARENT_COLUMNS,
            "account_id=? AND workspace_id=? AND responsibility_id=?",
            key,
        )

    def payer(self, payer_id):
        return self._one("effect_combined_payers", PAYER_COLUMNS, "payer_id=?", (payer_id,))

    def provider_quarantined(self):
        return bool(
            self._run(
                "SELECT EXISTS(SELECT 1 FROM effect_budget_incidents) OR EXISTS(SELECT 1 FROM effect_attempts WHERE outcome='conflicted')"
            )[0][0]
        )

    def refusal(
        self,
        key,
        payer_id,
        *,
        attempts,
        nbytes,
        fixture_units,
        slots,
        recovery=False,
        provider=False,
    ):
        """Pure actual totals govern all new spend, never an overrun discount."""
        p, y = self.parent(key), self.payer(payer_id)
        if not recovery and (p["quarantined"] or y["quarantined"]):
            return "payer_evidence_conflict"
        if not recovery and p["overrun_count"]:
            return "parent_overrun_recorded"
        if provider and self.provider_quarantined():
            return "provider_evidence_conflict"
        checks = (
            (p["attempts_used"] + attempts, p["attempts_allowance"], "parent_attempts_exhausted"),
            (
                p["bytes_consumed"] + p["bytes_reserved"] + p["bytes_unknown"] + nbytes,
                p["checkpoint_bytes_allowance"],
                "parent_checkpoint_bytes_exhausted",
            ),
            (
                p["fixture_recovery" if recovery else "fixture_forward"] + fixture_units,
                p["fixture_units_recovery_reserve"]
                if recovery
                else p["fixture_units_allowance"] - p["fixture_units_recovery_reserve"],
                "parent_recovery_exhausted" if recovery else "parent_fixture_units_exhausted",
            ),
            (
                p["fixture_consumed"]
                + p["fixture_reserved"]
                + p["fixture_unknown"]
                + fixture_units,
                p["fixture_units_allowance"],
                "parent_fixture_units_exhausted",
            ),
            (y["slots_held"] + slots, y["open_attempts_ceiling"], "payer_open_attempts_in_use"),
            (
                y["fixture_recovery" if recovery else "fixture_forward"] + fixture_units,
                y["recovery_reserve"]
                if recovery
                else y["fixture_units_ceiling"] - y["recovery_reserve"],
                "payer_recovery_exhausted" if recovery else "payer_fixture_units_exhausted",
            ),
            (
                y["fixture_consumed"]
                + y["fixture_reserved"]
                + y["fixture_unknown"]
                + fixture_units,
                y["fixture_units_ceiling"],
                "payer_fixture_units_exhausted",
            ),
        )
        for wanted, ceiling, reason in checks:
            if wanted > min(ceiling, self.range_limit):
                return reason
        return None

    def planning_refusal(self, key, payer_id):
        attempt = self.terms.attempt
        return self.refusal(
            key,
            payer_id,
            attempts=attempt.attempts,
            nbytes=attempt.checkpoint_bytes,
            fixture_units=attempt.fixture_units,
            slots=1,
        )

    def planning_predicate(self, alias="a"):
        """Indexed combined eligibility before the planning discovery limit."""
        attempt = self.terms.attempt
        return self.forward_predicate(
            alias, (attempt.attempts, attempt.checkpoint_bytes, attempt.fixture_units, 1)
        )

    def forward_predicate(self, alias, bounds):
        attempts, nbytes, units, slots = bounds
        return (
            f" AND EXISTS(SELECT 1 FROM effect_combined_parents p WHERE p.account_id={alias}.account_id AND p.workspace_id={alias}.workspace_id AND p.responsibility_id={alias}.responsibility_id AND p.quarantined=0 AND p.overrun_count=0"
            " AND p.attempts_used+?<=p.attempts_allowance AND p.bytes_consumed+p.bytes_reserved+p.bytes_unknown+?<=p.checkpoint_bytes_allowance"
            " AND p.fixture_forward+?<=p.fixture_units_allowance-p.fixture_units_recovery_reserve"
            " AND p.fixture_consumed+p.fixture_reserved+p.fixture_unknown+?<=p.fixture_units_allowance)"
            f" AND (SELECT count(*) FROM accounting_payer_members m WHERE m.account_id={alias}.account_id)=1"
            f" AND EXISTS(SELECT 1 FROM accounting_payer_members m JOIN effect_combined_payers y USING(payer_id) WHERE m.account_id={alias}.account_id AND y.quarantined=0"
            " AND y.slots_held+?<=y.open_attempts_ceiling AND y.fixture_forward+?<=y.fixture_units_ceiling-y.recovery_reserve"
            " AND y.fixture_consumed+y.fixture_reserved+y.fixture_unknown+?<=y.fixture_units_ceiling)",
            (attempts, nbytes, units, units, slots, units, units),
        )

    def bounds(self, kind, content_bytes=0):
        if kind == "content":
            return 0, content_bytes, 0, 0
        prefix = {"preparation": "preparation", "effect": "dispatch", "recovery": "lookup"}[kind]
        return tuple(
            self.binding.limits[prefix + "_" + part]
            for part in ("attempts", "bytes", "fixture_units", "slots")
        )

    @staticmethod
    def initial(kind, bounds):
        attempts, nbytes, fixture, slots = bounds
        values = dict(zip(AMOUNTS, (attempts, nbytes, fixture, slots, *(0,) * 9)))
        values["slots_held"] = slots
        if kind == "content":
            values["bytes_consumed"] = nbytes
        elif kind == "preparation":
            values["bytes_reserved"], values["fixture_reserved"] = nbytes, fixture
        else:
            values["bytes_unknown"] = nbytes
            if kind == "recovery":
                values["fixture_consumed"] = fixture
            else:
                values["fixture_unknown"] = fixture
        return values

    def reserve(
        self, *, charge_id, key, payer_id, permission_id, source_id, kind, stamp, content_bytes=0
    ):
        bounds = self.bounds(kind, content_bytes)
        refusal = self.refusal(
            key,
            payer_id,
            attempts=bounds[0],
            nbytes=bounds[1],
            fixture_units=bounds[2],
            slots=bounds[3],
            recovery=kind == "recovery",
            provider=kind == "effect",
        )
        if refusal:
            raise self._error(refusal)
        amounts = self.initial(kind, bounds)
        self._insert(
            "effect_charges",
            (
                charge_id,
                *key,
                payer_id,
                permission_id,
                source_id,
                kind,
                "recovery" if kind == "recovery" else "forward",
                *(amounts[n] for n in AMOUNTS),
                1,
                stamp,
            ),
        )
        self._event(
            charge_id,
            1,
            "content" if kind == "content" else "reservation",
            source_id,
            "content_retained" if kind == "content" else "reserved",
            amounts,
            stamp,
        )

    def dispatch_charge_current(self, charge_id, *, key, payer, permission, attempt):
        charge = self.charge(charge_id)
        return (
            charge["account_id"],
            charge["workspace_id"],
            charge["responsibility_id"],
            charge["payer_id"],
            charge["permission_id"],
            charge["source_id"],
            charge["kind"],
            charge["partition"],
            charge["revision"],
        ) == (*key, payer, permission, attempt, "effect", "forward", 1) and all(
            charge[name] == value
            for name, value in self.initial("effect", self.bounds("effect")).items()
        )

    def _event(self, charge_id, number, source, witness, reason, amounts, stamp):
        raw = canonical_json({n: amounts[n] for n in AMOUNTS}).decode()
        self._insert(
            "effect_charge_events", (charge_id, number, source, witness, reason, raw, stamp), raw
        )

    def _apply(self, charge, amounts, *, source, witness, reason, stamp):
        if any(
            type(amounts[n]) is not int or not 0 <= amounts[n] <= self.range_limit for n in AMOUNTS
        ):
            raise self._error("effect_amount_out_of_range")
        number = charge["revision"] + 1
        self._event(charge["charge_id"], number, source, witness, reason, amounts, stamp)
        self._run(
            f"UPDATE effect_charges SET {','.join(n + '=?' for n in MUTABLE)},revision=? WHERE charge_id=?",
            (*(amounts[n] for n in MUTABLE), number, charge["charge_id"]),
        )

    def close_preparation(self, charge_id, *, fixture_units, byte_count, qualified, witness, stamp):
        charge = self.charge(charge_id)
        amounts = {n: charge[n] for n in AMOUNTS}
        amounts.update(
            bytes_consumed=max(charge["bytes_consumed"], byte_count),
            bytes_reserved=0,
            bytes_unknown=0,
            bytes_released=max(0, charge["reserved_bytes"] - byte_count),
            fixture_consumed=max(charge["fixture_consumed"], fixture_units),
            fixture_reserved=0,
            fixture_unknown=0
            if qualified
            else max(0, charge["reserved_fixture_units"] - fixture_units),
            fixture_released=max(0, charge["reserved_fixture_units"] - fixture_units)
            if qualified
            else 0,
            slots_held=0,
        )
        if amounts == {n: charge[n] for n in AMOUNTS}:
            return
        self._apply(
            charge,
            amounts,
            source="preparer" if qualified else "owner",
            witness=witness,
            reason="prepared" if qualified else "preparation_fenced",
            stamp=stamp,
        )

    @staticmethod
    def evidence_amounts(charge, state):
        result = {n: charge[n] for n in AMOUNTS}
        result.update(
            bytes_consumed=state.bytes_consumed,
            bytes_reserved=0,
            bytes_unknown=state.bytes_unknown,
            bytes_released=max(
                0, charge["reserved_bytes"] - state.bytes_consumed - state.bytes_unknown
            ),
            fixture_consumed=state.fixture_consumed,
            fixture_reserved=0,
            fixture_unknown=state.fixture_unknown,
            fixture_released=max(
                0, charge["reserved_fixture_units"] - state.fixture_consumed - state.fixture_unknown
            ),
            slots_held=state.slots_held,
        )
        return result

    def evidence_state(self, attempt_id):
        rows = self._run("SELECT charge_id FROM effect_attempts WHERE attempt_id=?", (attempt_id,))
        if len(rows) != 1:
            raise self._error("incompatible_stored_context")
        charge = self.charge(rows[0][0])
        state = EvidenceState(
            charge["reserved_fixture_units"], charge["reserved_bytes"], charge["reserved_slots"]
        )
        previous = None
        for evidence_id, raw, source in self._run(
            "SELECT evidence_id,fact_json,source FROM effect_evidence WHERE attempt_id=? ORDER BY evidence_no",
            (attempt_id,),
        ):
            fact = ProviderFact.model_validate_json(raw)
            state = reduce_recorded_evidence(state, fact, source)
            previous = evidence_id
        return charge, state, previous

    def apply_evidence(self, *, attempt_id, evidence_id, prior_state, prior_evidence, stamp, uuid):
        charge, state, _ = self.evidence_state(attempt_id)
        amounts = self.evidence_amounts(charge, state)
        fixture_credit = max(
            0,
            amounts["fixture_consumed"]
            + amounts["fixture_unknown"]
            - charge["fixture_consumed"]
            - charge["fixture_reserved"]
            - charge["fixture_unknown"],
        )
        bytes_credit = max(
            0,
            amounts["bytes_consumed"]
            + amounts["bytes_unknown"]
            - charge["bytes_consumed"]
            - charge["bytes_reserved"]
            - charge["bytes_unknown"],
        )
        slot_credit = max(0, amounts["slots_held"] - charge["slots_held"])
        reason = None
        source = self._run(
            "SELECT source FROM effect_evidence WHERE evidence_id=?", (evidence_id,)
        )[0][0]
        if source in {"receiver_bound_violation", "receiver_range_violation"}:
            reason = (
                "amount_out_of_range"
                if source == "receiver_range_violation"
                else "fact_bound_exceeded"
            )
        elif state.usage_state == "conflicted" and prior_state.usage_state != "conflicted":
            reason = "usage_qualification_lost"
        elif state.stop_state == "conflicted" and prior_state.stop_state != "conflicted":
            reason = "stop_qualification_lost"
        elif (
            state.fixture_consumed > charge["reserved_fixture_units"]
            or state.bytes_consumed > charge["reserved_bytes"]
        ) and (fixture_credit or bytes_credit or not prior_state.payer_quarantined):
            reason = "bound_exceeded"
        if reason is None and (fixture_credit or bytes_credit or slot_credit):
            # Already conflicted receipts can increase high-water truth later.
            reason = (
                "usage_qualification_lost"
                if state.usage_state == "conflicted"
                else "stop_qualification_lost"
            )
        if reason:
            self._insert(
                "effect_budget_incidents",
                (
                    uuid(),
                    charge["account_id"],
                    charge["workspace_id"],
                    charge["responsibility_id"],
                    charge["payer_id"],
                    charge["charge_id"],
                    charge["revision"] + 1,
                    evidence_id,
                    prior_evidence,
                    reason,
                    fixture_credit,
                    bytes_credit,
                    slot_credit,
                    stamp,
                ),
            )
        self._apply(
            charge,
            amounts,
            source="receiver",
            witness=evidence_id,
            reason="original_evidence",
            stamp=stamp,
        )
        return state

    def complete_lookup(self, charge_id, *, witness, stamp, fact_bytes=None):
        charge = self.charge(charge_id)
        amounts = {n: charge[n] for n in AMOUNTS}
        if fact_bytes is not None:
            amounts.update(
                bytes_consumed=fact_bytes,
                bytes_unknown=0,
                bytes_released=max(0, charge["reserved_bytes"] - fact_bytes),
            )
        self._apply(
            charge, amounts, source="lookup", witness=witness, reason="lookup_finished", stamp=stamp
        )

    def view(self, key, *, parent_cut, now, revision):
        p = self.parent(key)
        payer_rows = self._run(
            "SELECT payer_id FROM accounting_payer_members WHERE account_id=?", (key[0],)
        )
        y = self.payer(payer_rows[0][0]) if len(payer_rows) == 1 else None
        payer_quarantine = bool(y and y["quarantined"])
        # This is the parent's own protected remainder, not a payer balance.
        # Shared shortages are disclosed only as a generic contention fact.
        protected = max(0, p["fixture_units_recovery_reserve"] - p["fixture_recovery"])

        def unit(name, allowance, consumed, reserved=0, unknown=0, recovery=0):
            total = consumed + reserved + unknown
            return CombinedUnit(
                unit=name,
                allowance=str(allowance),
                consumed=str(consumed),
                reserved=str(reserved),
                uncertain=str(unknown),
                recovery_remaining=str(recovery),
                remaining=str(max(0, allowance - total)),
                over_limit=str(max(0, total - allowance)),
            )

        totals = (
            unit("attempts", p["attempts_allowance"], p["attempts_used"]),
            unit(
                "bytes",
                p["checkpoint_bytes_allowance"],
                p["bytes_consumed"],
                p["bytes_reserved"],
                p["bytes_unknown"],
            ),
            unit(
                "fixture_units",
                p["fixture_units_allowance"],
                p["fixture_consumed"],
                p["fixture_reserved"],
                p["fixture_unknown"],
                protected,
            ),
            unit("execution_slots", y["open_attempts_ceiling"] if y else 0, 0, p["slots_held"]),
        )
        attribution = []
        planning = self._run(
            "SELECT attempts_settled+attempts_reserved,checkpoint_bytes_settled,checkpoint_bytes_reserved,fixture_units_settled,fixture_units_reserved,fixture_units_unknown FROM parent_allowances WHERE account_id=? AND workspace_id=? AND responsibility_id=?",
            key,
        )[0]
        planning_slots = self._run(
            "SELECT count(*) FROM planning_attempts WHERE account_id=? AND workspace_id=? AND responsibility_id=? AND status='open'",
            key,
        )[0][0]
        attribution.append(
            CombinedAttribution(
                source="planning",
                units=(
                    unit("attempts", p["attempts_allowance"], planning[0]),
                    unit("bytes", p["checkpoint_bytes_allowance"], planning[1], planning[2]),
                    unit(
                        "fixture_units",
                        p["fixture_units_allowance"],
                        planning[3],
                        planning[4],
                        planning[5],
                    ),
                    unit(
                        "execution_slots", y["open_attempts_ceiling"] if y else 0, 0, planning_slots
                    ),
                ),
            )
        )
        for kind in ("content", "preparation", "effect", "recovery"):
            values = self._run(
                "SELECT coalesce(sum(reserved_attempts),0),coalesce(sum(bytes_consumed),0),coalesce(sum(bytes_reserved),0),coalesce(sum(bytes_unknown),0),coalesce(sum(fixture_consumed),0),coalesce(sum(fixture_reserved),0),coalesce(sum(fixture_unknown),0),coalesce(sum(slots_held),0) FROM effect_charges WHERE account_id=? AND workspace_id=? AND responsibility_id=? AND kind=?",
                (*key, kind),
            )[0]
            attribution.append(
                CombinedAttribution(
                    source=kind,
                    units=(
                        unit("attempts", p["attempts_allowance"], values[0]),
                        unit("bytes", p["checkpoint_bytes_allowance"], *values[1:4]),
                        unit("fixture_units", p["fixture_units_allowance"], *values[4:7]),
                        unit(
                            "execution_slots", y["open_attempts_ceiling"] if y else 0, 0, values[7]
                        ),
                    ),
                )
            )
        coverage = "planning_preparation_effect_recovery"
        if self._u2:
            rows = self._run(
                "SELECT attempts,bytes_consumed,bytes_reserved,slots,revision FROM u2_parent_usage WHERE account_id=? AND workspace_id=? AND responsibility_id=?",
                key,
            )
            attempts, consumed, reserved, slots, increment = rows[0] if rows else (0, 0, 0, 0, 0)
            revision += increment
            coverage = "planning_preparation_effect_recovery_u2"
            attribution.append(
                CombinedAttribution(
                    source="u2",
                    units=(
                        unit("attempts", p["attempts_allowance"], attempts),
                        unit("bytes", p["checkpoint_bytes_allowance"], consumed, reserved),
                        unit("fixture_units", p["fixture_units_allowance"], 0),
                        unit("execution_slots", y["open_attempts_ceiling"] if y else 0, 0, slots),
                    ),
                )
            )
        if self._computer:
            attempts, slots = self._run(
                "SELECT count(*),coalesce(sum(status IN ('reserved','cleanup_required')),0) FROM n8_steps WHERE "
                "account_id=? AND workspace_id=? AND responsibility_id=?",
                key,
            )[0]
            revision += self._run(
                "SELECT coalesce(sum(revision),0) FROM n8_runs WHERE "
                "account_id=? AND workspace_id=? AND responsibility_id=?",
                key,
            )[0][0]
            coverage = "planning_preparation_effect_recovery_u2_computer"
            attribution.append(
                CombinedAttribution(
                    source="computer",
                    units=(
                        unit("attempts", p["attempts_allowance"], attempts),
                        unit("bytes", p["checkpoint_bytes_allowance"], 512 * attempts),
                        unit("fixture_units", p["fixture_units_allowance"], attempts),
                        unit("execution_slots", y["open_attempts_ceiling"] if y else 0, 0, slots),
                    ),
                )
            )
        waiting = (
            ("payer_evidence_conflict",)
            if payer_quarantine
            else (
                ("shared_capacity_in_use",)
                if y
                and (
                    y["slots_held"] >= y["open_attempts_ceiling"]
                    or y["recovery_reserve"] - y["fixture_recovery"] < protected
                )
                else ()
            )
        )
        return CombinedAccountingView(
            responsibility_id=key[2],
            observed_at=now,
            parent=parent_cut,
            accounting_revision=max(1, revision),
            coverage=coverage,
            units=totals,
            attribution=tuple(attribution),
            payer_quarantined=payer_quarantine,
            provider_quarantined=self.provider_quarantined(),
            waiting=waiting,
        )

    def verify(self):
        """Recompute originals, evidence/event history, incident credits and partitions.

        The old planning verifier still runs separately. This checker derives
        original N4 bounds from the pinned policy and independent canonical
        content, rather than trusting mutable aggregate or event snapshots.
        """
        ok = True
        for row in self._run(f"SELECT {','.join(CHARGE_COLUMNS)} FROM effect_charges"):
            charge = dict(zip(CHARGE_COLUMNS, row))
            ok &= all(
                type(charge[name]) is int and 0 <= charge[name] <= self.range_limit
                for name in AMOUNTS
            )
            kind, cid = charge["kind"], charge["charge_id"]
            memberships = self._run(
                "SELECT payer_id FROM accounting_payer_members WHERE account_id=?",
                (charge["account_id"],),
            )
            ok &= memberships == [(charge["payer_id"],)]
            events = self._run(
                "SELECT event_no,source,witness_id,reason,state_json FROM effect_charge_events WHERE charge_id=? ORDER BY event_no",
                (cid,),
            )
            ok &= bool(events) and [r[0] for r in events] == list(range(1, charge["revision"] + 1))
            content_bytes = 0
            if kind == "content":
                originals = self._run(
                    "SELECT canonical_json FROM effect_intent_versions WHERE content_charge_id=?",
                    (cid,),
                )
                ok &= len(originals) == 1
                content_bytes = len(originals[0][0].encode()) if originals else 0
            bounds = self.bounds(kind, content_bytes)
            ok &= tuple(charge[n] for n in AMOUNTS[:4]) == bounds
            expected = self.initial(kind, bounds)
            if events:
                ok &= json.loads(events[0][4]) == expected
            if kind == "effect":
                attempts = self._run(
                    "SELECT attempt_id,outcome,usage_state,stop_state FROM effect_attempts WHERE charge_id=?",
                    (cid,),
                )
                ok &= len(attempts) == 1
                if attempts:
                    aid, outcome, usage, stop = attempts[0]
                    state = EvidenceState(bounds[2], bounds[1], bounds[3])
                    facts = self._run(
                        "SELECT evidence_id,evidence_no,fact_json,source FROM effect_evidence WHERE attempt_id=? ORDER BY evidence_no",
                        (aid,),
                    )
                    ok &= [r[1] for r in facts] == list(range(1, len(facts) + 1))
                    prior_id = None
                    for number, (eid, _, raw, source) in enumerate(facts, start=2):
                        fact = ProviderFact.model_validate_json(raw)
                        before = state
                        state = reduce_recorded_evidence(state, fact, source)
                        next_amounts = self.evidence_amounts(charge, state)
                        credits = (
                            max(
                                0,
                                next_amounts["fixture_consumed"]
                                + next_amounts["fixture_unknown"]
                                - expected["fixture_consumed"]
                                - expected["fixture_reserved"]
                                - expected["fixture_unknown"],
                            ),
                            max(
                                0,
                                next_amounts["bytes_consumed"]
                                + next_amounts["bytes_unknown"]
                                - expected["bytes_consumed"]
                                - expected["bytes_reserved"]
                                - expected["bytes_unknown"],
                            ),
                            max(0, next_amounts["slots_held"] - expected["slots_held"]),
                        )
                        incident = self._run(
                            "SELECT fixture_credit,bytes_credit,slot_credit,charge_revision,previous_evidence_id FROM effect_budget_incidents WHERE charge_id=? AND evidence_id=?",
                            (cid, eid),
                        )
                        required = (
                            any(credits)
                            or (state.payer_quarantined and not before.payer_quarantined)
                            or source in {"receiver_bound_violation", "receiver_range_violation"}
                        )
                        ok &= (len(incident) == 1) if required else (len(incident) == 0)
                        if incident:
                            ok &= incident == [(*credits, number, prior_id)]
                        expected = next_amounts
                        matching = [r for r in events if r[0] == number]
                        ok &= len(matching) == 1 and matching[0][1:3] == ("receiver", eid)
                        if matching:
                            ok &= json.loads(matching[0][4]) == expected
                        prior_id = eid
                    ok &= (outcome, usage, stop) == (
                        state.outcome,
                        state.usage_state,
                        state.stop_state,
                    )
                    ok &= len(events) == len(facts) + 1
            elif kind == "preparation":
                attempts = self._run(
                    "SELECT intent_id,generation,preparation_no,status,fixture_report,close_basis FROM effect_preparations WHERE charge_id=?",
                    (cid,),
                )
                ok &= len(attempts) == 1
                if attempts:
                    intent, generation, number, status, report, basis = attempts[0]
                    if status == "closed":
                        actions = self._run(
                            "SELECT canonical_json FROM effect_actions WHERE intent_id=? AND generation=? AND preparation_no=?",
                            (intent, generation, number),
                        )
                        nbytes = len(actions[0][0].encode()) if actions else 0
                        qualified = basis in ("adopted", "worker_released") or (
                            len(events) > 1 and events[-1][1] == "preparer"
                        )
                        expected.update(
                            bytes_consumed=nbytes,
                            bytes_reserved=0,
                            bytes_unknown=0,
                            bytes_released=max(0, bounds[1] - nbytes),
                            fixture_consumed=report,
                            fixture_reserved=0,
                            fixture_unknown=0 if qualified else max(0, bounds[2] - report),
                            fixture_released=max(0, bounds[2] - report) if qualified else 0,
                            slots_held=0,
                        )
                    ok &= len(events) <= 3
            elif kind == "recovery":
                lookup = self._run(
                    "SELECT lookup_id,state,result_evidence_id FROM effect_lookups WHERE charge_id=?",
                    (cid,),
                )
                ok &= len(lookup) == 1
                if lookup and lookup[0][1] != "pending":
                    facts = self._run(
                        "SELECT fact_json FROM effect_evidence WHERE evidence_id=?", (lookup[0][2],)
                    )
                    if facts:
                        nbytes = lookup_bytes(
                            lookup[0][0], ProviderFact.model_validate_json(facts[0][0])
                        )
                        expected.update(
                            bytes_consumed=nbytes,
                            bytes_unknown=0,
                            bytes_released=max(0, bounds[1] - nbytes),
                        )
                    ok &= len(events) == 2
            elif kind == "content":
                ok &= len(events) == 1
            if events:
                ok &= json.loads(events[-1][4]) == expected
            ok &= {n: charge[n] for n in AMOUNTS} == expected
        partitions = self._run(
            "SELECT payer_id,recovery_reserve FROM effect_payer_partitions ORDER BY payer_id"
        )
        ok &= partitions == sorted((p.payer_id, 8) for p in self.terms.payers)
        # Exact incident credit explains every over-limit *restoration*, never
        # future spending authority. Recompute totals from original rows above.
        for (payer_id,) in self._run("SELECT payer_id FROM accounting_payers"):
            y = self.payer(payer_id)
            over = (
                y["slots_held"] > y["open_attempts_ceiling"]
                or y["fixture_forward"] > y["fixture_units_ceiling"] - y["recovery_reserve"]
                or y["fixture_consumed"] + y["fixture_reserved"] + y["fixture_unknown"]
                > y["fixture_units_ceiling"]
            )
            ok &= not over or bool(y["quarantined"])
        if not ok:
            raise self._error("incompatible_stored_context")
