"""Pure canonical identity, evidence authentication and dimensional reduction."""

from __future__ import annotations

from dataclasses import dataclass, replace
import hashlib
import hmac
import json
import unicodedata

from pydantic import ValidationError

from .effects_models import ACTION_ADAPTER, DRAFT_ADAPTER, ActionContext, ProviderFact


class EffectValidationError(ValueError):
    def __init__(self):
        super().__init__("invalid_effect_action")


def canonical_json(value) -> bytes:
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")


def canonical_action(context: ActionContext, draft, *, binding=None) -> tuple[bytes, str]:
    try:
        context = ActionContext.model_validate(context.model_dump(mode="json"))
        draft = DRAFT_ADAPTER.validate_python(
            draft.model_dump(mode="json") if hasattr(draft, "model_dump") else draft
        )
        from .calendar_payload import calendar_bound
        from .classroom_effect import CLASSROOM_PROVIDER, classroom_bound
        from .paired_copy_payload import TARGET as PAIRED_TARGET
        from .paired_copy_payload import CopyProposal, paired_bound

        provider = "fake-effects-v1"
        if calendar_bound(binding, context.account_id, draft.target):
            provider = "sandbox-calendar-v1"
        if classroom_bound(binding, context.account_id, draft.target):
            provider = CLASSROOM_PROVIDER
        if draft.target == PAIRED_TARGET:
            if (
                not paired_bound(binding, context.account_id, context.workspace_id, draft.target)
                or draft.operation != "document.update"
                or draft.expected_version != 1
                or CopyProposal.model_validate_json(draft.content).responsibility_id
                != context.responsibility_id
            ):
                raise ValueError()
            provider = "paired-notes-v1"
        action = ACTION_ADAPTER.validate_python(
            {
                **context.model_dump(mode="json"),
                **draft.model_dump(mode="json"),
                "provider": provider,
            }
        )
        raw = canonical_json(action.model_dump(mode="json"))
        if len(raw) > 16384:
            raise ValueError()
    except (ValidationError, ValueError, UnicodeError, TypeError, RecursionError):
        raise EffectValidationError() from None
    return raw, hashlib.sha256(raw).hexdigest()


# Increment when any message classification or qualification rule changes.
OUTBOUND_POLICY_VERSION = "fake-message-text-v1"


def outbound_policy_revision(binding):
    return (OUTBOUND_POLICY_VERSION, binding.digest)


def outbound_content_refusal(draft):
    """Closed synthetic text classification. Never returns the matched span."""
    if draft.operation != "message.send":
        return None
    if not draft.body.strip():
        return "outbound_content_refused"
    for field in (draft.subject, draft.body):
        inspected = field.replace("\r\n", "\n")
        if "[[aven-" in inspected.casefold() or any(
            unicodedata.category(char) in {"Cc", "Cf"} and char not in "\t\n" for char in inspected
        ):
            return "outbound_content_refused"
    return None


def command_fingerprint(envelope) -> str:
    return hashlib.sha256(canonical_json(envelope.model_dump(mode="json"))).hexdigest()


def fact_body(fact: ProviderFact) -> bytes:
    return canonical_json(fact.model_dump(mode="json", exclude={"signature"}))


def sign_fact(fact: ProviderFact, key: bytes) -> ProviderFact:
    signature = hmac.new(
        key, b"aven-effects-receiver-v1\n" + fact_body(fact), hashlib.sha256
    ).hexdigest()
    return fact.model_copy(update={"signature": signature})


def authenticate_fact(fact: ProviderFact, key: bytes) -> bool:
    try:
        fact = ProviderFact.model_validate(fact.model_dump(mode="json"))
        return len(canonical_json(fact.model_dump(mode="json"))) <= 4096 and hmac.compare_digest(
            fact.signature, sign_fact(fact, key).signature
        )
    except (ValueError, TypeError, UnicodeError):
        return False


def verify_fact(fact: ProviderFact, key: bytes) -> bool:
    try:
        fact = ProviderFact.model_validate(fact.model_dump(mode="json"))
        if not authenticate_fact(fact, key):
            return False
        # A signed malformed fact is not final-usage or stop qualification.
        if fact.usage_final and (fact.fixture_units is None or fact.byte_count is None):
            return False
        if fact.committed_effects > fact.observed_invocations or fact.committed_effects > 1:
            return False
        # Receiver facts attest an original invocation; an empty lookup is not
        # a zero-call receipt. Only the separately checked owner no-handoff path
        # can establish that positive local fact.
        if fact.observed_invocations < 1:
            return False
        if fact.outcome == "succeeded" and fact.committed_effects != 1:
            return False
        if fact.outcome == "failed" and fact.committed_effects != 0:
            return False
        if fact.usage_final and (fact.fixture_units <= 0 or fact.byte_count <= 0):
            return False
        return True
    except (ValueError, TypeError, UnicodeError):
        return False


