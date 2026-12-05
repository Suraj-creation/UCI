"""Process entry points for the controlled local acceptance runner only."""

import argparse
import asyncio
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from hashlib import sha256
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
COMPANION_REPLY = (
    "Deterministic evaluation reply. A test-only engine produced this text, not a model."
)
COMPANION_LOGOUT_READS = frozenset(
    {"/api/settings/workspace/resources", "/api/sessions/capabilities"}
)
STUDY_REVIEW_PROMPT = "What are the inputs and outputs of photosynthesis?"
STUDY_REVIEW_REPLY = (
    "Photosynthesis uses light energy to turn carbon dioxide and water into glucose and oxygen."
)
# Research connection browser fixture. The reply has two lesson sections and a closing "Next:"
# line, so Step by step and Quiet have units to show and narrate. The queries are the exact
# normalized text each mode sends to the fixture arXiv client; the client answers only these.
RESEARCH_REPLY = (
    "On a real road network the travel time of a road changes with the time of day, so the cost "
    "of reaching a junction depends on when you arrive.\n\n"
    "A textbook graph gives every edge one fixed weight, so one shortest path can be computed "
    "once and reused.\n\n"
    "Next: how live traffic updates change the estimate."
)
RESEARCH_MODES = ("chat", "lesson", "quiet", "interactive")
RESEARCH_PROMPTS = dict(
    chat="Why does a road network with changing travel times behave differently from a textbook graph?",
    lesson="Teach me step by step why changing travel times make route planning harder.",
    quiet="Explain quietly how live traffic changes a shortest route.",
    interactive="Walk me through why predicted traffic and live traffic need different handling.",
)
RESEARCH_QUERIES = dict(
    chat="time dependent A* potentials road routing",
    lesson="time dependent route planning with predicted and live traffic",
    quiet="A* potentials with live traffic updates",
    interactive="predicted and live traffic shortest paths on road networks",
)
RESEARCH_GOAL = "Explain how the time of arrival changes the distance estimate."
# The ready scenarios read the real record; the lesson query ends partial with one checked claim
# and one rejected irrelevant claim (research_connection_fixture.DRAFTS / VERDICTS).
RESEARCH_SCENARIOS = dict(
    chat="ready", lesson="two_claims_one_supported", quiet="ready", interactive="ready"
)
RESEARCH_EXPECTED = dict(chat="ready", lesson="partial", quiet="ready", interactive="ready")
RESEARCH_RELEASE = "research-connection-release"
# Slice 2 handoff fixture: the two registered synthetic planner workers.
HANDOFF_WORKERS = ("w_alpha", "w_beta")
U2_WORKERS = {"w_u2-" + stage: stage for stage in ("learning", "access", "synthesis", "challenge")}
OCCURRENCE_CLOCK = "occurrence-clock"
GUIDED_REVIEW_CLOCK = "guided-review-clock-advanced"
# Slice 3 accounting fixture (design §12, DESIGN DECISION 24): alice and bob share one payer,
# carol has her own; the bootstrap admin is allowlisted but belongs to no payer.
ACCOUNTING_PAYERS = (("p_shared", ("alice", "bob")), ("p_solo", ("carol",)))


def owned_home():
    home = Path(os.environ["DEEPTUTOR_HOME"]).resolve(strict=True)
    if (
        home.parent != Path(tempfile.gettempdir()).resolve()
        or not home.name.startswith("aven-evaluation-")
        or (home / ".evaluation-owner").read_text() != home.name
    ):
        raise RuntimeError("Expected a new harness-owned evaluation home")
    return home


def bootstrap(
    home,
    mode="responsibility",
    listener_port=None,
    accounting=False,
    effects=False,
    u2=False,
    *,
    n6=False,
    n7=False,
    n8=False,
    study_review=False,
    learning_offers=False,
    offer_review=False,
    history_search=False,
    native_check=False,
    native_check_layout=False,
    classroom=False,
    research_connection=False,
):
    from deeptutor.multi_user.context import user_from_token_payload
    from deeptutor.multi_user.paths import user_context
    from deeptutor.services import auth
    from deeptutor.services.workspace import get_content_workspace_service
    from tests.responsibility.conftest import evaluation_marker

    if not auth.AUTH_ENABLED or auth.POCKETBASE_ENABLED or not auth.is_first_user():
        raise RuntimeError("Expected an empty native authentication store")
    accounts = []
    names = [("bootstrap", "admin"), ("alice", "user"), ("bob", "user")]
    if classroom:
        if not (effects and accounting and listener_port):
            raise ValueError("Classroom preview requires the synthetic effects fixture")
        names[1:] = [("alice", "teacher"), ("bob", "student")]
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
        if name == "bob" and classroom:
            bob_user = user_from_token_payload(credential)
        if name == "alice":
            alice_user = user_from_token_payload(credential)
            with user_context(alice_user):
                catalog = get_content_workspace_service()
                workspaces = [
                    catalog.create_workspace(label)["workspace_id"]
                    for label in ["Tracking", "Separate workspace"]
                ]
    marker = evaluation_marker([account["uid"] for account in accounts])
    path = home / "data/system/aven/evaluation.json"
    path.parent.mkdir(parents=True, exist_ok=False)
    path.write_text(json.dumps(marker), encoding="utf-8")
    if listener_port is not None:
        write_handoff_registration(home, marker, listener_port, u2=u2)
    fixture = dict(
        alice=accounts[1], bob=accounts[2], workspaces=workspaces, instance=marker["instance_id"]
    )
    if accounting:
        fixture["carol"] = accounts[3]
        # The allowlisted account with no payer (admin role): its work is refused `payer_unresolved`.
        fixture["no_payer"] = accounts[0]
        write_accounting_file(
            home,
            marker,
            {account["username"]: account["uid"] for account in accounts},
            u2=u2,
            n6=n6,
        )
    if effects:
        binding = write_effects_file(
            home, marker, classroom_account=alice_user.id if classroom else None
        )
        if classroom:
            from tests.responsibility.classroom_preview import seed_classroom

            fixture["classroom"] = seed_classroom(home, alice_user, bob_user)
        if u2:
            u2_binding = write_u2_file(home, marker, binding)
            if n6:
                occurrence = write_occurrence_file(home, marker, u2_binding)
                if n7:
                    write_memory_file(home, marker, occurrence)
                if n8:
                    write_computer_file(
                        home,
                        marker,
                        Path(os.environ["N8_TEST_CHROMIUM"]),
                        session_control=os.environ.get("N8_TEST_SESSION_CONTROL") == "1",
                    )
    if mode == "companion":
        fixture["companion"] = seed_companion(accounts[1]["uid"])
    if study_review or offer_review or research_connection:
        start = datetime.now(UTC)
        duration = timedelta(days=2) if offer_review else timedelta(hours=2)
        private_file(
            home / "data/system/aven/study-review-pilot.json",
            dict(
                version=1,
                enabled=True,
                starts_at=(start - timedelta(seconds=10)).isoformat(),
                ends_at=(start + duration).isoformat(),
                retention_days=7,
                # Pinned, never defaulted: the offer-review audit runs with native checks off, the
                # native-check audit and the crash cuts with them on (reminders visible).
                native_check=native_check,
                due_notices="visible" if native_check else "shadow",
                # The research flag is a pilot-profile field, off unless this fixture asks for it.
                **(dict(research_enabled=True) if research_connection else {}),
                members=[
                    dict(
                        account_id=accounts[1]["uid"],
                        workspace_id=workspaces[0],
                        adult_confirmed=True,
                        **COMPANION_PAIR,
                    ),
                ],
            ),
        )
    if study_review:
        fixture["study_review"] = dict(
            workspace=workspaces[0], prompt=STUDY_REVIEW_PROMPT, reply=STUDY_REVIEW_REPLY
        )
    if research_connection:
        fixture["research_connection"] = seed_research_connection(accounts, workspaces[0])
    if learning_offers or offer_review:
        from tests.responsibility.learning_offers_fixture import (
            pilot_configuration,
            seed_learning_records,
        )

        workspace_id = workspaces[0]
        private_file(
            home / "data/system/aven/learning-offers-pilot.json",
            pilot_configuration(alice_user.id, workspace_id),
        )
        with user_context(alice_user):
            fixture["learning_offers"] = asyncio.run(
                seed_learning_records(workspace_id, layout_questions=native_check_layout)
            )
    if offer_review:
        fixture["offer_review"] = True
        fixture["native_check"] = native_check
        if native_check_layout:
            fixture["native_check_layout"] = True
    if history_search:
        from tests.responsibility.history_search_fixture import seed_history_search

        with user_context(alice_user):
            fixture["history_search"] = asyncio.run(seed_history_search(workspaces))
    with (home / "browser-fixture.json").open("x", encoding="utf-8") as output:
        json.dump(fixture, output)
    print("Synthetic native accounts and workspaces", marker["synthetic_uids"], workspaces)


def private_file(path, value):
    """Create a new 0600 file holding JSON; never replaces an existing file."""
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, "w", encoding="utf-8") as output:
        json.dump(value, output)
    os.chmod(path, 0o600)


