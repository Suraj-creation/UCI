"""SES bounce/complaint/delivery events via SNS (A12).

Every message's signature is verified against the AWS signing certificate
before anything is read from it, and its ``TopicArn`` must equal the
configured topic.
"""

from __future__ import annotations

import base64
from collections.abc import Callable
import json
import logging
import re
from typing import Any
from urllib.parse import urlparse

from cryptography import x509
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding
from sqlalchemy.engine import Engine

from deeptutor.institution.audit import AuditRepository
from deeptutor.institution.context import SystemPrincipal, TenantContext
from deeptutor.institution.db import unit_of_work
from deeptutor.institution.errors import InstitutionError

from .outbox import OutboundEmailRepository, SuppressionRepository

logger = logging.getLogger(__name__)
SNS_HOST = re.compile(r"^sns\.[a-z0-9-]+\.amazonaws\.com$")
SNS_SYSTEM = SystemPrincipal("sns")

_NOTIFICATION_KEYS = ("Message", "MessageId", "Subject", "Timestamp", "TopicArn", "Type")
_SUBSCRIPTION_KEYS = ("Message", "MessageId", "SubscribeURL", "Timestamp", "Token", "TopicArn", "Type")


class SnsSignatureInvalid(InstitutionError):
    status, code = 403, "sns.signature_invalid"


def _aws_url(url: str) -> bool:
    parsed = urlparse(url or "")
    return parsed.scheme == "https" and bool(SNS_HOST.match(parsed.hostname or ""))


def canonical_string(message: dict[str, Any]) -> bytes:
    keys = _NOTIFICATION_KEYS if message.get("Type") == "Notification" else _SUBSCRIPTION_KEYS
    parts: list[str] = []
    for key in keys:
        if key == "Subject" and key not in message:
            continue
        parts += [key, str(message[key])]
    return ("\n".join(parts) + "\n").encode()


def verify(message: dict[str, Any], *, expected_topic_arn: str, fetch: Callable[[str], bytes]) -> None:
    if not expected_topic_arn or message.get("TopicArn") != expected_topic_arn:
        raise SnsSignatureInvalid("Unexpected topic.")
    if message.get("Type") not in {"Notification", "SubscriptionConfirmation", "UnsubscribeConfirmation"}:
        raise SnsSignatureInvalid("Unsupported message type.")
    cert_url = message.get("SigningCertURL", "")
    if not _aws_url(cert_url) or not urlparse(cert_url).path.endswith(".pem"):
        raise SnsSignatureInvalid("Untrusted signing certificate URL.")
    algorithm = {"1": hashes.SHA1(), "2": hashes.SHA256()}.get(str(message.get("SignatureVersion")))
    if algorithm is None:
        raise SnsSignatureInvalid("Unsupported signature version.")
    try:
        certificate = x509.load_pem_x509_certificate(fetch(cert_url))
        certificate.public_key().verify(
            base64.b64decode(message.get("Signature", "")),
            canonical_string(message),
            padding.PKCS1v15(),
            algorithm,
        )
    except (InvalidSignature, ValueError, KeyError) as exc:
        raise SnsSignatureInvalid("Signature check failed.") from exc


_cert_cache: dict[str, bytes] = {}


def fetch_aws(url: str) -> bytes:
    """Fetch an AWS SNS URL (signing certificate or subscribe URL); host checked first."""
    if not _aws_url(url):
        raise SnsSignatureInvalid("Untrusted URL.")
    if url in _cert_cache:
        return _cert_cache[url]
    import urllib.request

    with urllib.request.urlopen(url, timeout=10) as response:  # noqa: S310 - host validated above
        body = response.read()
    if url.endswith(".pem"):
        _cert_cache[url] = body
    return body


def handle(
    engine: Engine,
    message: dict[str, Any],
    *,
    expected_topic_arn: str,
    fetch: Callable[[str], bytes] = fetch_aws,
) -> str:
    verify(message, expected_topic_arn=expected_topic_arn, fetch=fetch)
    kind = message["Type"]
    if kind == "SubscriptionConfirmation":
        fetch(message["SubscribeURL"])  # confirms the subscription; host validated in fetch
        return "subscribed"
    if kind == "UnsubscribeConfirmation":
        return "ignored"
    return _apply_ses_event(engine, json.loads(message["Message"]))


def _apply_ses_event(engine: Engine, event: dict[str, Any]) -> str:
    kind = event.get("eventType") or event.get("notificationType") or ""
    provider_id = (event.get("mail") or {}).get("messageId", "")
    with unit_of_work(engine) as conn:
        outbox = OutboundEmailRepository(conn)
        row = outbox.find_by_provider_id(provider_id) if provider_id else None
        if row is None:
            logger.info("SES event %s for unknown message", kind)
            return "unknown"
        ctx = TenantContext(row["tenant_id"], SNS_SYSTEM)
        suppress = SuppressionRepository(conn)
        if kind == "Bounce":
            permanent = (event.get("bounce") or {}).get("bounceType") == "Permanent"
            if not permanent:
                return "transient_bounce"
            suppress.suppress(row["recipient_email"], "hard_bounce")
            status = "bounced"
        elif kind == "Complaint":
            suppress.suppress(row["recipient_email"], "complaint")
            status = "complained"
        elif kind == "Delivery":
            status = "delivered"
        else:
            return "ignored"
        outbox.update(ctx, row["id"], status=status)
        AuditRepository(conn).record(
            ctx, f"mail.{status}", target_type=row["related_type"], target_id=row["related_id"],
            detail={"outbound_email_id": row["id"]},
        )
        return status
