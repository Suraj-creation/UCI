"""``deeptutor inst ...``: operator commands for the institutional profile (A8, B4).

Run on the deployment host inside an IAM-gated SSM session. Every command
imports ``deeptutor.institution`` lazily, so personal CLI users never load it.

Operator session: ``eval "$(deeptutor inst login --email you@example.org)"``
exports ``AVEN_OPERATOR_TOKEN`` (30 minutes) into the shell process only; it is
never written to disk.
"""

from __future__ import annotations

import os

import typer

TOKEN_ENV = "AVEN_OPERATOR_TOKEN"
MIGRATE_URL_ENV = "AVEN_MIGRATE_DATABASE_URL"


def _settings():
    from deeptutor.institution.settings import InstitutionalSettings
    from deeptutor.runtime.deployment_profile import current_deployment_profile

    return InstitutionalSettings.from_profile(current_deployment_profile())


def _app_engine():
    from deeptutor.institution.db import make_engine

    return make_engine(_settings().database_url())


def _migrate_url() -> str:
    url = os.environ.get(MIGRATE_URL_ENV, "")
    if not url:
        raise typer.BadParameter(f"{MIGRATE_URL_ENV} must hold the aven_migrate database URL")
    return url.replace("postgresql://", "postgresql+psycopg://", 1)


def _operator(engine):
    from deeptutor.institution.operator import authenticate_operator

    return authenticate_operator(engine, os.environ.get(TOKEN_ENV, ""), secret=_settings().jwt_secret())


def _check_tenant(tenant: str) -> None:
    if tenant != _settings().tenant_key:
        raise typer.BadParameter("--tenant must equal this deployment's tenant_key")


def _fail(exc: Exception) -> None:
    typer.secho(f"error: {getattr(exc, 'message', exc)}", fg=typer.colors.RED, err=True)
    raise typer.Exit(code=1)


