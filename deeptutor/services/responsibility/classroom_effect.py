"""Internal worksheet publication under the canonical effects owner's permit."""

from pathlib import Path
from uuid import uuid4

from deeptutor.services.classroom import (
    ClassroomDenied,
    ClassroomStore,
    ClassroomUnavailable,
    worksheet_approval_identity,
)

from .effects import authenticate_fact, sign_fact
from .effects_models import ProviderFact
from .fake_effect_receiver import CompletionHandle
from .paired_notes import PairedNotesReceiver

CLASSROOM_TARGET = "test-aven-classroom-share"
CLASSROOM_PROVIDER = "synthetic-classroom-v1"


def classroom_bound(binding, account, target):
    return getattr(binding, "classroom_account", None) == account and target == CLASSROOM_TARGET


def classroom_draft_valid(draft):
    if draft.operation != "document.update":
        return False
    try:
        _, revision = worksheet_approval_identity(draft.content)
    except (TypeError, ValueError):
        return False
    return revision == draft.expected_version


def classroom_store(home, *, access=None):
    directory = Path(home) / "data" / "system" / "aven-classroom"
    if access is None:
        return ClassroomStore(directory)

    def course_current(account, workspace, course):
        from deeptutor.multi_user.context import get_current_user_or_none
        from deeptutor.services.courses import CourseNotFoundError, get_course_service

        from .access import AccessError

        try:
            with access.current_account(account, workspace, write=False) as scope:
                actor = get_current_user_or_none()
                return (
                    not scope.archived
                    and actor is not None
                    and actor.role == "teacher"
                    and get_course_service().get(course).status == "active"
                )
        except (AccessError, CourseNotFoundError, OSError, ValueError):
            return False

    return ClassroomStore(directory, course_current=course_current)


def _scope(binding, action, intent_id):
    return (
        binding.classroom_id,
        action.account_id,
        action.workspace_id,
        action.responsibility_id,
        intent_id,
        action.content,
    )


def classroom_action_current(store, binding, action, intent_id):
    if action is None or getattr(action, "provider", None) != CLASSROOM_PROVIDER:
        return True
    try:
        return (
            store is not None and classroom_draft_valid(action)
            and store.current(*_scope(binding, action, intent_id)) is not None
        )
    except (ClassroomDenied, ClassroomUnavailable, OSError):
        return False


class _ClassroomReservation:
    def __init__(self, receiver, delegate):
        self.receiver = receiver
        self.delegate = delegate

    def _fact(self, admission):
        receiver = self.receiver
        return sign_fact(
            ProviderFact(
                receipt_id=str(uuid4()),
                receiver_id=admission.receiver_id,
                store_epoch=admission.store_epoch,
                operation_id=admission.operation_id,
                action_id=admission.action_id,
                attempt_id=admission.attempt_id,
                digest=admission.digest,
                target=CLASSROOM_TARGET,
                outcome="succeeded",
                fixture_units=1,
                byte_count=len(admission.canonical_bytes),
                usage_final=True,
                stopped=True,
                observed_invocations=1,
                committed_effects=1,
                signature="0" * 64,
            ),
            receiver._key,
        ).model_dump_json()

    def _handle(self, raw, admission):
        if raw is None:
            return None
        fact = ProviderFact.model_validate_json(raw)
        if (
            fact.target != CLASSROOM_TARGET
            or not authenticate_fact(fact, self.receiver._key)
            or any(
                getattr(fact, field) != getattr(admission, field)
                for field in (
                    "operation_id",
                    "action_id",
                    "attempt_id",
                    "receiver_id",
                    "store_epoch",
                    "digest",
                )
            )
        ):
            return None
        return CompletionHandle(fact)

    def accept(self, admission, *, validate):
        action = self.receiver._action(admission)
        if action.provider != CLASSROOM_PROVIDER:
            return self.delegate.accept(admission, validate=validate)
        if not classroom_draft_valid(action):
            return None
        try:
            raw = self.receiver.classroom.apply(
                *_scope(self.receiver.binding, action, admission.intent_id),
                admission.operation_id,
                lambda: validate(admission),
                lambda: self._fact(admission),
            )
            return self._handle(raw, admission)
        except ClassroomDenied:
            return None
        except (ClassroomUnavailable, OSError, ValueError):
            # A commit or its reply may have been lost. Only original lookup settles it.
            return CompletionHandle(None)

    def lookup(self, admission, *, lookup_id, validate):
        action = self.receiver._action(admission)
        if action.provider != CLASSROOM_PROVIDER:
            return self.delegate.lookup(admission, lookup_id=lookup_id, validate=validate)
        try:
            if validate():
                # The lookup handle may not carry the private intent ID; the
                # original operation, canonical payload and parent identify it.
                raw = self.receiver.classroom.lookup(
                    *_scope(self.receiver.binding, action, None), admission.operation_id
                )
                return self._handle(raw, admission) or CompletionHandle(None)
        except (ClassroomDenied, ClassroomUnavailable, OSError, ValueError):
            pass
        return CompletionHandle(None)

    def close(self):
        self.delegate.close()


class ClassroomReceiver(PairedNotesReceiver):
    def reserve(self, *, lookup=False):
        delegate = super().reserve(lookup=lookup)
        return _ClassroomReservation(self, delegate) if delegate is not None else None
