"""Old clients: byte-compatible Slice 1 responses and an additive exported schema."""

import hashlib
import json
import os
from pathlib import Path
import re
from uuid import uuid4

import pytest

from tests.responsibility.conftest import evaluation_marker, handoff_registration
from tests.responsibility.test_http import evaluation_http
from tests.responsibility.test_owner import admit
from tests.responsibility.test_stream import stream

ROOT = Path(__file__).resolve().parents[2]
NEW_PATH = "/api/responsibilities/v1/responsibilities/{id}/planning-handoff"
ACCOUNTING_PATH = "/api/responsibilities/v1/responsibilities/{id}/accounting"
INBOX_PATH = "/api/responsibilities/v1/inbox"
NEW_COMPONENTS = {
    "PlanningHandoffView",
    "HandoffParentCut",
    "HandoffAssignment",
    "HandoffAttempt",
    "HandoffProposal",
    "AttemptUsage",
    "CheckpointSummary",
    "SyntheticPlan",
    "SyntheticTrack",
    "PlanFixtureLimits",
    "TrackFixtureLimits",
    # Slice 3: the accounting read and its parts.
    "ResponsibilityAccountingView",
    "AccountingUnitView",
    "AccountingAttempt",
    "AccountingAttemptUnit",
    # Slice 4: explicitly additive public models, never private session/worker facts.
    "ActionView",
    "ApprovalView",
    "ApproveEffect",
    "AttemptView",
    "CanonicalDocumentUpdate",
    "CanonicalMessageSend",
    "CombinedAccountingView",
    "CombinedAttribution",
    "CombinedUnit",
    "DocumentUpdate",
    "EffectAuditEntry",
    "EffectCommandEnvelope",
    "EffectCommandResult",
    "EffectDetail",
    "EffectTargetView",
    "EffectsProtocolDocument",
    "EffectsView",
    "EffectActionHistory",
    "IntentSummary",
    "LookupEffect",
    "LookupView",
    "MessageSend",
    "PermissionView",
    "RejectEffect",
    "RenewReview",
    "RequestIntent",
    "ReviseIntent",
    "RevokePermission",
    "StopOutcomeChecks",
    "U2Artifact",
    "U2Assumptions",
    "U2Attempt",
    "U2Receipt",
    "U2RunHistory",
    "U2Verification",
    "U2View",
    "Acknowledge",
    "Configure",
    "FakeNoticeView",
    "FakeTarget",
    "NoticeView",
    "OccurrenceEntry",
    "OccurrenceEnvelope",
    "OccurrenceReceipt",
    "OccurrenceReport",
    "OccurrenceView",
    "PauseOccurrences",
    "PolicyView",
    "PrepareFake",
    "ResumeOccurrences",
    "Revoke",
    "Schedule",
    "Signal",
    "ArtifactReference",
    "ArtifactVersion",
    "Decide",
    "Delete",
    "MemoryEnvelope",
    "MemoryReceipt",
    "MemoryRecord",
    "MemoryView",
    "NoticeReference",
    "Propose",
    "RecallQuery",
    "RecallResult",
    "RetainedSource",
    "Review",
    "Withdraw",
    "ComputerArtifact",
    "ComputerEnvelope",
    "ComputerEvent",
    "ComputerFill",
    "ComputerGenerate",
    "ComputerReceipt",
    "ComputerReport",
    "ComputerRun",
    "ComputerRunControl",
    "ComputerStart",
    "ComputerView",
    "ComputerRuntimeStatus",
    "ComputerRuntimeView",
    "InboxDecision",
    "InboxPage",
    "InboxReconciliation",
    "InboxResult",
    "InboxView",
}
EFFECT_PATHS = {
    "/api/responsibilities/v1/responsibilities/{id}/" + suffix
    for suffix in (
        "effects",
        "effects/{intent_id}",
        "effect-commands",
        "effect-commands/{command_id}",
    )
}
U2_PATHS = {
    "/api/responsibilities/v1/responsibilities/{responsibility_id}/u2" + suffix
    for suffix in (
        "",
        "/commands",
        "/commands/{command_id}",
        "/{run_id}",
        "/{run_id}/artifacts/{filename}",
    )
}
OCCURRENCE_PATHS = {
    "/api/responsibilities/v1/responsibilities/{responsibility_id}/occurrences" + suffix
    for suffix in ("", "/commands", "/commands/{command_id}")
}
MEMORY_PATHS = {
    "/api/responsibilities/v1/responsibilities/{responsibility_id}/memory" + suffix
    for suffix in ("", "/commands", "/commands/{command_id}", "/recall")
}
COMPUTER_PATH = "/api/responsibilities/v1/responsibilities/{responsibility_id}/computer"
COMPUTER_PATHS = {
    COMPUTER_PATH + suffix
    for suffix in (
        "",
        "/runtime",
        "/commands",
        "/commands/{command_id}",
        "/runs/{run_id}/artifact",
    )
}
BASELINE_COMPUTER_READ = "aba480aff81198954495ffaf12cd3235546793f67cd170282d6429b5ed64ab81"
BASELINE_COMPUTER_VIEW = "1443536322ed9319244431ebe643c9bba63a79b2fef8ee2077cdefdbdd672685"
# The legacy tracking and Inbox cut at ee344ab60. Other product routes can grow
# independently. The complete generated document still matches the checked-in export.
LEGACY_PATHS = {
    "/api/responsibilities/v1/" + suffix
    for suffix in (
        "availability",
        "commands",
        "commands/{command_id}",
        "events",
        "responsibilities/{id}",
        "snapshot",
    )
} | {INBOX_PATH}
LEGACY_SCHEMAS = {
    "AcceptedScope",
    "Admit",
    "Availability",
    "Cancel",
    "CommandEnvelope",
    "CommandResult",
    "CurrentVersions",
    "HistoryEntry",
    "InboxDecision",
    "InboxPage",
    "InboxReconciliation",
    "InboxResult",
    "InboxView",
    "OccurrenceReport",
    "Pause",
    "ResponsibilityDetail",
    "ResponsibilityErrorDetail",
    "ResponsibilityState",
    "ResponsibilitySummary",
    "ResponsibilityTransportError",
    "Resume",
    "Revise",
    "ScopeInput",
    "Snapshot",
}
BASELINE_LEGACY_RESPONSIBILITIES = (
    "6b5e424dfc07c9344c85bbcd38e61c63a7cec165ffe8d26497b451da4dfa0e84"
)
BASELINE_PROTOCOL = "2905b4c165f9580ca68b25e085835ab3f83a1ff2fd5c33d90f33faa4c37d7f1e"


