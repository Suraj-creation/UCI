"""Mail (A12, A11 item 8): one recipient, SES request shape, SNS signature
checks, bounce -> suppression -> 'undeliverable', and no tokens in logs."""

from __future__ import annotations

import base64
from datetime import UTC, datetime, timedelta
import json
import logging

import boto3
from botocore.stub import Stubber
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from cryptography.x509.oid import NameOID
import pytest

from deeptutor.institution.context import OperatorPrincipal, TenantContext
from deeptutor.institution.db import unit_of_work
from deeptutor.institution.invites import create_invite, invite_status
from deeptutor.institution.mail import (
    OutgoingMessage,
    PermanentMailError,
    SesMailer,
    TransientMailError,
    render,
    sns,
)
from deeptutor.institution.mail.outbox import SuppressionRepository
from deeptutor.institution.mail.service import send_outbound

from .conftest import PUBLIC_URL, TOPIC_ARN, deliver

pytestmark = pytest.mark.pg_integration
OP = OperatorPrincipal("op-1", "cli-1")
CERT_URL = "https://sns.ap-south-1.amazonaws.com/SimpleNotificationService-test.pem"


# ------------------------------------------------------------------- SES shape


def _message(**overrides) -> OutgoingMessage:
    base = dict(to="a@example.org", subject="s", text="t", html="<p>t</p>", from_name="Fintech School on AVEN")
    base.update(overrides)
    return OutgoingMessage(**base)


def test_ses_request_has_one_recipient_display_name_and_reply_to() -> None:
    client = boto3.client("sesv2", region_name="ap-south-1", aws_access_key_id="x", aws_secret_access_key="y")
    expected = {
        "FromEmailAddress": "Fintech School on AVEN <no-reply@notify.aven.example>",
        "Destination": {"ToAddresses": ["a@example.org"]},
        "ReplyToAddresses": ["help@fintech.example"],
        "Content": {"Simple": {
            "Subject": {"Data": "s", "Charset": "UTF-8"},
            "Body": {"Text": {"Data": "t", "Charset": "UTF-8"}, "Html": {"Data": "<p>t</p>", "Charset": "UTF-8"}},
        }},
    }
    with Stubber(client) as stub:
        stub.add_response("send_email", {"MessageId": "ses-1"}, expected)
        mailer = SesMailer("no-reply@notify.aven.example", client=client)
        assert mailer.send(_message(reply_to="help@fintech.example")) == "ses-1"
        stub.add_client_error("send_email", service_error_code="MessageRejected")
        with pytest.raises(PermanentMailError):
            mailer.send(_message())
        stub.add_client_error("send_email", service_error_code="TooManyRequestsException")
        with pytest.raises(TransientMailError):
            mailer.send(_message())


def test_templates_escape_html_and_carry_no_other_data() -> None:
    subject, text, html_body = render("invite", org_name="<Fintech>", link="https://x/y#token=abc")
    assert "&lt;Fintech&gt;" in html_body and "<Fintech>" in text
    assert subject == "You're invited to <Fintech> on AVEN"


# ------------------------------------------------------------- outbound flow


def _queue_invite(runtime, email="z@example.org"):
    with unit_of_work(runtime.engine) as conn:
        return create_invite(conn, TenantContext(runtime.tenant_id, OP), email=email, role_key="learner")


def test_send_is_idempotent_and_suppression_is_honoured(inst_runtime) -> None:
    _, outbound = _queue_invite(inst_runtime)
    deliver(inst_runtime, [outbound])
    again = send_outbound(inst_runtime.engine, inst_runtime.tenant_id, outbound,
                          mailer=inst_runtime.mailer, public_base_url=PUBLIC_URL)
    assert again == "sent" and len(inst_runtime.mailer.sent) == 1
    _, second = _queue_invite(inst_runtime, "later@example.org")
    with unit_of_work(inst_runtime.engine) as conn:
        SuppressionRepository(conn).suppress("later@example.org", "manual")
    assert send_outbound(inst_runtime.engine, inst_runtime.tenant_id, second,
                         mailer=inst_runtime.mailer, public_base_url=PUBLIC_URL) == "suppressed"
    assert len(inst_runtime.mailer.sent) == 1


