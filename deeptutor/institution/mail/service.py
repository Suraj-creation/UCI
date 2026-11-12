"""Send one queued ``outbound_email`` row (the body of the ``mail.send`` job)."""

from __future__ import annotations

import logging

from sqlalchemy.engine import Engine

from deeptutor.institution.audit import AuditRepository
from deeptutor.institution.context import SystemPrincipal, TenantContext
from deeptutor.institution.db import unit_of_work
from deeptutor.institution.identity.pg import EmailTokenRepository, PersonRepository
from deeptutor.institution.identity.security import new_token, now
from deeptutor.institution.org import OrganizationRepository

from . import Mailer, OutgoingMessage, PermanentMailError, link_for, render
from .outbox import OutboundEmailRepository, SuppressionRepository

logger = logging.getLogger(__name__)
MAILER = SystemPrincipal("mailer")


def send_outbound(
    engine: Engine, tenant_id: str, outbound_id: str, *, mailer: Mailer, public_base_url: str
) -> str:
    """Idempotent: only a ``queued`` row is sent. Returns the final status.

    The single-use token is generated here, its hash stored on the invite or
    email token, and the raw value exists only in the message body. A retry
    issues a fresh token, so an unsent token is never valid.
    """
    from deeptutor.institution.invites import InviteRepository

    ctx = TenantContext(tenant_id, MAILER)
    with unit_of_work(engine) as conn:
        outbox = OutboundEmailRepository(conn)
        row = outbox.get_for_update(ctx, outbound_id)
        if row is None or row["status"] != "queued":
            return row["status"] if row else "missing"
        if SuppressionRepository(conn).is_suppressed(row["recipient_email"]):
            outbox.update(ctx, outbound_id, status="suppressed")
            return "suppressed"
        raw, digest = new_token()
        recipient_name = ""
        if row["purpose"] == "notice":
            # Notices carry no token and no details: the learner reads them on
            # their privacy page (E8). Nothing about a transcript is emailed.
            raw = ""
        elif row["related_type"] == "invite":
            invite = InviteRepository(conn).get(ctx, row["related_id"])
            if invite is None or invite["claimed_at"] or invite["revoked_at"] or invite["expires_at"] <= now():
                outbox.update(ctx, outbound_id, status="failed", last_error="invite no longer valid")
                return "failed"
            InviteRepository(conn).set_token(ctx, invite["id"], digest)
        else:
            tokens = EmailTokenRepository(conn)
            token = tokens.get(ctx, row["related_id"])
            if token is None or token["used_at"] or token["expires_at"] <= now():
                outbox.update(ctx, outbound_id, status="failed", last_error="token no longer valid")
                return "failed"
            tokens.set_hash(ctx, token["id"], digest)
            person = PersonRepository(conn).get(token["person_id"])
            recipient_name = (person or {}).get("display_name") or ""
        org = OrganizationRepository(conn).get(ctx)
        settings = org.get("settings") or {}
        reply_to = settings.get("reply_to") if settings.get("reply_to_authorized") else None
        subject, text, html_body = render(
            row["purpose"],
            org_name=org["display_name"],
            link=link_for(row["purpose"], public_base_url, raw) if raw else
            f"{public_base_url.rstrip('/')}/institution/privacy",
            recipient_name=recipient_name,
        )
        message = OutgoingMessage(
            to=row["recipient_email"], subject=subject, text=text, html=html_body,
            from_name=f"{org['display_name']} on AVEN", reply_to=reply_to,
        )
    # The token hash is committed before sending: a crash after send still
    # leaves a claimable invite, and a crash before send leaves nothing usable.
    try:
        provider_id = mailer.send(message)
    except PermanentMailError as exc:
        with unit_of_work(engine) as conn:
            OutboundEmailRepository(conn).update(ctx, outbound_id, status="failed", last_error=str(exc)[:200])
        logger.warning("mail %s failed permanently: %s", outbound_id, exc)
        return "failed"
    except Exception as exc:
        with unit_of_work(engine) as conn:
            OutboundEmailRepository(conn).update(ctx, outbound_id, last_error=type(exc).__name__)
        raise  # transient: the job retries
    with unit_of_work(engine) as conn:
        OutboundEmailRepository(conn).update(
            ctx, outbound_id, status="sent", ses_message_id=provider_id, last_error=None
        )
        AuditRepository(conn).record(
            ctx, "mail.sent", target_type="outbound_email", target_id=outbound_id,
            detail={"purpose": row["purpose"], "related_type": row["related_type"]},
        )
    return "sent"