def guided_review_clock(home, account_id, workspace_id, *, scoped=True):
    """Advance only the combined fixture's authorized guided-review scope.

    `scoped=False` (the native-check fixture) advances every guided-ledger read and write once the
    marker exists. Link ages, notice release and the loop's reconciler then share one synthetic
    time; a scoped shift would stamp a link 12 hours ahead of the unscoped loop that settles it.
    """
    from deeptutor.multi_user.context import get_current_user_or_none
    from deeptutor.services.workspace.context import get_workspace_scope

    advance = home / GUIDED_REVIEW_CLOCK

    def now():
        if not (advance.is_file() and not advance.is_symlink()):
            return time.time()
        if not scoped:
            # An optional number of further seconds in the marker lets a test age a link past the
            # reconciler's minimum without waiting for real time.
            try:
                extra = float(advance.read_text() or 0)
            except ValueError:
                extra = 0.0
            return time.time() + 12 * 3600 + 300 + extra
        user = get_current_user_or_none()
        scope = get_workspace_scope()
        if (
            user is not None
            and user.id == account_id
            and scope is not None
            and scope.workspace_id == workspace_id
        ):
            return time.time() + 12 * 3600 + 300
        return time.time()

    return now


STUDY_REVIEW_CRASH_CUT = "study-review-crash-cut"
STUDY_REVIEW_CONTEND_RESULT = "study-review-contend-result"
STUDY_REVIEW_CRASH_REACHED = "study-review-crash-reached"
STUDY_REVIEW_CRASH_EXIT = 97


def study_review_crash(home, reviews):
    """Process-kill cuts of the native check (FIRST_SLICE.md 10.1, AC-3P, AC-64).

    `<home>/study-review-crash-cut` holds a label (`after_tx1`, `after_practice`, `after_tx2`) and
    optionally further words. When the service reaches that label this process calls
    `os._exit(97)` without any cleanup, as a SIGKILL would; with `hold` it instead writes
    `study-review-crash-reached` and parks the calling thread so that the test can send a real
    SIGKILL. `contend` first starts one resolver for the same native request and waits until the
    port reports it blocked on the key (the writer holds the key at `after_practice`), so the
    process dies with a resolver waiting. `contend-expired` does the same with
    `key_wait_seconds = 0`: the resolver gives up at once and its `transient` result is written to
    `study-review-contend-result` before the cut.
    """
    import logging
    import sys

    from deeptutor.app.study_review_checks import CheckOp

    # AC-70: the loop's revocation and restoration observations (INFO) reach the process log
    # beside the write_after_revocation oracle (ERROR), so the harness can read both.
    observations = logging.StreamHandler(sys.stdout)
    observations.setFormatter(logging.Formatter("%(levelname)s %(message)s"))
    study_review_logger = logging.getLogger("deeptutor.app.study_review")
    study_review_logger.setLevel(logging.INFO)
    study_review_logger.addHandler(observations)

    cut = home / STUDY_REVIEW_CRASH_CUT
    port = reviews.port
    waiting = threading.Event()
    contended = {}
    # Only a wait on the contending request's own key counts as the resolver being blocked.
    port.key_waiting = lambda key: key == contended.get("key") and waiting.set()

    def contend(expired):
        ledger = reviews.ledger()
        rows = ledger.pending_outcomes(0, 8)
        if len(rows) != 1:
            raise RuntimeError("Expected exactly one pending outcome link to contend for")
        row = rows[0]
        op = CheckOp.from_frozen(row)
        contended["key"] = op.native_request_id
        waiting.clear()
        if expired:
            port.key_wait_seconds = 0

        def resolver():
            result = port.resolve_sync(
                row["workspace_id"], None, op, ledger, "native_source_unavailable"
            )
            (home / STUDY_REVIEW_CONTEND_RESULT).write_text(
                json.dumps(dict(kind=result.kind, reason=result.reason))
            )

        thread = threading.Thread(target=resolver, daemon=True)
        thread.start()
        if not waiting.wait(30):
            raise RuntimeError("The resolver never reported waiting on the key")
        if expired:
            thread.join(30)

    def crash(label):
        try:
            words = cut.read_text().split()
        except OSError:
            return
        if not words or words[0] != label:
            return
        if "contend" in words[1:] or "contend-expired" in words[1:]:
            contend("contend-expired" in words[1:])
        if "hold" in words[1:]:
            (home / STUDY_REVIEW_CRASH_REACHED).write_text(label)
            threading.Event().wait()  # parked until the test kills this process
        os._exit(STUDY_REVIEW_CRASH_EXIT)

    reviews._crash = crash


def write_handoff_registration(home, marker, listener_port, *, u2=False):
    """The operator act: registration (0600 in a 0700 directory) before the owner starts.

    The harness-only handoff-fixture.json repeats the worker ids, secrets and
    port for launching workers; it is never given to the browser.
    """
    from deeptutor.services.responsibility.config import registration_path
    from tests.responsibility.conftest import handoff_registration

    workers = (*HANDOFF_WORKERS, *U2_WORKERS) if u2 else HANDOFF_WORKERS
    registration = handoff_registration(marker, int(listener_port), workers)
    if u2:
        registration["limits"]["registered_workers_max"] = len(workers)
    path = registration_path(home)
    path.parent.mkdir(mode=0o700, exist_ok=False)
    os.chmod(path.parent, 0o700)
    private_file(path, registration)
    private_file(
        home / "handoff-fixture.json",
        dict(
            listener_port=registration["listener_port"],
            workers={worker["worker_id"]: worker["secret"] for worker in registration["workers"]},
        ),
    )
    print("Wrote handoff registration for", list(workers), "port", listener_port)


def write_accounting_file(home, marker, uids, *, u2=False, n6=False):
    """The operator act for a level 3 store: accounting.json (0600 in a 0700 directory).

    Written before the owner's first start, with the accepted evaluation numbers
    (conftest ACCOUNTING_PARENT / ACCOUNTING_ATTEMPT) and the fixture payers.
    """
    from deeptutor.services.responsibility.config import accounting_path, registration_path
    from tests.responsibility.conftest import accounting_file, accounting_payer

    registration = json.loads(registration_path(home).read_text(encoding="utf-8"))
    payers = [
        accounting_payer(payer_id, *(uids[name] for name in members), open_attempts=2 if u2 else 1)
        for payer_id, members in ACCOUNTING_PAYERS
    ]
    path = accounting_path(home)
    path.parent.mkdir(mode=0o700, exist_ok=False)
    os.chmod(path.parent, 0o700)
    config = accounting_file(marker, registration, payers)
    if n6:
        from deeptutor.services.responsibility.occurrence_config import PARENT_ATTEMPTS_LIMIT

        config["parent"]["attempts"] = PARENT_ATTEMPTS_LIMIT
    elif u2:
        from deeptutor.services.responsibility.u2_config import PARENT_ATTEMPTS_LIMIT

        config["parent"]["attempts"] = PARENT_ATTEMPTS_LIMIT
    private_file(path, config)
    print("Wrote accounting file with payers", [payer_id for payer_id, _ in ACCOUNTING_PAYERS])


def write_effects_file(home, marker, *, classroom_account=None):
    """Opt into a fresh level 4 store before its first owner starts."""
    from deeptutor.services.responsibility.config import accounting_path, registration_path
    from deeptutor.services.responsibility.effects_config import effects_path
    from tests.responsibility.conftest import effects_file

    registration = json.loads(registration_path(home).read_text(encoding="utf-8"))
    accounting = json.loads(accounting_path(home).read_text(encoding="utf-8"))
    path = effects_path(home)
    path.parent.mkdir(mode=0o700, exist_ok=False)
    os.chmod(path.parent, 0o700)
    binding = effects_file(marker, registration, accounting)
    binding["preparer_worker_ids"] = [
        worker for worker in binding["preparer_worker_ids"] if worker in HANDOFF_WORKERS
    ]
    members = {uid for payer in accounting["payers"] for uid in payer["member_account_ids"]}
    binding["targets"] = [
        target for target in binding["targets"] if target["account_id"] in members
    ]
    if classroom_account is not None:
        from deeptutor.services.responsibility.classroom_effect import CLASSROOM_TARGET

        binding["synthetic_classroom"] = {
            "account_id": classroom_account,
            "class_id": "preview-algebra",
        }
        binding["targets"].append(
            {
                "account_id": classroom_account,
                "operation": "document.update",
                "target": CLASSROOM_TARGET,
                "audience": None,
            }
        )
    private_file(path, binding)
    print("Wrote fresh effects binding for deterministic test receiver", flush=True)
    return binding


def write_u2_file(home, marker, binding):
    from deeptutor.services.responsibility.effects import canonical_json
    from deeptutor.services.responsibility.u2_config import operator_values

    path = home / "data/system/aven-u2/u2.json"
    path.parent.mkdir(mode=0o700, exist_ok=False)
    os.chmod(path.parent, 0o700)
    values = operator_values(
        marker["store_id"], marker["instance_id"], sha256(canonical_json(binding)).hexdigest()
    )
    private_file(path, values)
    print("Wrote fresh offline U2 binding", flush=True)
    return values


def write_occurrence_file(home, marker, u2_binding):
    from deeptutor.services.responsibility.effects import canonical_json
    from deeptutor.services.responsibility.occurrence_config import operator_values

    path = home / "data/system/aven-occurrences/occurrences.json"
    path.parent.mkdir(mode=0o700, exist_ok=False)
    os.chmod(path.parent, 0o700)
    u2_digest = sha256(canonical_json(u2_binding)).hexdigest()
    values = operator_values(marker["store_id"], marker["instance_id"], u2_digest)
    private_file(path, values)
    descriptor = os.open(home / OCCURRENCE_CLOCK, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, "w", encoding="ascii") as clock:
        clock.write("2024-01-14T08:59:00.000Z")
    print("Wrote fresh closed occurrence binding", flush=True)
    return values


