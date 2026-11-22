"""Private guided-practice progression over an immutable saved review."""

from dataclasses import dataclass
import json
from typing import Literal

from .study_review_errors import StudyReviewConflict, StudyReviewNotFound

GuidanceAction = Literal["help", "reveal", "answer", "advance", "check"]
GuidancePhase = Literal["question", "comparison", "scheduled", "due", "checked", "finished"]
ANSWER_LIMIT = 3_000
_CHECK_DELAY_SECONDS = 12 * 60 * 60


@dataclass(frozen=True)
class GuidedQuestions:
    practice: list[dict[str, str]]
    check: dict[str, str]
    hint: str | None

    @classmethod
    def from_result(cls, result: dict):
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
        return cls(
            questions[:1] if len(questions) == 1 else questions[:-1][:3],
            questions[-1],
            hint if isinstance(hint, str) and hint.strip() else None,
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

    @classmethod
    def from_row(cls, row, total: int):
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
        )

    def visible_phase(self, now: float) -> GuidancePhase:
        return visible_phase(self.phase, self.due_at, now)

    def projection(self, questions: GuidedQuestions, now: float) -> dict:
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
            answer = self.check_answer if phase == "checked" else None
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
        }

    def apply(
        self,
        action: GuidanceAction,
        answer: str | None,
        *,
        now: float,
        schedule_until: float,
    ) -> None:
        if action == "check" and self.visible_phase(now) == "due":
            self.check_answer, self.phase = answer, "checked"
        elif action == "advance" and self.phase == "comparison":
            if self.position < len(self.responses):
                self.position += 1
                self.phase = "question"
            elif now + _CHECK_DELAY_SECONDS < schedule_until:
                self.due_at = now + _CHECK_DELAY_SECONDS
                self.phase = "scheduled"
            else:
                self.phase = "finished"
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
