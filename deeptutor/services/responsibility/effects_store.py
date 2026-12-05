"""Canonical N4 records, composed privately by the existing SQLiteLedger.

All methods run within the caller's owner-thread transaction. The callbacks
retain that transaction, connection and counted-insert authority in the ledger.
"""

from __future__ import annotations

from datetime import datetime, timedelta
import hashlib
from uuid import uuid4

from .effects import (
    canonical_action,
    canonical_json,
    command_fingerprint,
    lookup_bytes,
    outbound_content_refusal,
    verify_fact,
)
from .effects_models import (
    ACTION_ADAPTER,
    DRAFT_ADAPTER,
    ActionContext,
    ActionView,
    ApprovalView,
    AttemptView,
    CheckedEffectAuthority,
    EffectActionHistory,
    EffectAdmission,
    EffectAuditEntry,
    EffectCommandEnvelope,
    EffectCommandResult,
    EffectDetail,
    EffectMeterAmount,
    EffectPreparationEnvelope,
    EffectPreparationOutcome,
    EffectPreparationResult,
    EffectsView,
    EffectTargetView,
    IntentSummary,
    LookupView,
    PermissionView,
    ProviderFact,
    ReceiverState,
    TestMessageCost,
)
from .handoff_models import HandoffParentCut
from .inbox_models import InboxDecision, InboxReconciliation
from .models import MAX_INTEGER
from .occurrence_policy import NOTICE_BODY_GLOB, NOTICE_SUBJECT, is_generated_notice

INTENT = (
    "intent_id",
    "account_id",
    "workspace_id",
    "responsibility_id",
    "request_id",
    "request_fingerprint",
    "generation",
    "permission_id",
    "status",
    "fence",
    "created_by",
    "created_at",
)
PERMISSION = (
    "permission_id",
    "account_id",
    "workspace_id",
    "responsibility_id",
    "intent_id",
    "scope_version",
    "name",
    "issuer_id",
    "operation",
    "target",
    "audience",
    "version",
    "forward_active",
    "recovery_active",
    "forward_expires_at",
    "recovery_expires_at",
    "created_at",
)
PREPARATION = (
    "intent_id",
    "generation",
    "preparation_no",
    "worker_id",
    "instance_id",
    "owner_incarnation",
    "fence",
    "parent_record_version",
    "parent_control_version",
    "status",
    "close_basis",
    "charge_id",
    "fixture_report",
    "opened_at",
    "closed_at",
)
ACTION = (
    "action_id",
    "intent_id",
    "generation",
    "preparation_no",
    "canonical_json",
    "digest",
    "adopted_at",
)
APPROVAL = (
    "approval_id",
    "action_id",
    "review_revision",
    "intended_approver",
    "surface",
    "session_hash",
    "context_hash",
    "parent_record_version",
    "parent_scope_version",
    "parent_control_version",
    "permission_version",
    "status",
    "created_at",
    "expires_at",
    "decided_at",
    "consumed_at",
)
ATTEMPT = (
    "attempt_id",
    "intent_id",
    "action_id",
    "approval_id",
    "owner_incarnation",
    "owner_fence",
    "operation_id",
    "idempotency_key",
    "charge_id",
    "admitted_at",
    "acceptance_expires_at",
    "outcome",
    "usage_state",
    "stop_state",
    "observed_invocations",
    "committed_effects",
)
LOOKUP = (
    "lookup_id",
    "attempt_id",
    "number",
    "command_id",
    "permission_id",
    "charge_id",
    "state",
    "requested_at",
    "completed_at",
    "result_evidence_id",
)


