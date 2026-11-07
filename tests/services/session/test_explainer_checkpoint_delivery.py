"""I4 delivery receipts are bounded optional restoration evidence, never mastery."""

from pydantic import ValidationError
import pytest

from deeptutor.services.session.learning_experience import LearningExperienceCheckpoint


def checkpoint():
    return {
        "v": 1,
        "revision": 1,
        "mode": "quiet",
        "experience_id": "experience",
        "batch": {
            "sessionId": "home",
            "messageId": "message",
            "turnId": "turn",
            "contentRevision": "batch",
            "unitContract": "lu1",
            "displayedUnitIds": ["unit"],
        },
        "return_unit": None,
        "units": [
            {
                "target": {
                    "kind": "home_unit",
                    "key": "unit",
                    "revision": "a" * 64,
                    "source": {
                        "sessionId": "home",
                        "messageId": "message",
                        "unitId": "unit",
                        "revision": "a" * 64,
                    },
                },
                "state": "completed",
                "narration": {
                    "id": "narration",
                    "revision": "b" * 64,
                    "targetRevision": "a" * 64,
                    "deliveryRole": "full",
                    "scriptDigest": "b" * 64,
                    "complete": True,
                },
            }
        ],
    }


def receipt():
    return {
        "v": 1,
        "narration_revision": "b" * 64,
        "target_revision": "a" * 64,
        "raw_script_sha256": "b" * 64,
        "raw_script_chars": 20,
        "prepared_script_sha256": "c" * 64,
        "prepared_script_chars": 20,
        "preparation_policy": "spoken_prose_v1",
        "preparation_version": 1,
        "effective_budget": 3000,
        "coverage": "whole",
        "truncated": False,
        "audio_sha256": "d" * 64,
        "media_type": "audio/wav",
    }


def test_legacy_narration_roundtrip_does_not_manufacture_or_add_null_receipts():
    value = checkpoint()
    assert LearningExperienceCheckpoint.model_validate(value).model_dump() == value


def test_optional_whole_delivery_roundtrip_requires_exact_speech_identity():
    value = checkpoint()
    narration = value["units"][0]["narration"]
    narration.update(
        speechReceipt=receipt(),
        wholeDelivery={
            "attemptId": "attempt",
            "coverage": "whole",
            "startedFromZero": True,
            "naturalEnd": True,
            "unskipped": True,
        },
    )
    assert LearningExperienceCheckpoint.model_validate(value).model_dump() == value
    narration["speechReceipt"]["target_revision"] = "e" * 64
    with pytest.raises(ValidationError):
        LearningExperienceCheckpoint.model_validate(value)


@pytest.mark.parametrize(
    "change", [{"naturalEnd": False}, {"unskipped": 1}, {"coverage": "partial"}, {"attemptId": ""}]
)
def test_invalid_or_receiptless_delivery_cannot_claim_complete(change):
    value = checkpoint()
    value["units"][0]["narration"].update(
        speechReceipt=receipt(),
        wholeDelivery={
            "attemptId": "attempt",
            "coverage": "whole",
            "startedFromZero": True,
            "naturalEnd": True,
            "unskipped": True,
            **change,
        },
    )
    with pytest.raises(ValidationError):
        LearningExperienceCheckpoint.model_validate(value)


def test_delivery_without_receipt_is_not_completion_evidence():
    value = checkpoint()
    value["units"][0]["narration"]["wholeDelivery"] = {
        "attemptId": "attempt",
        "coverage": "whole",
        "startedFromZero": True,
        "naturalEnd": True,
        "unskipped": True,
    }
    with pytest.raises(ValidationError):
        LearningExperienceCheckpoint.model_validate(value)