def write_memory_file(home, marker, occurrence):
    from deeptutor.services.responsibility.effects import canonical_json
    from deeptutor.services.responsibility.memory_config import operator_values

    path = home / "data/system/aven-memory/memory.json"
    path.parent.mkdir(mode=0o700, exist_ok=False)
    os.chmod(path.parent, 0o700)
    private_file(
        path,
        operator_values(
            marker["store_id"],
            marker["instance_id"],
            sha256(canonical_json(occurrence)).hexdigest(),
        ),
    )


def write_computer_file(home, marker, image, *, session_control=False):
    import shutil

    from deeptutor.services.responsibility.computer_config import image_digest, operator_values
    from deeptutor.services.responsibility.effects import canonical_json

    source = image.parent
    if image.name != "chrome-headless-shell.exe" or not image.is_file():
        raise RuntimeError("A pinned headless-shell executable is required")
    image_digest(source, installed=True)  # Refuse reparse entries before copying the image.
    memory = json.loads((home / "data/system/aven-memory/memory.json").read_text())
    root = home / "data/system/aven-computer"
    (root / "work").mkdir(parents=True)
    runtime = root / "runtime"
    shutil.copytree(
        source,
        runtime,
        ignore=lambda directory, names: {"debug.log"} if Path(directory) == source else set(),
    )
    private_file(
        root / "computer.json",
        operator_values(
            marker["store_id"],
            marker["instance_id"],
            sha256(canonical_json(memory)).hexdigest(),
            image_digest(runtime),
            session_control=session_control,
        ),
    )


def read_occurrence_clock(home):
    now = datetime.fromisoformat((home / OCCURRENCE_CLOCK).read_text(encoding="ascii").strip())
    if now.utcoffset() is None:
        raise ValueError("The occurrence fixture clock must have a timezone")
    return now.astimezone(UTC)


def effects_faults(home, runtime, observations):
    """Private process cuts; no fault selector exists in an effect/user payload.

    The accepted cut is after the receiver's durable atomic mutation and before
    the dispatcher can start its completion thread. Counts are independent
    receiver observations, never a substitute for canonical uncertainty.
    """
    receiver = runtime.receiver
    if receiver is None:
        return lambda: None
    accept, append, lookup = receiver._accept, receiver._append, receiver._lookup_locked
    tick = runtime.tick
    effects = runtime.owner._ledger._effects
    decision_availability = effects.decision_availability
    owner_now = effects._now
    gates = []

    def expiry_cut(actor, detail, *, include_review_expiry=False):
        # The private marker arms one exact detail on the owner thread. It cannot
        # change context issuance, other owner reads, commands or receiver time.
        if include_review_expiry and detail.approval is not None:
            try:
                armed = (home / "effects-review-expiry-cut").read_text(encoding="ascii")
            except FileNotFoundError:
                armed = None
            if armed == detail.approval.approval_id:
                effects._now = lambda: detail.approval.expires_at
                try:
                    return decision_availability(actor, detail, include_review_expiry=True)
                finally:
                    effects._now = owner_now
        return decision_availability(actor, detail, include_review_expiry=include_review_expiry)

    effects.decision_availability = expiry_cut

    def snapshot():
        value = dict(
            operations=[
                dict(
                    operation_id=key,
                    action_id=entry["identity"]["action_id"],
                    account_id=entry["identity"]["account_id"],
                    invocations=entry["invocations"],
                    accepted=entry["fact"] is not None,
                    committed_effects=0
                    if entry["fact"] is None
                    else entry["fact"].committed_effects,
                )
                for key, entry in receiver._operations.items()
            ]
        )
        (home / "effects-receiver-state.json").write_text(json.dumps(value))

    snapshot()

    def crash(label, admission=None):
        armed = home / "effects-crash-cut"
        if armed.exists() and armed.read_text().strip() == label:
            observed = observations.snapshot()
            evidence = dict(
                cut=label,
                pid=os.getpid(),
                outbound_attempts=observed["outbound_attempts"],
                process_actions=observed["process_actions"],
                process_sites=observed["process_sites"],
                platform_sites=observed["platform_sites"],
            )
            if admission is not None:
                evidence.update(
                    operation_id=admission.operation_id,
                    attempt_id=admission.attempt_id,
                    counts=list(receiver.counts(admission.operation_id)),
                )
            (home / "effects-cut-reached.json").write_text(json.dumps(evidence))
            os._exit({"after_admission": 82, "after_acceptance": 83, "after_invocation": 84}[label])

    runtime.after_admission = lambda admission: crash("after_admission", admission)

    def gated_tick():
        if (home / "effects-hold-dispatch").exists():
            # Withhold scheduling only. Native authority/time and the final G
            # check stay real; no transaction or guard is held by the barrier.
            runtime._next = runtime.owner._monotonic() + 0.1
            (home / "effects-dispatch-held").touch(exist_ok=True)
            return
        return tick()

    runtime.tick = gated_tick

    def gate(name):
        path = home / ("effects-hold-" + name)
        event = threading.Event()
        if not path.exists():
            event.set()
        gates.append((path, event))
        return event

    def observe(admission):
        snapshot()
        (home / "effects-receiver-observations.json").write_text(
            json.dumps(
                dict(
                    operation_id=admission.operation_id,
                    counts=list(receiver.counts(admission.operation_id)),
                )
            )
        )

    def accepted(admission, validate):
        scenario = home / "effects-scenario"
        receiver.scenario = scenario.read_text().strip() if scenario.exists() else "success"
        receiver.completion_gate = gate("completion")
        handle = accept(admission, validate)
        observe(admission)
        original = receiver._operations.get(admission.operation_id)
        if original is not None and original["fact"] is not None:
            crash("after_acceptance", admission)
        return handle

    def appended(value, **kwargs):
        result = append(value, **kwargs)
        snapshot()  # An invocation remains visible even if acceptance later fails.
        if value["kind"] == "invocation":
            crash("after_invocation")
        return result

    def queried(admission, action):
        receiver.lookup_gate = gate("lookup")
        if (home / "effects-lookup-no-result").exists():
            return None
        return lookup(admission, action)

    receiver._accept, receiver._append, receiver._lookup_locked = accepted, appended, queried

    async def release_gates():
        while True:
            for path, event in gates:
                if not path.exists():
                    event.set()
            await asyncio.sleep(0.05)

    watcher = asyncio.create_task(release_gates())

    def close():
        watcher.cancel()
        for _, event in gates:
            event.set()
        receiver._accept, receiver._append, receiver._lookup_locked = accept, append, lookup
        effects.decision_availability = decision_availability
        runtime.tick = tick
        runtime.after_admission = None

    return close


def seed_companion(alice_uid):
    """One local LLM pair and its exact grant for Alice, through the native services.

    STT and TTS stay unset. Bob and the bootstrap admin receive no assignment.
    """
    from deeptutor.multi_user.grants import save_grant
    from deeptutor.multi_user.paths import get_admin_path_service
    from deeptutor.services.config.model_catalog import ModelCatalogService

    service = ModelCatalogService.get_instance(
        get_admin_path_service().get_settings_file("model_catalog")
    )
    saved = service.save(
        {
            "services": {
                "llm": {
                    "active_profile_id": COMPANION_PAIR["profile_id"],
                    "active_model_id": COMPANION_PAIR["model_id"],
                    "profiles": [
                        {
                            "id": COMPANION_PAIR["profile_id"],
                            "name": "Evaluation profile",
                            "binding": "lmstudio",
                            "base_url": "http://127.0.0.1:9/v1",
                            "models": [
                                {
                                    "id": COMPANION_PAIR["model_id"],
                                    "name": "Deterministic model",
                                    "model": "deterministic-evaluation-model",
                                }
                            ],
                        }
                    ],
                }
            }
        }
    )
    for kind in ("stt", "tts"):
        if saved["services"][kind]["profiles"]:
            raise RuntimeError("Speech services must stay unset in the companion fixture")
    save_grant(
        alice_uid,
        {
            "models": {
                "llm": [
                    dict(
                        profile_id=COMPANION_PAIR["profile_id"],
                        model_ids=[COMPANION_PAIR["model_id"]],
                    )
                ]
            }
        },
    )
    print("Seeded the local companion model pair and Alice's exact grant")
    return dict(
        COMPANION_PAIR,
        reply=COMPANION_REPLY,
        model_name="Deterministic model",
        profile_name="Evaluation profile",
    )


class CompanionObservations:
    """Counts only. Never retains message text, credentials or request bodies."""

    def __init__(self):
        self.lock = threading.Lock()
        self.outbound = []
        self.engine_turns = 0
        self.patches_restored = None

    def snapshot(self):
        with self.lock:
            return dict(
                outbound_attempts=len(self.outbound),
                outbound=list(self.outbound[:20]),
                engine_turns=self.engine_turns,
                patches_restored=self.patches_restored,
            )


class StudyReviewObservations(CompanionObservations):
    def __init__(self):
        super().__init__()
        self.review_stages = []
        self.review_patch_restored = None

    def stage(self, value):
        with self.lock:
            self.review_stages.append(value)

    def snapshot(self):
        snapshot = super().snapshot()
        with self.lock:
            return dict(
                snapshot,
                review_stages=list(self.review_stages),
                review_patch_restored=self.review_patch_restored,
            )


