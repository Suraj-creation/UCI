"""``POST /api/inst/mail/events``: SES events via SNS (A12). No cookie; the SNS
signature and topic are verified before the body is trusted."""

from __future__ import annotations

import json

from fastapi import APIRouter, Request, Response

from deeptutor.institution import get_runtime
from deeptutor.institution.mail import sns

router = APIRouter()

#: Replaced in tests with a fetcher that serves a test certificate.
fetch_aws = sns.fetch_aws


@router.post("/mail/events", status_code=204)
async def mail_events(request: Request) -> Response:
    raw = await request.body()
    if len(raw) > 256 * 1024:
        raise sns.SnsSignatureInvalid("Message too large.")
    try:
        message = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise sns.SnsSignatureInvalid("Malformed message.") from exc
    if not isinstance(message, dict):
        raise sns.SnsSignatureInvalid("Malformed message.")
    runtime = get_runtime()
    import asyncio

    await asyncio.to_thread(
        sns.handle, runtime.engine, message,
        expected_topic_arn=runtime.settings.mail.sns_topic_arn, fetch=fetch_aws,
    )
    return Response(status_code=204)
