from contextlib import contextmanager
from dataclasses import replace
from hashlib import sha256

import pytest

from deeptutor.services.responsibility.computer_desktop_simulation import (
    DesktopWorksheetSimulation,
)
from deeptutor.services.responsibility.computer_sandbox import SandboxError
from tests.responsibility.test_computer_store import REPORT, Owner, Refused


@pytest.fixture
def owner(tmp_path):
    from contextlib import closing
    import sqlite3

    with closing(sqlite3.connect(tmp_path / "owner.sqlite", isolation_level=None)) as db:
        yield Owner(db, session_control=True)


def permit(allowed=True):
    @contextmanager
    def check():
        if not allowed:
            raise SandboxError("fenced")
        yield

    return check


def settle(owner, assignment, result):
    owner.settle(
        assignment,
        cleaned=result.cleaned,
        succeeded=result.succeeded,
        artifact=result.artifact,
        reason=result.reason,
    )


def test_desktop_simulation_uses_exclusive_owner_and_reopens_same_result(owner, tmp_path):
    runtime = DesktopWorksheetSimulation(tmp_path / "desktop")
    runtime.scratch.mkdir()
    started = owner.command("start").run_id
    opened = owner.advance()
    settle(owner, opened, runtime.execute(opened, permit=permit(), cancelled=lambda: False))
    takeover = dict(run_id=started, expected_revision=owner.view().revision)
    owner.command("takeover", session="a" * 64, **takeover)
    current = owner.view()
    assert current.status == "owner_control"
    with pytest.raises(Refused) as refused:
        owner.command(
            "fill",
            session="b" * 64,
            run_id=started,
            expected_revision=current.revision,
            draft="North reading room",
            window="morning",
        )
    assert str(refused.value) == "computer_conflict"
    owner.command(
        "fill",
        session="a" * 64,
        run_id=started,
        expected_revision=current.revision,
        draft="North reading room",
        window="morning",
    )
    filled = owner.advance()
    settle(owner, filled, runtime.execute(filled, permit=permit(), cancelled=lambda: False))
    owner.command(
        "handback",
        session="a" * 64,
        run_id=started,
        expected_revision=owner.view().revision,
    )
    generated = owner.advance()
    result = runtime.execute(generated, permit=permit(), cancelled=lambda: False)
    assert result.artifact == REPORT and result.cleaned
    settle(owner, generated, result)
    owner.store = owner.new_store()
    assert owner.view().status == "completed"
    assert owner.view().run_id == started
    assert owner.view().artifact.sha256 == sha256(REPORT).hexdigest()
    assert list(runtime.scratch.iterdir()) == []


def test_desktop_simulation_holds_cleanup_on_host_loss_and_fences_stop(owner, tmp_path):
    runtime = DesktopWorksheetSimulation(tmp_path / "desktop")
    runtime.scratch.mkdir()
    run = owner.command("start").run_id
    assignment = owner.advance()

    @contextmanager
    def lose_contact():
        yield
        runtime.contact.clear()

    result = runtime.execute(assignment, permit=lose_contact, cancelled=lambda: False)
    assert not result.cleaned and not result.succeeded
    assert result.artifact is None and result.reason == "process_stop_unconfirmed"
    owner.command("cancel", run_id=run)
    settle(owner, assignment, result)
    assert owner.view().status == "cleanup_required"
    assert not runtime.reap(assignment.job_id).cleaned

    runtime.contact.set()
    assert runtime.reap(assignment.job_id).cleaned
    assert list(runtime.scratch.iterdir()) == []
    stopped = runtime.execute(
        replace(assignment, action="generate"), permit=permit(False), cancelled=lambda: True
    )
    assert stopped.cleaned and stopped.reason == "fenced" and stopped.artifact is None
    assert list(runtime.scratch.iterdir()) == []