def canonical_digest(value):
    text = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(text.encode()).hexdigest()


def store_writer(home, *, handoff):
    """write_marker for evaluation_http, rooted at `home`, optionally with a registration."""

    def write(uids):
        marker = home / "data/system/aven/evaluation.json"
        marker.parent.mkdir(parents=True)
        data = evaluation_marker(uids)
        marker.write_text(json.dumps(data), encoding="utf-8")
        if handoff:
            directory = home / "data/system/aven-handoff"
            directory.mkdir(mode=0o700)
            os.chmod(directory, 0o700)
            path = directory / "registration.json"
            path.write_text(json.dumps(handoff_registration(data)), encoding="utf-8")
            os.chmod(path, 0o600)
        return marker

    return write


_UUID = re.compile(
    r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}|u_[0-9a-f]{32}|\b[0-9a-f]{64}\b"
)
_TIME = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|\+00:00)")


def _cursors(value, found):
    if isinstance(value, dict):
        for key, item in value.items():
            if key == "cursor" and isinstance(item, str):
                found.append(item)
            _cursors(item, found)
    elif isinstance(value, list):
        for item in value:
            _cursors(item, found)


def normalise(transcript):
    """Replace generated ids, fingerprints, cursors and times by first-seen ordinal tokens."""
    cursors = []
    for _, _, text in transcript:
        try:
            _cursors(json.loads(text), cursors)
        except ValueError:
            pass
    tokens = {cursor: f"<cursor{index}>" for index, cursor in enumerate(dict.fromkeys(cursors))}

    def token(kind):
        def replace(match):
            return tokens.setdefault(match.group(0), f"<{kind}{len(tokens)}>")

        return replace

    result = []
    for status, headers, text in transcript:
        for cursor in sorted(set(cursors), key=len, reverse=True):
            text = text.replace(cursor, tokens[cursor])
        text = _UUID.sub(token("id"), _TIME.sub(token("time"), text))
        result.append((status, headers, text))
    return result


