"""Pure comparison, challenge and artifact rendering over retained evidence."""

import csv
import hashlib
import io
import json

from .corpus import ASSUMPTIONS, CUTOFF, SOURCES, SUPPLEMENTS, VERSION

ARTIFACT_NAMES = ("decision_report.md", "comparison.csv", "sources.jsonl", "verification.md")
STAGES = ("learning", "access", "synthesis", "challenge")
DIMENSIONS = {
    "learning": ("prerequisites", "topics", "exercises", "fit"),
    "access": ("access", "cost", "accessibility", "maintenance", "limitations"),
}
DECISIVE = ("prerequisites", "topics", "exercises", "fit", "access", "cost", "limitations")
RUBRIC = {"direct_json": 2, "explicit_timeout": 1, "default_timeout": 1}
PLAN = {
    "topics": (
        25,
        "Python dictionaries",
        "Adapt a GET example to send two query parameters.",
        "Show both parameters in the captured query and decode a successful JSON response.",
    ),
    "exercises": (
        30,
        "Successful GET exercise",
        "Build a small function that checks status before reading JSON.",
        "A local mock returns JSON on 200 and the function reports an HTTP error on 404.",
    ),
    "limitations": (
        25,
        "Status-handling function",
        "Set an explicit timeout and handle the timeout separately.",
        "A slow local mock produces a timeout rather than an HTTP error.",
    ),
}


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def encode(value) -> bytes:
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")


def fixture_snapshot():
    resources, evidence = [], []
    for key, name, edition, rationale, url, fragments in SOURCES:
        resources.append(dict(id=key, name=name, edition=edition, rationale=rationale))
        for dimension, locator, excerpt, traits in fragments:
            supplement = SUPPLEMENTS.get((key, dimension))
            evidence.append(
                dict(
                    id=f"{key}-{dimension}",
                    resource=name,
                    dimension=dimension,
                    traits=list(traits),
                    canonical_url=url,
                    reference_urls=[url, supplement] if supplement else [url],
                    retrieved_url=None,
                    retrieved_at=None,
                    retrieval_precision=None,
                    acquisition_attempt=None,
                    edition=edition,
                    locator=locator,
                    excerpt=excerpt,
                    evidence_kind="curated_paraphrase",
                    digest=digest(excerpt.encode("utf-8")),
                    digest_scope="utf8_curated_paraphrase",
                )
            )
    policy = dict(
        stages=list(STAGES),
        tracks=[[track, list(dimensions)] for track, dimensions in DIMENSIONS.items()],
        decisive=list(DECISIVE),
        rubric=dict(RUBRIC),
        plan=[[dimension, *rule] for dimension, rule in PLAN.items()],
    )
    return dict(
        version=VERSION,
        cutoff=CUTOFF,
        assumptions=dict(ASSUMPTIONS),
        resources=resources,
        evidence=evidence,
        policy=policy,
    )


def _observations(snapshot, resource, dimension):
    return [
        entry
        for entry in snapshot["evidence"]
        if entry["resource"] == resource and entry["dimension"] == dimension
    ]


def _verified(entries):
    if len(entries) != 1:
        return None
    entry = entries[0]
    return entry if digest(entry["excerpt"].encode("utf-8")) == entry["digest"] else None


def _cell(entries):
    entry = _verified(entries)
    if entry is None:
        reason = "conflicting observations" if len(entries) > 1 else "no verified retained evidence"
        return dict(value=f"Unknown: {reason}", evidence=None, traits=[])
    return dict(value=entry["excerpt"], evidence=entry["id"], traits=entry["traits"])


def evaluate_track(snapshot, track):
    return [
        dict(
            resource=resource["name"],
            cells={
                dimension: _cell(_observations(snapshot, resource["name"], dimension))
                for dimension in DIMENSIONS[track]
            },
        )
        for resource in snapshot["resources"]
    ]


def _matrix(tracks):
    matrix = {}
    for track in DIMENSIONS:
        for row in tracks[track]:
            matrix.setdefault(row["resource"], {}).update(row["cells"])
    return matrix


