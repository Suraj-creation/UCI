"""Operator opt-in for fresh level-7 synthetic evaluation."""

from dataclasses import dataclass
from hashlib import sha256
import json

from .effects import canonical_json


@dataclass(frozen=True, slots=True)
class MemoryBinding:
    digest: str
    store_id: str
    instance_id: str
    occurrence_digest: str


def operator_values(store_id, instance_id, occurrence_digest):
    return dict(
        profile="evaluation-v1-memory",
        store_id=store_id,
        instance_id=instance_id,
        occurrence_digest=occurrence_digest,
    )


def read_memory(home, profile, occurrences):
    from .config import ProfileError, _finite, _qualify_operator_file, _unique

    path = _qualify_operator_file(home / "data/system/aven-memory/memory.json")
    if path is None:
        return None
    if occurrences is None:
        raise ProfileError("memory_requires_occurrences")
    expected = operator_values(profile.store_id, profile.authority.instance_id, occurrences.digest)
    try:
        with path.open("rb") as stream:
            raw = stream.read(4097)
        if len(raw) > 4096:
            raise ValueError()
        payload = json.loads(raw, object_pairs_hook=_unique, parse_constant=_finite)
        if canonical_json(payload) != canonical_json(expected):
            raise ValueError()
    except (OSError, ValueError, TypeError, RecursionError):
        raise ProfileError("invalid_memory_file") from None
    return MemoryBinding(
        sha256(canonical_json(expected)).hexdigest(),
        profile.store_id,
        profile.authority.instance_id,
        occurrences.digest,
    )
