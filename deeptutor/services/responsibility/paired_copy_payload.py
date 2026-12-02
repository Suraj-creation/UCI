"""Owner-side binding for the enrolled paired-notes helper."""

from deeptutor.responsibility_protocol.paired_copy import (
    DESTINATION,
    LOOKUP_IDENTITY,
    MAX_BYTES,
    SOURCE,
    TARGET,
    CopyProposal,
    request_signature,
    response_signature,
)

__all__ = [
    "CopyProposal",
    "DESTINATION",
    "LOOKUP_IDENTITY",
    "MAX_BYTES",
    "SOURCE",
    "TARGET",
    "paired_bound",
    "request_signature",
    "response_signature",
]


def paired_bound(binding, account, workspace, target):
    return (
        target == TARGET
        and getattr(binding, "paired_account", None) == account
        and getattr(binding, "paired_workspace", None) == workspace
    )