def synthesize(snapshot, tracks):
    matrix = _matrix(tracks)
    scores = {
        resource: sum(
            RUBRIC[trait]
            for trait in RUBRIC.keys()
            & {trait for cell in cells.values() for trait in cell["traits"]}
        )
        for resource, cells in matrix.items()
    }
    ranked = sorted(scores, key=scores.get, reverse=True)
    complete = all(
        cells[dimension]["evidence"] for cells in matrix.values() for dimension in DECISIVE
    )
    winner = (
        ranked[0]
        if len(ranked) == 3 and complete and scores[ranked[0]] > scores[ranked[1]]
        else None
    )
    plan = []
    if winner:
        for dimension, (minutes, prerequisite, activity, checkpoint) in PLAN.items():
            plan.append(
                dict(
                    resource=winner,
                    dimension=dimension,
                    minutes=minutes,
                    prerequisite=prerequisite,
                    activity=activity,
                    checkpoint=checkpoint,
                    evidence=matrix[winner][dimension]["evidence"],
                )
            )
    return dict(recommendation=winner, scores=scores, plan=plan)


def challenge(snapshot, tracks, proposal):
    objections = []
    verified_scores = {}
    evidence_ids = [entry["id"] for entry in snapshot["evidence"]]
    if len(evidence_ids) != len(set(evidence_ids)):
        objections.append("Duplicate retained evidence identifiers.")
    resources = {resource["name"] for resource in snapshot["resources"]}
    if len(resources) != 3 or any(
        len(tracks[track]) != 3 or {row["resource"] for row in tracks[track]} != resources
        for track in DIMENSIONS
    ):
        objections.append("Tracks do not cover exactly the same three resources.")
    matrix = _matrix(tracks)
    for resource in sorted(resources):
        supported_traits = set()
        for track, dimensions in DIMENSIONS.items():
            row = next((row for row in tracks[track] if row["resource"] == resource), {"cells": {}})
            for dimension in dimensions:
                source = _verified(_observations(snapshot, resource, dimension))
                observed = row["cells"].get(dimension, {})
                if source is None:
                    if dimension in DECISIVE or observed.get("evidence"):
                        objections.append(
                            f"{resource}: {dimension} is missing, corrupt or contradictory."
                        )
                elif (observed.get("evidence"), observed.get("value"), observed.get("traits")) != (
                    source["id"],
                    source["excerpt"],
                    source["traits"],
                ):
                    objections.append(
                        f"{resource}: {dimension} does not match its retained observation."
                    )
                else:
                    supported_traits.update(source["traits"])
        verified_scores[resource] = sum(
            weight for trait, weight in RUBRIC.items() if trait in supported_traits
        )

    chosen = proposal["recommendation"]
    if (
        chosen not in resources
        or proposal["scores"] != verified_scores
        or any(
            verified_scores[chosen] <= score
            for resource, score in verified_scores.items()
            if resource != chosen
        )
    ):
        objections.append(
            "No unique recommendation supported by the rubric and comparable evidence."
        )
    plan = proposal["plan"]
    if not plan or sum(item["minutes"] for item in plan) > snapshot["assumptions"]["time_minutes"]:
        objections.append("No feasible plan within the synthetic learner’s time budget.")
    if tuple(item["dimension"] for item in plan) != tuple(PLAN):
        objections.append("The plan does not cover the required checkpoints in order.")
    for item in plan:
        source = _verified(_observations(snapshot, chosen, item["dimension"]))
        expected = PLAN.get(item["dimension"])
        if (
            not source
            or not expected
            or item["resource"] != chosen
            or item["evidence"] != source["id"]
            or matrix.get(chosen, {}).get(item["dimension"], {}).get("evidence") != source["id"]
            or (item["minutes"], item["prerequisite"], item["activity"], item["checkpoint"])
            != expected
        ):
            objections.append(
                "A study activity lacks a supported exercise, prerequisite or time allocation."
            )
            break
    return dict(
        substantive="inconclusive" if objections else "fixture_supported", objections=objections
    )


