"""Fresh, closed N6 qualification binding; the default application has no synthetic clock."""

from dataclasses import dataclass
from hashlib import sha256
import json

from .effects import canonical_json

PROFILE = "evaluation-v1-occurrences"
PARENT_ATTEMPTS_LIMIT = 24
MAX_GRANT_OCCURRENCES = 3


@dataclass(frozen=True, slots=True)
class OccurrenceBinding:
    digest: str
    store_id: str
    instance_id: str
    u2_digest: str


def operator_values(store_id, instance_id, u2_digest):
    return dict(
        profile=PROFILE,
        store_id=store_id,
        instance_id=instance_id,
        u2_digest=u2_digest,
        parent_attempts=PARENT_ATTEMPTS_LIMIT,
        max_grant_occurrences=MAX_GRANT_OCCURRENCES,
        synthetic_clock_only=True,
        external_monitoring=False,
        external_delivery=False,
        fake_send_exact_approval=True,
    )


def qualify_occurrences(home):
    from .config import _qualify_operator_file

    return _qualify_operator_file(home / "data/system/aven-occurrences/occurrences.json")


def read_occurrences(home, profile, u2):
    from .config import ProfileError, _finite, _unique

    path = qualify_occurrences(home)
    if path is None:
        return None
    if u2 is None:
        raise ProfileError("occurrences_require_u2")
    expected = operator_values(profile.store_id, profile.authority.instance_id, u2.digest)
    try:
        with path.open("rb") as stream:
            raw = stream.read(4097)
        if len(raw) > 4096:
            raise ValueError()
        data = json.loads(raw, object_pairs_hook=_unique, parse_constant=_finite)
        if canonical_json(data) != canonical_json(expected):
            raise ValueError()
        return OccurrenceBinding(
            sha256(canonical_json(data)).hexdigest(),
            expected["store_id"],
            expected["instance_id"],
            u2.digest,
        )
    except (OSError, ValueError, TypeError, RecursionError):
        raise ProfileError("invalid_occurrence_file") from None