def _date(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


class EffectStore:
    def __init__(
        self,
        *,
        run,
        insert,
        error,
        accounting,
        binding,
        store_epoch,
        owner_incarnation,
        profile_expiry,
        now,
        current_parent,
        current_instance,
        lease_ms,
        history_max,
        handoff_bytes,
        receipt_rows,
        notice_refusal=None,
        notice_linked=None,
    ):
        self._run, self._insert, self._error = run, insert, error
        self.accounting, self.binding = accounting, binding
        self.store_epoch, self.owner_incarnation = store_epoch, owner_incarnation
        self.profile_expiry, self._now = profile_expiry, now
        self._current_parent, self._current_instance = current_parent, current_instance
        self.lease_ms, self.history_max, self.handoff_bytes, self.receipt_rows = (
            lease_ms,
            history_max,
            handoff_bytes,
            receipt_rows,
        )
        self._notice_refusal, self._notice_linked = notice_refusal, notice_linked

    @staticmethod
    def _uuid():
        return str(uuid4())

    def _rows(self, table, columns, where, args, suffix=""):
        return [
            dict(zip(columns, row))
            for row in self._run(
                f"SELECT {','.join(columns)} FROM {table} WHERE {where} {suffix}", args
            )
        ]

    def _one(self, table, columns, where, args, suffix=""):
        found = self._rows(table, columns, where, args, suffix)
        if len(found) != 1:
            raise self._error("incompatible_stored_context")
        return found[0]

    def parent(self, key):
        record, _ = self._current_parent(*key)
        if record is None:
            raise self._error("not_found")
        return record

    @staticmethod
    def parent_cut(record):
        return HandoffParentCut(
            **{
                name: getattr(record, name)
                for name in (
                    "state",
                    "blocker",
                    "record_version",
                    "scope_version",
                    "control_version",
                    "last_seq",
                )
            }
        )

    def intent(self, key, intent_id):
        found = self._rows(
            "effect_intents",
            INTENT,
            "account_id=? AND workspace_id=? AND responsibility_id=? AND intent_id=?",
            (*key, intent_id),
        )
        if not found:
            raise self._error("not_found")
        return found[0]

    def permission(self, intent):
        return self._one(
            "effect_permissions", PERMISSION, "permission_id=?", (intent["permission_id"],)
        )

    def action(self, intent, action_id=None):
        rows = self._rows(
            "effect_actions",
            ACTION,
            "intent_id=? AND generation=?" + (" AND action_id=?" if action_id else ""),
            (intent["intent_id"], intent["generation"], *((action_id,) if action_id else ())),
        )
        return rows[0] if rows else None

    def approval(self, action_id):
        rows = self._rows(
            "effect_approvals", APPROVAL, "action_id=?", (action_id,), "ORDER BY rowid DESC LIMIT 1"
        )
        return rows[0] if rows else None

    def _audit(self, key, intent_id, event, role, actor_id, reference, stamp):
        sequence = self._run("SELECT audit_sequence FROM effect_runtime_meta")[0][0] + 1
        if sequence > MAX_INTEGER:
            raise self._error("capacity_exhausted")
        self._insert(
            "effect_audit", (sequence, *key, intent_id, event, role, actor_id, reference, stamp)
        )
        self._run("UPDATE effect_runtime_meta SET audit_sequence=? WHERE singleton=1", (sequence,))

    def revision(self, key):
        return (
            1
            + self._run(
                "SELECT count(*) FROM effect_audit WHERE account_id=? AND workspace_id=? AND responsibility_id=?",
                key,
            )[0][0]
        )

    def _operational_refusal(self, extra_bytes=32768, extra_rows=10):
        payload, rows = self._run("SELECT payload_bytes,row_count FROM handoff_usage")[0]
        if payload + extra_bytes + (rows + extra_rows) * 256 > self.handoff_bytes:
            return "handoff_capacity_exhausted"
        return None

    def _receipt(self, key, principal_id, command_id):
        rows = self._run(
            "SELECT fingerprint,result_json,instance_id FROM effect_command_receipts WHERE account_id=? AND workspace_id=? AND responsibility_id=? AND principal_id=? AND command_id=?",
            (*key, principal_id, command_id),
        )
        return rows[0] if rows else None

    def result(self, key, principal_id, command_id):
        self.parent(key)
        original = self._receipt(key, principal_id, command_id)
        return EffectCommandResult.model_validate_json(original[1]) if original else None

    def _save_receipt(
        self, key, principal, envelope, result, stamp, instance_id=None, *, request_fingerprint=None
    ):
        raw = result.model_dump_json()
        command_id = envelope.command_id
        fingerprint = command_fingerprint(envelope)
        if request_fingerprint is not None:
            command_id = envelope.command.request_id
            fingerprint = request_fingerprint
        self._insert(
            "effect_command_receipts",
            (
                *key,
                principal,
                command_id,
                fingerprint,
                envelope.command.operation,
                instance_id,
                raw,
                stamp,
            ),
            raw,
        )

    @staticmethod
    def _cut_matches(record, command):
        return (record.record_version, record.scope_version, record.control_version) == (
            command.expected_record_version,
            command.expected_scope_version,
            command.expected_control_version,
        )

    def _forward_refusal(self, record, permission=None, *, now=None):
        if (now or _date(self._now())) >= _date(self.profile_expiry):
            return "evaluation_expired"
        if record.state.value != "waiting" or record.blocker != "execution_unavailable":
            return "parent_not_current"
        if permission and (
            not permission["forward_active"]
            or permission["scope_version"] != record.scope_version
            or (now or _date(self._now())) >= _date(permission["forward_expires_at"])
        ):
            return "permission_not_current"
        if permission:
            intent_id = permission["intent_id"]
            if self._notice_refusal is not None:
                refusal = self._notice_refusal(intent_id)
                if refusal is not None:
                    return refusal
            if permission["operation"] == "message.send":
                raw = self._run(
                    """SELECT v.canonical_json FROM effect_intents i
                    JOIN effect_intent_versions v USING(intent_id,generation) WHERE i.intent_id=?""",
                    (intent_id,),
                )[0][0]
                if self._unlinked_generated_notice(intent_id, ACTION_ADAPTER.validate_json(raw)):
                    return "occurrence_notice_requires_original"
        return None

    def _target_valid(self, account, workspace, rid, draft):
        from .calendar_payload import CalendarPayload, calendar_bound
        from .classroom_effect import CLASSROOM_TARGET, classroom_bound, classroom_draft_valid
        from .paired_copy_payload import TARGET as PAIRED_TARGET
        from .paired_copy_payload import CopyProposal, paired_bound

        if draft.target == CLASSROOM_TARGET and not (
            classroom_bound(self.binding, account, draft.target) and classroom_draft_valid(draft)
        ):
            return False

        if draft.target == PAIRED_TARGET:
            if (
                not paired_bound(self.binding, account, workspace, draft.target)
                or draft.operation != "document.update"
                or draft.expected_version != 1
            ):
                return False
            try:
                if CopyProposal.model_validate_json(draft.content).responsibility_id != rid:
                    return False
            except ValueError:
                return False

        if calendar_bound(self.binding, account, draft.target):
            if draft.operation != "document.update" or draft.expected_version != 1:
                return False
            try:
                CalendarPayload.parse(draft.content)
            except ValueError:
                return False
        return any(
            (t.account_id, t.operation, t.target, t.audience)
            == (account, draft.operation, draft.target, getattr(draft, "audience", None))
            for t in self.binding.targets
        )

    def _version_bytes(self, intent_id, generation):
        return self._run(
            "SELECT canonical_json,digest FROM effect_intent_versions WHERE intent_id=? AND generation=?",
            (intent_id, generation),
        )[0]

    def _unlinked_generated_notice(self, intent_id, payload):
        return is_generated_notice(payload) and not (
            self._notice_linked is not None and self._notice_linked(intent_id)
        )

    def outbound_detail_refusal(self, detail):
        if detail.permission.operation != "message.send":
            return None
        if detail.action is not None:
            return outbound_content_refusal(detail.action.payload)
        raw, _ = self._version_bytes(detail.intent.intent_id, detail.intent.generation)
        payload = ACTION_ADAPTER.validate_json(raw)
        if self._unlinked_generated_notice(detail.intent.intent_id, payload):
            return "occurrence_notice_requires_original"
        return outbound_content_refusal(payload)

    def _message_current(self, key, record, intent, permission, action):
        if permission["operation"] != "message.send":
            return True
        raw, digest = action["canonical_json"], action["digest"]
        payload = ACTION_ADAPTER.validate_json(raw)
        return (
            (raw, digest) == self._version_bytes(intent["intent_id"], intent["generation"])
            and canonical_json(payload.model_dump(mode="json")).decode() == raw
            and hashlib.sha256(raw.encode()).hexdigest() == digest
            and (
                payload.account_id,
                payload.workspace_id,
                payload.responsibility_id,
                payload.store_epoch,
                payload.scope_version,
                payload.permission_id,
                payload.permission_version,
            )
            == (
                *key,
                self.store_epoch,
                record.scope_version,
                permission["permission_id"],
                permission["version"],
            )
            and (payload.operation, payload.target, getattr(payload, "audience", None))
            == (permission["operation"], permission["target"], permission["audience"])
            and self._target_valid(*key, payload)
            and outbound_content_refusal(payload) is None
        )

    def _payer(self, account):
        rows = self._run(
            "SELECT payer_id FROM accounting_payer_members WHERE account_id=?", (account,)
        )
        return (
            (rows[0][0], None)
            if len(rows) == 1
            else (None, "payer_unresolved" if not rows else "payer_ambiguous")
        )

    def _dispatch_refusal(self, key, payer):
        if not self.receiver_state().initialized:
            return "receiver_unavailable"
        attempts, nbytes, units, slots = self.accounting.bounds("effect")
        return self._operational_refusal(extra_bytes=8192, extra_rows=6) or self.accounting.refusal(
            key,
            payer,
            attempts=attempts,
            nbytes=nbytes,
            fixture_units=units,
            slots=slots,
            provider=True,
        )

    @staticmethod
    def _request_original(command_id, fingerprint, prior):
        if prior[0] != fingerprint:
            return EffectCommandResult(
                command_id=command_id,
                operation="request_intent",
                outcome="rejected",
                reason="request_conflict",
            )
        return EffectCommandResult.model_validate_json(prior[1]).model_copy(
            update={"command_id": command_id}
        )

    def _intent_request_receipt(self, key, request_id):
        rows = self._run(
            """SELECT i.request_fingerprint, r.result_json FROM effect_intents i
            JOIN effect_intent_versions v ON v.intent_id=i.intent_id AND v.generation=1
            JOIN effect_command_receipts r USING(account_id,workspace_id,responsibility_id)
            WHERE i.account_id=? AND i.workspace_id=? AND i.responsibility_id=? AND i.request_id=?
            AND r.principal_id=i.account_id AND r.command_id=v.created_command_id""",
            (*key, request_id),
        )
        return rows[0] if rows else None

    def command(
        self,
        actor,
        responsibility_id,
        envelope,
        *,
        authority=None,
        owner_refusal=None,
        notice_link_pending=False,
    ):
        envelope = EffectCommandEnvelope.model_validate(envelope.model_dump(mode="json"))
        key = (actor.principal_id, actor.workspace_id, responsibility_id)
        self.parent(key)
        original = self._receipt(key, actor.principal_id, envelope.command_id)
        if original:
            if original[0] != command_fingerprint(envelope):
                return EffectCommandResult(
                    command_id=envelope.command_id,
                    operation=envelope.command.operation,
                    outcome="rejected",
                    reason="command_conflict",
                )
            return EffectCommandResult.model_validate_json(original[1]).model_copy(
                update={"duplicate": True}
            )
        stamp, command = self._now(), envelope.command
        first_message_request = None
        replay = None
        request_principal = "request:" + actor.principal_id
        if command.operation == "request_intent":
            fingerprint = command_fingerprint(command)
            prior = self._receipt(key, request_principal, command.request_id)
            if command.draft.operation == "message.send":
                prior = prior or self._intent_request_receipt(key, command.request_id)
                if prior is None:
                    first_message_request = fingerprint
            if prior is not None:
                replay = self._request_original(envelope.command_id, fingerprint, prior)
        if (
            self._run(
                "SELECT count(*) FROM effect_command_receipts WHERE account_id=? AND workspace_id=? AND responsibility_id=?",
                key,
            )[0][0]
            + 1
            + int(first_message_request is not None)
            > self.receipt_rows
        ):
            raise self._error("capacity_exhausted")
        if replay is not None:
            self._save_receipt(key, actor.principal_id, envelope, replay, stamp)
            return replay
        result = dict(
            command_id=envelope.command_id,
            operation=command.operation,
            outcome="rejected",
            reason="not_current",
        )
        record = self.parent(key)
        refusal = None
        if not self._cut_matches(record, command):
            refusal = "stale_parent_context"
        elif (
            len(canonical_json(envelope.model_dump(mode="json")))
            > self.binding.limits["request_bytes"]
        ):
            refusal = "invalid_effect_action"
        elif _date(stamp) >= _date(self.profile_expiry):
            refusal = "evaluation_expired"
        if not refusal and owner_refusal is not None:
            if owner_refusal not in {"approval_capacity", "receiver_unavailable", "lookup_busy"}:
                raise ValueError("invalid owner refusal")
            refusal = owner_refusal
        if not refusal:
            if command.operation in ("request_intent", "revise_intent"):
                result.update(
                    self._request(
                        key,
                        record,
                        command,
                        envelope.command_id,
                        stamp,
                        notice_link_pending=notice_link_pending,
                    )
                )
            else:
                intent = self.intent(key, command.intent_id)
                result.update(intent_id=intent["intent_id"], generation=intent["generation"])
                permission = self.permission(intent)
                if command.operation in ("revoke_permission", "stop_outcome_checks"):
                    result.update(self._revoke(key, intent, permission, command, stamp))
                elif command.operation == "lookup":
                    result.update(
                        self._lookup(key, intent, permission, command, envelope.command_id, stamp)
                    )
                else:
                    action = self.action(intent, command.action_id)
                    if action is None:
                        result["reason"] = "action_not_current"
                    else:
                        result.update(action_id=action["action_id"])
                        if command.operation == "renew_review":
                            result.update(
                                self._renew_review(key, record, intent, permission, action, stamp)
                            )
                        else:
                            result.update(
                                self._decide(
                                    key,
                                    record,
                                    intent,
                                    permission,
                                    action,
                                    command,
                                    authority,
                                    stamp,
                                )
                            )
        else:
            result["reason"] = refusal
        answer = EffectCommandResult(**result)
        self._save_receipt(key, actor.principal_id, envelope, answer, stamp)
        if first_message_request is not None:
            self._save_receipt(
                key,
                request_principal,
                envelope,
                answer,
                stamp,
                request_fingerprint=first_message_request,
            )
        return answer

    def _request(self, key, record, command, command_id, stamp, *, notice_link_pending):
        fingerprint = command_fingerprint(command)
        old = None
        if command.operation == "request_intent":
            prior = (
                self._intent_request_receipt(key, command.request_id)
                if command.draft.operation != "message.send"
                else None
            )
            if prior is not None:
                original = self._request_original(command_id, fingerprint, prior)
                return dict(
                    outcome=original.outcome,
                    reason=original.reason,
                    intent_id=original.intent_id,
                    generation=original.generation,
                )
        else:
            old = self.intent(key, command.intent_id)
            if self._notice_linked is not None and self._notice_linked(old["intent_id"]):
                return dict(reason="occurrence_notice_immutable")
            if old["generation"] != command.expected_generation:
                return dict(reason="stale_intent_generation")
            if self._run("SELECT 1 FROM effect_attempts WHERE intent_id=?", (old["intent_id"],)):
                return dict(reason="occurrence_already_admitted")
        refusal = self._forward_refusal(record) or self._operational_refusal()
        payer, payer_refusal = self._payer(key[0])
        refusal = refusal or payer_refusal
        if not self._target_valid(*key, command.draft):
            refusal = refusal or "unsupported_target"
        if not notice_link_pending and is_generated_notice(command.draft):
            refusal = refusal or "occurrence_notice_requires_original"
        refusal = refusal or outbound_content_refusal(command.draft)
        if not (
            _date(stamp)
            < _date(command.forward_expires_at)
            <= _date(command.recovery_expires_at)
            <= _date(self.profile_expiry)
        ):
            refusal = refusal or "invalid_permission_expiry"
        if (
            not old
            and self._run(
                "SELECT count(*) FROM effect_intents WHERE account_id=? AND workspace_id=? AND responsibility_id=?",
                key,
            )[0][0]
            >= self.history_max
        ):
            refusal = refusal or "intent_capacity_exhausted"
        intent_id, permission_id = old["intent_id"] if old else self._uuid(), self._uuid()
        generation = old["generation"] + 1 if old else 1
        context = ActionContext(
            account_id=key[0],
            workspace_id=key[1],
            responsibility_id=key[2],
            store_epoch=self.store_epoch,
            scope_version=record.scope_version,
            permission_id=permission_id,
            permission_version=1,
        )
        try:
            raw, digest = canonical_action(context, command.draft, binding=self.binding)
        except ValueError:
            return dict(reason="invalid_effect_action")
        if not refusal:
            refusal = self.accounting.refusal(
                key, payer, attempts=0, nbytes=len(raw), fixture_units=0, slots=0
            )
        if refusal:
            return dict(reason=refusal)
        if old:
            self._invalidate(key, old, "intent_revised", stamp)
            self._run(
                "UPDATE effect_permissions SET forward_active=0,version=version+forward_active WHERE permission_id=?",
                (old["permission_id"],),
            )
        self._insert(
            "effect_permissions",
            (
                permission_id,
                *key,
                intent_id,
                record.scope_version,
                command.permission_name,
                key[0],
                command.draft.operation,
                command.draft.target,
                getattr(command.draft, "audience", None),
                1,
                1,
                1,
                command.forward_expires_at,
                command.recovery_expires_at,
                stamp,
            ),
        )
        if old:
            self._run(
                "UPDATE effect_intents SET generation=?,permission_id=?,status='queued',fence=fence+1 WHERE intent_id=?",
                (generation, permission_id, intent_id),
            )
        else:
            self._insert(
                "effect_intents",
                (
                    intent_id,
                    *key,
                    command.request_id,
                    fingerprint,
                    generation,
                    permission_id,
                    "queued",
                    0,
                    key[0],
                    stamp,
                ),
            )
        charge_id = self._uuid()
        self.accounting.reserve(
            charge_id=charge_id,
            key=key,
            payer_id=payer,
            permission_id=permission_id,
            source_id=f"{intent_id}:{generation}:content",
            kind="content",
            stamp=stamp,
            content_bytes=len(raw),
        )
        text = raw.decode()
        self._insert(
            "effect_intent_versions",
            (
                intent_id,
                generation,
                permission_id,
                record.scope_version,
                text,
                digest,
                charge_id,
                command_id,
                stamp,
            ),
            text,
        )
        self._audit(
            key,
            intent_id,
            "intent_requested" if old is None else "intent_revised",
            "human",
            key[0],
            command_id,
            stamp,
        )
        return dict(
            outcome="applied",
            reason="intent_requested" if old is None else "intent_revised",
            intent_id=intent_id,
            generation=generation,
        )

    def _authority_matches(
        self, authority, key, record, action, approval, permission, *, context=None, approved=False
    ):
        if not isinstance(authority, CheckedEffectAuthority):
            return False
        if (
            authority.principal_id,
            authority.workspace_id,
            authority.owner_incarnation,
            authority.approval_id,
            authority.action_id,
            authority.digest,
            authority.review_revision,
            authority.parent_record_version,
            authority.parent_scope_version,
            authority.parent_control_version,
        ) != (
            key[0],
            key[1],
            self.owner_incarnation,
            approval["approval_id"],
            action["action_id"],
            action["digest"],
            approval["review_revision"],
            record.record_version,
            record.scope_version,
            record.control_version,
        ):
            return False
        if (
            approval["parent_record_version"],
            approval["parent_scope_version"],
            approval["parent_control_version"],
            approval["permission_version"],
            approval["intended_approver"],
        ) != (
            record.record_version,
            record.scope_version,
            record.control_version,
            permission["version"],
            key[0],
        ):
            return False
        try:
            if not (
                _date(self._now())
                < _date(authority.expires_at)
                <= min(
                    _date(approval["expires_at"]),
                    _date(permission["forward_expires_at"]),
                    _date(self.profile_expiry),
                )
            ):
                return False
            for digest in (authority.session_hash, authority.review_context_hash):
                if len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
                    return False
        except (ValueError, TypeError):
            return False
        if (
            context is not None
            and hashlib.sha256(context.encode()).hexdigest() != authority.review_context_hash
        ):
            return False
        if approved and (approval["session_hash"], approval["context_hash"]) != (
            authority.session_hash,
            authority.review_context_hash,
        ):
            return False
        return True

    def _new_review(self, key, record, permission, action, stamp):
        previous = self.approval(action["action_id"])
        revision = previous["review_revision"] + 1 if previous else 1
        expires = min(
            _date(stamp) + timedelta(seconds=self.binding.limits["approval_ttl_seconds"]),
            _date(permission["forward_expires_at"]),
            _date(self.profile_expiry),
        ).isoformat()
        aid = self._uuid()
        self._insert(
            "effect_approvals",
            (
                aid,
                action["action_id"],
                revision,
                key[0],
                "native-responsibility-http-v1",
                None,
                None,
                record.record_version,
                record.scope_version,
                record.control_version,
                permission["version"],
                "pending",
                stamp,
                expires,
                None,
                None,
            ),
        )
        return aid

    def _renew_review(self, key, record, intent, permission, action, stamp):
        refusal = self._forward_refusal(record, permission) or self._operational_refusal(
            extra_bytes=4096, extra_rows=4
        )
        if self._run("SELECT 1 FROM effect_attempts WHERE intent_id=?", (intent["intent_id"],)):
            refusal = "occurrence_already_admitted"
        payload = ACTION_ADAPTER.validate_json(action["canonical_json"])
        if (
            payload.scope_version != record.scope_version
            or payload.permission_id != permission["permission_id"]
        ):
            refusal = "action_not_current"
        refusal = refusal or outbound_content_refusal(payload)
        if refusal:
            return dict(reason=refusal)
        old = self.approval(action["action_id"])
        if old and old["status"] in ("pending", "approved", "needs_fresh_review"):
            self._run(
                "UPDATE effect_approvals SET status='invalidated',review_revision=review_revision+1 WHERE approval_id=?",
                (old["approval_id"],),
            )
        approval_id = self._new_review(key, record, permission, action, stamp)
        self._run(
            "UPDATE effect_intents SET status='prepared' WHERE intent_id=?", (intent["intent_id"],)
        )
        self._audit(key, intent["intent_id"], "review_renewed", "human", key[0], approval_id, stamp)
        return dict(outcome="applied", reason="review_renewed", approval_id=approval_id)

    def _decide(self, key, record, intent, permission, action, command, authority, stamp):
        approval = self.approval(action["action_id"])
        if (
            not approval
            or approval["status"] != "pending"
            or (command.approval_id, command.digest, command.review_revision)
            != (approval["approval_id"], action["digest"], approval["review_revision"])
        ):
            return dict(reason="review_not_current")
        if self._forward_refusal(record, permission):
            return dict(reason="permission_not_current")
        refusal = outbound_content_refusal(ACTION_ADAPTER.validate_json(action["canonical_json"]))
        if refusal:
            return dict(reason=refusal)
        if not self._authority_matches(
            authority, key, record, action, approval, permission, context=command.review_context
        ):
            return dict(reason="review_context_required")
        if command.operation == "approve" and permission["operation"] == "message.send":
            payer, unresolved = self._payer(key[0])
            refusal = unresolved or self._dispatch_refusal(key, payer)
            if refusal:
                return dict(reason=refusal)
        status = "approved" if command.operation == "approve" else "rejected"
        self._run(
            "UPDATE effect_approvals SET status=?,session_hash=?,context_hash=?,expires_at=?,decided_at=?,review_revision=review_revision+1 WHERE approval_id=?",
            (
                status,
                authority.session_hash,
                authority.review_context_hash,
                authority.expires_at,
                stamp,
                approval["approval_id"],
            ),
        )
        self._run(
            "UPDATE effect_intents SET status=? WHERE intent_id=?", (status, intent["intent_id"])
        )
        self._audit(
            key, intent["intent_id"], status, "human", key[0], approval["approval_id"], stamp
        )
        return dict(outcome="applied", reason=status, approval_id=approval["approval_id"])

    def _revoke(self, key, intent, permission, command, stamp):
        if permission["permission_id"] != command.permission_id:
            return dict(reason="permission_not_current")
        stop_forward = command.operation == "revoke_permission"
        stop_recovery = command.operation == "stop_outcome_checks" or getattr(
            command, "stop_recovery", False
        )
        self._run(
            "UPDATE effect_permissions SET forward_active=?,recovery_active=?,version=version+? WHERE permission_id=?",
            (
                0 if stop_forward else permission["forward_active"],
                0 if stop_recovery else permission["recovery_active"],
                int(stop_forward and permission["forward_active"]),
                permission["permission_id"],
            ),
        )
        if stop_forward:
            self._invalidate(key, intent, "permission_revoked", stamp)
        self._audit(
            key,
            intent["intent_id"],
            "outcome_checks_stopped" if stop_recovery else "forward_permission_revoked",
            "human",
            key[0],
            permission["permission_id"],
            stamp,
        )
        return dict(
            outcome="applied",
            reason="permission_revoked" if stop_forward else "outcome_checks_stopped",
        )

    def _lookup(self, key, intent, permission, command, command_id, stamp):
        action = self.action(intent, command.action_id)
        rows = self._rows(
            "effect_attempts",
            ATTEMPT,
            "intent_id=? AND action_id=?",
            (intent["intent_id"], command.action_id),
        )
        if not action or not rows:
            return dict(reason="original_operation_required")
        attempt = rows[0]
        if not permission["recovery_active"] or _date(stamp) >= min(
            _date(permission["recovery_expires_at"]), _date(self.profile_expiry)
        ):
            return dict(reason="recovery_permission_not_current")
        if self._run(
            "SELECT 1 FROM effect_lookups WHERE attempt_id=? AND state='pending'",
            (attempt["attempt_id"],),
        ):
            return dict(reason="lookup_in_progress")
        refusal = self._operational_refusal(extra_bytes=8192, extra_rows=5)
        payer, unresolved = self._payer(key[0])
        if not refusal and not unresolved:
            refusal = self.accounting.refusal(
                key, payer, attempts=0, nbytes=16384, fixture_units=1, slots=0, recovery=True
            )
        if refusal or unresolved:
            return dict(reason=refusal or unresolved)
        lookup_id, charge_id = self._uuid(), self._uuid()
        number = self._run(
            "SELECT coalesce(max(number),0)+1 FROM effect_lookups WHERE attempt_id=?",
            (attempt["attempt_id"],),
        )[0][0]
        self.accounting.reserve(
            charge_id=charge_id,
            key=key,
            payer_id=payer,
            permission_id=permission["permission_id"],
            source_id=lookup_id,
            kind="recovery",
            stamp=stamp,
        )
        self._insert(
            "effect_lookups",
            (
                lookup_id,
                attempt["attempt_id"],
                number,
                command_id,
                permission["permission_id"],
                charge_id,
                "pending",
                stamp,
                None,
                None,
            ),
        )
        self._audit(
            key, intent["intent_id"], "original_lookup_requested", "human", key[0], lookup_id, stamp
        )
        return dict(
            outcome="applied",
            reason="lookup_requested",
            action_id=action["action_id"],
            attempt_id=attempt["attempt_id"],
            lookup_id=lookup_id,
        )

    def receiver_state(self):
        initialized, header = self._run(
            "SELECT receiver_initialized,header_fingerprint FROM effect_runtime_meta"
        )[0]
        admitted = bool(self._run("SELECT EXISTS(SELECT 1 FROM effect_attempts)")[0][0])
        return ReceiverState(bool(initialized), header, admitted)

    def initialize_receiver(self, header_fingerprint):
        if (
            not isinstance(header_fingerprint, str)
            or len(header_fingerprint) != 64
            or any(c not in "0123456789abcdef" for c in header_fingerprint)
        ):
            raise self._error("receiver_anchor_mismatch")
        state = self.receiver_state()
        if state.initialized:
            if state.header_fingerprint != header_fingerprint:
                raise self._error("receiver_anchor_mismatch")
            return
        if state.admitted:
            raise self._error("receiver_initialization_unavailable")
        self._run(
            "UPDATE effect_runtime_meta SET receiver_initialized=1,header_fingerprint=? WHERE singleton=1",
            (header_fingerprint,),
        )

    def _close_preparation(
        self, prep, basis, stamp, *, report=None, byte_count=0, qualified=False, witness=None
    ):
        report = prep["fixture_report"] if report is None else max(prep["fixture_report"], report)
        key = (prep["intent_id"], prep["generation"], prep["preparation_no"])
        if prep["status"] == "open":
            self._run(
                "UPDATE effect_preparations SET status='closed',close_basis=?,fixture_report=?,closed_at=? WHERE intent_id=? AND generation=? AND preparation_no=?",
                (basis, report, stamp, *key),
            )
            if basis != "adopted":
                self._run(
                    "UPDATE effect_intents SET status=CASE WHEN status='preparing' THEN 'queued' ELSE status END,fence=fence+1 WHERE intent_id=?",
                    (prep["intent_id"],),
                )
            identity = self._one("effect_intents", INTENT, "intent_id=?", (prep["intent_id"],))
            parent_key = tuple(
                identity[name] for name in ("account_id", "workspace_id", "responsibility_id")
            )
            self._audit(
                parent_key,
                prep["intent_id"],
                "preparation_closed",
                "owner",
                "owner",
                prep["charge_id"],
                stamp,
            )
        else:
            self._run(
                "UPDATE effect_preparations SET fixture_report=? WHERE intent_id=? AND generation=? AND preparation_no=?",
                (report, *key),
            )
        self.accounting.close_preparation(
            prep["charge_id"],
            fixture_units=report,
            byte_count=byte_count,
            qualified=qualified,
            witness=witness or ":".join(map(str, key)) + ":" + basis,
            stamp=stamp,
        )
        return key

    def _invalidate(self, key, intent, reason, stamp):
        closed = set()
        for prep in self._rows(
            "effect_preparations",
            PREPARATION,
            "intent_id=? AND status='open'",
            (intent["intent_id"],),
        ):
            closed.add(self._close_preparation(prep, "owner_control", stamp))
        self._run(
            "UPDATE effect_approvals SET status='invalidated',review_revision=review_revision+1 WHERE status IN ('pending','approved','needs_fresh_review') AND action_id IN (SELECT action_id FROM effect_actions WHERE intent_id=?)",
            (intent["intent_id"],),
        )
        self._run(
            "UPDATE effect_intents SET status='invalidated',fence=fence+1 WHERE intent_id=? AND status<>'admitted'",
            (intent["intent_id"],),
        )
        return frozenset(closed)

    def control(self, key, operation, stamp):
        closed = set()
        if operation not in ("pause", "cancel", "revise"):
            return frozenset()
        for intent in self._rows(
            "effect_intents", INTENT, "account_id=? AND workspace_id=? AND responsibility_id=?", key
        ):
            closed.update(self._invalidate(key, intent, "parent_" + operation, stamp))
            if operation in ("cancel", "revise"):
                self._run(
                    "UPDATE effect_permissions SET forward_active=0,version=version+forward_active WHERE permission_id=?",
                    (intent["permission_id"],),
                )
            if operation == "cancel":
                self._run(
                    "UPDATE effect_intents SET status='cancelled' WHERE intent_id=? AND status<>'admitted'",
                    (intent["intent_id"],),
                )
            self._audit(
                key,
                intent["intent_id"],
                "parent_" + operation,
                "human",
                key[0],
                intent["intent_id"],
                stamp,
            )
        return frozenset(closed)

    def close_preparations(self, keys, basis):
        if basis not in (
            "owner_restart",
            "owner_control",
            "lease_expired_fenced",
            "account_access_lost",
        ):
            raise ValueError("invalid preparation closure")
        closed, stamp = set(), self._now()
        for key in keys:
            prep = self._rows(
                "effect_preparations",
                PREPARATION,
                "intent_id=? AND generation=? AND preparation_no=?",
                tuple(key),
            )
            if prep and prep[0]["status"] == "open":
                closed.add(self._close_preparation(prep[0], basis, stamp))
        return frozenset(closed)

    def restart(self):
        keys = self.open_preparation_keys()
        closed = self.close_preparations(keys, "owner_restart")
        # Persist the loss of the old RAM witness before ready discovery.
        for (action_id,) in self._run(
            "SELECT p.action_id FROM effect_approvals p WHERE p.status='approved'"
        ):
            self.needs_fresh_review(action_id)
        # A crashed off-owner query is not still running in this incarnation.
        # Closing its handle never invents zero usage or refunds its bytes.
        for (lookup_id,) in self._run("SELECT lookup_id FROM effect_lookups WHERE state='pending'"):
            self.lookup_complete(lookup_id)
        return closed

    def needs_fresh_review(self, action_id):
        rows = self._run(
            "SELECT p.approval_id,i.intent_id,i.account_id,i.workspace_id,i.responsibility_id FROM effect_approvals p JOIN effect_actions a USING(action_id) JOIN effect_intents i USING(intent_id) WHERE p.action_id=? AND p.status='approved' AND NOT EXISTS(SELECT 1 FROM effect_attempts t WHERE t.intent_id=i.intent_id)",
            (action_id,),
        )
        if not rows:
            return False
        approval_id, intent_id, account, workspace, responsibility = rows[0]
        self._run(
            "UPDATE effect_approvals SET status='needs_fresh_review',review_revision=review_revision+1 WHERE approval_id=?",
            (approval_id,),
        )
        self._run("UPDATE effect_intents SET status='prepared' WHERE intent_id=?", (intent_id,))
        self._audit(
            (account, workspace, responsibility),
            intent_id,
            "needs_fresh_review",
            "owner",
            "owner",
            approval_id,
            self._now(),
        )
        return True

    def open_preparation_keys(self):
        return frozenset(
            tuple(r)
            for r in self._run(
                "SELECT intent_id,generation,preparation_no FROM effect_preparations WHERE status='open'"
            )
        )

    def prepare_candidates(self, limit):
        linked_notice = (
            "AND NOT EXISTS (SELECT 1 FROM n6_effect_links l WHERE l.intent_id=i.intent_id)"
            if self._notice_linked is not None
            else ""
        )
        return tuple(
            tuple(r)
            for r in self._run(
                f"""SELECT i.intent_id,i.account_id,i.workspace_id,i.responsibility_id,i.generation
                FROM effect_intents i
                JOIN effect_intent_versions v USING(intent_id,generation)
                JOIN responsibilities r ON r.account_id=i.account_id AND r.workspace_id=i.workspace_id
                    AND r.responsibility_id=i.responsibility_id
                JOIN effect_permissions g ON g.permission_id=i.permission_id
                JOIN effect_combined_parents p ON p.account_id=i.account_id AND p.workspace_id=i.workspace_id
                    AND p.responsibility_id=i.responsibility_id
                WHERE i.status='queued' AND r.state='waiting' AND r.blocker='execution_unavailable'
                    AND g.forward_active=1 AND g.scope_version=r.scope_version AND g.forward_expires_at>?
                    AND NOT (g.operation='message.send' AND json_extract(v.canonical_json,'$.subject')=?
                        AND json_extract(v.canonical_json,'$.body') GLOB ? {linked_notice})
                    AND p.quarantined=0 AND p.overrun_count=0 AND p.attempts_used+1<=p.attempts_allowance
                    AND p.bytes_consumed+p.bytes_reserved+p.bytes_unknown+16384<=p.checkpoint_bytes_allowance
                    AND p.fixture_forward+1<=p.fixture_units_allowance-p.fixture_units_recovery_reserve
                    AND (SELECT count(*) FROM accounting_payer_members m WHERE m.account_id=i.account_id)=1
                    AND EXISTS (SELECT 1 FROM accounting_payer_members m JOIN effect_combined_payers y USING(payer_id)
                        WHERE m.account_id=i.account_id AND y.quarantined=0 AND y.slots_held+1<=y.open_attempts_ceiling
                        AND y.fixture_forward+1<=y.fixture_units_ceiling-y.recovery_reserve
                        AND y.fixture_consumed+y.fixture_reserved+y.fixture_unknown+1<=y.fixture_units_ceiling)
                ORDER BY i.created_at,i.intent_id LIMIT ?""",
                (self._now(), NOTICE_SUBJECT, NOTICE_BODY_GLOB, limit),
            )
        )

    def _materialize_preparation(self, result, worker, lease_view, duplicate):
        result = result.model_copy(update={"duplicate": duplicate})
        if result.operation != "claim" or result.outcome != "applied":
            return result
        keys = (result.intent_id, result.generation, result.preparation_no)
        prep = self._rows(
            "effect_preparations",
            PREPARATION,
            "intent_id=? AND generation=? AND preparation_no=?",
            keys,
        )
        lease = lease_view.get(keys)
        if (
            not prep
            or prep[0]["status"] != "open"
            or (
                prep[0]["worker_id"],
                prep[0]["instance_id"],
                prep[0]["owner_incarnation"],
                prep[0]["fence"],
            )
            != (worker.worker_id, worker.instance_id, self.owner_incarnation, result.fence)
            or (duplicate and (lease is None or lease.expired))
        ):
            return result.model_copy(update={"draft": None, "lease_ms": None})
        intent = self._one("effect_intents", INTENT, "intent_id=?", (result.intent_id,))
        record = self.parent(
            tuple(intent[name] for name in ("account_id", "workspace_id", "responsibility_id"))
        )
        if (
            result.generation != intent["generation"]
            or self._forward_refusal(record, self.permission(intent))
            or (prep[0]["parent_record_version"], prep[0]["parent_control_version"])
            != (record.record_version, record.control_version)
        ):
            return result.model_copy(update={"draft": None, "lease_ms": None})
        raw, _ = self._version_bytes(*keys[:2])
        canonical = ACTION_ADAPTER.validate_json(raw)
        if outbound_content_refusal(canonical):
            return result.model_copy(update={"draft": None, "lease_ms": None})
        draft = DRAFT_ADAPTER.validate_python(
            {
                n: getattr(canonical, n)
                for n in (
                    ("operation", "target", "audience", "subject", "body")
                    if canonical.operation == "message.send"
                    else ("operation", "target", "expected_version", "content")
                )
            }
        )
        return result.model_copy(update={"draft": draft, "lease_ms": self.lease_ms})

    def prepare_execute(self, worker, envelope, *, lease_view, denied=False):
        envelope = EffectPreparationEnvelope.model_validate(envelope.model_dump(mode="json"))
        command, stamp = envelope.command, self._now()
        # A signed worker must already be a current registered instance. It can
        # name only an existing canonical occurrence, never create one.
        self._current_instance(worker)
        if worker.worker_id not in self.binding.preparer_worker_ids:
            raise self._error("worker_credential_required")
        found = self._rows("effect_intents", INTENT, "intent_id=?", (command.intent_id,))
        if not found:
            raise self._error("not_found")
        intent = found[0]
        key = tuple(intent[n] for n in ("account_id", "workspace_id", "responsibility_id"))
        denied_closed = (
            self.close_preparations(
                [
                    tuple(row)
                    for row in self._run(
                        "SELECT intent_id,generation,preparation_no FROM effect_preparations WHERE intent_id=? AND status='open'",
                        (intent["intent_id"],),
                    )
                ],
                "account_access_lost",
            )
            if denied
            else frozenset()
        )
        principal = "worker:" + worker.worker_id
        original = self._receipt(key, principal, envelope.command_id)
        if original:
            if original[0] != command_fingerprint(envelope):
                result = EffectPreparationResult(
                    command_id=envelope.command_id,
                    operation=command.operation,
                    outcome="rejected",
                    reason="command_conflict",
                    intent_id=command.intent_id,
                    generation=command.generation,
                )
                return EffectPreparationOutcome(result, False, denied_closed)
            original_result = EffectPreparationResult.model_validate_json(original[1])
            result = self._materialize_preparation(original_result, worker, lease_view, True)
            return EffectPreparationOutcome(result, True, denied_closed)
        answer = dict(
            command_id=envelope.command_id,
            operation=command.operation,
            outcome="rejected",
            reason="not_current",
            intent_id=intent["intent_id"],
            generation=command.generation,
        )
        closed, granted = set(denied_closed), None
        record = self.parent(key)
        permission = self.permission(intent)
        refusal = "account_access_lost" if denied else self._forward_refusal(record, permission)
        if command.generation != intent["generation"]:
            refusal = "stale_intent_generation"
        if command.operation == "claim":
            refusal = refusal or self._operational_refusal(extra_bytes=8192, extra_rows=5)
            if intent["status"] != "queued":
                refusal = refusal or "intent_not_claimable"
            if not refusal:
                raw, _ = self._version_bytes(intent["intent_id"], intent["generation"])
                refusal = outbound_content_refusal(ACTION_ADAPTER.validate_json(raw))
            payer, unresolved = self._payer(key[0])
            refusal = refusal or unresolved
            if not refusal:
                refusal = self.accounting.refusal(
                    key, payer, attempts=1, nbytes=16384, fixture_units=1, slots=1
                )
            if not refusal:
                number = self._run(
                    "SELECT coalesce(max(preparation_no),0)+1 FROM effect_preparations WHERE intent_id=? AND generation=?",
                    (intent["intent_id"], command.generation),
                )[0][0]
                fence, charge_id = intent["fence"] + 1, self._uuid()
                source = f"{intent['intent_id']}:{command.generation}:{number}"
                self.accounting.reserve(
                    charge_id=charge_id,
                    key=key,
                    payer_id=payer,
                    permission_id=permission["permission_id"],
                    source_id=source,
                    kind="preparation",
                    stamp=stamp,
                )
                self._insert(
                    "effect_preparations",
                    (
                        intent["intent_id"],
                        command.generation,
                        number,
                        worker.worker_id,
                        worker.instance_id,
                        self.owner_incarnation,
                        fence,
                        record.record_version,
                        record.control_version,
                        "open",
                        None,
                        charge_id,
                        0,
                        stamp,
                        None,
                    ),
                )
                self._run(
                    "UPDATE effect_intents SET status='preparing',fence=? WHERE intent_id=?",
                    (fence, intent["intent_id"]),
                )
                self._audit(
                    key,
                    intent["intent_id"],
                    "preparation_claimed",
                    "preparer",
                    worker.worker_id,
                    charge_id,
                    stamp,
                )
                answer.update(
                    outcome="applied", reason="claimed", preparation_no=number, fence=fence
                )
                granted = (
                    (intent["intent_id"], command.generation, number),
                    fence,
                    worker.worker_id,
                )
        else:
            prep_key = (intent["intent_id"], command.generation, command.preparation_no)
            rows = self._rows(
                "effect_preparations",
                PREPARATION,
                "intent_id=? AND generation=? AND preparation_no=?",
                prep_key,
            )
            prep = rows[0] if rows else None
            answer.update(preparation_no=command.preparation_no, fence=command.fence)
            holder = prep and (
                prep["worker_id"],
                prep["instance_id"],
                prep["owner_incarnation"],
                prep["fence"],
            ) == (worker.worker_id, worker.instance_id, self.owner_incarnation, command.fence)
            lease = lease_view.get(prep_key)
            if not holder:
                refusal = "stale_preparation_holder"
            elif prep["status"] != "open":
                refusal = "preparation_closed"
                # Original live-holder late cost evidence never adopts content
                # and cannot prove anything after an owner restart/re-hello.
                if (
                    prep["close_basis"]
                    in ("owner_control", "lease_expired_fenced", "account_access_lost")
                    and command.fixture_units <= 1
                    and command.fixture_units >= prep["fixture_report"]
                    and not self._run(
                        "SELECT 1 FROM effect_charge_events WHERE charge_id=? AND source='preparer'",
                        (prep["charge_id"],),
                    )
                ):
                    self._close_preparation(
                        prep,
                        prep["close_basis"],
                        stamp,
                        report=command.fixture_units,
                        qualified=True,
                        witness=envelope.command_id,
                    )
            elif lease is None or lease.expired or prep["fence"] != intent["fence"]:
                refusal = "lease_expired"
                closed.add(self._close_preparation(prep, "lease_expired_fenced", stamp))
            elif (prep["parent_record_version"], prep["parent_control_version"]) != (
                record.record_version,
                record.control_version,
            ):
                refusal = "stale_parent_context"
            elif command.fixture_units > 1 or command.fixture_units < prep["fixture_report"]:
                refusal = "invalid_fixture_report"
            elif not refusal and command.operation == "release":
                closed.add(
                    self._close_preparation(
                        prep,
                        "worker_released",
                        stamp,
                        report=command.fixture_units,
                        qualified=True,
                        witness=envelope.command_id,
                    )
                )
                answer.update(outcome="applied", reason="released")
            elif not refusal:
                version = self._version_bytes(*prep_key[:2])
                canonical = ACTION_ADAPTER.validate_json(version[0])
                context = ActionContext(
                    **{n: getattr(canonical, n) for n in ActionContext.model_fields}
                )
                try:
                    raw, digest = canonical_action(context, command.draft, binding=self.binding)
                except ValueError:
                    raw, digest = b"", None
                    refusal = "invalid_effect_action"
                if refusal:
                    pass
                elif (raw.decode(), digest) != version:
                    refusal = "proposal_does_not_match_intent"
                elif outbound_content_refusal(canonical):
                    refusal = "outbound_content_refused"
                else:
                    action_id = self._uuid()
                    self._insert(
                        "effect_actions",
                        (
                            action_id,
                            intent["intent_id"],
                            command.generation,
                            command.preparation_no,
                            raw.decode(),
                            digest,
                            stamp,
                        ),
                        raw.decode(),
                    )
                    action = self._one("effect_actions", ACTION, "action_id=?", (action_id,))
                    approval_id = self._new_review(key, record, permission, action, stamp)
                    closed.add(
                        self._close_preparation(
                            prep,
                            "adopted",
                            stamp,
                            report=command.fixture_units,
                            byte_count=len(raw),
                            qualified=True,
                            witness=envelope.command_id,
                        )
                    )
                    self._run(
                        "UPDATE effect_intents SET status='prepared' WHERE intent_id=?",
                        (intent["intent_id"],),
                    )
                    self._audit(
                        key,
                        intent["intent_id"],
                        "action_adopted",
                        "preparer",
                        worker.worker_id,
                        action_id,
                        stamp,
                    )
                    answer.update(
                        outcome="applied",
                        reason="action_adopted",
                        action_id=action_id,
                        approval_id=approval_id,
                    )
        if refusal:
            answer["reason"] = refusal
        result = EffectPreparationResult(**answer)
        self._save_receipt(key, principal, envelope, result, stamp, worker.instance_id)
        materialized = self._materialize_preparation(result, worker, lease_view, False)
        return EffectPreparationOutcome(materialized, False, frozenset(closed), granted)

    def prepare_renew_check(self, worker, request, lease_view):
        self._current_instance(worker)
        key = (request.intent_id, request.generation, request.preparation_no)
        prep = self._one(
            "effect_preparations",
            PREPARATION,
            "intent_id=? AND generation=? AND preparation_no=?",
            key,
        )
        intent = self._one("effect_intents", INTENT, "intent_id=?", (request.intent_id,))
        parent_key = tuple(intent[n] for n in ("account_id", "workspace_id", "responsibility_id"))
        record = self.parent(parent_key)
        if (
            prep["worker_id"],
            prep["instance_id"],
            prep["owner_incarnation"],
            prep["fence"],
            prep["status"],
        ) != (worker.worker_id, worker.instance_id, self.owner_incarnation, request.fence, "open"):
            raise self._error("stale_preparation_holder")
        if key not in lease_view or lease_view[key].expired:
            raise self._error("lease_expired")
        if self._forward_refusal(record, self.permission(intent)):
            raise self._error("permission_not_current")
        return key

    def prepare_result(self, worker, command_id, *, lease_view):
        self._current_instance(worker)
        rows = self._run(
            "SELECT account_id,workspace_id,responsibility_id,result_json FROM effect_command_receipts WHERE principal_id=? AND command_id=?",
            ("worker:" + worker.worker_id, command_id),
        )
        if not rows:
            return None
        if len(rows) != 1:
            raise self._error("command_conflict")
        result = EffectPreparationResult.model_validate_json(rows[0][3])
        return self._materialize_preparation(result, worker, lease_view, True)

    def ready(self, limit=1):
        if not self.receiver_state().initialized or self.accounting.provider_quarantined():
            return ()
        # Session witnesses are rechecked by the owner. SQL is canonical
        # discovery only and includes combined resource eligibility before LIMIT.
        capacity, args = self.accounting.forward_predicate("i", self.accounting.bounds("effect"))
        return tuple(
            tuple(r)
            for r in self._run(
                "SELECT a.action_id,i.account_id,i.workspace_id,i.responsibility_id,p.approval_id FROM effect_intents i JOIN effect_actions a ON a.intent_id=i.intent_id AND a.generation=i.generation JOIN effect_approvals p ON p.action_id=a.action_id JOIN responsibilities r ON r.account_id=i.account_id AND r.workspace_id=i.workspace_id AND r.responsibility_id=i.responsibility_id JOIN effect_permissions g ON g.permission_id=i.permission_id WHERE i.status='approved' AND p.status='approved' AND r.state='waiting' AND r.blocker='execution_unavailable' AND p.parent_record_version=r.record_version AND p.parent_scope_version=r.scope_version AND p.parent_control_version=r.control_version AND p.permission_version=g.version AND g.forward_active=1 AND p.expires_at>? AND g.forward_expires_at>? AND NOT EXISTS(SELECT 1 FROM effect_attempts t WHERE t.intent_id=i.intent_id)"
                + capacity
                + " ORDER BY p.created_at,p.approval_id LIMIT ?",
                (self._now(), self._now(), *args, limit),
            )
        )

    def admit(self, actor, responsibility_id, action_id, *, authority, owner_fence):
        key = (actor.principal_id, actor.workspace_id, responsibility_id)
        record = self.parent(key)
        found = self._run("SELECT intent_id FROM effect_actions WHERE action_id=?", (action_id,))
        if not found:
            raise self._error("not_found")
        intent = self.intent(key, found[0][0])
        action, permission = self.action(intent, action_id), self.permission(intent)
        approval = self.approval(action_id)
        if (
            not action
            or not approval
            or approval["status"] != "approved"
            or intent["status"] != "approved"
            or self._run("SELECT 1 FROM effect_attempts WHERE intent_id=?", (intent["intent_id"],))
        ):
            return None
        if type(owner_fence) is not int or not 1 <= owner_fence <= MAX_INTEGER:
            raise ValueError("current owner fence required")
        if self._forward_refusal(record, permission):
            if self._notice_linked is not None and self._notice_linked(intent["intent_id"]):
                self.needs_fresh_review(action_id)
            return None
        if not self._message_current(key, record, intent, permission, action):
            self.needs_fresh_review(action_id)
            return None
        if not self._authority_matches(
            authority, key, record, action, approval, permission, approved=True
        ):
            return None
        payer, unresolved = self._payer(key[0])
        if unresolved or self._dispatch_refusal(key, payer):
            return None
        stamp = self._now()
        from .calendar_payload import calendar_bound
        from .paired_copy_payload import paired_bound

        attempt_id, charge_id = self._uuid(), self._uuid()
        durable_provider_id = calendar_bound(
            self.binding, actor.principal_id, permission["target"]
        ) or paired_bound(self.binding, *key[:2], permission["target"])
        operation_id = action_id if durable_provider_id else self._uuid()
        self.accounting.reserve(
            charge_id=charge_id,
            key=key,
            payer_id=payer,
            permission_id=permission["permission_id"],
            source_id=attempt_id,
            kind="effect",
            stamp=stamp,
        )
        self._insert(
            "effect_attempts",
            (
                attempt_id,
                intent["intent_id"],
                action_id,
                approval["approval_id"],
                self.owner_incarnation,
                owner_fence,
                operation_id,
                operation_id,
                charge_id,
                stamp,
                authority.expires_at,
                "unknown",
                "unknown",
                "unknown",
                0,
                0,
            ),
        )
        self._run(
            "UPDATE effect_approvals SET status='consumed',consumed_at=?,review_revision=review_revision+1 WHERE approval_id=?",
            (stamp, approval["approval_id"]),
        )
        self._run(
            "UPDATE effect_intents SET status='admitted',fence=fence+1 WHERE intent_id=?",
            (intent["intent_id"],),
        )
        self._audit(
            key, intent["intent_id"], "dispatch_admitted", "owner", "owner", attempt_id, stamp
        )
        return EffectAdmission(
            intent["intent_id"],
            action_id,
            approval["approval_id"],
            attempt_id,
            operation_id,
            operation_id,
            action["digest"],
            action["canonical_json"].encode(),
            self.binding.receiver_id,
            self.store_epoch,
            self.owner_incarnation,
            owner_fence,
            authority.expires_at,
            charge_id,
        )

    def message_handoff_current(self, actor, responsibility_id, admission, authority):
        key = (actor.principal_id, actor.workspace_id, responsibility_id)
        record, intent = self.parent(key), self.intent(key, admission.intent_id)
        permission = self.permission(intent)
        if permission["operation"] != "message.send":
            return False
        action = self.action(intent, admission.action_id)
        approval = self.approval(admission.action_id)
        attempt = self._one("effect_attempts", ATTEMPT, "attempt_id=?", (admission.attempt_id,))
        payer, unresolved = self._payer(key[0])
        return (
            action is not None
            and approval is not None
            and attempt is not None
            and intent["status"] == "admitted"
            and approval["status"] == "consumed"
            and approval["approval_id"] == admission.approval_id
            and approval["review_revision"] == authority.review_revision + 1
            and (record.record_version, record.scope_version, record.control_version)
            == (
                authority.parent_record_version,
                authority.parent_scope_version,
                authority.parent_control_version,
            )
            and self._admission_value(attempt, action) == admission
            and self._forward_refusal(record, permission) is None
            and self._message_current(key, record, intent, permission, action)
            and not unresolved
            and self.accounting.dispatch_charge_current(
                admission.charge_id,
                key=key,
                payer=payer,
                permission=permission["permission_id"],
                attempt=admission.attempt_id,
            )
        )

    def record_evidence(self, fact, *, lookup_id=None, local=False):
        if not isinstance(fact, ProviderFact):
            return False
        try:
            fact = ProviderFact.model_validate(fact.model_dump(mode="json"))
        except ValueError:
            return False
        receiver_key = bytes.fromhex(self.binding.receiver_key.get_secret_value())
        if not local and not verify_fact(fact, receiver_key):
            return False
        rows = self._rows("effect_attempts", ATTEMPT, "attempt_id=?", (fact.attempt_id,))
        if not rows:
            return False
        attempt = rows[0]
        action = self._one("effect_actions", ACTION, "action_id=?", (attempt["action_id"],))
        payload = ACTION_ADAPTER.validate_json(action["canonical_json"])
        if (
            fact.receiver_id,
            fact.store_epoch,
            fact.operation_id,
            fact.action_id,
            fact.digest,
            fact.target,
        ) != (
            self.binding.receiver_id,
            self.store_epoch,
            attempt["operation_id"],
            attempt["action_id"],
            action["digest"],
            payload.target,
        ):
            return False
        if lookup_id is not None:
            query = self._rows(
                "effect_lookups",
                LOOKUP,
                "lookup_id=? AND attempt_id=? AND state='pending'",
                (lookup_id, attempt["attempt_id"]),
            )
            if not query:
                return False
        raw = canonical_json(fact.model_dump(mode="json")).decode()
        body_hash = hashlib.sha256(raw.encode()).hexdigest()
        if self._run(
            "SELECT 1 FROM effect_evidence WHERE receiver_id=? AND receipt_id=? AND body_hash=?",
            (fact.receiver_id, fact.receipt_id, body_hash),
        ):
            return False
        charge, prior_state, prior_evidence = self.accounting.evidence_state(attempt["attempt_id"])
        evidence_id = self._uuid()
        number = self._run(
            "SELECT coalesce(max(evidence_no),0)+1 FROM effect_evidence WHERE attempt_id=?",
            (attempt["attempt_id"],),
        )[0][0]
        maximum = self.binding.limits["facts_per_dispatch"]
        if number > maximum + 1:
            return False
        out_of_range = any(
            value is not None and value > self.accounting.range_limit
            for value in (
                fact.fixture_units,
                fact.byte_count,
                fact.observed_invocations,
                fact.committed_effects,
            )
        )
        reused = bool(
            self._run(
                "SELECT 1 FROM effect_evidence WHERE receiver_id=? AND receipt_id=? LIMIT 1",
                (fact.receiver_id, fact.receipt_id),
            )
        )
        source = (
            "receiver_bound_violation"
            if number > maximum
            else "local_no_handoff"
            if local
            else "receiver_range_violation"
            if out_of_range
            else "receiver_protocol_conflict"
            if reused
            else "receiver"
        )
        self._insert(
            "effect_evidence",
            (
                evidence_id,
                attempt["attempt_id"],
                number,
                fact.receipt_id,
                fact.receiver_id,
                body_hash,
                raw,
                source,
                lookup_id,
                self._now(),
            ),
            raw,
        )
        state = self.accounting.apply_evidence(
            attempt_id=attempt["attempt_id"],
            evidence_id=evidence_id,
            prior_state=prior_state,
            prior_evidence=prior_evidence,
            stamp=self._now(),
            uuid=self._uuid,
        )
        qualified_counts = source == "receiver" or (
            source == "receiver_protocol_conflict" and verify_fact(fact, receiver_key)
        )
        self._run(
            "UPDATE effect_attempts SET outcome=?,usage_state=?,stop_state=?,observed_invocations=max(observed_invocations,?),committed_effects=max(committed_effects,?) WHERE attempt_id=?",
            (
                state.outcome,
                state.usage_state,
                state.stop_state,
                fact.observed_invocations if qualified_counts else 0,
                fact.committed_effects if qualified_counts else 0,
                attempt["attempt_id"],
            ),
        )
        key = tuple(charge[n] for n in ("account_id", "workspace_id", "responsibility_id"))
        self._audit(
            key,
            attempt["intent_id"],
            "original_evidence_recorded",
            "owner" if local else "receiver",
            "owner" if local else "receiver",
            evidence_id,
            self._now(),
        )
        return True

    def lookup_handle(self, lookup_id):
        lookup = self._one("effect_lookups", LOOKUP, "lookup_id=?", (lookup_id,))
        attempt = self._one("effect_attempts", ATTEMPT, "attempt_id=?", (lookup["attempt_id"],))
        action = self._one("effect_actions", ACTION, "action_id=?", (attempt["action_id"],))
        return self._admission_value(attempt, action)

    def _admission_value(self, attempt, action):
        return EffectAdmission(
            attempt["intent_id"],
            attempt["action_id"],
            attempt["approval_id"],
            attempt["attempt_id"],
            attempt["operation_id"],
            attempt["idempotency_key"],
            action["digest"],
            action["canonical_json"].encode(),
            self.binding.receiver_id,
            self.store_epoch,
            attempt["owner_incarnation"],
            attempt["owner_fence"],
            attempt["acceptance_expires_at"],
            attempt["charge_id"],
        )

    def lookup_complete(self, lookup_id, fact=None):
        query = self._one("effect_lookups", LOOKUP, "lookup_id=?", (lookup_id,))
        if query["state"] != "pending":
            return False
        accepted = self.record_evidence(fact, lookup_id=lookup_id) if fact is not None else False
        raw = (
            canonical_json(fact.model_dump(mode="json")) if isinstance(fact, ProviderFact) else None
        )
        existing = (
            self._run(
                "SELECT evidence_id,source FROM effect_evidence WHERE attempt_id=? AND receipt_id=? AND body_hash=?",
                (query["attempt_id"], fact.receipt_id, hashlib.sha256(raw).hexdigest()),
            )
            if raw is not None
            else []
        )
        accepted = bool(existing and existing[0][1] == "receiver")
        raw = raw if accepted else None
        self.accounting.complete_lookup(
            query["charge_id"],
            witness=lookup_id,
            stamp=self._now(),
            fact_bytes=lookup_bytes(lookup_id, fact) if raw is not None else None,
        )
        self._run(
            "UPDATE effect_lookups SET state=?,completed_at=?,result_evidence_id=? WHERE lookup_id=?",
            (
                "completed" if accepted else "unknown",
                self._now(),
                existing[0][0] if accepted else None,
                lookup_id,
            ),
        )
        attempt = self._one("effect_attempts", ATTEMPT, "attempt_id=?", (query["attempt_id"],))
        intent = self._one("effect_intents", INTENT, "intent_id=?", (attempt["intent_id"],))
        self._audit(
            tuple(intent[name] for name in ("account_id", "workspace_id", "responsibility_id")),
            intent["intent_id"],
            "original_lookup_completed" if accepted else "original_lookup_unknown",
            "owner",
            "owner",
            lookup_id,
            self._now(),
        )
        return True

    def _pending_review_query(self, actor, *, now=None, expired=False):
        now = now or _date(self._now())
        if now >= _date(self.profile_expiry) or getattr(actor.trusted_scope, "archived", False):
            return None
        linked = (
            "EXISTS(SELECT 1 FROM n6_effect_links n WHERE n.intent_id=i.intent_id)"
            if self._notice_refusal
            else "0"
        )
        deadline_operator = "<=" if expired else ">"
        query = f"""SELECT i.responsibility_id,r.scope_version,i.intent_id,a.action_id,
                p.approval_id,p.review_revision,p.created_at,p.expires_at,{linked},
                g.operation,g.target,g.audience,a.canonical_json
            FROM effect_intents i
            JOIN responsibilities r USING(account_id,workspace_id,responsibility_id)
            JOIN effect_actions a ON a.intent_id=i.intent_id AND a.generation=i.generation
            JOIN effect_permissions g ON g.permission_id=i.permission_id AND g.intent_id=i.intent_id
                AND (g.account_id,g.workspace_id,g.responsibility_id)=(i.account_id,i.workspace_id,i.responsibility_id)
            JOIN effect_approvals p ON p.action_id=a.action_id
            WHERE i.account_id=? AND i.workspace_id=? AND p.intended_approver=i.account_id
                AND i.status='prepared' AND p.status='pending' AND p.expires_at{deadline_operator}?
                AND r.state='waiting' AND r.blocker='execution_unavailable'
                AND p.parent_record_version=r.record_version AND p.parent_scope_version=r.scope_version
                AND p.parent_control_version=r.control_version AND p.permission_version=g.version
                AND g.forward_active=1 AND g.scope_version=r.scope_version
                AND NOT EXISTS(SELECT 1 FROM effect_attempts t WHERE t.intent_id=i.intent_id)"""
        return query, (actor.principal_id, actor.workspace_id, now.isoformat())

    def _review_notice_refusal(self, intent_id, is_linked):
        return self._notice_refusal(intent_id) if is_linked else None

    def _inbox_review_refused(self, intent_id, is_linked, raw):
        if self._review_notice_refusal(intent_id, is_linked) is not None:
            return True
        payload = ACTION_ADAPTER.validate_json(raw)
        return (not is_linked and is_generated_notice(payload)) or outbound_content_refusal(
            payload
        ) is not None

    def message_cost(self, actor, detail):
        if detail.permission.operation != "message.send" or detail.historical:
            return None
        if detail.approval is None or (
            detail.attempt is None
            and (detail.action is None or detail.approval.status not in ("pending", "approved"))
        ):
            return None
        key = (actor.principal_id, actor.workspace_id, detail.responsibility_id)
        attempts, nbytes, units, slots = self.accounting.bounds("effect")
        attempt_id, amounts, refusal = None, {}, None
        deadline = detail.approval.expires_at
        if detail.attempt is not None:
            attempt_id = detail.attempt.attempt_id
            attempt = self._one("effect_attempts", ATTEMPT, "attempt_id=?", (attempt_id,))
            deadline = attempt["acceptance_expires_at"]
            amounts = self.accounting.charge(attempt["charge_id"])
            attempts, nbytes, units, slots = (
                amounts[f"reserved_{name}"]
                for name in ("attempts", "bytes", "fixture_units", "slots")
            )
        else:
            intent = self.intent(key, detail.intent.intent_id)
            if not self._forward_refusal(self.parent(key), self.permission(intent)):
                payer, unresolved = self._payer(key[0])
                refusal = unresolved or self._dispatch_refusal(key, payer)

        def meter(prefix, limit):
            return EffectMeterAmount(
                limit=str(limit),
                counted=str(amounts.get(f"{prefix}_consumed", 0)),
                reserved=str(amounts.get(f"{prefix}_reserved", 0)),
                held=str(amounts.get(f"{prefix}_unknown", 0)),
            )

        parent = self.accounting.parent(key)
        return TestMessageCost(
            meter="test_message_v1",
            pricing="unavailable",
            deadline=deadline,
            attempt_id=attempt_id,
            attempt_limit=str(attempts),
            slot_limit=str(slots),
            accounted_bytes=meter("bytes", nbytes),
            test_units=meter("fixture", units),
            protected_recovery=str(
                max(0, parent["fixture_units_recovery_reserve"] - parent["fixture_recovery"])
            ),
            refusal=refusal,
        )

    def decision_availability(self, actor, detail, *, include_review_expiry=False):
        if detail.historical or detail.approval is None:
            return "unavailable"
        attempt = detail.attempt
        if attempt is not None:
            # A zero in the invocation counter alone can mean missing evidence.
            if (
                attempt.outcome == "failed"
                and attempt.usage_state == "final"
                and attempt.stop_state == "stopped"
                and attempt.observed_invocations == attempt.committed_effects == 0
                and self._run(
                    "SELECT 1 FROM effect_evidence WHERE attempt_id=? AND source='local_no_handoff'",
                    (attempt.attempt_id,),
                )
            ):
                return "blocked_before_invocation"
            return "unavailable"
        if detail.approval.status in ("rejected", "consumed"):
            return "unavailable"
        key = (actor.principal_id, actor.workspace_id, detail.responsibility_id)
        permission = self.permission(self.intent(key, detail.intent.intent_id))
        now = _date(self._now()) if include_review_expiry else None
        refusal = self._forward_refusal(self.parent(key), permission, now=now)
        if refusal == "permission_not_current":
            return "permission_refused"
        if refusal in {
            "occurrence_notice_requires_original",
            "policy_revoked",
            "policy_superseded",
            "policy_expired",
            "policy_paused",
            "policy_not_current",
        }:
            return "occurrence_policy_refused"
        if detail.approval.status != "pending":
            return "unavailable"
        pending = self._pending_review_query(actor, now=now)
        if pending is None:
            return "unavailable"
        query, params = pending
        exact = " AND i.responsibility_id=? AND p.approval_id=?"
        ids = (detail.responsibility_id, detail.approval.approval_id)
        rows = self._run(query + exact, (*params, *ids))
        if not rows:
            if include_review_expiry and refusal is None:
                # The live query already established an active profile and scope at this cut.
                query, params = self._pending_review_query(actor, now=now, expired=True)
                if self._run(query + exact, (*params, *ids)):
                    return "review_expired"
            return "unavailable"
        if refusal == "policy_quiet":
            return "waiting_for_window"
        return "review_required" if refusal is None else "unavailable"

    def inbox_decisions(self, actor, limit, *, after=None):
        pending = self._pending_review_query(actor)
        if pending is None:
            if after is not None:
                raise self._error("inbox_cursor_stale")
            return []
        query, params = pending
        seek = None
        if after is not None:
            anchor = self._run(query + " AND p.approval_id=?", (*params, after))
            if not anchor or self._inbox_review_refused(anchor[0][2], anchor[0][8], anchor[0][-1]):
                raise self._error("inbox_cursor_stale")
            seek = (anchor[0][7], after)

        decisions = []
        while True:
            page = self._run(
                query
                + (" AND (p.expires_at,p.approval_id)>(?,?)" if seek else "")
                + " ORDER BY p.expires_at,p.approval_id LIMIT ?",
                (*params, *(seek or ()), limit),
            )
            for (
                rid,
                scope,
                intent,
                action,
                approval,
                revision,
                created,
                expires,
                is_linked,
                operation,
                target,
                audience,
                raw,
            ) in page:
                if self._inbox_review_refused(intent, is_linked, raw):
                    continue
                decisions.append(
                    InboxDecision(
                        kind="decision",
                        responsibility_id=rid,
                        scope_version=scope,
                        intent_id=intent,
                        action_id=action,
                        approval_id=approval,
                        review_revision=revision,
                        available_at=created,
                        expires_at=expires,
                        operation=operation,
                        target=target,
                        audience=audience,
                    )
                )
                if len(decisions) == limit:
                    return decisions
            if len(page) < limit:
                return decisions
            seek = (page[-1][7], page[-1][4])

    def view(self, actor, responsibility_id, *, read_only=False):
        key = (actor.principal_id, actor.workspace_id, responsibility_id)
        record = self.parent(key)
        intents = self._rows(
            "effect_intents",
            INTENT,
            "account_id=? AND workspace_id=? AND responsibility_id=?",
            key,
            "ORDER BY created_at,intent_id",
        )
        from .classroom_effect import classroom_bound
        from .paired_copy_payload import TARGET as PAIRED_TARGET
        from .paired_copy_payload import paired_bound

        catalogue = tuple(
            EffectTargetView(operation=t.operation, target=t.target, audience=t.audience)
            for t in self.binding.targets
            if t.account_id == actor.principal_id
            and not classroom_bound(self.binding, t.account_id, t.target)
            and (
                t.target != PAIRED_TARGET
                or paired_bound(self.binding, actor.principal_id, actor.workspace_id, t.target)
            )
        )
        from .calendar_payload import CALENDAR_TARGET, calendar_bound
        from .effects_models import EffectsViewWithCalendar

        result = EffectsView(
            responsibility_id=responsibility_id,
            parent=self.parent_cut(record),
            revision=self.revision(key),
            catalogue=catalogue,
            intents=tuple(self._intent_summary(i) for i in intents),
            provider_quarantined=self.accounting.provider_quarantined(),
            read_only=read_only,
        )
        if calendar_bound(self.binding, actor.principal_id, CALENDAR_TARGET):
            return EffectsViewWithCalendar(**result.model_dump(), calendar_target=CALENDAR_TARGET)
        return result

    def _intent_summary(self, intent):
        permission = self.permission(intent)
        return IntentSummary(
            intent_id=intent["intent_id"],
            generation=intent["generation"],
            status=intent["status"],
            operation=permission["operation"],
            target=permission["target"],
            created_at=intent["created_at"],
        )

    def _approval_view(self, approval, decisions):
        if approval is None:
            return None
        decision = decisions.get(approval["approval_id"])
        if (decision is None) != (approval["decided_at"] is None) or (
            decision and decision[1] != approval["decided_at"]
        ):
            raise self._error("incompatible_stored_context")
        return ApprovalView(
            approval_id=approval["approval_id"],
            action_id=approval["action_id"],
            review_revision=approval["review_revision"],
            status=approval["status"],
            created_at=approval["created_at"],
            expires_at=approval["expires_at"],
            intended_approver=approval["intended_approver"],
            record_version=approval["parent_record_version"],
            scope_version=approval["parent_scope_version"],
            control_version=approval["parent_control_version"],
            decision=decision[0] if decision else None,
            decided_at=approval["decided_at"],
            consumed_at=approval["consumed_at"],
        )

    def detail(self, actor, responsibility_id, intent_id, *, action_id=None, approval_id=None):
        key = (actor.principal_id, actor.workspace_id, responsibility_id)
        record, intent = self.parent(key), self.intent(key, intent_id)
        permission, current_action = self.permission(intent), self.action(intent)
        action = current_action
        if action_id is not None:
            actions = self._rows(
                "effect_actions", ACTION, "intent_id=? AND action_id=?", (intent_id, action_id)
            )
            if not actions:
                raise self._error("not_found")
            action = actions[0]
        elif approval_id is not None:
            actions = self._rows(
                "effect_actions",
                ACTION,
                "intent_id=? AND action_id IN (SELECT action_id FROM effect_approvals WHERE approval_id=?)",
                (intent_id, approval_id),
            )
            if not actions:
                raise self._error("not_found")
            action = actions[0]
        latest = self.approval(action["action_id"]) if action else None
        approval = latest
        if approval_id is not None:
            rows = self._rows(
                "effect_approvals",
                APPROVAL,
                "approval_id=? AND action_id=?",
                (approval_id, action["action_id"] if action else ""),
            )
            if not rows:
                raise self._error("not_found")
            approval = rows[0]
        historical = bool(
            action
            and (current_action is None or action["action_id"] != current_action["action_id"])
        ) or bool(approval and latest and approval["approval_id"] != latest["approval_id"])
        if historical and action:
            payload = ACTION_ADAPTER.validate_json(action["canonical_json"])
            permission = self._one(
                "effect_permissions", PERMISSION, "permission_id=?", (payload.permission_id,)
            )
        attempts = self._rows(
            "effect_attempts",
            ATTEMPT,
            "intent_id=? AND action_id=?",
            (intent_id, action["action_id"] if action else ""),
        )
        if approval_id is not None:
            attempts = [row for row in attempts if row["approval_id"] == approval_id]
        attempt = attempts[0] if attempts else None
        lookups = (
            self._rows(
                "effect_lookups",
                LOOKUP,
                "attempt_id=?",
                (attempt["attempt_id"],),
                "ORDER BY number",
            )
            if attempt
            else []
        )
        audit = self._run(
            "SELECT local_sequence,event,actor_role,actor_id,recorded_at FROM (SELECT row_number() OVER(ORDER BY sequence) AS local_sequence,intent_id,event,actor_role,actor_id,recorded_at FROM effect_audit WHERE account_id=? AND workspace_id=? AND responsibility_id=?) WHERE intent_id=? ORDER BY local_sequence DESC LIMIT ?",
            (*key, intent_id, self.history_max),
        )
        decisions = {
            row[0]: row[1:]
            for row in self._run(
                "SELECT reference_id,event,recorded_at FROM effect_audit WHERE account_id=? AND workspace_id=? AND responsibility_id=? AND intent_id=? AND event IN ('approved','rejected')",
                (*key, intent_id),
            )
        }
        public_permission = PermissionView(
            permission_id=permission["permission_id"],
            name=permission["name"],
            version=permission["version"],
            operation=permission["operation"],
            target=permission["target"],
            audience=permission["audience"],
            forward_active=bool(permission["forward_active"]),
            recovery_active=bool(permission["recovery_active"]),
            forward_expires_at=permission["forward_expires_at"],
            recovery_expires_at=permission["recovery_expires_at"],
        )
        from .calendar_payload import calendar_bound
        from .effects_models import CalendarAttemptView, PairedNotesAttemptView
        from .paired_copy_payload import paired_bound

        paired = paired_bound(self.binding, *key[:2], permission["target"])
        receipt = []
        if (
            attempt
            and attempt["outcome"] == "succeeded"
            and (paired or calendar_bound(self.binding, key[0], permission["target"]))
        ):
            receipt = self._run(
                """SELECT receipt_id FROM effect_evidence WHERE attempt_id=? AND source='receiver'
                   AND json_extract(fact_json,'$.outcome')='succeeded' ORDER BY evidence_no LIMIT 1""",
                (attempt["attempt_id"],),
            )
        attempt_model = AttemptView
        provider_fields = {}
        if receipt:
            attempt_model = PairedNotesAttemptView if paired else CalendarAttemptView
            field = "paired_notes_receipt_id" if paired else "calendar_receipt_id"
            provider_fields[field] = receipt[0][0]
        return EffectDetail(
            responsibility_id=responsibility_id,
            parent=self.parent_cut(record),
            revision=self.revision(key),
            intent=self._intent_summary(intent),
            permission=public_permission,
            action=ActionView(
                action_id=action["action_id"],
                intent_id=intent_id,
                generation=action["generation"],
                digest=action["digest"],
                payload=ACTION_ADAPTER.validate_json(action["canonical_json"]),
                adopted_at=action["adopted_at"],
            )
            if action
            else None,
            approval=self._approval_view(approval, decisions),
            attempt=attempt_model(
                **provider_fields,
                attempt_id=attempt["attempt_id"],
                action_id=attempt["action_id"],
                admitted_at=attempt["admitted_at"],
                outcome=attempt["outcome"],
                usage_state=attempt["usage_state"],
                stop_state=attempt["stop_state"],
                observed_invocations=attempt["observed_invocations"],
                committed_effects=attempt["committed_effects"],
            )
            if attempt
            else None,
            lookups=tuple(
                LookupView(
                    **{
                        n: q[n]
                        for n in ("lookup_id", "attempt_id", "number", "state", "requested_at")
                    }
                )
                for q in lookups
            ),
            audit=tuple(
                EffectAuditEntry(
                    **dict(zip(("sequence", "event", "actor_role", "actor_id", "recorded_at"), row))
                )
                for row in audit
            ),
            historical=historical,
            action_history=tuple(
                EffectActionHistory(
                    **{
                        name: row[name]
                        for name in ("action_id", "intent_id", "generation", "digest", "adopted_at")
                    }
                )
                for row in self._rows(
                    "effect_actions",
                    ACTION,
                    "intent_id=?",
                    (intent_id,),
                    "ORDER BY generation DESC LIMIT " + str(self.history_max),
                )
            ),
            approval_history=tuple(
                self._approval_view(row, decisions)
                for row in self._rows(
                    "effect_approvals",
                    APPROVAL,
                    "action_id=?",
                    (action["action_id"],),
                    "ORDER BY rowid DESC LIMIT " + str(self.history_max),
                )
            )
            if action
            else (),
        )

    def approval_authority_facts(self, key, action_id):
        """Detached nonsecret original hashes for the owner's RAM witness check."""
        intent_id = self._run(
            "SELECT intent_id FROM effect_actions WHERE action_id=?", (action_id,)
        )
        if not intent_id:
            raise self._error("not_found")
        intent = self.intent(key, intent_id[0][0])
        action = self.action(intent, action_id)
        return dict(self.approval(action["action_id"])) if action else None

    def inbox_reconciliation(self, actor, limit, *, after=None, awaiting_completion=()):
        """Project original attempts after observed completion or loss of its runner."""
        query = """SELECT i.responsibility_id, p.parent_scope_version, i.intent_id,
                          t.action_id, t.approval_id, t.attempt_id, t.admitted_at,
                          json_extract(a.canonical_json,'$.operation'), t.outcome, t.usage_state, t.stop_state
                   FROM effect_attempts t
                   JOIN effect_intents i ON i.intent_id=t.intent_id
                   JOIN effect_actions a ON a.action_id=t.action_id AND a.intent_id=i.intent_id
                   JOIN effect_approvals p ON p.approval_id=t.approval_id AND p.action_id=t.action_id
                   WHERE i.account_id=? AND i.workspace_id=?
                       AND (t.outcome IN ('unknown','conflicted') OR t.usage_state<>'final' OR t.stop_state<>'stopped')"""
        params = (actor.principal_id, actor.workspace_id)
        if awaiting_completion:
            placeholders = ",".join("?" for _ in awaiting_completion)
            query += f" AND t.attempt_id NOT IN ({placeholders})"
            params = (*params, *awaiting_completion)
        if after is not None:
            anchor = self._run(query + " AND t.attempt_id=?", (*params, after))
            if not anchor:
                raise self._error("inbox_cursor_stale")
            query += " AND (t.admitted_at,t.attempt_id)>(?,?)"
            params = (*params, anchor[0][6], after)
        rows = self._run(query + " ORDER BY t.admitted_at,t.attempt_id LIMIT ?", (*params, limit))
        return [
            InboxReconciliation(
                kind="reconciliation",
                responsibility_id=rid,
                scope_version=scope,
                intent_id=intent,
                action_id=action,
                approval_id=approval,
                attempt_id=attempt,
                available_at=admitted,
                operation=operation,
                outcome=outcome,
                usage_state=usage,
                stop_state=stop,
            )
            for rid, scope, intent, action, approval, attempt, admitted, operation, outcome, usage, stop in rows
        ]

    def verify(self):
        # Authentication/identity checks are deliberately independent of mutable
        # summary projections; accounting separately replays every original fact.
        ok = (
            self._run("SELECT audit_sequence FROM effect_runtime_meta")[0][0]
            == self._run("SELECT coalesce(max(sequence),0) FROM effect_audit")[0][0]
        )
        for intent in self._rows("effect_intents", INTENT, "1=1", ()):
            key = tuple(intent[n] for n in ("account_id", "workspace_id", "responsibility_id"))
            versions = self._run(
                "SELECT generation,permission_id,canonical_json,digest,created_command_id FROM effect_intent_versions WHERE intent_id=? ORDER BY generation",
                (intent["intent_id"],),
            )
            ok &= [r[0] for r in versions] == list(range(1, intent["generation"] + 1))
            for generation, permission_id, raw, digest, command_id in versions:
                action = ACTION_ADAPTER.validate_json(raw)
                canonical = canonical_json(action.model_dump(mode="json"))
                ok &= (canonical.decode(), hashlib.sha256(canonical).hexdigest()) == (raw, digest)
                ok &= (
                    action.account_id,
                    action.workspace_id,
                    action.responsibility_id,
                    action.store_epoch,
                    action.permission_id,
                ) == (*key, self.store_epoch, permission_id)
                permission = self._one(
                    "effect_permissions", PERMISSION, "permission_id=?", (permission_id,)
                )
                ok &= tuple(
                    permission[n]
                    for n in ("account_id", "workspace_id", "responsibility_id", "intent_id")
                ) == (*key, intent["intent_id"])
                ok &= (
                    action.scope_version,
                    action.operation,
                    action.target,
                    getattr(action, "audience", None),
                ) == (
                    permission["scope_version"],
                    permission["operation"],
                    permission["target"],
                    permission["audience"],
                )
                ok &= self._receipt(key, key[0], command_id) is not None
            for action in self._rows(
                "effect_actions", ACTION, "intent_id=?", (intent["intent_id"],)
            ):
                version = next((v for v in versions if v[0] == action["generation"]), None)
                ok &= (
                    version is not None
                    and action["canonical_json"] == version[2]
                    and action["digest"] == version[3]
                )
                prep = self._one(
                    "effect_preparations",
                    PREPARATION,
                    "intent_id=? AND generation=? AND preparation_no=?",
                    (intent["intent_id"], action["generation"], action["preparation_no"]),
                )
                ok &= prep["status"] == "closed" and prep["close_basis"] == "adopted"
                ok &= bool(
                    self._run(
                        "SELECT 1 FROM effect_command_receipts WHERE instance_id=? AND operation='propose' AND json_extract(result_json,'$.action_id')=? AND json_extract(result_json,'$.outcome')='applied'",
                        (prep["instance_id"], action["action_id"]),
                    )
                )
        for attempt in self._rows("effect_attempts", ATTEMPT, "1=1", ()):
            approval = self._one(
                "effect_approvals", APPROVAL, "approval_id=?", (attempt["approval_id"],)
            )
            action = self._one("effect_actions", ACTION, "action_id=?", (attempt["action_id"],))
            intent = self._one("effect_intents", INTENT, "intent_id=?", (attempt["intent_id"],))
            ok &= approval["status"] == "consumed" and approval["action_id"] == action["action_id"]
            ok &= action["intent_id"] == intent["intent_id"] and intent["status"] == "admitted"
            ok &= approval["session_hash"] is not None and approval["context_hash"] is not None
            observed, committed = 0, 0
            for number, rowid, evidence_id, raw, body_hash, source in self._run(
                "SELECT evidence_no,rowid,evidence_id,fact_json,body_hash,source FROM effect_evidence WHERE attempt_id=? ORDER BY evidence_no",
                (attempt["attempt_id"],),
            ):
                fact = ProviderFact.model_validate_json(raw)
                ok &= hashlib.sha256(raw.encode()).hexdigest() == body_hash
                if source == "local_no_handoff":
                    ok &= (
                        fact.signature,
                        fact.outcome,
                        fact.observed_invocations,
                        fact.committed_effects,
                        fact.fixture_units,
                        fact.byte_count,
                        fact.usage_final,
                        fact.stopped,
                    ) == ("0" * 64, "failed", 0, 0, 0, 0, True, True)
                else:
                    ok &= verify_fact(
                        fact, bytes.fromhex(self.binding.receiver_key.get_secret_value())
                    )
                    out_of_range = any(
                        value is not None and value > self.accounting.range_limit
                        for value in (
                            fact.fixture_units,
                            fact.byte_count,
                            fact.observed_invocations,
                            fact.committed_effects,
                        )
                    )
                    reused = bool(
                        self._run(
                            "SELECT 1 FROM effect_evidence WHERE receiver_id=? AND receipt_id=? AND rowid<? LIMIT 1",
                            (fact.receiver_id, fact.receipt_id, rowid),
                        )
                    )
                    expected_source = (
                        "receiver_bound_violation"
                        if number > self.binding.limits["facts_per_dispatch"]
                        else "receiver_range_violation"
                        if out_of_range
                        else "receiver_protocol_conflict"
                        if reused
                        else "receiver"
                    )
                    ok &= source == expected_source
                    if source in {"receiver", "receiver_protocol_conflict"}:
                        observed, committed = (
                            max(observed, fact.observed_invocations),
                            max(committed, fact.committed_effects),
                        )
                payload = ACTION_ADAPTER.validate_json(action["canonical_json"])
                ok &= (
                    fact.receiver_id,
                    fact.store_epoch,
                    fact.operation_id,
                    fact.action_id,
                    fact.attempt_id,
                    fact.digest,
                    fact.target,
                ) == (
                    self.binding.receiver_id,
                    self.store_epoch,
                    attempt["operation_id"],
                    action["action_id"],
                    attempt["attempt_id"],
                    action["digest"],
                    payload.target,
                )
            ok &= (attempt["observed_invocations"], attempt["committed_effects"]) == (
                observed,
                committed,
            )
            ok &= (
                observed <= self.accounting.range_limit and committed <= self.accounting.range_limit
            )
        if not ok:
            raise self._error("incompatible_stored_context")
        self.accounting.verify()
