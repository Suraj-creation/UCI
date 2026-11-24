"""Deterministic synthetic planner. Pure: it calls nothing and reads nothing."""

from __future__ import annotations

import hashlib
import json

PLANNER = "synthetic-deterministic-v1"
# Same values as handoff.U2_PLAN_LIMITS / U2_TRACKS (checked by the tests).
PLAN_LIMITS = {
    "author_proposed_not_policy": True,
    "total_invocations": 60,
    "tokens": 60000,
    "active_execution_minutes": 30,
    "retained_artifact_bytes": 20971520,
    "completion_notifications_per_audience_and_version": 1,
}
TRACKS = (
    ("research-1", "research", 10, "Survey candidate resources for: {title}"),
    ("research-2", "research", 10, "Assess prerequisites and exercises for: {title}"),
    ("synthesis", "synthesis", None, "Combine findings into a study plan for: {title}"),
    (
        "challenge",
        "challenge",
        None,
        "Challenge the plan against the completion criteria of: {title}",
    ),
)


def canonical_json(value) -> bytes:
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")


def payload_digest(value) -> str:
    return hashlib.sha256(canonical_json(value)).hexdigest()


def _track(scope: dict, spec: tuple) -> dict:
    track_id, role, invocations, template = spec
    return {
        "track_id": track_id,
        "role": role,
        "objective": template.format(title=scope["title"])[:500],
        "expected_evidence": [str(item)[:300] for item in scope["completion_criteria"][:4]],
        "fixture_limits": {
            "author_proposed_not_policy": True,
            "replacements_max": 1,
            "delegation_depth_max": 1,
            "invocations_per_attempt": invocations,
        },
    }


def build_plan(scope: dict) -> dict:
    return {
        "plan_version": 1,
        "planner": PLANNER,
        "scope_version": scope["scope_version"],
        "scope_digest": scope["scope_digest"],
        "not_adopted": True,
        "fixture_limits": dict(PLAN_LIMITS),
        "tracks": [_track(scope, spec) for spec in TRACKS],
    }


def _checkpoint(step: int, track: dict) -> dict:
    return {"step": step, "track_id": track["track_id"], "track": track}


def plan_steps(scope: dict, prior=()):
    """Yield ("checkpoint", payload) after each of the first three tracks, then ("propose", plan).

    `prior` holds verified checkpoints from earlier attempts; steps whose exact
    payload is already there, counted consecutively from the first, are skipped.
    """
    plan = build_plan(scope)
    expected = [_checkpoint(index, plan["tracks"][index - 1]) for index in (1, 2, 3)]
    have = [item.get("payload") for item in prior or ()]
    done = 0
    while done < 3 and expected[done] in have:
        done += 1
    for payload in expected[done:]:
        yield "checkpoint", payload
    yield "propose", plan
