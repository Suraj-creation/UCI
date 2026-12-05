import asyncio
from contextlib import contextmanager
import os
from pathlib import Path
import secrets
import socket
import sys
import time
from types import SimpleNamespace
from uuid import uuid4

from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
import pytest

from deeptutor.api.routers import study_reviews
from deeptutor.app.study_review import StudyReviewService, _BriefWorker
from deeptutor.services.responsibility.ledger import CanonicalStudyReviewLedger
from deeptutor.services.responsibility.study_review_ledger import StudyReviewLedger
from deeptutor.workers import brief_wire


class IndependentWorker:
    def __init__(self, tmp_path):
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            self.port = sock.getsockname()[1]
        self.key = secrets.token_hex(32)
        self.process = None
        self.directory = tmp_path

    async def start(self):
        env = {
            key: os.environ[key]
            for key in ("SYSTEMROOT", "WINDIR", "TEMP", "TMP")
            if key in os.environ
        }
        env.update(
            AVEN_BRIEF_WORKER_SECRET=self.key,
            PYTHONDONTWRITEBYTECODE="1",
            PYTHONPATH=str(Path(__file__).resolve().parents[2]),
        )
        self.process = await asyncio.create_subprocess_exec(
            sys.executable,
            "-B",
            "-m",
            "deeptutor.workers.managed_brief",
            "--port",
            str(self.port),
            "--worker-id",
            "w_course",
            "--generation",
            "1",
            cwd=self.directory,
            env=env,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        assert (await asyncio.wait_for(self.process.stdout.readline(), 10)).strip() == b"Ready"

    async def close(self):
        if self.process and self.process.returncode is None:
            self.process.kill()
            await self.process.wait()
        self.process = None


@pytest.mark.asyncio
async def test_same_brief_on_enrolled_worker_survives_disconnect_and_replacement(
    tmp_path, monkeypatch
):
    directory = tmp_path / "service"
    directory.mkdir()
    StudyReviewLedger(directory / "study-reviews-v1.sqlite3")
    CanonicalStudyReviewLedger.activate(directory)
    worker = IndependentWorker(tmp_path)
    from deeptutor.app.managed_brief import enrollment_key

    master = secrets.token_hex(32)
    monkeypatch.setenv("AVEN_BRIEF_ENROLLMENT_MASTER", master)
    worker.key = enrollment_key(master, "w_course", 1)
    credential = brief_wire.signed(worker.key, "hello", {"worker_id": "w_course", "generation": 2})
    with pytest.raises(ValueError):
        brief_wire.checked(enrollment_key(master, "w_course", 2), "hello", credential)
    registration = _BriefWorker(
        worker_id="w_course", generation=1, port=worker.port, expires_at=time.time() + 120
    )
    send = brief_wire.send

    async def verify_deadline(writer, frame):
        if "expires_at" in frame["value"]:
            assert frame["value"]["expires_at"] <= registration.expires_at
        return await send(writer, frame)

    monkeypatch.setattr(brief_wire, "send", verify_deadline)
    scope = ("adult", "course")
    member = SimpleNamespace(selection=lambda: {"profile_id": "test", "model_id": "test"})
    profile = SimpleNamespace(
        active=lambda: True,
        member=lambda *pair: member if pair == scope else None,
        brief_enabled=True,
        brief_worker=registration,
        retention_days=1,
    )
    source = {
        "digest": "a" * 64,
        "source_title": "Geometry",
        "source_label": "Similar triangles",
        "messages": [
            {"id": 1, "text": "Question: What do similar triangles share?"},
            {"id": 2, "text": "Explanation: Their corresponding angles are equal."},
        ],
    }

    @contextmanager
    def current(owner, workspace, *, write):
        assert (owner, workspace) == scope
        yield SimpleNamespace(archived=False)

    access = SimpleNamespace(
        current_account=current,
        current=lambda proof, write: current(proof.principal_id, proof.workspace_id, write=write),
    )

    async def read(workspace, pin):
        assert workspace == scope[1] and pin["item_id"] == "7"
        return dict(source)

    def restart():
        ledger = CanonicalStudyReviewLedger.open_active(directory)
        service = StudyReviewService(
            directory,
            SimpleNamespace(study_review_ledger=lambda: ledger),
            access,
            None,
            None,
            age_refused=lambda _: False,
        )
        service._incarnation = ledger.start_incarnation()
        service.profile = lambda: profile
        service.learning_source = read
        return service, ledger

    service, ledger = restart()
    container = SimpleNamespace(study_reviews=service)
    app = FastAPI()
    app.include_router(study_reviews.router)
    app.dependency_overrides[study_reviews.require_auth] = lambda: "synthetic"
    monkeypatch.setattr(study_reviews, "_container", lambda request: container)
    monkeypatch.setattr(
        study_reviews,
        "_capture",
        lambda request, payload: SimpleNamespace(principal_id=scope[0], workspace_id=scope[1]),
    )
    base = "/api/study-reviews"

    def client():
        return AsyncClient(transport=ASGITransport(app=app), base_url="http://synthetic")

    async def prepare(host):
        async with client() as laptop:
            preview = (
                await laptop.post(base + "/briefs/source", json={"practice_entry_id": 7})
            ).json()
            assert preview["worker"] == {"worker_id": "w_course", "generation": 1}
            command = {
                "command_id": str(uuid4()),
                "practice_entry_id": 7,
                "source_revision": preview["source_revision"],
                "placement": {**preview["worker"], "host": host},
            }
            admitted = await laptop.post(base + "/briefs", json=command)
            assert admitted.status_code == 201, admitted.text
            review = admitted.json()
            assert review["placement"] == command["placement"]
            record = ledger.claim({scope}, incarnation=service._incarnation)
            await service._work_body(record, ledger)
            held = ledger.get(*scope, review["id"], 1)
            assert held["reason"] == "brief_needs_focus" and held["lease_id"] is None
            answer = await laptop.post(
                f"{base}/{review['id']}/brief-answer",
                json={
                    "command_id": str(uuid4()),
                    "revision": 1,
                    "blocker_id": review["brief"]["blocker_id"],
                    "focus": "explain",
                },
            )
            assert answer.status_code == 200, answer.text
            return review["id"], command

    async def read_on_phone(identity):
        async with client() as phone:
            row = await phone.get(f"{base}/{identity}?revision=1&include_custody=true")
            assert row.status_code == 200
            return row.json()["review"]

    async def work():
        record = ledger.claim({scope}, incarnation=service._incarnation)
        assert record
        await service._work_body(record, ledger)
        return record

    try:
        local_id, _ = await prepare("local")
        await work()
        local = await read_on_phone(local_id)
        assert local["status"] == "partial"
        remote_id, command = await prepare("managed")
        # No client remains connected. The owner can work; a missing host has an explicit state.
        await work()
        assert (await read_on_phone(remote_id))["reason"] == "brief_worker_offline"
        async with client() as phone:
            retry = await phone.post(
                f"{base}/{remote_id}/action", json={"revision": 1, "action": "retry"}
            )
            assert retry.status_code == 200
        await worker.start()
        # Cut the service after the existing draft checkpoint and before verification dispatch.
        original = service._complete

        async def interrupted(record, payload, instructions, output_type):
            if "draft" in payload:
                raise asyncio.CancelledError()
            return await original(record, payload, instructions, output_type)

        service._complete = interrupted
        with pytest.raises(asyncio.CancelledError):
            await work()
        checkpoint = ledger.get(*scope, remote_id, 1)["draft"]
        assert checkpoint and checkpoint["worker_instance"]
        await worker.close()
        container.study_reviews, ledger = restart()
        service = container.study_reviews
        await worker.start()
        await work()
        remote = await read_on_phone(remote_id)
        saved = ledger.get(*scope, remote_id, 1)
        assert (remote["id"], remote["revision"]) == (remote_id, 1)
        assert (remote["status"], remote["result"]) == (local["status"], local["result"])
        instances = saved["result"]["worker_instances"]
        assert instances["draft"] == checkpoint["worker_instance"] != instances["verification"]
        assert saved["result"]["usage"] == {
            "draft": {"output_tokens": 0},
            "verification": {"output_tokens": 0},
        }
        async with client() as phone:
            assert (await phone.post(base + "/briefs", json=command)).json()["id"] == remote_id
            conflict = await phone.post(
                base + "/briefs",
                json={**command, "placement": {**command["placement"], "host": "local"}},
            )
            assert conflict.status_code == 409
        revoked_id, _ = await prepare("managed")
        profile.brief_worker = None
        await work()
        assert (await read_on_phone(revoked_id))["reason"] == "brief_worker_revoked"
        profile.brief_worker = registration
        invalid_id, _ = await prepare("managed")
        source["digest"] = "b" * 64
        await work()
        assert await read_on_phone(invalid_id) is None
        assert ledger.get(*scope, invalid_id, 1)["result"] is None
    finally:
        await worker.close()


def test_signed_stage_has_separate_direction_and_binds_every_field():
    secret = secrets.token_hex(32)
    frame = brief_wire.signed(secret, "stage", {"source_revision": "a" * 64})
    assert brief_wire.checked(secret, "stage", frame)["source_revision"] == "a" * 64
    with pytest.raises(ValueError):
        brief_wire.checked(secret, "receipt", frame)
    frame["value"]["source_revision"] = "b" * 64
    with pytest.raises(ValueError):
        brief_wire.checked(secret, "stage", frame)