def study_review_completion(home, observations):
    """Replace only the provider leaf while exercising both production passes."""
    from deeptutor.services.llm.factory import CompletionReceipt

    passages = (
        ("What energy source powers photosynthesis?", "Light energy.", "light energy"),
        ("Which gas does photosynthesis use?", "Carbon dioxide.", "carbon dioxide"),
        ("Which other input does photosynthesis use?", "Water.", "water"),
        ("What sugar does photosynthesis produce?", "Glucose.", "glucose"),
        ("Which gas is released?", "Oxygen.", "oxygen"),
    )

    async def complete(_engine, selection, content, instructions, schema=None):
        try:
            payload = json.loads(content)
            verifying = "draft" in payload
            expected = {"messages", "criteria", "note"} | ({"draft"} if verifying else set())
            messages = payload["messages"]
            criteria = payload["criteria"]
            if (
                selection != COMPANION_PAIR
                or set(payload) != expected
                or payload["note"] != ""
                or not isinstance(criteria, list)
                or not criteria
                or not all(isinstance(criterion, str) and criterion for criterion in criteria)
                or [(row["role"], row["text"]) for row in messages]
                != [("user", STUDY_REVIEW_PROMPT), ("assistant", STUDY_REVIEW_REPLY)]
                or any(
                    set(row) != {"id", "role", "text", "created_at"}
                    or type(row["id"]) is not int
                    or row["id"] <= 0
                    for row in messages
                )
                or messages[0]["id"] >= messages[1]["id"]
            ):
                raise ValueError
            answer_id = messages[1]["id"]

            def cite(quote):
                return [dict(message_id=answer_id, quote=quote)]

            draft = dict(
                recap=[
                    dict(
                        text="Plants use light energy to make glucose and release oxygen.",
                        citations=cite(STUDY_REVIEW_REPLY),
                    )
                ],
                questions=[
                    dict(question=question, answer=answer, citations=cite(quote))
                    for question, answer, quote in passages
                ],
                worked_example=dict(
                    text="Given light, water, and carbon dioxide, a plant can make glucose and oxygen.",
                    citations=cite(STUDY_REVIEW_REPLY),
                ),
            )
            if verifying:
                if "Independently verify" not in instructions or payload["draft"] != draft:
                    raise ValueError
            elif "only the selected messages" not in instructions:
                raise ValueError
        except (TypeError, KeyError, IndexError, ValueError):
            observations.stage("invalid_payload")
            raise RuntimeError("The review fixture received an unexpected source payload") from None

        if verifying:
            observations.stage("verifying")
            async with asyncio.timeout(50):
                while not (home / "study-review-release").is_file():
                    await asyncio.sleep(0.05)
            result = dict(
                source_supported=True,
                checks=[
                    dict(index=index, status="met", detail="Checked against the selected source.")
                    for index, _ in enumerate(criteria)
                ],
            )
            observations.stage("verified")
        else:
            result = draft
            observations.stage("draft")
        return CompletionReceipt(
            content=json.dumps(result, ensure_ascii=False),
            finish_reason="stop",
            usage={"input_tokens": 150, "output_tokens": 100, "total_tokens": 250},
        )

    return complete


def seed_research_connection(accounts, workspace):
    """The research browser fixture's data, and a dummy speech selection for Quiet narration.

    The selection only lets the real narration route resolve a configuration: the server swaps
    its adapter for a silent in-process leaf, so nothing is ever sent to the loopback address.
    Alice is enrolled in the pilot file (research flag on); bob stays outside it.
    """
    from deeptutor.multi_user.paths import get_admin_path_service
    from deeptutor.services.config.model_catalog import ModelCatalogService
    from tests.responsibility.research_connection_fixture import (
        READY_ARXIV_ID,
        READY_SUPPORTED_QUOTE,
    )

    def add_speech(catalog):
        catalog["services"]["tts"] = {
            "active_profile_id": "research-media",
            "active_model_id": "research-media-model",
            "profiles": [
                {
                    "id": "research-media",
                    "name": "Silent fixture speech",
                    "binding": "custom",
                    "base_url": "http://127.0.0.1:9/fixture-audio",
                    "api_key": "",
                    "models": [
                        {
                            "id": "research-media-model",
                            "model": "silent-pcm",
                            "voice": "fixture",
                            "response_format": "wav",
                        }
                    ],
                }
            ],
        }

    ModelCatalogService.get_instance(
        get_admin_path_service().get_settings_file("model_catalog")
    ).update(add_speech)
    print("Seeded the research connection fixture (pilot flag on, silent speech leaf)")
    return dict(
        workspace=workspace,
        outsider=accounts[2],
        prompts=RESEARCH_PROMPTS,
        reply=RESEARCH_REPLY,
        queries=RESEARCH_QUERIES,
        goal=RESEARCH_GOAL,
        scenarios=RESEARCH_SCENARIOS,
        expected=RESEARCH_EXPECTED,
        quote=READY_SUPPORTED_QUOTE,
        arxiv_ids=[READY_ARXIV_ID],
        expected_stages=sorted(
            f"{mode}:{stage}" for mode in RESEARCH_MODES for stage in ("search", "draft", "verify")
        ),
    )


class ResearchObservations(StudyReviewObservations):
    """Counts and stage labels only; never a query, claim, title or message text."""

    def __init__(self):
        super().__init__()
        self.research_stages = []
        self.research_searches = 0
        self.tts_requests = 0
        self.narration_calls = 0
        self.research_patch_restored = None
        self.research_status = {}

    def research_stage(self, value):
        with self.lock:
            self.research_stages.append(value)
            if value.endswith(":search"):
                self.research_searches += 1

    def count(self, name):
        with self.lock:
            setattr(self, name, getattr(self, name) + 1)

    def snapshot(self):
        snapshot = super().snapshot()
        with self.lock:
            return dict(
                snapshot,
                research_searches=self.research_searches,
                research_stages=list(self.research_stages),
                tts_requests=self.tts_requests,
                narration_calls=self.narration_calls,
                research_patch_restored=self.research_patch_restored,
                **self.research_status,
            )


def research_client(observations, queries=RESEARCH_QUERIES):
    """The arXiv leaf: no network. It answers only the fixture's exact normalized queries."""
    from deeptutor.services.research.primitives import ResearchError, parse_feed
    from tests.responsibility.research_connection_fixture import ATOM_FEEDS

    labels = {query: label for label, query in queries.items()}

    class Client:
        async def search(self, query, limit=3):
            label = labels.get(query)
            if label is None or limit != 3:
                observations.research_stage("invalid_search")
                raise ResearchError("The research fixture received an unexpected query")
            observations.research_stage(f"{label}:search")
            return parse_feed(ATOM_FEEDS["ready"])

    return Client()


def research_completion(observations, queries=RESEARCH_QUERIES):
    """Replace only the provider leaf of both research stages (draft, then verification)."""
    from deeptutor.app import research_connection as research
    from deeptutor.services.llm.factory import CompletionReceipt
    from tests.responsibility.research_connection_fixture import DRAFTS, USAGE, VERDICTS

    labels = {query: label for label, query in queries.items()}

    async def complete(_engine, selection, content, instructions, schema=None):
        try:
            payload = json.loads(content)
            verifying = "candidate" in payload
            label = labels[payload["query"]]
            if (
                selection != COMPANION_PAIR
                or payload["task"] != research.RESEARCH_KIND
                or payload["depth"] not in ("overview", "methods")
                or not payload["evidence"]
                or instructions
                != (research.VERIFY_INSTRUCTIONS if verifying else research.DRAFT_INSTRUCTIONS)
                or schema
                != (
                    research.ResearchVerdicts if verifying else research.ResearchDraft
                ).model_json_schema()
            ):
                raise ValueError
            scenario = RESEARCH_SCENARIOS[label]
            answer = (VERDICTS if verifying else DRAFTS)[scenario]
        except (TypeError, KeyError, ValueError):
            observations.research_stage("invalid_payload")
            raise RuntimeError("The research fixture received an unexpected payload") from None
        observations.research_stage(f"{label}:{'verify' if verifying else 'draft'}")
        return CompletionReceipt(
            content=json.dumps(answer, ensure_ascii=False),
            finish_reason="stop",
            usage=dict(USAGE),
        )

    return complete


def gate_research_claims(ledger, home):
    """No work is claimed until the audit writes `<home>/research-connection-release`.

    The learner's browser is closed first, so no search or model call can start while it is open.
    """
    claim = ledger.claim

    def gated(*args, **kwargs):
        if not (home / RESEARCH_RELEASE).is_file():
            return None
        return claim(*args, **kwargs)

    ledger.claim = gated


