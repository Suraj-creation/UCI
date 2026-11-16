"""Process entry points for the controlled local acceptance runner only."""

import argparse
import asyncio
from contextlib import asynccontextmanager
import json
import os
from pathlib import Path
import secrets
import tempfile
import threading
import time
from types import SimpleNamespace

MODES = ("responsibility", "companion")
# Test-only companion fixture identity. The reply is produced by a deterministic
# engine leaf, never by a model; no provider is configured or reachable.
COMPANION_PAIR = dict(profile_id="companion-eval", model_id="deterministic-v1")
COMPANION_REPLY = "Deterministic evaluation reply. A test-only engine produced this text, not a model."
# Slice 2 handoff fixture: the two registered synthetic planner workers.
HANDOFF_WORKERS = ("w_alpha", "w_beta")
# Slice 3 accounting fixture (design §12, DESIGN DECISION 24): alice and bob share one payer,
# carol has her own; the bootstrap admin is allowlisted but belongs to no payer.
ACCOUNTING_PAYERS = (("p_shared", ("alice", "bob")), ("p_solo", ("carol",)))


def owned_home():
    home = Path(os.environ["DEEPTUTOR_HOME"]).resolve(strict=True)
    if (home.parent != Path(tempfile.gettempdir()).resolve()
            or not home.name.startswith("aven-evaluation-")
            or (home / ".evaluation-owner").read_text() != home.name):
        raise RuntimeError("Expected a new harness-owned evaluation home")
    return home


def bootstrap(home, mode="responsibility", listener_port=None, accounting=False):
    from deeptutor.multi_user.context import user_from_token_payload
    from deeptutor.multi_user.paths import user_context
    from deeptutor.services import auth
    from deeptutor.services.workspace import get_content_workspace_service
    from tests.responsibility.conftest import evaluation_marker

    if not auth.AUTH_ENABLED or auth.POCKETBASE_ENABLED or not auth.is_first_user():
        raise RuntimeError("Expected an empty native authentication store")
    accounts = []
    names = [("bootstrap", "admin"), ("alice", "user"), ("bob", "user")]
    if accounting:
        # Created with the others, before the marker: allowlisted, fingerprint fixed at creation.
        names.append(("carol", "user"))
    for name, role in names:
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
    if listener_port is not None:
        write_handoff_registration(home, marker, listener_port)
    fixture = dict(alice=accounts[1], bob=accounts[2], workspaces=workspaces,
                   instance=marker["instance_id"])
    if accounting:
        fixture["carol"] = accounts[3]
        # The allowlisted account with no payer (admin role): its work is refused `payer_unresolved`.
        fixture["no_payer"] = accounts[0]
        write_accounting_file(home, marker, {account["username"]: account["uid"] for account in accounts})
    if mode == "companion":
        fixture["companion"] = seed_companion(accounts[1]["uid"])
    with (home / "browser-fixture.json").open("x", encoding="utf-8") as output:
        json.dump(fixture, output)
    print("Synthetic native accounts and workspaces", marker["synthetic_uids"], workspaces)


def private_file(path, value):
    """Create a new 0600 file holding JSON; never replaces an existing file."""
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, "w", encoding="utf-8") as output:
        json.dump(value, output)
    os.chmod(path, 0o600)


def write_handoff_registration(home, marker, listener_port):
    """The operator act: registration (0600 in a 0700 directory) before the owner starts.

    The harness-only handoff-fixture.json repeats the worker ids, secrets and
    port for launching workers; it is never given to the browser.
    """
    from deeptutor.services.responsibility.config import registration_path
    from tests.responsibility.conftest import handoff_registration

    registration = handoff_registration(marker, int(listener_port), HANDOFF_WORKERS)
    path = registration_path(home)
    path.parent.mkdir(mode=0o700, exist_ok=False)
    os.chmod(path.parent, 0o700)
    private_file(path, registration)
    private_file(home / "handoff-fixture.json", dict(
        listener_port=registration["listener_port"],
        workers={worker["worker_id"]: worker["secret"] for worker in registration["workers"]},
    ))
    print("Wrote handoff registration for", list(HANDOFF_WORKERS), "port", listener_port)