async def scripted(surface):
    """admit/pause/resume/revise/cancel/snapshot/detail/events as an old client sends them."""
    c, transcript = surface.client, []

    async def call(method, path, **kwargs):
        response = await getattr(c, method)(path, **kwargs)
        headers = {
            k: response.headers.get(k)
            for k in (
                "content-type",
                "cache-control",
                "x-responsibility-duplicate",
                "www-authenticate",
            )
        }
        transcript.append((response.status_code, headers, response.text))
        return response

    def control(record, operation, **extra):
        command = dict(
            operation=operation,
            responsibility_id=record["responsibility_id"],
            expected_record_version=record["record_version"],
            expected_scope_version=record["scope_version"],
            expected_control_version=record["control_version"],
            **extra,
        )
        return {"protocol_version": "1.0", "command_id": str(uuid4()), "command": command}

    await call("get", "availability")
    empty = (await call("get", "snapshot")).json()
    item = admit().model_dump(mode="json")
    record = (await call("post", "commands", json=item)).json()["record"]
    await call("post", "commands", json=item)
    await call(
        "post",
        "commands",
        json={**item, "command": {**item["command"], "request_id": str(uuid4())}},
    )
    await call("post", "commands", json=control({**record, "record_version": 9}, "pause"))
    for operation, extra in (
        ("pause", {}),
        ("resume", {}),
        (
            "revise",
            {
                "scope": dict(
                    title="Revised",
                    outcome="Other",
                    completion_criteria=["Two"],
                    execution_policy="tracking_only",
                )
            },
        ),
    ):
        record = (await call("post", "commands", json=control(record, operation, **extra))).json()[
            "record"
        ]
    await call("get", "snapshot")
    rid = record["responsibility_id"]
    await call("get", f"responsibilities/{rid}", params={"history_limit": 2})
    await call("get", "commands/" + item["command_id"])
    await call("get", "commands/" + str(uuid4()))
    record = (await call("post", "commands", json=control(record, "cancel"))).json()["record"]
    await call("get", f"responsibilities/{rid}")
    await call("get", f"responsibilities/{rid}", headers=surface.headers[1])
    await call("get", "snapshot", headers={"Authorization": "Bearer expired"})
    async with stream(surface, empty["cursor"]) as wire:
        frames = [(await wire.next())["body"].decode()]
        while len(frames) < 5:  # admit, pause, resume, revise, cancel
            wire.release.set()  # deliver the next frame
            frames.append((await wire.next())["body"].decode())
        assert "".join(frames).count("event: responsibility_changed") == 5
    transcript.append((wire.start["status"], {}, "".join(frames)))
    return transcript


@pytest.mark.asyncio
async def test_existing_slice1_responses_byte_compatible_on_v2_store(
    tmp_path, monkeypatch, require_qualified_storage
):
    from deeptutor.services.responsibility.ledger import inspect_sqlite_runtime

    runtime = inspect_sqlite_runtime()
    require_qualified_storage(runtime.version_admissible, str(runtime.reason))
    transcripts = {}
    for name, handoff in (("v1", False), ("v2", True)):
        home = tmp_path / name
        home.mkdir()
        async with evaluation_http(
            home, store_writer(home, handoff=handoff), monkeypatch
        ) as surface:
            assert surface.owner.handoff_enabled is handoff
            transcripts[name] = await scripted(surface)
            if handoff:
                rid = json.loads(transcripts[name][2][2])["record"]["responsibility_id"]
                view = (await surface.client.get(f"responsibilities/{rid}/planning-handoff")).json()
                assert [a["status"] for a in view["assignments"]] == ["cancelled", "cancelled"]
    assert len(transcripts["v1"]) == len(transcripts["v2"]) == 18
    assert normalise(transcripts["v1"]) == normalise(transcripts["v2"])


def rendered_openapi():
    from deeptutor.api.contracts.export import render_contracts

    return json.loads(render_contracts()["openapi.json"])


