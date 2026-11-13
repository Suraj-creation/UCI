"""Process entry points for the controlled local acceptance runner only."""

import argparse
import asyncio
from contextlib import asynccontextmanager
import json
import os
from pathlib import Path
import secrets
import tempfile
import time
from types import SimpleNamespace


def owned_home():
    home = Path(os.environ["DEEPTUTOR_HOME"]).resolve(strict=True)
    if (home.parent != Path(tempfile.gettempdir()).resolve()
            or not home.name.startswith("aven-evaluation-")
            or (home / ".evaluation-owner").read_text() != home.name):
        raise RuntimeError("Expected a new harness-owned evaluation home")
    return home


def bootstrap(home):
    from deeptutor.multi_user.context import user_from_token_payload
    from deeptutor.multi_user.paths import user_context
    from deeptutor.services import auth
    from deeptutor.services.workspace import get_content_workspace_service
    from tests.responsibility.conftest import evaluation_marker

    if not auth.AUTH_ENABLED or auth.POCKETBASE_ENABLED or not auth.is_first_user():
        raise RuntimeError("Expected an empty native authentication store")
    accounts = []
    for name, role in [("bootstrap", "admin"), ("alice", "user"), ("bob", "user")]:
        password = secrets.token_urlsafe(24)
        auth.add_user(name, password, role=role)
        credential = auth.authenticate(name, password)
        if credential is None or credential.role != role:
            raise RuntimeError("Synthetic account did not authenticate with its intended role")
        accounts.append(dict(username=name, password=password, uid=credential.user_id))
        if name == "alice":
            with user_context(user_from_token_payload(credential)):
                catalog = get_content_workspace_service()
                workspaces = [catalog.create_workspace(label)["workspace_id"]
                              for label in ["Tracking", "Separate workspace"]]
    marker = evaluation_marker([account["uid"] for account in accounts])
    path = home / "data/system/aven/evaluation.json"
    path.parent.mkdir(parents=True, exist_ok=False)
    path.write_text(json.dumps(marker), encoding="utf-8")
    with (home / "browser-fixture.json").open("x", encoding="utf-8") as output:
        json.dump(dict(alice=accounts[1], bob=accounts[2], workspaces=workspaces,
                       instance=marker["instance_id"]), output)
    print("Synthetic native accounts and workspaces", marker["synthetic_uids"], workspaces)