class ResearchPatches:
    """Scoped test-only leaves for Quiet: the narration model and the speech adapter.

    Both are the ports the real routes already call. Neither sends anything: the speech leaf
    returns silent PCM, and both are counted. Restored on exit.
    """

    restored = None

    def __init__(self, observations):
        self.observations = observations

    def narration(self, **_kwargs):
        from deeptutor.services.llm.factory import CompletionReceipt
        from deeptutor.services.llm.metrics import CallMeasurement

        async def complete(**kwargs):
            self.observations.count("narration_calls")
            receipt = CompletionReceipt(
                content="Travel times change during the day. The cost of a road depends on when "
                "you arrive. This scripted narration tests transport, not teaching quality.",
                finish_reason="stop",
                usage={"prompt_tokens": 100, "completion_tokens": 30, "total_tokens": 130},
            )
            CallMeasurement(model="research-narration", provider="fixture").finish(receipt)
            return receipt

        return complete

    def __enter__(self):
        import io
        import math
        import wave

        from deeptutor.services.voice.adapters import TTS_ADAPTERS
        from deeptutor.services.voice.base import BaseTTSAdapter

        observations = self.observations

        class SilentPCMAdapter(BaseTTSAdapter):
            async def synthesize(self, text, config):
                observations.count("tts_requests")
                seconds = max(20, len(text) / 100 + 0.1)
                target = io.BytesIO()
                with wave.open(target, "wb") as audio:
                    audio.setnchannels(1)
                    audio.setsampwidth(2)
                    audio.setframerate(24000)
                    audio.writeframes(b"\0\0" * math.ceil(seconds * 24000))
                return target.getvalue(), "audio/wav"

        self.adapters = TTS_ADAPTERS
        self.saved = TTS_ADAPTERS.get("openai_compat")
        self.leaf = TTS_ADAPTERS["openai_compat"] = SilentPCMAdapter()
        return self

    def __exit__(self, *exc):
        if self.saved is None:
            self.adapters.pop("openai_compat", None)
        else:
            self.adapters["openai_compat"] = self.saved
        self.restored = self.adapters.get("openai_compat") is self.saved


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
        self.process_sites = []
        self.platform_sites = []
        self.lifecycle = []
        self.faults = []
        self.listener = None

    def note(self, kind, value):
        with self.lock:
            getattr(self, kind).append(value)

    def snapshot(self):
        with self.lock:
            return dict(
                outbound_attempts=len(self.outbound),
                outbound=list(self.outbound[:20]),
                process_actions=len(self.process_actions),
                process=list(self.process_actions[:20]),
                lifecycle=list(self.lifecycle),
                process_sites=list(self.process_sites[:20]),
                platform_sites=list(self.platform_sites[:1]),
                faults=list(self.faults),
                listener=self.listener,
            )


def count_process_actions(observations, *, platform_probe=False):
    """Count (never deny) every process creation by the owner process."""
    import sys

    events = {
        "subprocess.Popen",
        "os.system",
        "os.exec",
        "os.posix_spawn",
        "os.spawn",
        "os.fork",
        "os.forkpty",
        "os.startfile",
    }

    def sites(frame):
        result = []
        while frame is not None and len(result) < 64:
            result.append(
                dict(
                    file=frame.f_code.co_filename,
                    function=frame.f_code.co_name,
                    line=frame.f_lineno,
                )
            )
            frame = frame.f_back
        return result

    def hook(event, args):
        if event in events:
            frame = sys._getframe(1)
            try:
                captured = sites(frame)
            finally:
                del frame
            with observations.lock:
                observations.process_actions.append(event)
                observations.process_sites.append(captured)

    sys.addaudithook(hook)
    if not platform_probe:
        return lambda: None
    captured_platform = threading.Event()

    def stop_profile():
        sys.setprofile(None)
        threading.setprofile(None)

    def profile(frame, event, arg):
        if captured_platform.is_set():
            sys.setprofile(None)
            return
        if event != "call" or frame.f_code.co_name != "system" or frame.f_back is None:
            return
        if frame.f_code.co_filename.replace("\\", "/").endswith(
            "/platform.py"
        ) and frame.f_back.f_code.co_filename.replace("\\", "/").endswith("/aiohttp/helpers.py"):
            with observations.lock:
                observations.platform_sites.append(sites(frame))
            captured_platform.set()
            stop_profile()  # No substitution of the platform call or its result.

    sys.setprofile(profile)
    threading.setprofile(profile)
    return stop_profile


