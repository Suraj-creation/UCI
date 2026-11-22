"""Report the existing Study Suggestions metrics from approved aggregate counts."""

from __future__ import annotations

import argparse
from datetime import datetime
import json
from pathlib import Path
import sys
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, model_validator

Count = Annotated[int, Field(ge=0)]
Source = Literal["mastery", "practice"]
Suppression = Literal["quiet", "cap", "duplicate", "stale", "opt_in_off", "access_lost"]


class AggregateModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Tally(AggregateModel):
    count: Count
    sample: Count

    @model_validator(mode="after")
    def validate_count(self) -> Tally:
        if self.count > self.sample:
            raise ValueError("Count exceeds sample")
        return self


class SourceAggregate(AggregateModel):
    suppression: dict[Suppression, Count] | None = None


class ShadowSource(SourceAggregate):
    eligibility: Tally | None = None
    relevance: Tally | None = None
    timing: Tally | None = None

    def summary(self) -> dict:
        return {
            "eligibility": _summarize(self.eligibility),
            "relevance": _summarize(self.relevance),
            "timing": _summarize(self.timing),
            "suppression": self.suppression,
        }


class VisibleSource(SourceAggregate):
    shown: Count | None = None
    accepted: Count | None = None
    completed: Count | None = None
    dismissed: Count | None = None
    interrupted: Count | None = None
    false_interruptions: Count | None = None
    missed_opportunity: Tally | None = None
    study_completion_before: Tally | None = None
    study_completion_after: Tally | None = None
    help_dependence: Tally | None = None
    median_return_seconds: Count | None = None
    returned: Count | None = None
    visible_recall: Tally | None = None
    holdout_recall: Tally | None = None

    @model_validator(mode="after")
    def validate_counts(self) -> VisibleSource:
        for count, sample in (
            (self.accepted, self.shown),
            (self.completed, self.accepted),
            (self.dismissed, self.shown),
            (self.interrupted, self.shown),
            (self.false_interruptions, self.shown),
            (self.returned, self.shown),
        ):
            if count is not None and (sample is None or count > sample):
                raise ValueError("Outcome count requires and cannot exceed its parent count")
        if self.dismissed is not None and self.interrupted is not None:
            if self.dismissed > self.interrupted:
                raise ValueError("Dismissals cannot exceed all interruptions")
        if bool(self.returned) != (self.median_return_seconds is not None):
            raise ValueError("A return median requires a positive sample and vice versa")
        return self

    def summary(self) -> dict:
        return {
            "acceptance": _rate(self.accepted, self.shown),
            "meaningful_completion": _rate(self.completed, self.accepted, minimum=50),
            "dismissal": _rate(self.dismissed, self.shown, maximum=20),
            "interruption": _rate(self.interrupted, self.shown),
            "false_interruption": _rate(self.false_interruptions, self.shown, maximum=10),
            "missed_opportunity": _summarize(self.missed_opportunity),
            "study_completion": {
                "before": _summarize(self.study_completion_before),
                "after": _summarize(self.study_completion_after),
                "difference_pp": _difference(
                    self.study_completion_after, self.study_completion_before
                ),
            },
            "help_dependence": _summarize(self.help_dependence),
            "time_to_return": (
                {"median_seconds": self.median_return_seconds, "sample": self.returned}
                if self.returned is not None
                else None
            ),
            "recall": {
                "visible": _summarize(self.visible_recall),
                "holdout": _summarize(self.holdout_recall),
                "difference_pp": _difference(self.visible_recall, self.holdout_recall),
            },
            "suppression": self.suppression,
        }


class ObservationWindow(AggregateModel):
    version: Annotated[int, Field(ge=1, le=1)]
    origin: Literal["fixture", "pilot_aggregate"]
    window_start: str
    window_end: str

    @model_validator(mode="after")
    def validate_window(self) -> ObservationWindow:
        start = datetime.fromisoformat(self.window_start)
        end = datetime.fromisoformat(self.window_end)
        if start.utcoffset() is None or end.utcoffset() is None or start >= end:
            raise ValueError("The observation window must be timezone-aware and ordered")
        return self


class ShadowAggregate(ObservationWindow):
    phase: Literal["shadow"]
    sources: Annotated[dict[Source, ShadowSource], Field(min_length=1)]


class VisibleAggregate(ObservationWindow):
    phase: Literal["visible"]
    sources: Annotated[dict[Source, VisibleSource], Field(min_length=1)]


AGGREGATE = TypeAdapter(Annotated[ShadowAggregate | VisibleAggregate, Field(discriminator="phase")])


def _rate(
    count: int | None,
    sample: int | None,
    *,
    minimum: int | None = None,
    maximum: int | None = None,
) -> dict | None:
    if count is None or sample is None:
        return None
    result = {
        "count": count,
        "sample": sample,
        "percent": round(100 * count / sample, 2) if sample else None,
    }
    if minimum is not None:
        result.update(
            benchmark_percent=minimum,
            benchmark_direction="at_least",
            meets_benchmark=100 * count >= minimum * sample if sample else None,
        )
    elif maximum is not None:
        result.update(
            benchmark_percent=maximum,
            benchmark_direction="at_most",
            meets_benchmark=100 * count <= maximum * sample if sample else None,
        )
    return result


def _summarize(tally: Tally | None) -> dict | None:
    return _rate(tally.count, tally.sample) if tally is not None else None


def _difference(first: Tally | None, second: Tally | None) -> float | None:
    if first is None or second is None or not first.sample or not second.sample:
        return None
    return round(100 * (first.count / first.sample - second.count / second.sample), 2)


def _unique_keys(pairs: list[tuple[str, object]]) -> dict:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Duplicate keys")
    return result


def build_report(document: str) -> dict:
    """Validate counts and summarize each source within its own observation window."""
    aggregate = AGGREGATE.validate_python(json.loads(document, object_pairs_hook=_unique_keys))
    return {
        **aggregate.model_dump(exclude={"sources"}),
        "sources": {source: counts.summary() for source, counts in aggregate.sources.items()},
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("aggregate", type=Path, help="explicit file containing aggregate counts")
    args = parser.parse_args(argv)
    try:
        report = build_report(args.aggregate.read_text(encoding="utf-8"))
    except OSError:
        print("Could not read the Study Suggestions aggregate file.", file=sys.stderr)
        return 2
    except (ValueError, RecursionError):
        print(
            "Invalid Study Suggestions aggregate. Check the documented format and counts.",
            file=sys.stderr,
        )
        return 2
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
