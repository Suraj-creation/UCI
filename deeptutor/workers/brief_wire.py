"""One source-scoped study brief stage on an enrolled loopback worker."""

import json
import struct

from .handoff_wire import body_digest, sign, strict_json, verify

MAX_FRAME = 640 * 1024
ADAPTER = "extractive-brief-v1"
MODEL = {"profile_id": "bounded-brief", "model_id": ADAPTER}


def encoded(value) -> bytes:
    return json.dumps(
        value, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False
    ).encode()


def stage_digest(value):
    return body_digest(encoded(value))


def signed(secret, kind, value):
    message = "aven-brief-v1/" + kind + "\n" + encoded(value).decode()
    return {"value": value, "signature": sign(secret, message)}


def checked(secret, kind, frame):
    if (
        not isinstance(frame, dict)
        or set(frame) != {"value", "signature"}
        or not isinstance(frame["value"], dict)
    ):
        raise ValueError("Invalid brief envelope")
    value = frame["value"]
    message = "aven-brief-v1/" + kind + "\n" + encoded(value).decode()
    if not verify(secret, message, frame["signature"]):
        raise ValueError("Unverified brief envelope")
    return value


async def send(writer, value):
    data = encoded(value)
    if len(data) > MAX_FRAME:
        raise ValueError("Brief frame too large")
    writer.write(struct.pack("!I", len(data)) + data)
    await writer.drain()


async def receive(reader):
    (size,) = struct.unpack("!I", await reader.readexactly(4))
    if not 0 < size <= MAX_FRAME:
        raise ValueError("Invalid frame size")
    return strict_json(await reader.readexactly(size))


def execute_stage(stage, payload):
    """The same bounded, provider-free adapter in the local and managed placements."""
    messages = payload["messages"]
    if (
        not isinstance(messages, list)
        or not 1 <= len(messages) <= 20
        or len(payload["criteria"]) != 2
    ):
        raise ValueError("Invalid brief stage input")
    passages = {row["id"]: row["text"] for row in messages}
    if stage == "draft":
        focus = payload["focus"]
        lines = []
        for identifier, text in list(passages.items())[:6]:
            if not isinstance(text, str) or not text.strip() or type(identifier) is not int:
                raise ValueError("Invalid source passage")
            excerpt = text.strip()[:480]
            lines.append(
                {"text": excerpt, "citations": [{"message_id": identifier, "quote": excerpt}]}
            )
        if not lines or not isinstance(focus, str):
            raise ValueError("Missing focus or passages")
        return {"recap": lines}
    if stage != "verification":
        raise ValueError("Unknown brief stage")
    recap = payload["draft"]["recap"]
    grounded = bool(recap) and all(
        row["citations"]
        and all(
            cite["quote"] and cite["quote"] in passages.get(cite["message_id"], "")
            for cite in row["citations"]
        )
        and any(row["text"] == cite["quote"] for cite in row["citations"])
        for row in recap
    )
    # Verbatim excerpts can ground a recap. They do not establish that an
    # explanation, comparison, or new example meets the learner's requested focus.
    return {
        "source_supported": grounded,
        "checks": [
            {
                "index": 0,
                "status": "unchecked",
                "detail": "The excerpts are cited. The requested focus needs a learner review.",
            },
            {
                "index": 1,
                "status": "met" if grounded else "not_met",
                "detail": "Each excerpt was compared with the pinned passage.",
            },
        ],
    }