def test_reply_to_only_when_authorized(inst_runtime) -> None:
    from deeptutor.institution.org import OrganizationRepository

    ctx = TenantContext(inst_runtime.tenant_id, OP)
    with unit_of_work(inst_runtime.engine) as conn:
        OrganizationRepository(conn).update_settings(ctx, {"reply_to": "help@a.example"})
    deliver(inst_runtime, [_queue_invite(inst_runtime, "r1@example.org")[1]])
    assert inst_runtime.mailer.sent[-1].reply_to is None
    with unit_of_work(inst_runtime.engine) as conn:
        OrganizationRepository(conn).update_settings(ctx, {"reply_to_authorized": True})
    deliver(inst_runtime, [_queue_invite(inst_runtime, "r2@example.org")[1]])
    assert inst_runtime.mailer.sent[-1].reply_to == "help@a.example"


# ----------------------------------------------------------------------- SNS


@pytest.fixture(scope="module")
def signer():
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "sns.amazonaws.com")])
    cert = (
        x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(datetime.now(UTC) - timedelta(days=1))
        .not_valid_after(datetime.now(UTC) + timedelta(days=1))
        .sign(key, hashes.SHA256())
    )
    pem = cert.public_bytes(serialization.Encoding.PEM)

    def sign(message: dict) -> dict:
        signed = {**message, "SignatureVersion": "2", "SigningCertURL": CERT_URL}
        signature = key.sign(sns.canonical_string(signed), padding.PKCS1v15(), hashes.SHA256())
        signed["Signature"] = base64.b64encode(signature).decode()
        return signed

    return sign, (lambda url: pem)


def _notification(event: dict) -> dict:
    return {
        "Type": "Notification", "MessageId": "m-1", "TopicArn": TOPIC_ARN,
        "Message": json.dumps(event), "Timestamp": "2026-11-08T00:00:00.000Z",
    }


def test_hard_bounce_suppresses_address_and_marks_invite_undeliverable(inst_runtime, signer) -> None:
    sign, fetch = signer
    invite_id, outbound = _queue_invite(inst_runtime, "bounce@example.org")
    deliver(inst_runtime, [outbound])
    provider_id = "recording-1"
    event = {"eventType": "Bounce", "bounce": {"bounceType": "Permanent"}, "mail": {"messageId": provider_id}}
    status = sns.handle(inst_runtime.engine, sign(_notification(event)), expected_topic_arn=TOPIC_ARN, fetch=fetch)
    assert status == "bounced"
    ctx = TenantContext(inst_runtime.tenant_id, OP)
    with inst_runtime.engine.connect() as conn:
        assert SuppressionRepository(conn).is_suppressed("bounce@example.org")
        assert invite_status(conn, ctx, invite_id)["delivery"] == "undeliverable"
    from deeptutor.institution.errors import Conflict

    with pytest.raises(Conflict):  # repeat invitation to a suppressed address is blocked
        _queue_invite(inst_runtime, "bounce@example.org")


@pytest.mark.parametrize(
    "tamper",
    [
        lambda m: {**m, "Message": m["Message"].replace("Complaint", "Delivery")},  # body altered
        lambda m: {**m, "TopicArn": "arn:aws:sns:ap-south-1:999:other"},  # wrong topic
        lambda m: {**m, "SigningCertURL": "https://evil.example/cert.pem"},  # untrusted cert host
        lambda m: {**m, "SigningCertURL": "http://sns.ap-south-1.amazonaws.com/x.pem"},  # not https
        lambda m: {**m, "Signature": base64.b64encode(b"garbage").decode()},
    ],
)
def test_bad_sns_messages_are_rejected(inst_runtime, signer, tamper) -> None:
    sign, fetch = signer
    event = {"eventType": "Complaint", "mail": {"messageId": "x"}}
    with pytest.raises(sns.SnsSignatureInvalid):
        sns.handle(inst_runtime.engine, tamper(sign(_notification(event))), expected_topic_arn=TOPIC_ARN, fetch=fetch)


def test_no_tokens_or_links_in_logs(inst_runtime, signer, caplog) -> None:
    """Log-scan (A12): run reset, invite and claim flows; logs hold no secrets."""
    from .test_identity import make_person

    caplog.set_level(logging.DEBUG)
    make_person(inst_runtime, email="logscan@example.org")
    tokens = deliver(inst_runtime, inst_runtime.identity.request_reset("logscan@example.org", ip="9.9.9.9"))
    tokens += deliver(inst_runtime, [_queue_invite(inst_runtime, "logscan2@example.org")[1]])
    inst_runtime.invites.claim(tokens[-1], ip="9.9.9.9", password="a long enough password")
    text = caplog.text
    for token in tokens:
        assert token not in text
    assert "#token=" not in text and "a long enough password" not in text
