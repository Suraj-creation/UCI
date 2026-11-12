"""Mail (A12, IP-D40): Amazon SES in ap-south-1, app-owned templates, one
recipient per message. ``RecordingMailer`` serves tests and localhost only.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from email.utils import formataddr
import html
from pathlib import Path
from string import Template
from typing import Protocol

TEMPLATES_DIR = Path(__file__).with_name("templates")
LINK_PATHS = {
    # The token travels in the URL fragment, which browsers never send to the
    # server, so it cannot reach access logs (A12: no tokens or links in logs).
    "invite": "/institution/invite#token=",
    "verify": "/institution/verify#token=",
    "reset": "/institution/reset#token=",
}


class TransientMailError(Exception):
    """Retry later (throttling, network)."""


class PermanentMailError(Exception):
    """Do not retry (rejected message, unverified sender)."""


@dataclass(frozen=True)
class OutgoingMessage:
    to: str
    subject: str
    text: str
    html: str
    from_name: str
    reply_to: str | None = None
    headers: dict[str, str] = field(default_factory=dict)


class Mailer(Protocol):
    def send(self, message: OutgoingMessage) -> str:
        """Send one message; return the provider message id."""
        ...


def render(purpose: str, *, org_name: str, link: str, recipient_name: str = "") -> tuple[str, str, str]:
    """``(subject, text, html)``. Bodies carry only the recipient's own name and
    the institution name, never other learner data (A12)."""
    raw = (TEMPLATES_DIR / f"{purpose}.txt").read_text(encoding="utf-8")
    subject_line, _, body = raw.partition("\n")
    values = {"org_name": org_name, "recipient_name": recipient_name or "there", "link": link}
    subject = Template(subject_line.removeprefix("Subject: ")).substitute(values)
    text = Template(body.strip()).substitute(values)
    escaped = {k: html.escape(v) for k, v in values.items()}
    paragraphs = Template(body.strip()).substitute(escaped).split("\n\n")
    html_body = "".join(
        f'<p><a href="{escaped["link"]}">{escaped["link"]}</a></p>' if p.strip() == escaped["link"]
        else f"<p>{p}</p>"
        for p in paragraphs
    )
    return subject, text, html_body


def link_for(purpose: str, public_base_url: str, raw_token: str) -> str:
    return f"{public_base_url.rstrip('/')}{LINK_PATHS[purpose]}{raw_token}"


class RecordingMailer:
    def __init__(self) -> None:
        self.sent: list[OutgoingMessage] = []
        self.fail_next: Exception | None = None

    def send(self, message: OutgoingMessage) -> str:
        if self.fail_next is not None:
            exc, self.fail_next = self.fail_next, None
            raise exc
        self.sent.append(message)
        return f"recording-{len(self.sent)}"


class FileMailer(RecordingMailer):
    """Localhost and end-to-end tests only (F16): each message is also written to
    ``directory`` as JSON, so a browser test can read an invite link. Enforced by
    settings exactly like ``RecordingMailer``."""

    def __init__(self, directory: str) -> None:
        super().__init__()
        from pathlib import Path

        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)

    def send(self, message: OutgoingMessage) -> str:
        import json

        message_id = super().send(message)
        (self.directory / f"{message_id}.json").write_text(json.dumps(
            {"to": message.to, "subject": message.subject, "text": message.text}), encoding="utf-8")
        return message_id


class SesMailer:
    """SES v2 ``SendEmail``. The sender is AVEN-owned; the institution is the display name."""

    PERMANENT = {"MessageRejected", "MailFromDomainNotVerifiedException", "AccountSuspendedException",
                 "SendingPausedException", "BadRequestException", "NotFoundException"}

    def __init__(self, from_address: str, *, region: str = "ap-south-1", client=None) -> None:
        if client is None:
            import boto3

            client = boto3.client("sesv2", region_name=region)
        self.client = client
        self.from_address = from_address

    def send(self, message: OutgoingMessage) -> str:
        from botocore.exceptions import BotoCoreError, ClientError

        request = {
            "FromEmailAddress": formataddr((message.from_name, self.from_address)),
            "Destination": {"ToAddresses": [message.to]},  # exactly one recipient
            "Content": {
                "Simple": {
                    "Subject": {"Data": message.subject, "Charset": "UTF-8"},
                    "Body": {
                        "Text": {"Data": message.text, "Charset": "UTF-8"},
                        "Html": {"Data": message.html, "Charset": "UTF-8"},
                    },
                }
            },
        }
        if message.reply_to:
            request["ReplyToAddresses"] = [message.reply_to]
        try:
            return self.client.send_email(**request)["MessageId"]
        except ClientError as exc:
            code = exc.response.get("Error", {}).get("Code", "")
            if code in self.PERMANENT:
                raise PermanentMailError(code) from exc
            raise TransientMailError(code or "ClientError") from exc
        except BotoCoreError as exc:
            raise TransientMailError(type(exc).__name__) from exc