def fault_listener_class(home, observations, *, u2=False):
    """The real worker listener with file-armed reply faults after the owner returned.

    `hold-after-worker-commit-<op>`: the command committed; write
    `worker-commit-reached`, then never reply (the harness SIGKILLs this group).
    `cut-worker-reply` (holding an operation name): send the signed headers,
    then tear the connection down before the body; with `<op> silent`, send
    nothing until the worker drops the connection. Both are lost replies.
    """
    import re

    from deeptutor.api.responsibility_worker_listener import WorkerListenerApp

    uuid4_metadata = re.compile(
        r"[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}"
    )
    digest_metadata = re.compile(r"[0-9a-f]{64}")
    worker_metadata = re.compile(r"w_[a-z0-9-]{1,32}")
    code_metadata = re.compile(r"[a-z][a-z0-9_]{0,79}")
    operations = {"hello", "discover", "claim", "renew", "propose", "release", "result"}

    def grammar(value, pattern):
        return value if isinstance(value, str) and pattern.fullmatch(value) else None

    def integer(value, minimum=0):
        return value if type(value) is int and minimum <= value <= 9007199254740991 else None

    def request_header(scope, name):
        values = [
            value.decode("latin-1")
            for key, value in scope.get("headers", ())
            if key.lower() == name
        ]
        return values[0] if len(values) == 1 else None

    def u2_attempt(value):
        if not isinstance(value, dict):
            return None
        run_id = grammar(value.get("run_id"), uuid4_metadata)
        attempt_no = integer(value.get("attempt_no"), 1)
        fence = grammar(value.get("fence"), uuid4_metadata)
        if run_id is None or attempt_no is None or fence is None:
            return None
        return dict(
            run_id=run_id,
            attempt_no=attempt_no,
            fence_sha256=sha256(fence.encode("ascii")).hexdigest(),
        )

    def append_u2(operation, worker, instance, incarnation, **metadata):
        with (home / "u2-worker-observations.jsonl").open("a", encoding="utf-8") as output:
            output.write(
                json.dumps(
                    dict(
                        operation=operation,
                        worker_id=worker,
                        worker_instance_id=instance,
                        owner_incarnation=incarnation,
                        owner_pid=os.getpid(),
                        **metadata,
                    )
                )
                + "\n"
            )

    def u2_operation_refused(exchange):
        return exchange.reply(
            503,
            b'{"protocol_version":"1.0","error":{"code":"operation_unavailable",'
            b'"message":"Operation unavailable.","outcome":"not_applied"}}',
        )

    def u2_hold_marker():
        try:
            return grammar(
                (home / "u2-hold-access-checkpoint").read_text(encoding="ascii"), uuid4_metadata
            )
        except FileNotFoundError:
            return None

    class FaultListenerApp(WorkerListenerApp):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.learning_ready_for = None
            self.observed_claims = set()
            self.held_checkpoints = set()
            self.observed_refusals = set()

        async def _dispatch(self, exchange, proof, body):
            if (
                u2
                and exchange.namespace.PATH_PREFIX == "/aven-u2/v1/"
                and U2_WORKERS.get(proof.worker_id) == "access"
            ):
                marker = u2_hold_marker()
                if marker is not None:
                    if exchange.operation == "claim" and marker != self.learning_ready_for:
                        return u2_operation_refused(exchange)
                    if exchange.operation == "checkpoint":
                        try:
                            attempt = u2_attempt(json.loads(body))
                        except (ValueError, RecursionError):
                            attempt = None
                        if attempt is not None:
                            refusal = u2_operation_refused(exchange)
                            key = (proof.instance_id, *attempt.values())
                            if key not in self.held_checkpoints:
                                self.held_checkpoints.add(key)
                                append_u2(
                                    "checkpoint_held",
                                    proof.worker_id,
                                    proof.instance_id,
                                    proof.owner_incarnation,
                                    stage="access",
                                    status=refusal[0],
                                    signed=refusal[2] is not None,
                                    **attempt,
                                )
                            return refusal
            return await super()._dispatch(exchange, proof, body)

        def observe_u2(self, scope, path, operation, status, reply, signature, request):
            if (
                not u2
                or signature is None
                or path
                not in ("/aven-handoff/v1/hello", "/aven-u2/v1/claim", "/aven-u2/v1/checkpoint")
            ):
                return
            worker = request_header(scope, b"x-aven-worker")
            if worker not in U2_WORKERS:
                return
            instance = grammar(request_header(scope, b"x-aven-instance"), uuid4_metadata)
            incarnation = grammar(request_header(scope, b"x-aven-incarnation"), uuid4_metadata)
            if status != 200:
                error = reply.get("error")
                code = (
                    grammar(error.get("code"), code_metadata) if isinstance(error, dict) else None
                )
                key = (worker, operation, status, code)
                if (
                    code is not None
                    and key not in self.observed_refusals
                    and len(self.observed_refusals) < 64
                ):
                    self.observed_refusals.add(key)
                    append_u2(
                        "refusal",
                        worker,
                        instance,
                        incarnation,
                        status=status,
                        signed=True,
                        request_operation=operation,
                        error_code=code,
                    )
                return
            if path == "/aven-handoff/v1/hello":
                instance = grammar(reply.get("instance_id"), uuid4_metadata)
                incarnation = grammar(reply.get("owner_incarnation"), uuid4_metadata)
                if instance and incarnation and reply.get("worker_id") == worker:
                    append_u2(operation, worker, instance, incarnation, status=status, signed=True)
                return
            if instance is None or incarnation is None:
                return
            stage = U2_WORKERS[worker]
            if operation == "claim":
                assignment = reply.get("assignment")
                attempt = u2_attempt(assignment)
                if attempt is None or assignment.get("stage") != stage:
                    return
                input_sha256 = grammar(assignment.get("input_sha256"), digest_metadata)
                if input_sha256 is None:
                    return
                key = (worker, instance, incarnation, *attempt.values(), input_sha256)
                if key in self.observed_claims:
                    return
                self.observed_claims.add(key)
                append_u2(
                    operation,
                    worker,
                    instance,
                    incarnation,
                    stage=stage,
                    status=status,
                    signed=True,
                    input_sha256=input_sha256,
                    **attempt,
                )
            elif reply.get("status") == "accepted":
                attempt = u2_attempt(request)
                if attempt is not None:
                    if stage == "learning":
                        self.learning_ready_for = u2_hold_marker()
                    append_u2(
                        operation,
                        worker,
                        instance,
                        incarnation,
                        stage=stage,
                        status=status,
                        signed=True,
                        **attempt,
                    )

        async def __call__(self, scope, receive, send):
            if scope["type"] != "http":
                return
            captured = bytearray()

            async def capture():
                message = await receive()
                if message.get("type") == "http.request":
                    captured.extend(message.get("body", b"")[:131072])
                return message

            observed_started = time.time()
            status, body, signature = await self._handle(scope, capture)
            operation = scope.get("path", "").rsplit("/", 1)[-1]
            try:
                request = json.loads(captured)
            except (ValueError, RecursionError):
                request = {}
            command_id = request.get("command_id") if isinstance(request, dict) else None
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
            if not isinstance(reply, dict):
                reply = {}
            path = scope.get("path", "")
            self.observe_u2(scope, path, operation, status, reply, signature, request)
            if path.startswith("/aven-effects/v1/") or (
                path == "/aven-handoff/v1/hello" and getattr(self._owner, "effects_enabled", False)
            ):
                count = getattr(self, "_effects_observation_count", 0)
                if count < 400:
                    observed = {
                        name: grammar(reply[name], uuid4_metadata)
                        for name in ("command_id", "intent_id", "action_id", "approval_id")
                        if name in reply
                    }
                    observed.update(
                        {
                            name: integer(reply[name], 1 if name != "fence" else 0)
                            for name in ("generation", "preparation_no", "fence")
                            if name in reply
                        }
                    )
                    if "outcome" in reply:
                        observed["outcome"] = (
                            reply["outcome"]
                            if reply["outcome"] in ("applied", "rejected")
                            else None
                        )
                    if "reason" in reply:
                        observed["reason"] = grammar(reply["reason"], code_metadata)
                    if "duplicate" in reply:
                        observed["duplicate"] = (
                            reply["duplicate"] if type(reply["duplicate"]) is bool else None
                        )
                    request_headers = {}
                    for name, value in scope.get("headers", ()):
                        key = name.decode("latin-1").lower()
                        if key in {"x-aven-worker", "x-aven-instance", "x-aven-sequence"}:
                            request_headers.setdefault(key, []).append(value.decode("latin-1"))

                    def header(name):
                        values = request_headers.get(name, ())
                        return values[0] if len(values) == 1 else None

                    worker = grammar(header("x-aven-worker"), worker_metadata)
                    worker = worker if worker in self._secrets else None
                    sequence = header("x-aven-sequence")
                    sequence = (
                        sequence
                        if isinstance(sequence, str)
                        and re.fullmatch(r"0|[1-9][0-9]{0,15}", sequence)
                        and int(sequence) <= 9007199254740991
                        else None
                    )
                    observed.update(
                        operation=operation if operation in operations else None,
                        status=status if type(status) is int and 100 <= status <= 599 else None,
                        has_draft=reply.get("draft") is not None,
                        lease_ms=integer(reply.get("lease_ms"), 1),
                        request_worker=worker,
                        request_instance=grammar(header("x-aven-instance"), uuid4_metadata),
                        sequence=sequence,
                        owner_observed_at=time.time(),
                        elapsed_ms=round((time.time() - observed_started) * 1000),
                    )
                    if operation == "hello":
                        observed["response_hello_instance"] = grammar(
                            reply.get("instance_id"), uuid4_metadata
                        )
                        observed["owner_incarnation"] = grammar(
                            reply.get("owner_incarnation"), uuid4_metadata
                        )
                    if isinstance(reply.get("error"), dict):
                        observed["error_code"] = grammar(reply["error"].get("code"), code_metadata)
                        outcome = reply["error"].get("outcome")
                        observed["error_outcome"] = (
                            outcome if outcome in ("unknown", "not_applied") else None
                        )
                    with (home / "effects-worker-observations.jsonl").open(
                        "a", encoding="utf-8"
                    ) as output:
                        output.write(json.dumps(observed) + "\n")
                    self._effects_observation_count = count + 1
            # A receipt (applied or rejected) means the command committed.
            committed = (
                bool(command_id) and "error" not in reply and reply.get("command_id") == command_id
            )
            hold = home / ("hold-after-worker-commit-" + operation)
            if committed and hold.exists():
                hold.unlink()
                observations.note("faults", "hold-after-worker-commit-" + operation)
                (home / "worker-commit-reached").write_text(json.dumps(evidence))
                print(
                    "Worker command committed; holding its reply", json.dumps(evidence), flush=True
                )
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

    def __init__(self, observations, reply=COMPANION_REPLY):
        self.observations = observations
        self.reply = reply

    async def execute(self, context):
        from deeptutor.core.stream import StreamEvent, StreamEventType

        with self.observations.lock:
            self.observations.engine_turns += 1
        yield StreamEvent(
            type=StreamEventType.CONTENT,
            content=self.reply,
            source="chat",
            metadata={"call_kind": "llm_final_response"},
        )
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
                return SimpleNamespace(
                    conversation_history=[],
                    conversation_summary="",
                    context_text="",
                    token_count=0,
                    budget=0,
                )

        async def no_title(self, **kwargs):
            return None

        self.saved = (
            SessionTitleService,
            SessionTitleService.__dict__["_maybe_generate_session_title"],
            context_builder,
            context_builder.ContextBuilder,
        )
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
        self.restored = (
            title_service.__dict__["_maybe_generate_session_title"] is title
            and module.ContextBuilder is builder
        )