def lookup_query(lookup_id, original, *, target=None):
    """The complete bounded local original-query request encoding."""
    value = {
        name: getattr(original, name)
        for name in (
            "receiver_id",
            "store_epoch",
            "operation_id",
            "action_id",
            "attempt_id",
            "digest",
        )
    }
    value.update(
        protocol_version="1.0",
        lookup_id=lookup_id,
        target=target if target is not None else original.target,
    )
    raw = canonical_json(value)
    if len(raw) > 4096:
        raise ValueError("lookup_frame_too_large")
    return raw


def lookup_response(lookup_id, query, fact):
    raw = canonical_json(
        dict(
            protocol_version="1.0",
            lookup_id=lookup_id,
            request_digest=hashlib.sha256(query).hexdigest(),
            fact=fact.model_dump(mode="json"),
        )
    )
    if len(raw) > 4096:
        raise ValueError("lookup_frame_too_large")
    return raw


def lookup_bytes(lookup_id, fact):
    query = lookup_query(lookup_id, fact)
    response = lookup_response(lookup_id, query, fact)
    return len(query) + len(response) + len(canonical_json(fact.model_dump(mode="json")))


@dataclass(frozen=True, slots=True)
class EvidenceObservation:
    outcome: str = "unknown"
    fixture_units: int | None = None
    byte_count: int | None = None
    usage_final: bool = False
    stopped: bool | None = None


@dataclass(frozen=True, slots=True)
class EvidenceState:
    reserved_fixture_units: int
    reserved_bytes: int
    reserved_slots: int
    outcome: str = "unknown"
    usage_state: str = "unknown"
    stop_state: str = "unknown"
    fixture_consumed: int = 0
    bytes_consumed: int = 0
    fixture_unknown: int | None = None
    bytes_unknown: int | None = None
    slots_held: int | None = None
    final_fixture: int | None = None
    final_bytes: int | None = None
    seen_stopped: bool | None = None
    payer_quarantined: bool = False
    provider_quarantined: bool = False

    def __post_init__(self):
        if self.fixture_unknown is None:
            object.__setattr__(
                self, "fixture_unknown", max(0, self.reserved_fixture_units - self.fixture_consumed)
            )
        if self.bytes_unknown is None:
            object.__setattr__(
                self, "bytes_unknown", max(0, self.reserved_bytes - self.bytes_consumed)
            )
        if self.slots_held is None:
            object.__setattr__(self, "slots_held", self.reserved_slots)


def reduce_evidence(state: EvidenceState, fact: EvidenceObservation) -> EvidenceState:
    """Qualified facts only. Each dimension loses qualification independently.

    Contradiction restores the original residual beyond the high-water confirmed
    use. This deliberately may exceed the original bound; an incident, rather
    than a discount on future admissions, is required to persist that truth.
    """
    if (
        fact.outcome not in {"unknown", "succeeded", "failed"}
        or any(
            n is not None and (type(n) is not int or n < 0)
            for n in (fact.fixture_units, fact.byte_count)
        )
        or (fact.usage_final and (fact.fixture_units is None or fact.byte_count is None))
    ):
        raise ValueError("invalid_evidence")
    outcome = state.outcome
    if fact.outcome != "unknown":
        outcome = (
            fact.outcome
            if outcome == "unknown"
            else outcome
            if outcome == fact.outcome
            else "conflicted"
        )
    fixture = max(state.fixture_consumed, fact.fixture_units or 0)
    nbytes = max(state.bytes_consumed, fact.byte_count or 0)
    usage = state.usage_state
    final_fixture, final_bytes = state.final_fixture, state.final_bytes
    if fact.usage_final:
        if final_fixture is None:
            final_fixture, final_bytes = fact.fixture_units, fact.byte_count
            usage = "final" if usage != "conflicted" else usage
        elif (fact.fixture_units, fact.byte_count) != (final_fixture, final_bytes):
            usage = "conflicted"
    if final_fixture is not None and (fixture > final_fixture or nbytes > final_bytes):
        usage = "conflicted"
    overrun = fixture > state.reserved_fixture_units or nbytes > state.reserved_bytes
    if usage == "conflicted":
        fixture_unknown = max(
            state.fixture_unknown, max(0, state.reserved_fixture_units - (final_fixture or 0))
        )
        bytes_unknown = max(state.bytes_unknown, max(0, state.reserved_bytes - (final_bytes or 0)))
    elif usage == "final":
        fixture_unknown = bytes_unknown = 0
    else:
        fixture_unknown = max(0, state.reserved_fixture_units - fixture)
        bytes_unknown = max(0, state.reserved_bytes - nbytes)
    stop, seen = state.stop_state, state.seen_stopped
    if fact.stopped is not None:
        if seen is None:
            seen = fact.stopped
            stop = "stopped" if seen else "unknown"
        elif seen is False and fact.stopped is True and stop != "conflicted":
            seen, stop = True, "stopped"
        elif seen != fact.stopped:
            stop = "conflicted"
    held = 0 if stop == "stopped" else state.reserved_slots
    quarantine = state.payer_quarantined or usage == "conflicted" or stop == "conflicted" or overrun
    return replace(
        state,
        outcome=outcome,
        usage_state=usage,
        stop_state=stop,
        fixture_consumed=fixture,
        bytes_consumed=nbytes,
        fixture_unknown=fixture_unknown,
        bytes_unknown=bytes_unknown,
        slots_held=held,
        final_fixture=final_fixture,
        final_bytes=final_bytes,
        seen_stopped=seen,
        payer_quarantined=quarantine,
        provider_quarantined=state.provider_quarantined or quarantine or outcome == "conflicted",
    )