def test_openapi_existing_responsibility_paths_and_components_unchanged():
    committed_text = (ROOT / "web/contracts/schema/openapi.json").read_text(encoding="utf-8")
    from deeptutor.api.contracts.export import render_contracts

    assert render_contracts()["openapi.json"] == committed_text
    document = json.loads(committed_text)
    paths, schemas = document["paths"], document["components"]["schemas"]
    assert canonical_digest(paths[COMPUTER_PATH]) == BASELINE_COMPUTER_READ
    assert canonical_digest(schemas["ComputerView"]) == BASELINE_COMPUTER_VIEW
    assert NEW_COMPONENTS <= schemas.keys()
    assert (
        EFFECT_PATHS
        | U2_PATHS
        | OCCURRENCE_PATHS
        | MEMORY_PATHS
        | COMPUTER_PATHS
        | {NEW_PATH, ACCOUNTING_PATH}
    ) <= paths.keys()
    assert (
        canonical_digest(
            [
                {path: paths[path] for path in LEGACY_PATHS},
                {name: schemas[name] for name in LEGACY_SCHEMAS},
            ]
        )
        == BASELINE_LEGACY_RESPONSIBILITIES
    )
    handoff = paths[NEW_PATH]["get"]
    assert handoff["operationId"] == "responsibility_v1_planning_handoff_get"
    assert handoff["responses"]["200"]["content"]["application/json"]["schema"] == {
        "$ref": "#/components/schemas/PlanningHandoffView",
    }
    accounting = paths[ACCOUNTING_PATH]["get"]
    assert accounting["operationId"] == "responsibility_v1_accounting_get"
    assert accounting["responses"]["200"]["content"]["application/json"]["schema"] == {
        "anyOf": [
            {"$ref": "#/components/schemas/ResponsibilityAccountingView"},
            {"$ref": "#/components/schemas/CombinedAccountingView"},
        ],
        "title": "Response Responsibility V1 Accounting Get",
    }


def test_effect_cost_and_expiry_are_opt_in_and_additive_to_existing_exact_review():
    document = rendered_openapi()
    route = document["paths"]["/api/responsibilities/v1/responsibilities/{id}/effects/{intent_id}"]
    operation = route["get"]
    parameters = {p["name"]: p for p in operation["parameters"]}
    for name in ("include_decision", "include_cost", "include_review_expiry"):
        assert parameters[name]["in"] == "query"
        assert parameters[name]["required"] is False
        assert parameters[name]["schema"]["default"] is False
    result = operation["responses"]["200"]["content"]["application/json"]["schema"]
    assert [arm["$ref"].rsplit("/", 1)[1] for arm in result["anyOf"]] == [
        "EffectDetailWithCost",
        "EffectDetailWithDecision",
        "EffectDetailWithReviewExpiryAndCost",
        "EffectDetailWithReviewExpiry",
        "EffectDetail",
    ]

    schemas = document["components"]["schemas"]
    fields = schemas["EffectDetailWithCost"]["properties"]
    old_fields = schemas["EffectDetailWithDecision"]["properties"]
    assert "work_cost" not in schemas["EffectDetail"]["properties"]
    assert {name: value for name, value in fields.items() if name != "work_cost"} == old_fields
    assert fields["work_cost"] == {"$ref": "#/components/schemas/TestMessageCost"}
    assert "review_expired" not in old_fields["decision_availability"]["enum"]

    base = schemas["EffectDetailWithDecision"]
    for name, cost in (
        ("EffectDetailWithReviewExpiry", False),
        ("EffectDetailWithReviewExpiryAndCost", True),
    ):
        arm = schemas[name]
        expected = {"decision_availability"}
        if cost:
            expected.add("work_cost")
        assert arm["additionalProperties"] is False
        assert set(arm["required"]) == set(base["required"]) | expected
        assert {k: v for k, v in arm["properties"].items() if k not in expected} == {
            k: v for k, v in old_fields.items() if k != "decision_availability"
        }
        assert arm["properties"]["decision_availability"]["const"] == "review_expired"
        if cost:
            assert arm["properties"]["work_cost"] == fields["work_cost"]


def test_protocol_document_schema_unchanged():
    from deeptutor.api.contracts.responsibility_protocol import ResponsibilityProtocolDocument

    schemas = rendered_openapi()["components"]["schemas"]
    assert canonical_digest(schemas["ResponsibilityProtocolDocument"]) == BASELINE_PROTOCOL
    assert not NEW_COMPONENTS & set(
        json.dumps(ResponsibilityProtocolDocument.model_json_schema()).split('"')
    )


def test_turn_protocol_bytes_unchanged():
    from deeptutor.api.contracts.export import render_contracts
    from scripts.verify_responsibility_slice import TURN_HASHES

    for name, expected in TURN_HASHES.items():
        assert hashlib.sha256((ROOT / "web/contracts" / name).read_bytes()).hexdigest() == expected
    rendered = render_contracts()["turn-protocol.json"].encode()
    assert hashlib.sha256(rendered).hexdigest() == TURN_HASHES["schema/turn-protocol.json"]
