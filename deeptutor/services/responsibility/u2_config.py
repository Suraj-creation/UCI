"""Operator opt-in bound to the exact N4 store and offline corpus."""

from dataclasses import dataclass
from functools import cache
import json

from deeptutor.u2_fixture.workload import digest, encode, fixture_snapshot

PROFILE = "evaluation-v1-u2"
DEADLINE_SECONDS = 300
ATTEMPTS_PER_STAGE = 2
PARENT_ATTEMPTS_LIMIT = 8
PAYLOAD_LIMITS = {"learning": 4096, "access": 4096, "synthesis": 4096, "challenge": 49152}
ATTEMPT_OVERHEAD = 256
RUN_OVERHEAD = 256
ARTIFACT_OVERHEAD = 256


@dataclass(frozen=True, slots=True)
class U2Binding:
    digest: str
    corpus_digest: str
    store_id: str
    instance_id: str
    effects_digest: str


@cache
def _corpus_digest():
    return digest(encode(fixture_snapshot()))


def operator_values(store_id, instance_id, effects_digest):
    return dict(
        profile=PROFILE,
        store_id=store_id,
        instance_id=instance_id,
        effects_digest=effects_digest,
        corpus_digest=_corpus_digest(),
        network_calls=0,
        provider_tokens=0,
        paid_actions=0,
        attempt_payload_bytes=dict(PAYLOAD_LIMITS),
        attempt_overhead_bytes=ATTEMPT_OVERHEAD,
        run_overhead_bytes=RUN_OVERHEAD,
        artifact_overhead_bytes=ARTIFACT_OVERHEAD,
        attempts_per_stage=ATTEMPTS_PER_STAGE,
        deadline_seconds=DEADLINE_SECONDS,
    )


def qualify_u2(home):
    from .config import _qualify_operator_file

    return _qualify_operator_file(home / "data/system/aven-u2/u2.json")


def read_u2(home, profile, effects):
    from .config import ProfileError, _finite, _unique

    path = qualify_u2(home)
    if path is None:
        return None
    if effects is None:
        raise ProfileError("u2_requires_effects")
    try:
        with path.open("rb") as stream:
            raw = stream.read(4097)
        if len(raw) > 4096:
            raise ValueError()
        data = json.loads(raw, object_pairs_hook=_unique, parse_constant=_finite)
        expected = operator_values(profile.store_id, profile.authority.instance_id, effects.digest)
        if encode(data) != encode(expected):
            raise ValueError()
        return U2Binding(
            digest(encode(data)),
            data["corpus_digest"],
            data["store_id"],
            data["instance_id"],
            data["effects_digest"],
        )
    except (OSError, ValueError, RecursionError, TypeError):
        raise ProfileError("invalid_u2_file") from None