def register(app: typer.Typer) -> None:
    db_app = typer.Typer(help="Database schema.")
    operator_app = typer.Typer(help="Operator accounts.")
    org_app = typer.Typer(help="Organisation lifecycle.")
    invite_app = typer.Typer(help="Invitations.")
    mail_app = typer.Typer(help="Outbound mail.")
    app.add_typer(db_app, name="db")
    app.add_typer(operator_app, name="operator")
    app.add_typer(org_app, name="org")
    app.add_typer(invite_app, name="invite")
    app.add_typer(mail_app, name="mail")

    @db_app.command("upgrade")
    def db_upgrade() -> None:
        """Migrate the schema to head as aven_migrate (forward-only)."""
        from deeptutor.institution.db.migrate import upgrade

        upgrade(_migrate_url())
        typer.echo("schema at head")

    @operator_app.command("create")
    def operator_create(
        email: str = typer.Option(...),
        name: str = typer.Option(..., "--name"),
    ) -> None:
        """Bootstrap an operator (runs as aven_migrate; no existing operator needed)."""
        from deeptutor.institution.db import make_engine
        from deeptutor.institution.operator import create_operator

        password = typer.prompt("Password", hide_input=True, confirmation_prompt=True)
        engine = make_engine(_migrate_url())
        try:
            created = create_operator(
                engine, email=email, display_name=name, password=password, key=_settings().operator_key()
            )
        except Exception as exc:  # surfaced, not swallowed
            _fail(exc)
        finally:
            engine.dispose()
        typer.echo(f"operator {created.operator_id} created")
        typer.echo("Enrol this in an authenticator app now; it is not shown again:", err=True)
        typer.echo(created.provisioning_uri, err=True)

    @app.command("login")
    def login(email: str = typer.Option(...)) -> None:
        """Print `export AVEN_OPERATOR_TOKEN=...` for eval in this shell."""
        from deeptutor.institution.operator import operator_login

        password = typer.prompt("Password", hide_input=True, err=True)
        code = typer.prompt("TOTP code", err=True)
        settings = _settings()
        engine = _app_engine()
        try:
            token = operator_login(
                engine, email=email, password=password, code=code,
                key=settings.operator_key(), secret=settings.jwt_secret(),
            )
        except Exception as exc:
            _fail(exc)
        finally:
            engine.dispose()
        typer.echo(f"export {TOKEN_ENV}={token}")

    @org_app.command("create")
    def org_create(
        tenant: str = typer.Option(..., help="Organisation key; must equal deployment tenant_key"),
        name: str = typer.Option(..., "--name"),
        category: str = typer.Option(...),
        country: str = typer.Option("IN"),
        region: str = typer.Option(None),
        legal_name: str = typer.Option(None),
    ) -> None:
        """Create the deployment's organisation (idempotent; CUJ 1)."""
        from deeptutor.institution.db import unit_of_work
        from deeptutor.institution.org import create_organization

        _check_tenant(tenant)
        engine = _app_engine()
        try:
            principal = _operator(engine)
            with unit_of_work(engine) as conn:
                tenant_id, created = create_organization(
                    conn, principal, key=tenant, display_name=name, category=category,
                    country=country, region=region, legal_name=legal_name,
                )
        except Exception as exc:
            _fail(exc)
        finally:
            engine.dispose()
        typer.echo(f"organisation {tenant_id} {'created' if created else 'already exists (no change)'}")

    @invite_app.command("owner")
    def invite_owner(
        tenant: str = typer.Option(...),
        email: str = typer.Option(...),
    ) -> None:
        """Invite the organisation owner (operator-only privilege; CUJ 1)."""
        from deeptutor.institution import shutdown, startup
        from deeptutor.institution.context import TenantContext
        from deeptutor.institution.db import unit_of_work
        from deeptutor.institution.invites import create_invite
        from deeptutor.institution.jobs import dispatch_mail

        _check_tenant(tenant)
        try:
            startup()
            from deeptutor.institution import get_runtime

            runtime = get_runtime()
            principal = _operator(runtime.engine)
            with unit_of_work(runtime.engine) as conn:
                invite_id, outbound_id = create_invite(
                    conn, TenantContext(runtime.tenant_id, principal), email=email, role_key="owner"
                )
            failed = dispatch_mail([outbound_id])
        except Exception as exc:
            _fail(exc)
        finally:
            shutdown()
        typer.echo(f"invite {invite_id} created" + (" (mail not queued; run `inst mail resend-queued`)" if failed else ""))

    @mail_app.command("resend-queued")
    def resend_queued(tenant: str = typer.Option(...)) -> None:
        """Re-dispatch outbound mail rows still `queued` (after an enqueue failure)."""
        import sqlalchemy as sa

        from deeptutor.institution import get_runtime, shutdown, startup
        from deeptutor.institution.db import tables
        from deeptutor.institution.jobs import dispatch_mail

        _check_tenant(tenant)
        try:
            startup()
            runtime = get_runtime()
            _operator(runtime.engine)
            t = tables.outbound_email
            with runtime.engine.connect() as conn:
                ids = [r[0] for r in conn.execute(
                    sa.select(t.c.id).where(t.c.tenant_id == runtime.tenant_id, t.c.status == "queued")
                )]
            failed = dispatch_mail(ids)
        except Exception as exc:
            _fail(exc)
        finally:
            shutdown()
        typer.echo(f"dispatched {len(ids) - len(failed)} of {len(ids)}")

    departures_app = typer.Typer(help="Departure exports (CUJ 9).")
    app.add_typer(departures_app, name="departures")

    @departures_app.command("resend")
    def departures_resend(tenant: str = typer.Option(...)) -> None:
        """Re-dispatch departure exports still `pending` or `failed` (metadata only)."""
        from deeptutor.institution import get_runtime, shutdown, startup
        from deeptutor.institution.departure import pending_departures
        from deeptutor.institution.jobs import dispatch_departures

        _check_tenant(tenant)
        try:
            startup()
            runtime = get_runtime()
            _operator(runtime.engine)
            ids = pending_departures(runtime.engine, runtime.tenant_id)
            failed = dispatch_departures(ids)
        except Exception as exc:
            _fail(exc)
        finally:
            shutdown()
        typer.echo(f"dispatched {len(ids) - len(failed)} of {len(ids)}")

    def _release_ctx():
        from deeptutor.institution import get_runtime, startup
        from deeptutor.institution.context import TenantContext

        startup()
        runtime = get_runtime()
        return runtime, TenantContext(runtime.tenant_id, _operator(runtime.engine))

    def _load_config(path: str) -> dict:
        import yaml

        with open(path, encoding="utf-8") as handle:
            return yaml.safe_load(handle)

    def _show_errors(exc) -> None:
        for detail in getattr(exc, "details", None) or []:
            typer.echo(f"  [{detail.get('code')}] op#{detail.get('operation_index')} "
                       f"{detail.get('key') or ''}: {detail.get('message')}", err=True)

    @app.command("plan")
    def plan_cmd(config: str = typer.Option(..., "--config"), out: str = typer.Option(None, "--out")) -> None:
        """Validate and show the diff for an organisation config. Writes nothing."""
        import json

        from deeptutor.institution import config as release_flow
        from deeptutor.institution import shutdown

        try:
            runtime, ctx = _release_ctx()
            result = release_flow.plan(runtime.engine, ctx, _load_config(config))
        except Exception as exc:
            _show_errors(exc)
            _fail(exc)
        finally:
            shutdown()
        typer.echo(result.text())
        if out:
            with open(out, "w", encoding="utf-8") as handle:
                json.dump(result.as_json(), handle, indent=2)

    @app.command("submit")
    def submit_cmd(config: str = typer.Option(..., "--config")) -> None:
        """Store a release awaiting owner/admin approval in the Institution UI."""
        from deeptutor.institution import config as release_flow
        from deeptutor.institution import shutdown

        try:
            runtime, ctx = _release_ctx()
            release_id, result = release_flow.submit(runtime.engine, ctx, _load_config(config))
        except Exception as exc:
            _show_errors(exc)
            _fail(exc)
        finally:
            shutdown()
        typer.echo(result.text())
        typer.echo(f"release {release_id} submitted; awaiting approval")

    @app.command("apply")
    def apply_cmd(release_id: str) -> None:
        """Apply an approved release (one transaction; refuses a stale plan)."""
        from deeptutor.institution import config as release_flow
        from deeptutor.institution import shutdown

        try:
            runtime, ctx = _release_ctx()
            status = release_flow.apply(runtime.engine, ctx, release_id)
        except Exception as exc:
            _show_errors(exc)
            _fail(exc)
        finally:
            shutdown()
        typer.echo(f"release {release_id}: {status}")

    @app.command("resume")
    def resume_cmd(release_id: str) -> None:
        """Retry failed provisioning items of a degraded release."""
        from deeptutor.institution import config as release_flow
        from deeptutor.institution import shutdown

        try:
            runtime, ctx = _release_ctx()
            status = release_flow.resume(runtime.engine, ctx, release_id)
        except Exception as exc:
            _fail(exc)
        finally:
            shutdown()
        typer.echo(f"release {release_id}: {status}")

    content_app = typer.Typer(help="Institutional content objects.")
    app.add_typer(content_app, name="content")

    @content_app.command("upload")
    def content_upload(
        tenant: str = typer.Option(...),
        file: str = typer.Option(..., "--file"),
        media_type: str = typer.Option(..., "--media-type"),
    ) -> None:
        """Store a file in the tenant object store; prints the object_key and
        content_hash to use in an add_resource_version operation."""
        from pathlib import Path

        from deeptutor.institution import content, shutdown
        from deeptutor.institution.audit import AuditRepository
        from deeptutor.institution.db import unit_of_work

        _check_tenant(tenant)
        try:
            runtime, ctx = _release_ctx()
            info = content.get_store().put(runtime.tenant_id, Path(file).read_bytes(), media_type)
            with unit_of_work(runtime.engine) as conn:
                AuditRepository(conn).record(ctx, "content.upload", target_type="object", target_id=info.key,
                                             detail={"byte_size": info.byte_size, "media_type": media_type})
        except Exception as exc:
            _fail(exc)
        finally:
            shutdown()
        typer.echo(f"object_key: {info.key}\ncontent_hash: {info.sha256}\nbyte_size: {info.byte_size}")

    @app.command("worker")
    def worker() -> None:
        """Run the job worker (one process; context-restoring tasks)."""
        import asyncio
        import sys

        from deeptutor.institution import startup
        from deeptutor.institution.jobs import get_app

        if sys.platform == "win32":
            asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
        startup()

        async def run() -> None:
            async with get_app().open_async():
                await get_app().run_worker_async()

        asyncio.run(run())