def make_app(home):
    import sqlite3
    from fastapi import Depends, FastAPI
    from deeptutor.api.routers import auth, responsibilities, task_board
    from deeptutor.app.container import NativeResponsibilityAccess
    from deeptutor.services.config import load_system_settings
    from deeptutor.services.responsibility.ledger import SQLiteLedger
    from deeptutor.services.responsibility.owner import ResponsibilityOwner
    from deeptutor.services.responsibility.stream import StreamRegistry
    from deeptutor.services.workspace.activity import WorkspaceActivityMiddleware

    system = load_system_settings()
    access = NativeResponsibilityAccess()
    owner = ResponsibilityOwner(
        home, system["responsibility_lifecycle"], native_enabled=access.enabled,
        workers=system["backend_workers"], reload=False, access=access,
    )
    streams = StreamRegistry()
    marker = json.loads((home / "data/system/aven/evaluation.json").read_text())
    # Faults are selected by local test-process files only. The original commit
    # completes before its acknowledgement is lost; lookup really fails in the
    # owner's driver until the test releases it. All routing/auth remains real.
    submit = owner.command_with_metadata
    lookup = SQLiteLedger.command_result
    lost_id = None

    async def submit_with_cut(proof, envelope, reviewed_context=None):
        nonlocal lost_id
        result = await submit(proof, envelope, reviewed_context)
        armed = home / "cut-reply"
        if armed.exists():
            armed.unlink()
            lost_id = str(envelope.command_id)
            print("Injected lost post-commit acknowledgement", lost_id)
            raise ConnectionResetError("evaluation acknowledgement cut")
        return result

    def lookup_with_cut(ledger, actor, command_id):
        if command_id != lost_id or not (home / "cut-lookup").exists():
            return lookup(ledger, actor, command_id)

        # Reject exactly the original receipt SELECT in SQLite itself. The
        # normal scoped lookup, transaction/rollback and HTTP adapter run.
        def deny_receipt_read(action, table, column, database, trigger):
            if action == sqlite3.SQLITE_READ and table == "command_dispositions":
                print("SQLite denied original receipt read", command_id)
                return sqlite3.SQLITE_DENY
            return sqlite3.SQLITE_OK

        ledger._connection.set_authorizer(deny_receipt_read)
        try:
            return lookup(ledger, actor, command_id)
        finally:
            ledger._connection.set_authorizer(None)

    @asynccontextmanager
    async def lifespan(_app):
        try:
            owner.command_with_metadata = submit_with_cut
            SQLiteLedger.command_result = lookup_with_cut
            await owner.start()
            yield
        finally:
            streams.close()
            await owner.close()
            SQLiteLedger.command_result = lookup
            print("Streams and retained-store owner closed", os.getpid())

    app = FastAPI(lifespan=lifespan)
    app.state.application_container = SimpleNamespace(
        responsibility_owner=owner, responsibility_access=access,
    )
    app.state.responsibility_streams = streams
    app.add_middleware(WorkspaceActivityMiddleware)
    app.include_router(auth.router, prefix="/api/auth")
    app.include_router(responsibilities.router)
    app.include_router(task_board.router, prefix="/api/task-board",
                       dependencies=[Depends(auth.require_learning_surface)])

    @app.get("/api/evaluation-instance")
    def instance():
        return {"instance": marker["instance_id"], "pid": os.getpid()}

    async def observed(scope, receive, send):
        # Pass every ASGI message through unchanged. Keep only bounded public
        # error metadata; never capture request bodies, cookies or credentials.
        if scope["type"] != "http" or not scope["path"].startswith("/api/responsibilities/v1/"):
            return await app(scope, receive, send)
        status = 0
        body = bytearray()
        start = time.time()

        async def record(message):
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
            if message["type"] == "http.response.body" and status >= 400:
                body.extend(message.get("body", b"")[:4096 - len(body)])
                if not message.get("more_body"):
                    try:
                        error = json.loads(body).get("error", {})
                    except (ValueError, AttributeError):
                        error = {}
                    print("Canonical refusal", json.dumps(dict(
                        started=start, elapsed_ms=round((time.time() - start) * 1000),
                        pid=os.getpid(), instance=marker["instance_id"], path=scope["path"],
                        status=status, code=error.get("code"), outcome=error.get("outcome"),
                        command_id=error.get("command_id"),
                    )))
            await send(message)

        return await app(scope, receive, record)

    return observed


async def serve(home, port):
    import uvicorn

    (home / "server.pid").write_text(str(os.getpid()))
    shutdown_complete = False
    app = make_app(home)

    async def confirm_lifespan(scope, receive, send):
        if scope["type"] != "lifespan":
            return await app(scope, receive, send)

        async def observe(message):
            nonlocal shutdown_complete
            await send(message)
            if message["type"] == "lifespan.shutdown.complete":
                shutdown_complete = True

        await app(scope, receive, observe)

    server = uvicorn.Server(uvicorn.Config(
        confirm_lifespan, host="127.0.0.1", port=port, lifespan="on", timeout_graceful_shutdown=2,
    ))
    async def stop_when_requested():
        while not (home / "stop-server").exists():
            await asyncio.sleep(.1)
        server.should_exit = True

    watcher = asyncio.create_task(stop_when_requested())
    try:
        await server.serve()
        if not server.started:
            raise RuntimeError("Evaluation backend failed to start")
        if not shutdown_complete or server.lifespan.error_occurred or server.lifespan.shutdown_failed:
            raise RuntimeError("Evaluation backend lifespan shutdown did not complete")
        with (home / "shutdown-complete").open("x") as proof:
            proof.write(str(os.getpid()))
    finally:
        watcher.cancel()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["bootstrap", "serve"])
    parser.add_argument("--port", type=int)
    args = parser.parse_args()
    home = owned_home()
    if args.action == "bootstrap":
        bootstrap(home)
    else:
        asyncio.run(serve(home, args.port))

