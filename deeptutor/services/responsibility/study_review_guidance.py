"""Private guided-practice progression over an immutable saved review."""

from dataclasses import dataclass
import json
from typing import Literal

from .study_review_errors import StudyReviewConflict, StudyReviewNotFound

GuidanceAction = Literal[
    "help", "reveal", "answer", "advance", "check", "rate", "self_assess", "remind"
]
GuidancePhase = Literal[
    "question", "comparison", "scheduled", "due", "submitted", "checked", "finished"
]
Binding = Literal["private", "practice"]
ANSWER_LIMIT = 3_000
CHECK_DELAY_SECONDS = 12 * 60 * 60
_CHECK_DELAY_SECONDS = CHECK_DELAY_SECONDS


@dataclass(frozen=True)
class GuidedQuestions:
    practice: list[dict[str, str]]
    check: dict[str, str] | None
    hint: str | None

    @classmethod
    def from_result(cls, result: dict, binding: Binding = "private"):
        return cls.for_binding(result, binding)

    @classmethod
    def for_binding(cls, result: dict, binding: Binding):
        """Split a saved review. A practice binding checks the native entry, not a question."""
        if binding not in ("private", "practice"):
            raise ValueError("Unknown guidance binding")
        questions = result.get("questions")
        if not isinstance(questions, list) or not 1 <= len(questions) <= 5:
            raise StudyReviewNotFound()
        if any(
            not isinstance(question, dict)
            or not all(
                isinstance(question.get(key), str) and question[key].strip()
                for key in ("question", "answer")
            )
            for question in questions
        ):
            raise StudyReviewNotFound()
        example = result.get("worked_example")
        hint = example.get("text") if isinstance(example, dict) else None
        hint = hint if isinstance(hint, str) and hint.strip() else None
        if binding == "practice":
            return cls(questions[:3], None, hint)
        return cls(
            questions[:1] if len(questions) == 1 else questions[:-1][:3],
            questions[-1],
            hint,
        )


@dataclass
class GuidedPractice:
    version: int
    phase: GuidancePhase
    position: int
    responses: list[dict]
    due_at: float | None
    check_answer: str | None
    last_command: str
    updated_at: float
    binding: Binding = "private"
    submitted_at: float | None = None
    self_assessment: str | None = None
    remind: bool = False
    window: dict | None = None

    @classmethod
    def from_row(cls, row, total: int, binding: Binding = "private"):
        """`binding` is the prospective one, used only while no row exists."""
        if row is None:
            return cls(
                0,
                "question",
                1,
                [
                    {"answer": None, "used_help": False, "hint_requested": False}
                    for _ in range(total)
                ],
                None,
                None,
                "",
                0,
                binding,
            )
        return cls(
            row["version"],
            row["phase"],
            row["position"],
            json.loads(row["responses"]),
            row["due_at"],
            row["check_answer"],
            row["last_command"],
            row["updated_at"],
            row["binding"],
            row["submitted_at"],
            row["self_assessment"],
            bool(row["remind"]),
            json.loads(row["window_json"]) if row["window_json"] else None,
        )

    def visible_phase(self, now: float) -> GuidancePhase:
        return visible_phase(self.phase, self.due_at, now)

    def projection(
        self,
        questions: GuidedQuestions,
        now: float,
        *,
        outcome: dict | None = None,
        notice: dict | None = None,
    ) -> dict:
        """The learner view. A practice-bound check is the native entry: the router supplies
        its question, options and reference, so none is returned here."""
        phase = self.visible_phase(now)
        response = self.responses[self.position - 1]
        practicing = phase in {"question", "comparison"}
        if practicing:
            card = questions.practice[self.position - 1]
        else:
            card = questions.check if phase in {"due", "checked"} else None
        if phase == "comparison":
            answer = response["answer"]
        else:
            answer = self.check_answer if phase in {"submitted", "checked"} else None
        return {
            "version": self.version,
            "phase": phase,
            "position": self.position,
            "total": len(questions.practice),
            "used_help": response["used_help"] if practicing else False,
            "question": card["question"] if card else None,
            "hint": questions.hint if practicing and response["hint_requested"] else None,
            "answer": answer,
            "reference": card["answer"] if card and phase in {"comparison", "checked"} else None,
            "due_at": self.due_at,
            "answered": sum(item["answer"] is not None for item in self.responses),
            "assisted": sum(item["used_help"] for item in self.responses),
            "binding": self.binding,
            "outcome": outcome,
            "needs_rating": self.binding == "practice" and phase == "submitted" and outcome is None,
            "notice": notice,
            "remind": self.remind,
            "window": self.window,
            "scheduled_at": self.due_at - _CHECK_DELAY_SECONDS if self.due_at is not None else None,
            "submitted_at": self.submitted_at,
            "self_assessment": self.self_assessment,
        }

    def apply(
        self,
        action: GuidanceAction,
        answer: str | None,
        *,
        now: float,
        schedule_until: float,
        self_assessment: str | None = None,
        remind: bool | None = None,
        window: dict | None = None,
        notices_visible: bool = False,
    ) -> None:
        """Actions that need no outcome link (FIRST_SLICE.md section 6.1.1)."""
        phase = self.visible_phase(now)
        if action == "check" and phase == "due":
            self.check_answer, self.submitted_at = answer, now
            self.phase = "checked" if self.binding == "private" else "submitted"
        elif action == "advance" and self.phase == "comparison":
            if self.position < len(self.responses):
                self.position += 1
                self.phase = "question"
            elif now + _CHECK_DELAY_SECONDS < schedule_until:
                if remind and not notices_visible:
                    raise StudyReviewConflict("Reminders are not enabled")
                if remind and window is None:
                    raise ValueError("A reminder needs its hours")
                self.due_at = now + _CHECK_DELAY_SECONDS
                self.phase = "scheduled"
                self.window = window
                self.remind = bool(remind)
            else:
                self.phase = "finished"
        elif action == "self_assess" and (
            self.binding == "private" and self.phase == "checked" and self.self_assessment is None
        ):
            self.self_assessment = self_assessment
        elif action == "remind" and self.phase == "scheduled":
            if remind and not self.remind and notices_visible:
                if window is None:
                    raise ValueError("A reminder needs its hours")
                self.remind, self.window = True, window
            elif remind is False and self.remind:
                self.remind = False
            else:
                raise StudyReviewConflict("Guided review action is unavailable")
        elif action in {"help", "answer", "reveal"} and self.phase == "question":
            response = self.responses[self.position - 1]
            if action in {"help", "reveal"}:
                response["used_help"] = True
                response["hint_requested"] |= action == "help"
            if action != "help":
                response["answer"] = answer
                self.phase = "comparison"
        else:
            raise StudyReviewConflict("Guided review action is unavailable")


def visible_phase(phase: GuidancePhase, due_at: float | None, now: float) -> GuidancePhase:
    return "due" if phase == "scheduled" and due_at is not None and due_at <= now else phase