def publish(snapshot, tracks, proposal, review, *, execution=None):
    fields = ("resource", "edition", *DIMENSIONS["learning"], *DIMENSIONS["access"])
    table = io.StringIO(newline="")
    writer = csv.DictWriter(table, fieldnames=fields, lineterminator="\n")
    writer.writeheader()
    matrix = _matrix(tracks)
    for resource in snapshot["resources"]:
        name = resource["name"]
        row = dict(resource=name, edition=resource["edition"])
        for dimension in fields[2:]:
            cell = _cell(_observations(snapshot, name, dimension))
            if cell["evidence"] and cell != matrix.get(name, {}).get(dimension):
                cell = dict(value="Unknown: track disagrees with retained evidence", evidence=None)
            row[dimension] = (
                f"{cell['value']} [{cell['evidence']}]" if cell["evidence"] else cell["value"]
            )
        writer.writerow(row)

    report = [
        "# Python API learning resource decision",
        "",
        "Synthetic learner evaluation, not a personalized assessment. Offline retained evidence only.",
        "",
        f"Corpus: {snapshot['version']}. Evidence cutoff: {snapshot['cutoff']} (day precision).",
        "",
        "Source records describe curated paraphrases, not network retrievals performed by this run. "
        "Retrieval time and acquisition attempts were not recorded; the digests cover the retained text.",
        "",
        "## Learner assumptions",
        "",
        *[f"- {key}: {value}" for key, value in snapshot["assumptions"].items()],
        "",
        "## Shortlist",
        "",
        *[f"- {item['name']}: {item['rationale']}" for item in snapshot["resources"]],
        "",
        "## Decision",
        "",
        "Rubric: direct JSON examples (2), explicit timeout guidance (1), default inactivity timeout (1). "
        "A unique leader and verified evidence for every decision-critical dimension across all three are required.",
        "",
        "See comparison.csv for all evidence IDs and unknowns. Unknown accessibility or maintenance is not a negative rating.",
        "",
    ]
    if review["substantive"] == "fixture_supported":
        chosen = proposal["recommendation"]
        report.extend(
            [
                f"**Start with {chosen}.**",
                "",
                *[
                    f"- {name}: {score} rubric points; evidence in comparison.csv."
                    for name, score in proposal["scores"].items()
                ],
                "",
                "## Study plan",
                "",
                "Use a local mock. No service subscription is assumed.",
                "",
            ]
        )
        for item in proposal["plan"]:
            report.append(
                f"- {item['minutes']} min, {item['resource']} [{item['evidence']}]: {item['activity']} "
                f"Prerequisite: {item['prerequisite']}. Checkpoint: {item['checkpoint']}"
            )
        report.append("")
    else:
        report.extend(
            [
                "**No verified recommendation.** Resolve the objections in verification.md before selecting a resource.",
                "",
            ]
        )
    if execution:
        report.extend(
            [
                "## Evaluation configuration",
                "",
                *[f"- {key}: {value}" for key, value in execution.items()],
                "",
            ]
        )

    valid = [entry for entry in snapshot["evidence"] if _verified([entry]) is not None]
    if len({entry["id"] for entry in valid}) != len(valid):
        raise ValueError("duplicate_evidence_identity")
    result = dict(
        zip(
            ARTIFACT_NAMES[:3],
            (
                "\n".join(report).encode("utf-8"),
                table.getvalue().encode("utf-8"),
                b"".join(encode(entry) + b"\n" for entry in valid),
            ),
            strict=True,
        )
    )
    parsed = list(csv.DictReader(io.StringIO(result["comparison.csv"].decode("utf-8"))))
    if len(parsed) != 3 or len({row["resource"] for row in parsed}) != 3:
        raise ValueError("invalid_artifact_comparison")
    retained = {json.loads(line)["id"] for line in result["sources.jsonl"].splitlines()}
    if any(
        cell.rsplit(" [", 1)[-1][:-1] not in retained
        for row in parsed
        for cell in (row[field] for field in fields[2:])
        if not cell.startswith("Unknown:")
    ):
        raise ValueError("invalid_artifact_reference")
    notes = [
        "# Verification",
        "",
        "- Produced: four owner-readable artifacts.",
        "- Mechanical: CSV, JSONL, and evidence reference checks passed; file digests are in the run manifest.",
        f"- Substantive: {review['substantive']} (separate deterministic challenge, not a human or live review).",
        "- Human acceptance: not recorded.",
        "- Delivery: available to the owner for download; no notification sent.",
        "",
        "## Challenge",
        "",
        "Checked both tracks against the retained corpus, the ranking, contradictions, access, and plan feasibility.",
        "",
        *(f"- {item}" for item in review["objections"]),
        "Accessibility and future maintenance are not qualified by this evaluation.",
        "",
        *(
            [f"Interruptions: {execution['Interruptions']}", ""]
            if execution and "Interruptions" in execution
            else []
        ),
        *(
            [f"Specialists: {execution['Specialists']}", ""]
            if execution and "Specialists" in execution
            else []
        ),
        "## Companion artifact digests",
        "",
        *(f"- {name}: `{digest(content)}`" for name, content in result.items()),
        "",
    ]
    result["verification.md"] = "\n".join(notes).encode("utf-8")
    return result