def make_app(
    home,
    mode="responsibility",
    observations=None,
    handoff=False,
    effects=False,
    u2=False,
    *,
    n6=False,
    n7=False,
    n8=False,
    study_review=False,
    learning_offers=False,
    offer_review=False,
    native_check=False,
    research_connection=False,
):
    import sqlite3

    from fastapi import Depends, FastAPI
    from starlette.requests import Request

    from deeptutor.api.routers import (
        auth,
        responsibilities,
        sessions,
        settings,
        task_board,
        workspace,
    )
    from deeptutor.api.routers import system as system_routes
    from deeptutor.app.container import NativeResponsibilityAccess
    from deeptutor.services.config import load_system_settings
    from deeptutor.services.responsibility.ledger import SQLiteLedger
    from deeptutor.services.responsibility.owner import ResponsibilityOwner
    from deeptutor.services.responsibility.stream import StreamRegistry
    from deeptutor.services.workspace.activity import WorkspaceActivityMiddleware

    system = load_system_settings()
    with_offers = learning_offers or offer_review
    with_reviews = study_review or offer_review or research_connection
    # The research fixture runs the production container (canonical store, bound writer scope).
    with_container = with_offers or research_connection
    if with_container:
        from deeptutor.app.container import ApplicationContainer

        container = ApplicationContainer.build()
        access = container.responsibility_access
        owner = container.responsibility_owner
    else:
        access = NativeResponsibilityAccess()
        test_clock = {"occurrence_clock": lambda: read_occurrence_clock(home)} if n6 else {}
        owner = ResponsibilityOwner(
            home,
            system["responsibility_lifecycle"],
            native_enabled=access.enabled,
            workers=system["backend_workers"],
            reload=False,
            access=access,
            **test_clock,
        )
        container = SimpleNamespace(responsibility_owner=owner, responsibility_access=access)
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

    registry = None
    review_provider = None
    if handoff:
        worker_methods = {
            name: getattr(SQLiteLedger, name) for name in ("worker_execute", "worker_renew_check")
        }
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
        from deeptutor.app.container import (
            RuntimeRegistry,
            StoreProvider,
            set_application_container,
        )
        from deeptutor.app.service import TurnApplicationService
        from deeptutor.runtime.coordination import MemoryCoordinator

        coordinator = container.coordinator if with_container else MemoryCoordinator()
        store_provider = container.store_provider if with_container else StoreProvider()
        engine = CompanionEngine(
            observations,
            RESEARCH_REPLY
            if research_connection
            else STUDY_REVIEW_REPLY
            if study_review
            else COMPANION_REPLY,
        )
        registry_class = RuntimeRegistry
        research_patches = None
        if research_connection:
            research_patches = ResearchPatches(observations)

            class registry_class(RuntimeRegistry):  # noqa: N801
                def get(self, store):
                    runtime = super().get(store)
                    runtime.narration_completion = research_patches.narration()
                    return runtime

        registry = registry_class(coordinator, "companion-eval", turn_engine=engine)
        container.turns = TurnApplicationService(store_provider, registry, coordinator)
        container.coordinator = coordinator
        if with_reviews:
            from unittest.mock import patch

            from deeptutor.api.routers import study_reviews
            from deeptutor.app.study_review import StudyReviewService
            from deeptutor.runtime.turn_engine import TurnEngine, get_turn_engine

            fixture = json.loads((home / "browser-fixture.json").read_text(encoding="utf-8"))
            review_account = fixture["alice"]["uid"]
            if offer_review:
                from tests.responsibility.learning_offers_fixture import offer_review_completion

                seeded = fixture["learning_offers"]
                review_workspace = seeded["workspace"]
                completion = offer_review_completion(
                    observations,
                    seeded,
                    COMPANION_PAIR,
                    layout_questions=fixture.get("native_check_layout", False),
                )
            elif research_connection:
                # The only injection: production wires no research client. The completion leaf
                # replaces the provider port that both research stages already call.
                review_workspace = fixture["research_connection"]["workspace"]
                container.study_reviews.research_client = research_client(observations)
                completion = research_completion(observations)
            else:
                review_workspace = fixture["study_review"]["workspace"]
                container.study_reviews = StudyReviewService(
                    home, owner, access, store_provider, get_turn_engine()
                )
                completion = study_review_completion(home, observations)
            original_review_provider = TurnEngine.complete_private_study_review
            review_provider = patch.object(
                TurnEngine,
                "complete_private_study_review",
                completion,
            )

    @asynccontextmanager
    async def lifespan(_app):
        patches = CompanionPatches() if mode == "companion" else None
        listener = None
        close_effects_faults = None
        original_computer_open = None
        original_computer_clean = None
        try:
            owner.command_with_metadata = submit_with_cut
            SQLiteLedger.command_result = lookup_with_cut
            if patches:
                patches.__enter__()
                set_application_container(container)
                if research_connection:
                    research_patches.__enter__()
            if handoff:
                for name, method in worker_methods.items():
                    setattr(SQLiteLedger, name, slowed(method))
            if n8:
                from deeptutor.services.responsibility.computer_browser import _Pipe
                from deeptutor.services.responsibility.computer_sandbox import (
                    SandboxError,
                    SandboxJob,
                )

                original_computer_open = _Pipe.open
                original_computer_clean = SandboxJob.clean
                gate = home / "n8-observe-step"
                cleanup_cut = home / "n8-cut-cleanup-once"

                def observed_open(pipe):
                    original_computer_open(pipe)
                    try:
                        with gate.open("r+b") as witness:
                            witness.write(b"open")
                    except FileNotFoundError:
                        return
                    deadline = time.monotonic() + 75
                    while gate.is_file() and not pipe.cancelled() and time.monotonic() < deadline:
                        time.sleep(0.025)

                def cut_cleanup(job):
                    # Test only: stop() has already confirmed that the real Job
                    # has zero active processes. Simulate a scratch removal failure.
                    try:
                        cleanup_cut.unlink()
                    except FileNotFoundError:
                        original_computer_clean(job)
                    else:
                        raise SandboxError("scratch_cleanup_unconfirmed")

                _Pipe.open = observed_open
                SandboxJob.clean = cut_cleanup
            await owner.start()
            if with_offers:
                container.learning_offers.start()
            if with_reviews:
                reviews = container.study_reviews
                profile = reviews.profile()
                member = profile.member(review_account, review_workspace) if profile else None
                # A crash-cut run may restart after the member left the pilot file (a refusal cause).
                removed = native_check and (home / "study-review-member-removed").is_file()
                if (
                    not profile
                    or (
                        not removed
                        and (
                            not profile.active()
                            or profile.retention_days != 7
                            or len(profile.members) != 1
                            or not member
                            or member.selection() != COMPANION_PAIR
                        )
                    )
                    or (removed and profile.members)
                ):
                    raise RuntimeError(
                        "The review evaluation pilot profile was not seeded correctly"
                    )
                # A crash-cut run may also restart after the account was disabled, given a
                # learning policy or had its workspace archived (AC-70): the setup below then
                # opens the owner's content-free bookkeeping scope instead of a write scope.
                revoked = native_check and (home / "study-review-access-revoked").is_file()
                scope = (
                    access.bookkeeping_account(review_account, review_workspace)
                    if revoked
                    else access.current_account(review_account, review_workspace, write=True)
                )
                with scope:
                    reviews.assert_model(COMPANION_PAIR)
                    ledger = reviews.ledger()
                    if research_connection:
                        gate_research_claims(ledger, home)
                    if offer_review:
                        ledger._guided_clock = guided_review_clock(
                            home, review_account, review_workspace, scoped=not native_check
                        )
                    if native_check:
                        study_review_crash(home, reviews)
                review_provider.start()
                reviews.start()
            if effects and not owner.effects_enabled:
                print("Effects fixture unavailable", owner._reason, flush=True)
            if effects and owner.effects_enabled:
                close_effects_faults = effects_faults(home, owner._effects_runtime, observations)
                print(f"Effects store (level {owner._ledger.schema_version}) bound", flush=True)
            if handoff and owner.handoff_enabled:
                # Same order as deeptutor/api/main.py: after the owner, before serving.
                original = responsibility_worker_listener.WorkerListenerApp
                responsibility_worker_listener.WorkerListenerApp = fault_listener_class(
                    home, observations, u2=u2
                )
                try:
                    listener = await responsibility_worker_listener.start_worker_listener(
                        owner, owner.handoff_binding()
                    )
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
                try:
                    try:
                        if with_reviews:
                            await container.study_reviews.close()
                    finally:
                        if with_offers:
                            await container.learning_offers.close()
                finally:
                    await owner.close()
                closed = True
                if handoff:
                    observations.note("lifecycle", "owner_closed")
            finally:
                if review_provider is not None:
                    review_provider.stop()
                    observations.review_patch_restored = (
                        TurnEngine.complete_private_study_review is original_review_provider
                    )
                if close_effects_faults is not None:
                    close_effects_faults()
                if original_computer_open is not None:
                    _Pipe.open = original_computer_open
                    SandboxJob.clean = original_computer_clean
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
                        if research_connection:
                            research_patches.__exit__(None, None, None)
                            observations.research_patch_restored = (
                                research_patches.restored is True
                                and observations.review_patch_restored is True
                            )
                        summary = home / "companion-fixture-summary.json"
                        summary.write_text(json.dumps(observations.snapshot()), encoding="utf-8")
                if closed:  # as before: reported only when the owner really closed
                    print("Streams and retained-store owner closed", os.getpid())

    app = FastAPI(lifespan=lifespan)
    app.state.application_container = container
    app.state.responsibility_streams = streams
    app.add_middleware(WorkspaceActivityMiddleware)
    guarded = [Depends(auth.require_learning_surface)]
    app.include_router(auth.router, prefix="/api/auth")
    app.include_router(responsibilities.router)
    app.include_router(settings.public_router, prefix="/api/settings")
    app.add_api_route(
        "/api/system/update", system_routes.get_update_status, methods=["GET"], dependencies=guarded
    )
    if effects:
        from deeptutor.api.routers import responsibility_effects, responsibility_u2

        app.include_router(responsibility_effects.router)
        app.include_router(responsibility_u2.router)
    if n6:
        from deeptutor.api.routers import responsibility_occurrences

        app.include_router(responsibility_occurrences.router)
    if n7:
        from deeptutor.api.routers import responsibility_memory

        app.include_router(responsibility_memory.router)
    if n8:
        from deeptutor.api.routers import responsibility_computer

        app.include_router(responsibility_computer.router)
    app.include_router(
        task_board.router,
        prefix="/api/task-board",
        dependencies=guarded,
    )

    if mode == "companion":
        from deeptutor.api.routers import unified_ws, voice

        # The real routers on their native prefixes and learning-surface dependency.
        app.include_router(settings.router, prefix="/api/settings", dependencies=guarded)
        app.include_router(
            workspace.settings_router, prefix="/api/settings/workspace", dependencies=guarded
        )
        app.include_router(sessions.router, prefix="/api/sessions", dependencies=guarded)
        app.include_router(voice.router, prefix="/api/voice", dependencies=guarded)
        app.include_router(unified_ws.router)
        if with_reviews:
            from deeptutor.api.routers import continue_targets

            app.include_router(study_reviews.router)
            app.include_router(continue_targets.router)
        if with_offers:
            from deeptutor.api.routers import (
                learning_offers as offers_router,
            )
            from deeptutor.api.routers import (
                mastery_path,
                practice,
                question_notebook,
            )

            app.include_router(offers_router.router)
            app.include_router(
                mastery_path.router, prefix="/api/mastery-paths", dependencies=guarded
            )
            app.include_router(mastery_path.ws_router, prefix="/ws")
            app.include_router(
                practice.router, prefix="/api/question-notebook/practice", dependencies=guarded
            )
            app.include_router(
                question_notebook.router, prefix="/api/question-notebook", dependencies=guarded
            )

        @app.get("/api/evaluation-companion")
        def companion_state():
            snapshot = observations.snapshot()
            if with_reviews:
                with access.current_account(review_account, review_workspace, write=False):
                    ledger = container.study_reviews.ledger()
                    rows = ledger.list(review_account, review_workspace, ready_only=True)
                    if offer_review:
                        snapshot["review_count"] = len(
                            ledger.list(review_account, review_workspace)
                        )
                    if research_connection:
                        research_rows = ledger.list(
                            review_account, review_workspace, kind="research"
                        )
                snapshot["ready_reviews"] = sum(row["status"] == "ready" for row in rows)
                if research_connection:
                    # Counts by status only: never a query, title or result.
                    statuses = {}
                    for row in research_rows:
                        statuses[row["status"]] = statuses.get(row["status"], 0) + 1
                    snapshot["research_ready"] = statuses.get("ready", 0)
                    snapshot["research_partial"] = statuses.get("partial", 0)
                    snapshot["research_statuses"] = statuses
            return snapshot
    else:
        # The tracking preview needs the same reads as the real workspace
        # shell. Mount those reads without adding settings or chat writes.
        app.add_api_route(
            "/api/settings/workspace/registrations",
            workspace.list_workspaces,
            methods=["GET"],
            dependencies=guarded,
        )
        app.add_api_route(
            "/api/sessions", sessions.list_sessions, methods=["GET"], dependencies=guarded
        )

    @app.get("/api/evaluation-instance")
    def instance():
        return {"instance": marker["instance_id"], "pid": os.getpid()}

    async def observed(scope, receive, send):
        if scope["type"] != "http":
            return await app(scope, receive, send)
        if (
            mode == "companion"
            and scope["method"] == "GET"
            and scope["path"] in COMPANION_LOGOUT_READS
        ):
            request = Request(scope)
            if not request.headers.get("authorization") and not request.cookies.get(
                auth.AUTH_COOKIE_NAME
            ):
                # The browser may discard the body during sign-out. Report only that the
                # native backend received no credentials, without changing the denial.
                async def flag_anonymous_denial(message):
                    if message["type"] == "http.response.start" and message["status"] == 401:
                        message["headers"] = [
                            *message.get("headers", ()),
                            (b"x-aven-evaluation-anonymous", b"1"),
                        ]
                    await send(message)

                return await app(scope, receive, flag_anonymous_denial)
        # Keep only bounded public error metadata from the canonical routes.
        if not scope["path"].startswith("/api/responsibilities/v1/"):
            return await app(scope, receive, send)
        status = 0
        body = bytearray()
        start = time.time()

        async def record(message):
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
            if message["type"] == "http.response.body" and status >= 400:
                body.extend(message.get("body", b"")[: 4096 - len(body)])
                if not message.get("more_body"):
                    try:
                        error = json.loads(body).get("error", {})
                    except (ValueError, AttributeError):
                        error = {}
                    print(
                        "Canonical refusal",
                        json.dumps(
                            dict(
                                started=start,
                                elapsed_ms=round((time.time() - start) * 1000),
                                pid=os.getpid(),
                                instance=marker["instance_id"],
                                path=scope["path"],
                                status=status,
                                code=error.get("code"),
                                outcome=error.get("outcome"),
                                command_id=error.get("command_id"),
                            )
                        ),
                    )
            await send(message)

        return await app(scope, receive, record)

    return observed


