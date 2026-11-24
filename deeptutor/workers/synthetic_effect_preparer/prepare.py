"""One deterministic typed-copy step. No model, provider or authority input."""

from __future__ import annotations

import json
import re

_TARGET = re.compile(r"test-[a-z0-9][a-z0-9-]{0,62}")
_FIELDS = {
    "message.send": {"operation", "target", "audience", "subject", "body"},
    "document.update": {"operation", "target", "expected_version", "content"},
}


def canonical_json(value):
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")


def prepare(draft):
    try:
        if not isinstance(draft, dict) or set(draft) != _FIELDS.get(draft.get("operation")):
            raise ValueError()
        if not isinstance(draft["target"], str) or not _TARGET.fullmatch(draft["target"]):
            raise ValueError()
        if draft["operation"] == "message.send":
            if not isinstance(draft["audience"], str) or not _TARGET.fullmatch(draft["audience"]):
                raise ValueError()
            text = (draft["subject"], draft["body"])
        else:
            if (
                type(draft["expected_version"]) is not int
                or not 1 <= draft["expected_version"] <= (1 << 63) - 2
            ):
                raise ValueError()
            text = (draft["content"],)
        if any(not isinstance(value, str) or len(value) > 16384 for value in text):
            raise ValueError()
        raw = canonical_json(draft)
        if len(raw) > 16384:
            raise ValueError()
        return json.loads(raw)
    except (ValueError, TypeError, KeyError, UnicodeError, RecursionError):
        raise ValueError("invalid_preparation_input") from None