def write_accounting_file(home, marker, uids):
    """The operator act for a level 3 store: accounting.json (0600 in a 0700 directory).

    Written before the owner's first start, with the accepted evaluation numbers
    (conftest ACCOUNTING_PARENT / ACCOUNTING_ATTEMPT) and the fixture payers.
    """
    from deeptutor.services.responsibility.config import accounting_path, registration_path
    from tests.responsibility.conftest import accounting_file, accounting_payer

    registration = json.loads(registration_path(home).read_text(encoding="utf-8"))
    payers = [accounting_payer(payer_id, *(uids[name] for name in members))
              for payer_id, members in ACCOUNTING_PAYERS]
    path = accounting_path(home)
    path.parent.mkdir(mode=0o700, exist_ok=False)
    os.chmod(path.parent, 0o700)
    private_file(path, accounting_file(marker, registration, payers))
    print("Wrote accounting file with payers", [payer_id for payer_id, _ in ACCOUNTING_PAYERS])


def seed_companion(alice_uid):
    """One local LLM pair and its exact grant for Alice, through the native services.

    STT and TTS stay unset. Bob and the bootstrap admin receive no assignment.
    """
    from deeptutor.multi_user.grants import save_grant
    from deeptutor.multi_user.paths import get_admin_path_service
    from deeptutor.services.config.model_catalog import ModelCatalogService

    service = ModelCatalogService.get_instance(get_admin_path_service().get_settings_file("model_catalog"))
    saved = service.save({"services": {"llm": {
        "active_profile_id": COMPANION_PAIR["profile_id"],
        "active_model_id": COMPANION_PAIR["model_id"],
        "profiles": [{
            "id": COMPANION_PAIR["profile_id"], "name": "Evaluation profile", "binding": "lmstudio",
            "base_url": "http://127.0.0.1:9/v1",
            "models": [{"id": COMPANION_PAIR["model_id"], "name": "Deterministic model",
                        "model": "deterministic-evaluation-model"}],
        }],
    }}})
    for kind in ("stt", "tts"):
        if saved["services"][kind]["profiles"]:
            raise RuntimeError("Speech services must stay unset in the companion fixture")
    save_grant(alice_uid, {"models": {"llm": [dict(
        profile_id=COMPANION_PAIR["profile_id"], model_ids=[COMPANION_PAIR["model_id"]])]}})
    print("Seeded the local companion model pair and Alice's exact grant")
    return dict(COMPANION_PAIR, reply=COMPANION_REPLY, model_name="Deterministic model",
                profile_name="Evaluation profile")


class CompanionObservations:
    """Counts only. Never retains message text, credentials or request bodies."""

    def __init__(self):
        self.lock = threading.Lock()
        self.outbound = []
        self.engine_turns = 0
        self.patches_restored = None

    def snapshot(self):
        with self.lock:
            return dict(outbound_attempts=len(self.outbound), outbound=list(self.outbound[:20]),
                        engine_turns=self.engine_turns, patches_restored=self.patches_restored)


def deny_outbound(observations):
    """Refuse and count every non-loopback connection attempt of this process."""
    import ipaddress
    import sys

    local_names = {None, "", "localhost", "localhost.localdomain"}

    def loopback(host):
        if isinstance(host, bytes):
            host = host.decode("ascii", "replace")
        if host in local_names:
            return True
        try:
            return ipaddress.ip_address(str(host).split("%", 1)[0]).is_loopback
        except ValueError:
            return False

    def hook(event, args):
        if event in ("socket.connect", "socket.sendto"):
            address = args[1]
            host = address[0] if isinstance(address, tuple) and address else None
            unix = not isinstance(address, tuple)
        elif event in ("socket.getaddrinfo", "socket.gethostbyname"):
            host, unix = args[0], False
        else:
            return
        if unix or loopback(host):
            return
        with observations.lock:
            observations.outbound.append(f"{event} {str(host)[:80]}")
        raise PermissionError("Outbound connection denied by the evaluation fixture")

    sys.addaudithook(hook)