async def serve(
    home,
    port,
    mode="responsibility",
    handoff=False,
    effects=False,
    u2=False,
    *,
    n6=False,
    n7=False,
    n8=False,
    study_review=False,
    learning_offers=False,
    offer_review=False,
    native_check=False,
    research_connection=False,
):
    import uvicorn

    (home / "server.pid").write_text(str(os.getpid()))
    shutdown_complete = False
    observations = None
    profile_cleanup = None
    if mode == "companion":
        observations = (
            ResearchObservations()
            if research_connection
            else StudyReviewObservations()
            if study_review or offer_review
            else CompanionObservations()
        )
        deny_outbound(observations)
    elif handoff:
        # As the companion fixture: refuse and count outbound connections; also
        # count any process creation (a computer action) by the owner process.
        observations = HandoffObservations()
        deny_outbound(observations)
        platform_probe = (home / "effects-platform-probe").exists()
        if os.name == "nt" and not platform_probe:
            # CPython can use the Windows version command on its first platform
            # read. Resolve only that startup metadata before observing work.
            # The dedicated platform diagnostic still measures the cold read.
            import platform

            platform.system()
        profile_cleanup = count_process_actions(observations, platform_probe=platform_probe)
    # The default fixture is built exactly as before.
    if mode == "companion":
        app = make_app(
            home,
            mode,
            observations,
            study_review=study_review,
            learning_offers=learning_offers,
            offer_review=offer_review,
            native_check=native_check,
            research_connection=research_connection,
        )
    elif handoff:
        app = make_app(
            home,
            observations=observations,
            handoff=True,
            effects=effects,
            u2=u2,
            n6=n6,
            n7=n7,
            n8=n8,
        )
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

    server = uvicorn.Server(
        uvicorn.Config(
            confirm_lifespan,
            host="127.0.0.1",
            port=port,
            lifespan="on",
            timeout_graceful_shutdown=2,
        )
    )

    async def stop_when_requested():
        while not (home / "stop-server").exists():
            await asyncio.sleep(0.1)
        server.should_exit = True

    watcher = asyncio.create_task(stop_when_requested())
    try:
        await server.serve()
        if not server.started:
            raise RuntimeError("Evaluation backend failed to start")
        if (
            not shutdown_complete
            or server.lifespan.error_occurred
            or server.lifespan.shutdown_failed
        ):
            raise RuntimeError("Evaluation backend lifespan shutdown did not complete")
        with (home / "shutdown-complete").open("x") as proof:
            proof.write(str(os.getpid()))
    finally:
        watcher.cancel()
        if profile_cleanup is not None:
            profile_cleanup()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["bootstrap", "serve"])
    parser.add_argument("--port", type=int)
    parser.add_argument("--mode", choices=MODES, default="responsibility")
    parser.add_argument("--study-review", action="store_true")
    parser.add_argument("--learning-offers", action="store_true")
    parser.add_argument("--offer-review", action="store_true")
    # The combined fixture with native checks and visible due notices on, and the crash cut.
    parser.add_argument("--native-check", action="store_true")
    parser.add_argument("--native-check-layout", action="store_true")
    # Seeded conversations only; the served routers are the ordinary companion set.
    parser.add_argument("--history-search", action="store_true")
    # Research connection: the production container (canonical store, research flag on) with
    # fixture leaves for arXiv, both model stages and Quiet speech. Companion mode only.
    parser.add_argument("--research-connection", action="store_true")
    # Slice 2: a version 2 store (registration before the first start) and its listener.
    parser.add_argument("--handoff", action="store_true")
    parser.add_argument("--listener-port", type=int)
    # Slice 3: a level 3 store (registration and accounting file before the first start).
    parser.add_argument("--accounting", action="store_true")
    # Slice 4: fresh-only effects binding and private deterministic fault seams.
    parser.add_argument("--effects", action="store_true")
    parser.add_argument("--u2", action="store_true")
    parser.add_argument("--n6", action="store_true")
    parser.add_argument("--n7", action="store_true")
    parser.add_argument("--n8", action="store_true")
    args = parser.parse_args()
    if args.study_review and args.mode != "companion":
        parser.error("--study-review applies to the companion mode")
    if args.learning_offers and (args.mode != "companion" or args.study_review):
        parser.error(
            "--learning-offers applies to the companion mode and runs separately from --study-review"
        )
    if args.offer_review and (
        args.mode != "companion" or args.study_review or args.learning_offers
    ):
        parser.error("--offer-review is the combined pilot fixture in companion mode")
    if args.native_check and not args.offer_review:
        parser.error("--native-check applies to the --offer-review fixture")
    if args.native_check_layout and (not args.native_check or args.action != "bootstrap"):
        parser.error("--native-check-layout applies to bootstrap --native-check")
    if args.history_search and (
        args.mode != "companion" or args.study_review or args.learning_offers or args.offer_review
    ):
        parser.error("--history-search applies to the companion mode and runs on its own")
    if args.research_connection and (
        args.mode != "companion"
        or args.study_review
        or args.learning_offers
        or args.offer_review
        or args.history_search
    ):
        parser.error("--research-connection is its own companion-mode fixture")
    if args.n8:
        args.n7 = True
    if args.n7:
        args.n6 = True
    if args.n6:
        args.u2 = True
    if args.u2:
        args.effects = True
    if args.effects:
        if args.mode != "responsibility":
            parser.error("--effects applies to the responsibility mode")
        args.handoff = True
        if args.action == "bootstrap":
            args.accounting = True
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
            bootstrap(
                home,
                args.mode,
                args.listener_port,
                accounting=True,
                effects=args.effects,
                u2=args.u2,
                n6=args.n6,
                n7=args.n7,
                n8=args.n8,
            )
        elif args.handoff:
            bootstrap(home, args.mode, args.listener_port)
        else:
            bootstrap(
                home,
                args.mode,
                study_review=args.study_review,
                learning_offers=args.learning_offers,
                offer_review=args.offer_review,
                history_search=args.history_search,
                native_check=args.native_check,
                native_check_layout=args.native_check_layout,
                research_connection=args.research_connection,
            )
    elif args.handoff:
        asyncio.run(
            serve(
                home,
                args.port,
                args.mode,
                handoff=True,
                effects=args.effects,
                u2=args.u2,
                n6=args.n6,
                n7=args.n7,
                n8=args.n8,
            )
        )
    else:
        asyncio.run(
            serve(
                home,
                args.port,
                args.mode,
                study_review=args.study_review,
                learning_offers=args.learning_offers,
                offer_review=args.offer_review,
                native_check=args.native_check,
                research_connection=args.research_connection,
            )
        )
