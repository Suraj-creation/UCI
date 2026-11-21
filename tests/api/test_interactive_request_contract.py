"""An Interactive wire identity is distinct from permission to activate capture."""

from pydantic import ValidationError
import pytest

from deeptutor.api.contracts.turn_protocol import StartTurnCommand
from deeptutor.core.turn_request import TurnRequest


def test_interactive_request_keeps_its_mode_and_final_submission_identity():
    payload = {
        "content": "Why does B follow A?",
        "client_submission_id": "final-question",
        "explanation_intent": {"experience_id": "experience", "intent_id": "question", "epoch": 4},
        "learning_mode": "interactive",
    }
    request = TurnRequest.model_validate(payload)
    assert request.to_payload()["learning_mode"] == "interactive"
    command = StartTurnCommand.model_validate(
        {**payload, "type": "start_turn", "protocol_version": "2.0"}
    )
    assert command.to_payload()["learning_mode"] == "interactive"
    assert command.to_payload()["client_submission_id"] == "final-question"


def test_unknown_modes_and_incomplete_final_question_identity_remain_rejected():
    with pytest.raises(ValidationError):
        TurnRequest.model_validate({"content": "question", "learning_mode": "speech_tutor"})
    with pytest.raises(ValidationError):
        TurnRequest.model_validate(
            {
                "content": "question",
                "learning_mode": "interactive",
                "explanation_intent": {
                    "experience_id": "experience",
                    "intent_id": "onset",
                    "epoch": 1,
                },
            }
        )