def quarantine_bound_violation(state: EvidenceState) -> EvidenceState:
    """Unexpected qualified frame counts cannot carry new release authority."""
    return replace(
        state,
        usage_state="conflicted",
        stop_state="conflicted",
        fixture_unknown=max(
            state.fixture_unknown, max(0, state.reserved_fixture_units - (state.final_fixture or 0))
        ),
        bytes_unknown=max(
            state.bytes_unknown, max(0, state.reserved_bytes - (state.final_bytes or 0))
        ),
        slots_held=state.reserved_slots,
        payer_quarantined=True,
        provider_quarantined=True,
    )


def qualification_bound(ledger_bytes: int) -> int:
    """Uniform arithmetic headroom for the hard-capped synthetic database.

    At most B rows fit in B logical bytes (even a b-tree cell needs a pointer).
    A qualified coordinate is <=Q; known plus restored residual is <2Q.
    All combined/credit expressions have fewer than64 nonnegative coordinates
    per stored row, so 64*B*Q <= the signed64 safe boundary. Raw out-of-domain
    claims are retained as text evidence and never enter those aggregates.
    """
    from .models import MAX_INTEGER

    if type(ledger_bytes) is not int or ledger_bytes <= 0:
        raise ValueError("invalid qualification bound")
    return MAX_INTEGER // (64 * ledger_bytes)


def reduce_recorded_evidence(state, fact, source):
    if source == "receiver_bound_violation":
        return quarantine_bound_violation(state)
    if source == "receiver_range_violation":
        # This raw amount never qualified as confirmed usage. Previously
        # qualified stop/outcome evidence stays independent and unchanged.
        return replace(
            state,
            usage_state="conflicted",
            payer_quarantined=True,
            provider_quarantined=True,
            fixture_unknown=max(
                state.fixture_unknown,
                max(0, state.reserved_fixture_units - (state.final_fixture or 0)),
            ),
            bytes_unknown=max(
                state.bytes_unknown, max(0, state.reserved_bytes - (state.final_bytes or 0))
            ),
        )
    final = fact.usage_final and fact.fixture_units is not None and fact.byte_count is not None
    observation = EvidenceObservation(
        fact.outcome, fact.fixture_units, fact.byte_count, final, fact.stopped
    )
    result = reduce_evidence(state, observation)
    if source == "receiver_protocol_conflict":
        # An altered receipt/protocol-invalid body may increase conservative
        # high-water use or contradict a release, but cannot qualify a new one.
        if state.usage_state == "unknown" and result.usage_state == "final":
            result = replace(
                result,
                usage_state="unknown",
                final_fixture=state.final_fixture,
                final_bytes=state.final_bytes,
                fixture_unknown=max(0, state.reserved_fixture_units - result.fixture_consumed),
                bytes_unknown=max(0, state.reserved_bytes - result.bytes_consumed),
            )
        if state.stop_state != "stopped" and result.stop_state == "stopped":
            result = replace(
                result,
                stop_state=state.stop_state,
                seen_stopped=state.seen_stopped,
                slots_held=state.slots_held,
            )
        result = replace(result, outcome="conflicted", provider_quarantined=True)
    return result