_ASSIGNMENT_CHECKPOINTS = {
    "learning": set(),
    "access": set(),
    "synthesis": {"learning", "access"},
    "challenge": {"learning", "access", "synthesis"},
}


def _has_keys(value, keys):
    return isinstance(value, dict) and value.keys() == keys


def _track_checkpoint(rows, track, resources):
    if not isinstance(rows, list) or len(rows) != len(resources):
        return False
    for row in rows:
        if (
            not _has_keys(row, {"resource", "cells"})
            or not isinstance(row["resource"], str)
            or not _has_keys(row["cells"], set(DIMENSIONS[track]))
        ):
            return False
        for cell in row["cells"].values():
            if (
                not _has_keys(cell, {"value", "evidence", "traits"})
                or not isinstance(cell["value"], str)
                or (cell["evidence"] is not None and not isinstance(cell["evidence"], str))
                or not isinstance(cell["traits"], list)
                or not all(isinstance(trait, str) for trait in cell["traits"])
            ):
                return False
    return {row["resource"] for row in rows} == resources


def _synthesis_checkpoint(proposal, resources):
    return (
        _has_keys(proposal, {"recommendation", "scores", "plan"})
        and (proposal["recommendation"] is None or isinstance(proposal["recommendation"], str))
        and _has_keys(proposal["scores"], resources)
        and all(type(score) is int for score in proposal["scores"].values())
        and isinstance(proposal["plan"], list)
        and len(proposal["plan"]) <= len(PLAN)
        and all(
            _has_keys(
                item,
                {
                    "minutes",
                    "resource",
                    "dimension",
                    "prerequisite",
                    "activity",
                    "checkpoint",
                    "evidence",
                },
            )
            and type(item["minutes"]) is int
            and item["minutes"] > 0
            and all(
                isinstance(item[field], str)
                for field in (
                    "resource",
                    "dimension",
                    "prerequisite",
                    "activity",
                    "checkpoint",
                    "evidence",
                )
            )
            for item in proposal["plan"]
        )
    )


def evaluate_assignment(stage, payload):
    """Evaluate only the assigned stage over the frozen U2 bundle and its prior checkpoints."""
    if (
        not isinstance(stage, str)
        or stage not in _ASSIGNMENT_CHECKPOINTS
        or not _has_keys(payload, {"snapshot", "checkpoints"})
        or not _has_keys(payload["checkpoints"], _ASSIGNMENT_CHECKPOINTS[stage])
    ):
        raise ValueError("invalid_u2_assignment")
    snapshot, checkpoints = payload["snapshot"], payload["checkpoints"]
    try:
        frozen = isinstance(snapshot, dict) and encode(snapshot) == encode(fixture_snapshot())
    except (ValueError, TypeError, RecursionError):
        frozen = False
    if not frozen:
        raise ValueError("invalid_u2_assignment")
    if stage in DIMENSIONS:
        return evaluate_track(snapshot, stage)
    resources = {resource["name"] for resource in snapshot["resources"]}
    if not all(_track_checkpoint(checkpoints[track], track, resources) for track in DIMENSIONS):
        raise ValueError("invalid_u2_assignment")
    if stage == "synthesis":
        return synthesize(snapshot, checkpoints)
    proposal = checkpoints["synthesis"]
    if not _synthesis_checkpoint(proposal, resources):
        raise ValueError("invalid_u2_assignment")
    return challenge(snapshot, checkpoints, proposal)
