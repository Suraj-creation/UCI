import csv
import hashlib
import io
import json

from deeptutor.u2_fixture.workload import (
    ARTIFACT_NAMES,
    challenge,
    evaluate_track,
    fixture_snapshot,
    publish,
    synthesize,
)


def outputs(snapshot):
    tracks = {track: evaluate_track(snapshot, track) for track in ("learning", "access")}
    return tracks, synthesize(snapshot, tracks)


def test_retained_fixture_is_a_complete_attributable_decision():
    snapshot = fixture_snapshot()
    tracks, proposal = outputs(snapshot)
    review = challenge(snapshot, tracks, proposal)
    assert review["substantive"] == "fixture_supported"
    artifacts = publish(snapshot, tracks, proposal, review)
    assert tuple(artifacts) == ARTIFACT_NAMES
    rows = list(csv.DictReader(io.StringIO(artifacts["comparison.csv"].decode())))
    evidence = [json.loads(line) for line in artifacts["sources.jsonl"].splitlines()]
    evidence_ids = {entry["id"] for entry in evidence}
    assert len({row["resource"] for row in rows}) == 3
    assert len(evidence_ids) == len(evidence)
    for row in rows:
        assert all(
            value.startswith("Unknown") or value.rsplit("[", 1)[-1][:-1] in evidence_ids
            for key, value in row.items()
            if key not in {"resource", "edition"}
        )
    assert all(
        entry["digest"] == hashlib.sha256(entry["excerpt"].encode()).hexdigest()
        for entry in evidence
    )
    assert proposal["recommendation"] in {row["resource"] for row in rows}
    assert (
        sum(activity["minutes"] for activity in proposal["plan"])
        <= snapshot["assumptions"]["time_minutes"]
    )
    assert b"Synthetic" in artifacts["decision_report.md"]
    assert b"not recorded" in artifacts["verification.md"]


def test_retained_paraphrases_do_not_claim_an_unrecorded_retrieval():
    snapshot = fixture_snapshot()
    tracks, proposal = outputs(snapshot)
    artifacts = publish(snapshot, tracks, proposal, challenge(snapshot, tracks, proposal))
    evidence = {
        entry["id"]: entry for entry in map(json.loads, artifacts["sources.jsonl"].splitlines())
    }
    for entry in evidence.values():
        assert entry["retrieved_at"] is None
        assert entry["retrieved_url"] is None
        assert entry["retrieval_precision"] is None
        assert entry["acquisition_attempt"] is None
        assert entry["evidence_kind"] == "curated_paraphrase"
        assert entry["digest_scope"] == "utf8_curated_paraphrase"
        assert entry["reference_urls"][0] == entry["canonical_url"]
    assert evidence["httpx-prerequisites"]["reference_urls"] == [
        "https://www.python-httpx.org/quickstart/",
        "https://www.python-httpx.org/#installation",
    ]
    assert (
        b"Retrieval time and acquisition attempts were not recorded"
        in artifacts["decision_report.md"]
    )


def test_unsupported_claim_or_unworkable_plan_is_not_certified():
    snapshot = fixture_snapshot()
    tracks, proposal = outputs(snapshot)
    proposal["plan"][0]["minutes"] = snapshot["assumptions"]["time_minutes"] + 10
    row = next(row for row in tracks["access"] if row["resource"] == proposal["recommendation"])
    row["cells"]["cost"]["evidence"] = "wrong-source"
    review = challenge(snapshot, tracks, proposal)
    assert review["substantive"] == "inconclusive"
    assert any("cost" in item for item in review["objections"])
    assert any("time" in item for item in review["objections"])
    artifacts = publish(snapshot, tracks, proposal, review)
    assert b"No verified recommendation" in artifacts["decision_report.md"]
    assert b"wrong-source" not in artifacts["comparison.csv"]


def test_missing_decisive_evidence_downgrades_instead_of_selecting_another_resource():
    snapshot = fixture_snapshot()
    snapshot["evidence"] = [entry for entry in snapshot["evidence"] if entry["dimension"] != "cost"]
    tracks, proposal = outputs(snapshot)
    review = challenge(snapshot, tracks, proposal)
    assert proposal["recommendation"] is None
    assert review["substantive"] == "inconclusive"
    assert b"Unknown" in publish(snapshot, tracks, proposal, review)["comparison.csv"]