class HandoffObservations(CompanionObservations):
    """Counts and lifecycle labels only; never bodies, secrets or credentials."""

    def __init__(self):
        super().__init__()
        self.process_actions = []
        self.lifecycle = []
        self.faults = []
        self.listener = None

    def note(self, kind, value):
        with self.lock:
            getattr(self, kind).append(value)

    def snapshot(self):
        with self.lock:
            return dict(outbound_attempts=len(self.outbound), outbound=list(self.outbound[:20]),
                        process_actions=len(self.process_actions),
                        process=list(self.process_actions[:20]), lifecycle=list(self.lifecycle),
                        faults=list(self.faults), listener=self.listener)


def count_process_actions(observations):
    """Count (never deny) every process creation by the owner process."""
    import sys

    events = {"subprocess.Popen", "os.system", "os.exec", "os.posix_spawn", "os.spawn",
              "os.fork", "os.forkpty", "os.startfile"}

    def hook(event, args):
        if event in events:
            with observations.lock:
                observations.process_actions.append(event)

    sys.addaudithook(hook)


def fault_listener_class(home, observations):
    """The real worker listener with file-armed reply faults after the owner returned.

    `hold-after-worker-commit-<op>`: the command committed; write
    `worker-commit-reached`, then never reply (the harness SIGKILLs this group).
    `cut-worker-reply` (holding an operation name): send the signed headers,
    then tear the connection down before the body; with `<op> silent`, send
    nothing until the worker drops the connection. Both are lost replies.
    """
    from deeptutor.api.responsibility_worker_listener import WorkerListenerApp

    class FaultListenerApp(WorkerListenerApp):
        async def __call__(self, scope, receive, send):
            if scope["type"] != "http":
                return
            captured = bytearray()

            async def capture():
                message = await receive()
                if message.get("type") == "http.request":
                    captured.extend(message.get("body", b"")[:131072])
                return message

            status, body, signature = await self._handle(scope, capture)
            operation = scope.get("path", "").rsplit("/", 1)[-1]
            try:
                command_id = json.loads(bytes(captured)).get("command_id")
            except (ValueError, AttributeError):
                command_id = None
            headers = [
                (b"content-type", b"application/json"),
                (b"cache-control", b"no-store"),
                (b"content-length", str(len(body)).encode()),
            ]
            if signature is not None:
                headers.append((b"x-aven-signature", signature.encode()))
            evidence = dict(operation=operation, command_id=command_id, status=status)
            try:
                reply = json.loads(body)
            except ValueError:
                reply = {}
            # A receipt (applied or rejected) means the command committed.
            committed = bool(command_id) and "error" not in reply and reply.get("command_id") == command_id
            hold = home / ("hold-after-worker-commit-" + operation)
            if committed and hold.exists():
                hold.unlink()
                observations.note("faults", "hold-after-worker-commit-" + operation)
                (home / "worker-commit-reached").write_text(json.dumps(evidence))
                print("Worker command committed; holding its reply", json.dumps(evidence), flush=True)
                await asyncio.Event().wait()
            cut = home / "cut-worker-reply"
            armed = cut.read_text().split() if cut.exists() else []
            if committed and armed[:1] == [operation]:
                cut.unlink()
                observations.note("faults", "cut-worker-reply")
                silent = armed[1:] == ["silent"]
                (home / "worker-reply-cut").write_text(json.dumps(dict(evidence, silent=silent)))
                print("Injected lost worker reply", json.dumps(evidence), flush=True)
                if silent:
                    # Never reply: wait until the worker gives up on this connection.
                    while (await receive()).get("type") != "http.disconnect":
                        pass
                    return
                await send({"type": "http.response.start", "status": status, "headers": headers})
                raise ConnectionResetError("evaluation worker reply cut")
            await send({"type": "http.response.start", "status": status, "headers": headers})
            await send({"type": "http.response.body", "body": body})

    return FaultListenerApp


class CompanionEngine:
    """Test-only TurnEngine leaf: one deterministic CONTENT, then DONE."""

    def __init__(self, observations):
        self.observations = observations

    async def execute(self, context):
        from deeptutor.core.stream import StreamEvent, StreamEventType

        with self.observations.lock:
            self.observations.engine_turns += 1
        yield StreamEvent(type=StreamEventType.CONTENT, content=COMPANION_REPLY, source="chat",
                          metadata={"call_kind": "llm_final_response"})
        yield StreamEvent(type=StreamEventType.DONE, source="chat")


