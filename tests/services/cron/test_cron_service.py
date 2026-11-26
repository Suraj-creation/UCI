"""CronService: scheduling math, persistence, scheduler loop, owner scoping."""

from __future__ import annotations

import asyncio
from dataclasses import asdict
import json
import sys
import time
from types import SimpleNamespace

import pytest

from deeptutor.services.cron import repository as cron_repository
from deeptutor.services.cron.service import (
    CronOwner,
    CronSchedule,
    CronService,
    compute_next_run,
    validate_schedule,
)


def _now_ms() -> int:
    return int(time.time() * 1000)


def _chat_owner(user_id: str = "local-admin") -> CronOwner:
    return CronOwner(kind="chat", user_id=user_id, session_id="s1")


def test_cron_repository_does_not_bind_fcntl_at_import() -> None:
    assert "fcntl" not in cron_repository.__dict__


def test_cron_repository_uses_msvcrt_locking_on_windows(
    tmp_path, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: list[tuple[int, int]] = []
    fake_msvcrt = SimpleNamespace(
        LK_LOCK=1,
        LK_UNLCK=2,
        locking=lambda _fileno, mode, length: calls.append((mode, length)),
    )
    monkeypatch.setattr(cron_repository, "sys", SimpleNamespace(platform="win32"))
    monkeypatch.setitem(sys.modules, "msvcrt", fake_msvcrt)

    repository = cron_repository.SQLiteCronRepository(tmp_path / "jobs.sqlite3")

    assert repository.revision() == 0
    assert calls == [
        (fake_msvcrt.LK_LOCK, 1),
        (fake_msvcrt.LK_UNLCK, 1),
        (fake_msvcrt.LK_LOCK, 1),
        (fake_msvcrt.LK_UNLCK, 1),
    ]
    assert repository._migration_lock_path.read_bytes() == b"\0"


class TestComputeNextRun:
    def test_at_future_and_expired(self):
        now = _now_ms()
        assert compute_next_run(CronSchedule(kind="at", at_ms=now + 5000), now) == now + 5000
        assert compute_next_run(CronSchedule(kind="at", at_ms=now - 5000), now) is None

    def test_every(self):
        now = _now_ms()
        assert compute_next_run(CronSchedule(kind="every", every_seconds=60), now) == now + 60_000
        assert compute_next_run(CronSchedule(kind="every", every_seconds=0), now) is None

    def test_cron_expression(self):
        pytest.importorskip("croniter")
        now = _now_ms()
        result = compute_next_run(CronSchedule(kind="cron", expr="0 9 * * *"), now)
        assert result is not None and result > now

    def test_bad_cron_expression_raises(self):
        pytest.importorskip("croniter")
        with pytest.raises(ValueError):
            compute_next_run(CronSchedule(kind="cron", expr="not a cron"), _now_ms())


class TestValidateSchedule:
    def test_rejects_past_at(self):
        with pytest.raises(ValueError):
            validate_schedule(CronSchedule(kind="at", at_ms=_now_ms() - 1000))

    def test_rejects_tiny_interval(self):
        with pytest.raises(ValueError):
            validate_schedule(CronSchedule(kind="every", every_seconds=5))

    def test_rejects_unknown_tz(self):
        pytest.importorskip("croniter")
        with pytest.raises(ValueError):
            validate_schedule(CronSchedule(kind="cron", expr="0 9 * * *", tz="Mars/Olympus"))


class TestJobManagement:
    def test_add_list_cancel_persist(self, tmp_path):
        store = tmp_path / "jobs.json"
        service = CronService(store_path=store)
        job = service.add_job(
            name="reminder",
            message="say hi",
            schedule=CronSchedule(kind="every", every_seconds=60),
            owner=_chat_owner(),
        )
        assert store.exists()

        # A fresh instance sees the persisted job.
        service2 = CronService(store_path=store)
        jobs = service2.list_jobs(owner_key="chat:local-admin")
        assert [j.id for j in jobs] == [job.id]
        assert jobs[0].state.next_run_at_ms is not None

        assert service2.cancel_job(job.id, owner_key="chat:local-admin") is True
        assert CronService(store_path=store).list_jobs() == []

    def test_owner_scoping(self, tmp_path):
        service = CronService(store_path=tmp_path / "jobs.json")
        chat_job = service.add_job(
            name="a",
            message="x",
            schedule=CronSchedule(kind="every", every_seconds=60),
            owner=_chat_owner(),
        )
        partner_job = service.add_job(
            name="b",
            message="y",
            schedule=CronSchedule(kind="every", every_seconds=60),
            owner=CronOwner(kind="partner", partner_id="ada", channel="telegram", chat_id="1"),
        )
        assert [j.id for j in service.list_jobs(owner_key="partner:ada")] == [partner_job.id]
        # Cancelling with the wrong owner is refused.
        assert service.cancel_job(chat_job.id, owner_key="partner:ada") is False
        assert service.remove_owner_jobs("partner:ada") == 1
        assert [j.id for j in service.list_jobs()] == [chat_job.id]

    def test_one_shot_defaults_to_delete_after_run(self, tmp_path):
        service = CronService(store_path=tmp_path / "jobs.json")
        job = service.add_job(
            name="once",
            message="x",
            schedule=CronSchedule(kind="at", at_ms=_now_ms() + 60_000),
            owner=_chat_owner(),
        )
        assert job.delete_after_run is True

    def test_corrupt_store_is_preserved_not_wiped(self, tmp_path):
        store = tmp_path / "jobs.json"
        store.write_text("{not json", encoding="utf-8")
        service = CronService(store_path=store)
        assert service.list_jobs() == []
        # The corrupt original was moved aside, not overwritten.
        assert any(p.name.startswith("jobs") and "corrupt" in p.name for p in tmp_path.iterdir())

    def test_two_service_instances_observe_each_others_changes(self, tmp_path):
        store = tmp_path / "jobs.sqlite3"
        first = CronService(store_path=store)
        second = CronService(store_path=store)
        one = first.add_job(
            name="one",
            message="first",
            schedule=CronSchedule(kind="every", every_seconds=60),
            owner=_chat_owner(),
        )
        two = second.add_job(
            name="two",
            message="second",
            schedule=CronSchedule(kind="every", every_seconds=60),
            owner=_chat_owner(),
        )

        assert {job.id for job in first.list_jobs()} == {one.id, two.id}
        assert first.cancel_job(two.id) is True
        assert [job.id for job in second.list_jobs()] == [one.id]
        assert store.read_bytes().startswith(b"SQLite format 3\x00")

    def test_legacy_json_is_migrated_once_and_archived(self, tmp_path):
        legacy = tmp_path / "jobs.json"
        database = tmp_path / "jobs.sqlite3"
        future = _now_ms() + 60_000
        legacy.write_text(
            json.dumps(
                {
                    "version": 1,
                    "jobs": [
                        {
                            "id": "legacy-job",
                            "name": "legacy",
                            "message": "remember",
                            "schedule": {"kind": "at", "at_ms": future},
                            "owner": {
                                "kind": "chat",
                                "user_id": "local-admin",
                                "session_id": "s1",
                            },
                            "enabled": True,
                            "delete_after_run": True,
                            "created_at_ms": _now_ms(),
                            "state": {"next_run_at_ms": future, "run_history": []},
                        }
                    ],
                }
            ),
            encoding="utf-8",
        )

        service = CronService(store_path=database, legacy_store_path=legacy)
        assert [job.id for job in service.list_jobs()] == ["legacy-job"]
        assert not legacy.exists()
        assert len(list(tmp_path.glob("jobs.legacy-*.json"))) == 1
        assert [job.id for job in CronService(store_path=database).list_jobs()] == ["legacy-job"]


class TestSchedulerLoop:
    @pytest.mark.asyncio
    async def test_due_job_fires_and_one_shot_is_removed(self, tmp_path):
        fired: list[str] = []

        async def on_job(job):
            fired.append(job.id)
            return "ok", None

        service = CronService(store_path=tmp_path / "jobs.json", on_job=on_job)
        job = service.add_job(
            name="soon",
            message="x",
            schedule=CronSchedule(kind="at", at_ms=_now_ms() + 150),
            owner=_chat_owner(),
        )
        await service.start()
        try:
            for _ in range(40):
                if fired:
                    break
                await asyncio.sleep(0.05)
        finally:
            await service.stop()
        assert fired == [job.id]
        assert service.get_job(job.id) is None  # one-shot removed after run

    @pytest.mark.asyncio
    async def test_failed_run_records_error(self, tmp_path):
        async def on_job(job):
            raise RuntimeError("boom")

        service = CronService(store_path=tmp_path / "jobs.json", on_job=on_job)
        service.add_job(
            name="failing",
            message="x",
            schedule=CronSchedule(kind="every", every_seconds=3600),
            owner=_chat_owner(),
        )
        # Force the job due immediately, then run one tick directly.
        job = service.list_jobs()[0]
        job.state.next_run_at_ms = _now_ms() - 10
        await service._tick()
        refreshed = service.get_job(job.id)
        assert refreshed is not None  # repeating job survives a failure
        assert refreshed.state.last_status == "error"
        assert "boom" in (refreshed.state.last_error or "")
        assert refreshed.state.next_run_at_ms is not None


# ── OD-7: a cancellation never re-arms a running job; learner jobs are skipped ──────────────


class TestCancelDuringRun:
    @pytest.mark.asyncio
    async def test_a_job_cancelled_while_it_runs_is_not_brought_back(self, tmp_path):
        """AC-20: the run's write-back is an UPDATE ... WHERE id = ?, so a deleted row stays gone."""
        service: CronService

        async def on_job(job):
            assert service.cancel_job(job.id)  # cancelled during the run
            return "ok", None

        service = CronService(store_path=tmp_path / "jobs.sqlite3", on_job=on_job)
        job = service.add_job(
            name="daily",
            message="x",
            schedule=CronSchedule(kind="every", every_seconds=3600),
            owner=_chat_owner(),
        )
        job.state.next_run_at_ms = _now_ms() - 10
        await service._tick()
        assert service.repository.list_payloads() == []
        assert service.get_job(job.id) is None
        ran = []
        service.on_job = lambda j: ran.append(j.id)  # would raise if it ever ran again
        await service._tick()
        assert ran == []
        # A second service on the same file (another worker or a restart) sees no job either.
        reopened = CronService(store_path=tmp_path / "jobs.sqlite3")
        assert reopened.list_jobs() == []

    @pytest.mark.asyncio
    async def test_a_cancel_from_another_worker_during_the_run_wins(self, tmp_path):
        store = tmp_path / "jobs.sqlite3"
        other = CronService(store_path=store)

        async def on_job(job):
            assert other.cancel_job(job.id)  # a different worker cancels it
            return "ok", None

        leader = CronService(store_path=store, on_job=on_job)
        job = leader.add_job(
            name="daily",
            message="x",
            schedule=CronSchedule(kind="every", every_seconds=3600),
            owner=_chat_owner(),
        )
        job.state.next_run_at_ms = _now_ms() - 10
        await leader._tick()
        assert leader.repository.list_payloads() == []
        assert leader.get_job(job.id) is None

    @pytest.mark.asyncio
    async def test_a_job_cancelled_by_an_earlier_job_of_the_same_tick_never_runs(self, tmp_path):
        ran: list[str] = []
        service: CronService
        ids: dict[str, str] = {}

        async def on_job(job):
            ran.append(job.name)
            if job.name == "a":
                assert service.cancel_job(ids["b"])  # a cancels b before b's turn comes
            return "ok", None

        service = CronService(store_path=tmp_path / "jobs.sqlite3", on_job=on_job)
        for name in ("a", "b"):
            job = service.add_job(
                name=name,
                message="x",
                schedule=CronSchedule(kind="every", every_seconds=3600),
                owner=_chat_owner(),
            )
            ids[name] = job.id
            job.state.next_run_at_ms = _now_ms() - 10
        await service._tick()
        assert ran == ["a"]
        assert service.get_job(ids["b"]) is None
        assert [row["id"] for row in service.repository.list_payloads()] == [ids["a"]]

    @pytest.mark.asyncio
    async def test_an_uncancelled_job_is_still_rearmed(self, tmp_path):
        async def on_job(job):
            return "ok", None

        service = CronService(store_path=tmp_path / "jobs.sqlite3", on_job=on_job)
        job = service.add_job(
            name="daily",
            message="x",
            schedule=CronSchedule(kind="every", every_seconds=3600),
            owner=_chat_owner(),
        )
        job.state.next_run_at_ms = _now_ms() - 10
        await service._tick()
        kept = service.repository.list_payloads()
        assert [row["id"] for row in kept] == [job.id]
        assert kept[0]["state"]["last_status"] == "ok"
        assert kept[0]["state"]["next_run_at_ms"] > _now_ms()

    def test_update_if_present_writes_only_an_existing_row(self, tmp_path):
        service = CronService(store_path=tmp_path / "jobs.sqlite3")
        job = service.add_job(
            name="a",
            message="x",
            schedule=CronSchedule(kind="every", every_seconds=3600),
            owner=_chat_owner(),
        )
        repository = service.repository
        before = repository.revision()
        job.name = "renamed"
        assert repository.update_if_present(asdict(job)) is True
        assert repository.revision() == before + 1
        assert repository.list_payloads()[0]["name"] == "renamed"
        assert repository.delete(job.id) is True
        after_delete = repository.revision()
        assert repository.update_if_present(asdict(job)) is False
        assert repository.list_payloads() == [] and repository.revision() == after_delete
        with pytest.raises(ValueError):
            repository.update_if_present({"id": ""})


from tests.multi_user.conftest import mu_isolated_root  # noqa: E402,F401  (fixture)


class TestLearnerJobsAreSkipped:
    @pytest.fixture
    def accounts(self, mu_isolated_root):  # noqa: F811
        from deeptutor.multi_user import grants
        from deeptutor.multi_user.identity import save_user

        save_user("root", "hash", role="admin")
        adult = save_user("adult", "hash")["id"]
        policy = save_user("learner-one", "hash")["id"]  # a standard account with a policy
        grants.save_grant(policy, grants.learner_grant(policy))
        preset = save_user("learner-two", "hash", preset="learner")["id"]
        return {"adult": adult, "learning_policy": policy, "learner_preset": preset}

    @pytest.mark.asyncio
    async def test_learner_jobs_are_skipped_with_their_records_kept_and_adult_jobs_run(
        self, tmp_path, accounts, monkeypatch
    ):
        """AC-55: no turn-engine call for a learning-policy or learner-preset owner."""
        from deeptutor.services.cron import executor

        engine_calls: list[str] = []

        async def fake_chat_job(job):
            engine_calls.append(job.owner.user_id)
            return "ok", None

        monkeypatch.setattr(executor, "_execute_chat_job", fake_chat_job)
        service = CronService(store_path=tmp_path / "jobs.sqlite3", on_job=executor.execute_job)
        jobs = {}
        for name, account in accounts.items():
            jobs[name] = service.add_job(
                name=name,
                message="x",
                schedule=CronSchedule(kind="every", every_seconds=3600),
                owner=CronOwner(kind="chat", user_id=account, is_admin=False, session_id="s1"),
            )
            jobs[name].state.next_run_at_ms = _now_ms() - 10
        # A one-shot learner job keeps its record too (it would otherwise be deleted after a run).
        one_shot = service.add_job(
            name="one-shot",
            message="x",
            schedule=CronSchedule(kind="at", at_ms=_now_ms() + 60_000),
            owner=CronOwner(
                kind="chat", user_id=accounts["learner_preset"], is_admin=False, session_id="s1"
            ),
        )
        one_shot.state.next_run_at_ms = _now_ms() - 10

        await service._tick()

        assert engine_calls == [accounts["adult"]]
        for name in ("learning_policy", "learner_preset"):
            job = service.get_job(jobs[name].id)
            assert job is not None  # the record is kept
            assert (job.state.last_status, job.state.last_error) == ("skipped", "learning_policy")
            assert job.state.next_run_at_ms and job.state.next_run_at_ms > _now_ms()
        adult = service.get_job(jobs["adult"].id)
        assert adult.state.last_status == "ok" and adult.state.last_error is None
        kept = service.get_job(one_shot.id)
        assert kept is not None and kept.state.last_error == "learning_policy"
        assert kept.state.next_run_at_ms is None  # nothing left to wait for
        persisted = {row["id"] for row in service.repository.list_payloads()}
        assert persisted == {job.id for job in jobs.values()} | {one_shot.id}
        # A restart does not drop the skipped one-shot as an expired job.
        one_shot.schedule.at_ms = _now_ms() - 1
        service.repository.update_if_present(asdict(one_shot))
        restarted = CronService(store_path=tmp_path / "jobs.sqlite3", on_job=executor.execute_job)
        await restarted.start()
        try:
            assert restarted.get_job(one_shot.id) is not None
        finally:
            await restarted.stop()

    @pytest.mark.asyncio
    async def test_an_unverifiable_owner_is_skipped_not_run(self, tmp_path, accounts, monkeypatch):
        from deeptutor.multi_user import grants
        from deeptutor.services.cron import executor

        calls: list[str] = []

        async def fake_chat_job(job):
            calls.append(job.id)
            return "ok", None

        monkeypatch.setattr(executor, "_execute_chat_job", fake_chat_job)

        def broken(user_id):
            raise grants.GrantStorageError("unreadable")

        monkeypatch.setattr("deeptutor.multi_user.learning_access.load_grant", broken)
        job = CronJob_for(accounts["adult"])
        # Not a learning policy: a distinct reason, so the one-shot is not disarmed for good.
        assert await executor.execute_job(job) == ("skipped", "owner_unverified")
        assert calls == []

    @pytest.mark.asyncio
    async def test_an_unverified_one_shot_is_retried_and_survives_a_restart(
        self, tmp_path, accounts, monkeypatch
    ):
        """A transient identity/grant read failure must not disarm an adult's reminder."""
        from deeptutor.multi_user import grants
        from deeptutor.services.cron import executor

        ran: list[str] = []

        async def fake_chat_job(job):
            ran.append(job.id)
            return "ok", None

        monkeypatch.setattr(executor, "_execute_chat_job", fake_chat_job)
        real = grants.load_grant
        broken = {"on": True}

        def flaky(user_id):
            if broken["on"]:
                raise grants.GrantStorageError("unreadable")
            return real(user_id)

        monkeypatch.setattr("deeptutor.multi_user.learning_access.load_grant", flaky)
        service = CronService(store_path=tmp_path / "jobs.sqlite3", on_job=executor.execute_job)
        job = service.add_job(
            name="one-shot",
            message="x",
            schedule=CronSchedule(kind="at", at_ms=_now_ms() + 60_000),
            owner=CronOwner(
                kind="chat", user_id=accounts["adult"], is_admin=False, session_id="s1"
            ),
        )
        job.state.next_run_at_ms = _now_ms() - 10
        await service._tick()

        kept = service.get_job(job.id)
        assert kept is not None and ran == []
        assert (kept.state.last_status, kept.state.last_error) == ("skipped", "owner_unverified")
        assert kept.state.next_run_at_ms and kept.state.next_run_at_ms > _now_ms()  # retried
        # A restart past its time does not drop it as an expired one-shot.
        kept.schedule.at_ms = _now_ms() - 1
        service.repository.update_if_present(asdict(kept))
        restarted = CronService(store_path=tmp_path / "jobs.sqlite3", on_job=executor.execute_job)
        await restarted.start()
        try:
            assert restarted.get_job(job.id) is not None
        finally:
            await restarted.stop()
        # Once the read works the job runs and, being a one-shot, is removed.
        broken["on"] = False
        again = service.get_job(job.id)
        again.state.next_run_at_ms = _now_ms() - 10
        await service._tick()
        assert ran == [job.id] and service.get_job(job.id) is None

    @pytest.mark.asyncio
    async def test_admin_and_partner_jobs_are_not_account_policy_jobs(self, monkeypatch):
        from deeptutor.services.cron import executor

        async def fake_chat_job(job):
            return "ok", None

        async def fake_partner_job(job):
            return "ok", None

        monkeypatch.setattr(executor, "_execute_chat_job", fake_chat_job)
        monkeypatch.setattr(executor, "_execute_partner_job", fake_partner_job)
        admin = CronJob_for("local-admin", is_admin=True)
        assert await executor.execute_job(admin) == ("ok", None)
        partner = CronJob_for("", kind="partner")
        assert await executor.execute_job(partner) == ("ok", None)


def CronJob_for(user_id, *, is_admin=False, kind="chat"):
    from deeptutor.services.cron.service import CronJob

    return CronJob(
        id="j1",
        name="n",
        message="m",
        schedule=CronSchedule(kind="every", every_seconds=3600),
        owner=CronOwner(kind=kind, user_id=user_id, is_admin=is_admin, session_id="s1"),
    )
