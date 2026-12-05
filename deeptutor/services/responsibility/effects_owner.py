"""Level-4 composition on the existing canonical owner thread and guard."""

from __future__ import annotations

import base64
from dataclasses import dataclass, field
from datetime import UTC, datetime
import hashlib
import hmac
import secrets

from .access import AccessError
from .arbitration import CONTROL
from .effects import canonical_json, outbound_policy_revision
from .effects_dispatcher import TrustedDispatcher
from .effects_models import (
    CheckedEffectAuthority,
    CheckedNoHandoff,
    EffectCommandEnvelope,
    EffectDetailWithCost,
    EffectDetailWithDecision,
    EffectDetailWithReviewExpiry,
    EffectDetailWithReviewExpiryAndCost,
)
from .fake_effect_receiver import FakeEffectReceiver, ReceiverError
from .leases import LeaseTable
from .models import CheckedActor


def _date(stamp):
    return datetime.fromisoformat(stamp.replace("Z", "+00:00"))


@dataclass(frozen=True, slots=True)
class _Witness:
    proof: object = field(repr=False)
    intent_id: str
    action_id: str
    session_hash: str
    outbound_revision: tuple[str, str] | None
    deadline: float


class EffectsOwner:
    def __init__(self, owner, binding):
        self.owner, self.binding = owner, binding
        self.preparations = LeaseTable(owner._registration.limits.lease_ms)
        self._witnesses = {}
        self._context_key = secrets.token_bytes(32)
        self._next = owner._monotonic() + 0.5
        self._fence = 0
        self.receiver, self.dispatcher, self.provider_reason = None, None, "receiver_unavailable"
        self.classroom = None
        self.after_admission = None  # Private deterministic test/crash cut, never user input.
        self.before_lookup = None

    def initialize(self, *, readonly):
        owner = self.owner
        state = owner._ledger.effect_receiver_state()
        try:
            receiver_type = FakeEffectReceiver
            if getattr(self.binding, "classroom_account", None) is not None:
                from .classroom_effect import ClassroomReceiver, classroom_store

                self.classroom = classroom_store(owner._home, access=owner._access)
                receiver_type = ClassroomReceiver
            elif getattr(self.binding, "paired_account", None) is not None:
                from .paired_notes import PairedNotesReceiver

                receiver_type = PairedNotesReceiver
            elif getattr(self.binding, "calendar_account", None) is not None:
                from .study_calendar import SandboxCalendarReceiver

                receiver_type = SandboxCalendarReceiver
            receiver = receiver_type.open(
                owner._home,
                self.binding,
                owner._ledger.store_epoch,
                initialized=state.initialized or readonly,
                admitted=state.admitted,
            )
            if state.initialized and state.header_fingerprint != receiver.header_fingerprint:
                raise ReceiverError()
            if not readonly:
                owner._ledger.effect_initialize_receiver(receiver.header_fingerprint)
            if self.classroom is not None:
                receiver.classroom = self.classroom
            self.receiver = receiver
            # Runners get only the receiver, stop event and their reserved
            # result ingress. The owner's 500 ms pass polls that ingress; no
            # callback/queue capability exposes owner jobs or native proofs.
            self.dispatcher = TrustedDispatcher(receiver)
            self.provider_reason = None
        except ReceiverError:
            # Retained canonical inspection stays available. Never recreate an
            # empty receiver history beside an initialized canonical store.
            if not state.initialized:
                raise
        if not readonly:
            owner._ledger.effect_restart()

    def _actor(self, proof, scope):
        owner = self.owner
        return CheckedActor(
            principal_id=proof.principal_id,
            workspace_id=proof.workspace_id,
            instance_id=owner.profile.authority.instance_id,
            evaluation_profile_fingerprint=owner.profile.authority.evaluation_profile_fingerprint,
            trusted_scope=scope,
            owner_incarnation=owner._incarnation,
        )

    def _session(self, proof, *, write):
        port = getattr(self.owner._access, "current_approval", None)
        if not callable(port):
            raise AccessError("approval_session_unavailable")
        return port(proof, write=write)

    def _current_profile(self, account):
        """Fresh base authority and all pinned files at the actual handoff."""
        from .config import qualify_storage, read_profile

        owner = self.owner
        current, _ = read_profile(qualify_storage(owner._home))
        if (
            current.authority != owner.profile.authority
            or current.initialization != "ready"
            or account not in current.uids
            or current.read_only(owner.mode)
        ):
            raise AccessError("access_denied")
        owner._check_registration(current)
        return current

    def _expiry(self, detail, session):
        return min(
            _date(detail.approval.expires_at),
            _date(session.expires_at),
            _date(detail.permission.forward_expires_at),
            _date(self.owner.profile.authority.evaluation_expires_at),
        )

    def _outbound_revision(self, detail):
        if detail.action and detail.action.payload.operation == "message.send":
            return outbound_policy_revision(self.binding)
        return None

    def _context(self, actor, detail, session, outbound_revision):
        if session.scope != actor.trusted_scope:
            raise AccessError("scope_denied")
        if detail.action is None or detail.approval is None:
            return None
        expiry = self._expiry(detail, session)
        if datetime.now(UTC) >= expiry:
            return None
        raw = canonical_json(
            [
                1,
                self.owner._incarnation,
                self.owner._ledger.store_epoch,
                session.session_hash,
                detail.action.action_id,
                detail.action.digest,
                detail.approval.approval_id,
                detail.approval.review_revision,
                detail.parent.record_version,
                detail.parent.scope_version,
                detail.parent.control_version,
                expiry.isoformat(),
            ]
        )
        signed = raw
        if outbound_revision is not None:
            signed = b"aven-outbound-policy\n" + canonical_json(outbound_revision) + b"\n" + raw
        signature = hmac.new(self._context_key, signed, hashlib.sha256).digest()
        return base64.urlsafe_b64encode(raw + b"." + signature).rstrip(b"=").decode("ascii")

    def _authority(self, actor, detail, session, *, context_hash):
        approval, action = detail.approval, detail.action
        expiry = self._expiry(detail, session)
        return CheckedEffectAuthority(
            principal_id=actor.principal_id,
            workspace_id=actor.workspace_id,
            owner_incarnation=self.owner._incarnation,
            session_hash=session.session_hash,
            expires_at=expiry.isoformat().replace("+00:00", "Z"),
            review_context_hash=context_hash,
            approval_id=approval.approval_id,
            action_id=action.action_id,
            digest=action.digest,
            review_revision=approval.review_revision,
            parent_record_version=detail.parent.record_version,
            parent_scope_version=detail.parent.scope_version,
            parent_control_version=detail.parent.control_version,
        )

    def _classroom_current(self, detail):
        from .classroom_effect import classroom_action_current

        return classroom_action_current(
            self.classroom,
            self.binding,
            detail.action.payload if detail.action else None,
            detail.intent.intent_id,
        )

    def _receiver_available(self):
        return self.dispatcher is not None and self.receiver.available

    def perform(self, job, actor):
        owner, ledger = self.owner, self.owner._ledger
        rid = job.args[0]
        if job.action == "effect_view":
            result = ledger.effect_view(actor, rid)
            available = self._receiver_available()
            return result.model_copy(
                update={
                    "provider_available": available,
                    "read_only": owner.profile.read_only(owner.mode),
                    "provider_reason": None if available else "receiver_unavailable",
                }
            )
        if job.action == "effect_pairing":
            from .paired_copy_payload import TARGET
            from .paired_notes import inspect_pairing

            view = ledger.effect_view(actor, rid)
            if not any(target.target == TARGET for target in view.catalogue):
                raise AccessError("scope_denied")
            self._current_profile(actor.principal_id)
            with self._session(job.proof, write=True) as session:
                if session.scope != actor.trusted_scope:
                    raise AccessError("scope_denied")
                return inspect_pairing(
                    self.binding,
                    account=actor.principal_id,
                    workspace=actor.workspace_id,
                    responsibility_id=rid,
                    revoke=job.args[1],
                )
        if job.action == "effect_result":
            return ledger.effect_result(actor, *job.args)
        if job.action == "effect_detail":
            rid, intent, action_id, approval_id, include_cost, include_review_expiry = job.args
            result, availability, cost = ledger.effect_detail(
                actor,
                rid,
                intent,
                action_id,
                approval_id,
                include_availability=True,
                include_cost=include_cost,
                include_review_expiry=include_review_expiry,
            )
            if not self._classroom_current(result):
                result = result.model_copy(
                    update={
                        "action": None,
                        "approval": None,
                        "approval_history": (),
                    }
                )
                availability, cost = "permission_refused", None
            if availability == "review_expired":
                with self._session(job.proof, write=False) as session:
                    if session.scope != actor.trusted_scope:
                        raise AccessError("scope_denied")
            elif availability == "review_required":
                with self._session(job.proof, write=False) as session:
                    context = self._context(actor, result, session, self._outbound_revision(result))
                    if cost is not None:
                        cost = cost.model_copy(
                            update={
                                "deadline": self._expiry(result, session)
                                .isoformat()
                                .replace("+00:00", "Z")
                            }
                        )
                if context is None:
                    availability = "unavailable"
                else:
                    result = result.model_copy(
                        update={
                            "approval": result.approval.model_copy(
                                update={"review_context": context}
                            )
                        }
                    )
            values = result.model_dump()
            if cost is not None:
                if (
                    cost.attempt_id is None
                    and cost.refusal is None
                    and not self._receiver_available()
                ):
                    cost = cost.model_copy(update={"refusal": "receiver_unavailable"})
                if availability == "review_expired":
                    return EffectDetailWithReviewExpiryAndCost(
                        **values, decision_availability=availability, work_cost=cost
                    )
                return EffectDetailWithCost(
                    **values, decision_availability=availability, work_cost=cost
                )
            if availability == "review_expired":
                return EffectDetailWithReviewExpiry(**values, decision_availability=availability)
            return EffectDetailWithDecision(**values, decision_availability=availability)
        if job.action != "effect_command":
            raise RuntimeError("unknown effect owner operation")
        envelope = EffectCommandEnvelope.model_validate(job.args[1].model_dump(mode="json"))
        command = envelope.command
        # Original recovery never renews a session witness, sends, or queries.
        if ledger.effect_result(actor, rid, envelope.command_id) is not None:
            return ledger.effect_command(actor, rid, envelope)
        authority, witness, reservation, refusal = None, None, None, None
        if command.operation in {"approve", "reject"}:
            detail = ledger.effect_detail(actor, rid, command.intent_id)
            with self._session(job.proof, write=True) as session:
                revision = self._outbound_revision(detail)
                expected = self._context(actor, detail, session, revision)
                if (
                    expected is not None
                    and hmac.compare_digest(expected, command.review_context)
                    and (command.operation == "reject" or self._classroom_current(detail))
                ):
                    authority = self._authority(
                        actor,
                        detail,
                        session,
                        context_hash=hashlib.sha256(expected.encode()).hexdigest(),
                    )
                    if command.operation == "approve":
                        self._expire_witnesses()
                        count = sum(
                            w.proof.principal_id == actor.principal_id
                            for w in self._witnesses.values()
                        )
                        if (
                            detail.permission.operation == "message.send"
                            and not self._receiver_available()
                        ):
                            refusal = "receiver_unavailable"
                        elif len(self._witnesses) >= 32 or count >= 4:
                            refusal = "approval_capacity"
                        expiry = self._expiry(detail, session)
                        witness = _Witness(
                            job.proof,
                            command.intent_id,
                            authority.action_id,
                            session.session_hash,
                            revision,
                            owner._monotonic()
                            + min(
                                self.binding.limits["approval_ttl_seconds"],
                                max(0, (expiry - datetime.now(UTC)).total_seconds()),
                            ),
                        )
        if command.operation == "lookup":
            if not self._receiver_available():
                refusal = "receiver_unavailable"
            else:
                reservation = self.dispatcher.reserve("lookup")
                if reservation is None:
                    refusal = "lookup_busy" if self.receiver.available else "receiver_unavailable"
        unowned_lookup = None
        try:
            result = ledger.effect_command(
                actor, rid, envelope, authority=authority, owner_refusal=refusal
            )
            job.write_may_have_applied = True
            if (
                result.outcome == "applied"
                and result.operation == "approve"
                and witness is not None
            ):
                self._witnesses[result.approval_id] = witness
            if (
                result.outcome == "applied"
                and result.lookup_id is not None
                and not result.duplicate
            ):
                unowned_lookup = result.lookup_id
                admission = ledger.effect_lookup_handle(result.lookup_id)
                detail = ledger.effect_detail(actor, rid, command.intent_id)
                if self.before_lookup is not None:
                    self.before_lookup(admission)
                recovery_deadline = min(
                    _date(detail.permission.recovery_expires_at),
                    _date(owner.profile.authority.evaluation_expires_at),
                )

                def validate_lookup():
                    if (
                        not CONTROL.owns_operation(owner)
                        or ledger._connection.in_transaction
                        or not owner._native_enabled()
                        or datetime.now(UTC) >= recovery_deadline
                    ):
                        return False
                    try:
                        self._current_profile(actor.principal_id)
                        with owner._recheck(actor.principal_id, actor.workspace_id, write=False):
                            pass
                        return datetime.now(UTC) < recovery_deadline
                    except Exception:
                        return False

                try:
                    reservation.lookup(result.lookup_id, admission, validate=validate_lookup)
                except Exception:
                    # Admission is durable but no runner owns this synchronous
                    # failure. Close the query unknown without a refund/resend.
                    ledger.effect_lookup_complete(result.lookup_id)
                else:
                    reservation = None
                unowned_lookup = None
            self.sync_preparations()
            return result
        finally:
            try:
                if unowned_lookup is not None:
                    ledger.effect_lookup_complete(unowned_lookup)
            finally:
                if reservation is not None:
                    reservation.close()

    def sync_preparations(self):
        current = self.preparations.snapshot(self.owner._monotonic())
        opened = self.owner._ledger.effect_open_preparation_keys()
        self.preparations.drop(set(current) - opened)

    def sync_witnesses(self):
        live = self.owner._ledger.effect_approved_ids(self._witnesses)
        for key in tuple(self._witnesses):
            if key not in live:
                del self._witnesses[key]

    def sweep(self):
        owner = self.owner
        leased = self.preparations.snapshot(owner._monotonic())
        opened = owner._ledger.effect_open_preparation_keys()
        expired = self.preparations.expired(owner._monotonic()) | (opened - set(leased))
        if expired:
            self.preparations.drop(
                owner._ledger.effect_close_preparations(expired, "lease_expired_fenced")
            )

    def _expire_witnesses(self):
        expired = [
            key
            for key, value in self._witnesses.items()
            if self.owner._monotonic() >= value.deadline
        ]
        for key in expired:
            # The public detail can withhold an action. Retire the exact
            # private witness even after the approval leaves ready discovery.
            witness = self._witnesses[key]
            self.owner._ledger.effect_needs_fresh_review(witness.action_id)
            del self._witnesses[key]

    def wait(self):
        return max(0.0, self._next - self.owner._monotonic())

    def tick(self):
        owner = self.owner
        if owner._monotonic() < self._next:
            return
        self._next = owner._monotonic() + 0.5
        try:
            with CONTROL.operation(owner, timeout=0.1), owner._ledger_context():
                self._expire_witnesses()
                if self.dispatcher is None or owner._closing or owner._terminal:
                    return
                from .config import qualify_storage, read_profile

                current, _ = read_profile(qualify_storage(owner._home))
                if (
                    current.authority != owner.profile.authority
                    or current.initialization != "ready"
                    or current.read_only(owner.mode)
                ):
                    return
                owner._check_registration(current)
                ready = owner._ledger.effect_ready(1)
                if not ready:
                    return
                action_id, account, workspace, rid, approval_id = ready[0]
                witness = self._witnesses.get(approval_id)
                if witness is None or not owner._native_enabled():
                    owner._ledger.effect_needs_fresh_review(action_id)
                    return
                reservation = self.dispatcher.reserve()
                if reservation is None:
                    return  # Capacity/readiness before one-time consumption.
                try:
                    with self._session(witness.proof, write=True) as session:
                        if session.session_hash != witness.session_hash:
                            raise AccessError("authentication_required")
                        actor = self._actor(witness.proof, session.scope)
                        detail = owner._ledger.effect_detail(actor, rid, witness.intent_id)
                        if not self._classroom_current(detail):
                            raise AccessError("access_denied")
                        if self._outbound_revision(detail) != witness.outbound_revision:
                            raise AccessError("outbound_policy_changed")
                        facts = owner._ledger.effect_approval_facts(actor, rid, action_id)
                        if (
                            facts is None
                            or facts["session_hash"] != session.session_hash
                            or owner._monotonic() >= witness.deadline
                        ):
                            raise AccessError("authentication_required")
                        authority = self._authority(
                            actor, detail, session, context_hash=facts["context_hash"]
                        )
                        self._fence += 1
                        admission = owner._ledger.effect_admit(
                            actor, rid, action_id, authority=authority, owner_fence=self._fence
                        )
                        if admission is None:
                            return
                        self._witnesses.pop(approval_id, None)
                        if self.after_admission is not None:
                            self.after_admission(admission)
                        acceptance_deadline = _date(admission.expires_at)

                        def validate(candidate):
                            # Same G; no transaction spans a provider call. No
                            # asynchronous gap exists after this final check.
                            if (
                                candidate != admission
                                or not CONTROL.owns_operation(owner)
                                or owner._ledger._connection.in_transaction
                                or not owner._native_enabled()
                                or owner._monotonic() >= witness.deadline
                                or datetime.now(UTC) >= acceptance_deadline
                            ):
                                return False
                            try:
                                self._current_profile(account)
                                with self._session(witness.proof, write=True) as final:
                                    session_deadline = _date(final.expires_at)
                                    if (
                                        final.session_hash != witness.session_hash
                                        or final.scope != actor.trusted_scope
                                        or datetime.now(UTC) >= session_deadline
                                        or not owner._ledger.effect_notice_current(
                                            admission.intent_id
                                        )
                                    ):
                                        return False
                                if witness.outbound_revision is not None and (
                                    outbound_policy_revision(self.binding)
                                    != witness.outbound_revision
                                    or not owner._ledger.effect_message_handoff_current(
                                        actor, rid, candidate, authority
                                    )
                                ):
                                    return False
                                deadline = min(acceptance_deadline, session_deadline)
                                return (
                                    owner._monotonic() < witness.deadline
                                    and datetime.now(UTC) < deadline
                                )
                            except Exception:
                                return False

                        handed = reservation.accept(admission, validate=validate)
                        if not handed:
                            owner._ledger.effect_record_no_handoff(
                                CheckedNoHandoff(
                                    admission.attempt_id,
                                    owner._incarnation,
                                    admission.owner_fence,
                                    "final_authority_lost",
                                )
                            )
                        reservation = None
                except AccessError:
                    owner._ledger.effect_needs_fresh_review(action_id)
                    self._witnesses.pop(approval_id, None)
                finally:
                    if reservation is not None:
                        reservation.close()
        except Exception:
            # Admission committed before an ambiguous receiver failure stays
            # unknown. There is no retry or second automatic handoff.
            pass

    def drain_results(self, limit=1):
        if self.dispatcher is None:
            return
        for _ in range(limit):
            item = self.dispatcher.take_result()
            if item is None:
                break
            job, reservation = item
            try:
                with CONTROL.operation(self.owner, timeout=2), self.owner._ledger_context():
                    if job.kind == "lookup":
                        self.owner._ledger.effect_lookup_complete(job.identity, job.fact)
                    elif job.fact is not None:
                        self.owner._ledger.effect_record_evidence(job.fact)
            finally:
                reservation.close()
        self.dispatcher.reap()

    def close(self):
        self._witnesses.clear()
        if self.dispatcher is not None:
            self.dispatcher.close()
            self.drain_results(limit=3)
