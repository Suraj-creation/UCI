"""One create-only study-note copy. A request can never supply a filesystem path."""

import hashlib
import hmac
from typing import Annotated, Literal

from pydantic import Field, StringConstraints

from .models import Fingerprint, PositiveInteger, StrictModel, UUID4String

TARGET = "test-aven-paired-notes"
SOURCE = "study-notes.txt"
DESTINATION = "study-notes-copy.txt"
MAX_BYTES = 65536
LOOKUP_IDENTITY = ("operation_id", "action_id", "attempt_id", "receiver_id", "store_epoch", "digest")


def request_signature(key, path, body):
    message = b"aven-paired-notes-v1\n" + path.encode("ascii") + b"\n" + body
    return hmac.new(key, message, hashlib.sha256).hexdigest()


def response_signature(key, path, request, reply):
    message = (
        b"aven-paired-notes-reply-v1\n" + path.encode("ascii") + b"\n"
        + hashlib.sha256(request).digest() + reply
    )
    return hmac.new(key, message, hashlib.sha256).hexdigest()


class CopyProposal(StrictModel):
    format: Literal["aven-paired-copy-v1"] = "aven-paired-copy-v1"
    proposal_id: UUID4String
    responsibility_id: UUID4String
    device: Fingerprint
    grant_id: UUID4String
    generation: PositiveInteger
    directory: Annotated[
        str, StringConstraints(strict=True, min_length=1, max_length=255, pattern=r"^[^\\/]+$")
    ]
    source: Literal["study-notes.txt"] = SOURCE
    destination: Literal["study-notes-copy.txt"] = DESTINATION
    source_identity: Annotated[
        str, StringConstraints(strict=True, pattern=r"^[0-9a-f]{8}\.[0-9a-f]{16}$")
    ]
    source_revision: Fingerprint
    byte_length: Annotated[int, Field(strict=True, ge=0, le=MAX_BYTES)]


def paired_bound(binding, account, workspace, target):
    return (
        target == TARGET
        and getattr(binding, "paired_account", None) == account
        and getattr(binding, "paired_workspace", None) == workspace
    )