class CompanionPatches:
    """Scoped test-only patches disabling auxiliary title and history-model work."""

    def __enter__(self):
        from deeptutor.services.session import context_builder
        from deeptutor.services.session.turns.title_service import SessionTitleService

        class Builder:
            def __init__(self, *args, **kwargs):
                pass

            async def build(self, **kwargs):
                return SimpleNamespace(conversation_history=[], conversation_summary="",
                                       context_text="", token_count=0, budget=0)

        async def no_title(self, **kwargs):
            return None

        self.saved = (SessionTitleService, SessionTitleService.__dict__["_maybe_generate_session_title"],
                      context_builder, context_builder.ContextBuilder)
        SessionTitleService._maybe_generate_session_title = no_title
        context_builder.ContextBuilder = Builder
        return self

    saved = None
    restored = None

    def __exit__(self, *exc):
        if self.saved is None:  # never entered: nothing was patched
            self.restored = True
            return
        title_service, title, module, builder = self.saved
        title_service._maybe_generate_session_title = title
        module.ContextBuilder = builder
        self.restored = (title_service.__dict__["_maybe_generate_session_title"] is title
                         and module.ContextBuilder is builder)


def make_app(home, mode="responsibility", observations=None, handoff=False):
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

    container = SimpleNamespace(responsibility_owner=owner, responsibility_access=access)
    registry = None
    if handoff:
        worker_methods = {name: getattr(SQLiteLedger, name)
                          for name in ("worker_execute", "worker_renew_check")}
        from deeptutor.api import responsibility_worker_listener
        from deeptutor.services.responsibility.access import AccessError

        account = access.current_account

        def current_account(account_id, workspace_id, *, write):
            # A transient native read failure, before any canonical transaction.
            if (home / "account-read-unavailable").exists():
                observations.note("faults", "account-read-unavailable")
                raise AccessError("native_source_unavailable")
            return account(account_id, workspace_id, write=write)

        access.current_account = current_account

        def slowed(method):
            def run(ledger, *args, **kwargs):
                slow = home / "slow-worker-transaction"
                if slow.exists():
                    # Holds the owner thread (and G) like a worker job at its budget.
                    time.sleep(int(slow.read_text() or "200") / 1000)
                return method(ledger, *args, **kwargs)
            return run

    if mode == "companion":
        from deeptutor.app.container import RuntimeRegistry, StoreProvider, set_application_container
        from deeptutor.app.service import TurnApplicationService
        from deeptutor.runtime.coordination import MemoryCoordinator

        coordinator = MemoryCoordinator()
        registry = RuntimeRegistry(coordinator, "companion-eval", turn_engine=CompanionEngine(observations))
        container.turns = TurnApplicationService(StoreProvider(), registry, coordinator)
        container.coordinator = coordinator

    @asynccontextmanager
    async def lifespan(_app):
        patches = CompanionPatches() if mode == "companion" else None
        listener = None
        try:
            owner.command_with_metadata = submit_with_cut
            SQLiteLedger.command_result = lookup_with_cut
            if patches:
                patches.__enter__()
                set_application_container(container)
            if handoff:
                for name, method in worker_methods.items():
                    setattr(SQLiteLedger, name, slowed(method))
            await owner.start()
            if handoff and owner.handoff_enabled:
                # Same order as deeptutor/api/main.py: after the owner, before serving.
                original = responsibility_worker_listener.WorkerListenerApp
                responsibility_worker_listener.WorkerListenerApp = fault_listener_class(home, observations)
                try:
                    listener = await responsibility_worker_listener.start_worker_listener(
                        owner, owner.handoff_binding())
                finally:
                    responsibility_worker_listener.WorkerListenerApp = original
                observations.listener = list(listener.address)
                observations.note("lifecycle", "listener_started")
                print("Handoff listener bound", json.dumps(list(listener.address)), flush=True)
                if owner.accounting_enabled:
                    print("Accounting store (level 3) bound", flush=True)
            yield
        finally:
            if listener is not None:
                # As in main.py: the listener closes first, then streams, then the owner.
                await listener.close()
                observations.note("lifecycle", "listener_closed")
            streams.close()
            closed = False
            try:
                await owner.close()
                closed = True
                if handoff:
                    observations.note("lifecycle", "owner_closed")
            finally:
                SQLiteLedger.command_result = lookup
                if handoff:
                    for name, method in worker_methods.items():
                        setattr(SQLiteLedger, name, method)
                    summary = home / "handoff-fixture-summary.json"
                    summary.write_text(json.dumps(observations.snapshot()), encoding="utf-8")
                if registry:
                    # Restore the patches and write the summary even if a close below raises.
                    try:
                        # Every owned turn runtime drains before the process may report shutdown.
                        await registry.close(drain_timeout_seconds=5.0)
                        await container.coordinator.close()
                    finally:
                        set_application_container(None)
                        patches.__exit__(None, None, None)
                        observations.patches_restored = patches.restored
                        summary = home / "companion-fixture-summary.json"
                        summary.write_text(json.dumps(observations.snapshot()), encoding="utf-8")
                if closed:  # as before: reported only when the owner really closed
                    print("Streams and retained-store owner closed", os.getpid())

    app = FastAPI(lifespan=lifespan)
    app.state.application_container = container
    app.state.responsibility_streams = streams
    app.add_middleware(WorkspaceActivityMiddleware)
    app.include_router(auth.router, prefix="/api/auth")
    app.include_router(responsibilities.router)
    app.include_router(task_board.router, prefix="/api/task-board",
                       dependencies=[Depends(auth.require_learning_surface)])

    if mode == "companion":
        from deeptutor.api.routers import sessions, settings, unified_ws, voice, workspace

        # The real routers on their native prefixes and learning-surface dependency.
        guarded = [Depends(auth.require_learning_surface)]
        app.include_router(settings.public_router, prefix="/api/settings")
        app.include_router(settings.router, prefix="/api/settings", dependencies=guarded)
        app.include_router(workspace.settings_router, prefix="/api/settings/workspace", dependencies=guarded)
        app.include_router(sessions.router, prefix="/api/sessions", dependencies=guarded)
        app.include_router(voice.router, prefix="/api/voice", dependencies=guarded)
        app.include_router(unified_ws.router)

        @app.get("/api/evaluation-companion")
        def companion_state():
            return observations.snapshot()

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


