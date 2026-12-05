"""Serve ordinary AVEN against a new synthetic classroom and one local preparer."""

import argparse
from datetime import UTC, datetime, timedelta
import json
import os
from pathlib import Path
import sys
import tempfile
import threading


def seed_classroom(home, teacher, student):
    from deeptutor.multi_user.paths import user_context
    from deeptutor.services.classroom import Member, Scope
    from deeptutor.services.courses import get_course_service
    from deeptutor.services.responsibility.classroom_effect import classroom_store
    from deeptutor.services.workspace.context import workspace_context

    def course(account):
        with user_context(account), workspace_context(""):
            return get_course_service().create(name="Algebra preview").id

    teacher_course, student_course = course(teacher), course(student)
    classroom_store(home).set_synthetic_roster(
        "preview-algebra",
        "Synthetic Algebra",
        Scope(teacher.id, "", teacher_course, "teacher"),
        [
            Member(
                student.id,
                "",
                student_course,
                "Synthetic student",
                (datetime.now(UTC) + timedelta(hours=3)).isoformat(),
            )
        ],
    )
    return {"teacher_course": teacher_course, "student_course": student_course}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--listener-port", type=int, required=True)
    args = parser.parse_args()
    home = Path(tempfile.mkdtemp(prefix="aven-classroom-preview-"))
    os.environ["DEEPTUTOR_HOME"] = str(home)
    os.environ["DEEPTUTOR_AUTH_ENABLED"] = "true"

    from deeptutor.services.config.runtime_settings import get_runtime_settings_service
    from deeptutor.workers.local_guard import SANITIZED_ENV
    from scripts.verify_responsibility_slice import OS_KEYS, process_tree
    from tests.responsibility.evaluation_app import bootstrap

    settings = get_runtime_settings_service()
    settings.save_auth({"enabled": True})
    settings.save_system(
        {
            **settings.load_system(),
            "responsibility_lifecycle": {"mode": "evaluation", "profile": "evaluation-v1"},
            "backend_workers": 1,
            "version_check_enabled": False,
        }
    )
    bootstrap(home, listener_port=args.listener_port, accounting=True, effects=True, classroom=True)

    import uvicorn

    from deeptutor.api.main import app

    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=args.port, access_log=False))
    os_keys = {name.upper() for name in OS_KEYS} - {
        "USERPROFILE",
        "APPDATA",
        "LOCALAPPDATA",
        "TMPDIR",
    }
    env = {
        name: value
        for name, value in os.environ.items()
        if name.upper() in SANITIZED_ENV and name.upper() in os_keys
    }
    fixture = json.loads((home / "handoff-fixture.json").read_text(encoding="utf-8"))
    root = Path(__file__).resolve().parents[2]
    worker_directory = home / "preparer-cwd"
    worker_directory.mkdir()
    env.update(
        PYTHONPATH=str(root),
        AVEN_WORKER_ID="w_alpha",
        AVEN_WORKER_SECRET=fixture["workers"]["w_alpha"],
        AVEN_LISTENER_PORT=str(fixture["listener_port"]),
        PYTHONDONTWRITEBYTECODE="1",
    )
    stop = threading.Event()

    def run_preparer():
        while not stop.wait(0.1):
            if server.started:
                break
        if stop.is_set():
            return
        attempt = 0
        while not stop.is_set():
            attempt += 1
            label = f"classroom-preparer-{attempt}"
            with process_tree(
                [sys.executable, "-B", "-m", "deeptutor.workers.synthetic_effect_preparer"],
                env,
                home / (label + ".log"),
                label,
                worker_directory,
                ownership_home=home,
            ) as (worker, _):
                while worker.poll() is None and not stop.wait(0.1):
                    pass
                status = worker.poll()
            if stop.is_set() or status != 73:
                if status and not stop.is_set():
                    print(f"Classroom preparer stopped ({status}); see {label}.log", flush=True)
                return
            # The private listener may be starting or temporarily busy.
            stop.wait(min(attempt, 5))

    worker = threading.Thread(target=run_preparer, name="classroom-preview-preparer")
    worker.start()
    print(f"Synthetic classroom logins and course IDs: {home / 'browser-fixture.json'}", flush=True)
    try:
        server.run()
    finally:
        stop.set()
        worker.join(timeout=7)


if __name__ == "__main__":
    main()
