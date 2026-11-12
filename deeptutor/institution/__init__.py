"""Institutional platform (B2B2C). Loaded only in the ``institutional`` profile (I14).

``startup()`` runs the A2 startup steps:
1. connect to PostgreSQL with the application role;
2. refuse unless the schema is at the Alembic head;
3. refuse unless the deployment tenant exists (the operator CLI creates it);
4. install the fail-closed missing-user policy (I2).
The API layer mounts the institutional routers separately
(``deeptutor.api.institution_setup``).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from sqlalchemy.engine import Engine
from sqlalchemy.exc import OperationalError

from deeptutor.multi_user.missing_user import enable_fail_closed, reset_fallback_counts
from deeptutor.runtime.deployment_profile import DeploymentProfile, current_deployment_profile

from .context import set_deployment_tenant
from .db import configure_engine, make_engine
from .db.migrate import database_revision, head_revision
from .errors import InstitutionStartupError
from .org import OrganizationRepository
from .settings import InstitutionalSettings

_settings: InstitutionalSettings | None = None
_runtime: Runtime | None = None


@dataclass
class Runtime:
    """Process-wide institutional services, built once by ``startup``."""

    settings: InstitutionalSettings
    engine: Engine
    tenant_id: str
    identity: Any
    invites: Any
    mailer: Any


def get_settings() -> InstitutionalSettings:
    if _settings is None:
        raise InstitutionStartupError("institutional profile has not started")
    return _settings


def get_runtime() -> Runtime:
    if _runtime is None:
        raise InstitutionStartupError("institutional profile has not started")
    return _runtime


def _build_mailer(settings: InstitutionalSettings):
    from .mail import FileMailer, RecordingMailer, SesMailer

    if settings.mail.provider == "ses":
        return SesMailer(settings.mail.from_address, region=settings.mail.region)
    if settings.mail.provider == "file":
        return FileMailer(settings.mail.directory)
    return RecordingMailer()


def startup(
    profile: DeploymentProfile | None = None,
    *,
    engine: Engine | None = None,
    mailer: Any = None,
    jobs_conninfo: str | None = None,
    object_store: Any = None,
) -> InstitutionalSettings:
    global _settings, _runtime
    settings = InstitutionalSettings.from_profile(profile or current_deployment_profile())
    jwt_secret = settings.jwt_secret()  # refuse to start without a signing secret
    engine = engine or make_engine(settings.database_url())
    try:
        revision = database_revision(engine)
        if revision != head_revision():
            raise InstitutionStartupError(
                f"schema revision {revision!r} is not the head {head_revision()!r}; "
                "run the migration first"
            )
        with engine.connect() as conn:
            org = OrganizationRepository(conn).get_by_key(settings.tenant_key)
    except OperationalError as exc:
        raise InstitutionStartupError("institutional database is unreachable") from exc
    if org is None:
        raise InstitutionStartupError(
            f"tenant {settings.tenant_key!r} does not exist; create it with "
            "`deeptutor inst org create`"
        )
    from . import jobs
    from .identity import IdentityService
    from .invites import InviteClaims

    configure_engine(engine)
    set_deployment_tenant(org["id"])
    mailer = mailer or _build_mailer(settings)
    job_app = jobs.build_app(
        jobs_conninfo or jobs.conninfo_from_url(engine.url.render_as_string(hide_password=False))
    )
    job_app.open()  # sync pool for deferring jobs from request handlers
    jobs.configure(job_app, mailer=mailer, public_base_url=settings.public_base_url)
    _runtime = Runtime(
        settings=settings,
        engine=engine,
        tenant_id=org["id"],
        identity=IdentityService(engine, org["id"], jwt_secret),
        invites=InviteClaims(engine, org["id"]),
        mailer=mailer,
    )
    from deeptutor.multi_user.access_policy import register_access_policy_resolver

    from . import content
    from .authz.policy import resolve_policy

    content.configure(object_store if object_store is not None else settings.object_store(),
                      settings.resolved_storage_root())
    register_access_policy_resolver(resolve_policy)
    # S7 (sub-draft E): departure exporter, usage counters, conversation store
    # resolver, interrupted-turn recovery.
    from . import departure, usage
    from .conversations import store as conversation_store

    departure.install_exporter()
    usage.ledger(org["id"]).seed(engine, org["id"])
    conversation_store.install(engine, org["id"])
    conversation_store.recover_interrupted_turns(engine, org["id"])
    reset_fallback_counts()
    enable_fail_closed(True)
    _settings = settings
    return settings


def shutdown(*, dispose: bool = True) -> None:
    """Tests only: undo ``startup`` so the process returns to personal behaviour."""
    global _settings, _runtime
    from . import jobs
    from .db import get_engine

    try:
        jobs.get_app().close()
    except RuntimeError:  # never configured
        pass
    if dispose:
        try:
            get_engine().dispose()
        except InstitutionStartupError:
            pass
    from deeptutor.multi_user.access_policy import register_access_policy_resolver

    register_access_policy_resolver(None)
    from . import content

    content.configure(None, None)
    from . import departure, usage
    from .conversations import store as conversation_store

    conversation_store.uninstall()
    departure.EXPORTERS.clear()
    usage.reset()
    configure_engine(None)
    set_deployment_tenant(None)
    jobs.configure(None)
    enable_fail_closed(False)
    _settings = None
    _runtime = None