async def serve(home, port, mode="responsibility", handoff=False):
    import uvicorn

    (home / "server.pid").write_text(str(os.getpid()))
    shutdown_complete = False
    observations = None
    if mode == "companion":
        observations = CompanionObservations()
        deny_outbound(observations)
    elif handoff:
        # As the companion fixture: refuse and count outbound connections; also
        # count any process creation (a computer action) by the owner process.
        observations = HandoffObservations()
        deny_outbound(observations)
        count_process_actions(observations)
    # The default fixture is built exactly as before.
    if mode == "companion":
        app = make_app(home, mode, observations)
    elif handoff:
        app = make_app(home, observations=observations, handoff=True)
    else:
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
    parser.add_argument("--mode", choices=MODES, default="responsibility")
    # Slice 2: a version 2 store (registration before the first start) and its listener.
    parser.add_argument("--handoff", action="store_true")
    parser.add_argument("--listener-port", type=int)
    # Slice 3: a level 3 store (registration and accounting file before the first start).
    parser.add_argument("--accounting", action="store_true")
    args = parser.parse_args()
    if args.handoff and args.mode != "responsibility":
        parser.error("--handoff applies to the responsibility mode")
    if args.listener_port is not None and not (args.handoff and args.action == "bootstrap"):
        parser.error("--listener-port applies to bootstrap --handoff")
    if args.handoff and args.action == "bootstrap" and args.listener_port is None:
        parser.error("bootstrap --handoff requires --listener-port")
    if args.accounting and not (args.handoff and args.action == "bootstrap"):
        parser.error("--accounting applies to bootstrap --handoff")
    home = owned_home()
    if args.action == "bootstrap":
        if args.accounting:
            bootstrap(home, args.mode, args.listener_port, accounting=True)
        elif args.handoff:
            bootstrap(home, args.mode, args.listener_port)
        else:
            bootstrap(home, args.mode)
    elif args.handoff:
        asyncio.run(serve(home, args.port, args.mode, handoff=True))
    else:
        asyncio.run(serve(home, args.port, args.mode))

