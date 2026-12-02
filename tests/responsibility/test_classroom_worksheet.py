from contextlib import closing
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from uuid import uuid4

import pytest

from deeptutor.services.classroom import (
    ClassroomConflict,
    ClassroomDenied,
    ClassroomStore,
    Member,
    Scope,
)
from deeptutor.services.responsibility.classroom_effect import classroom_draft_valid

TEACHER = Scope("u_teacher", "ws_teacher", "c_teacher", "teacher")
OTHER = Scope("u_other", "ws_other", "c_other", "teacher")
STUDENT = Scope("u_student", "ws_student", "c_student", "student")
REMOVED = Scope("u_removed", "ws_removed", "c_removed", "student")


def student(scope, name, *, allowed=True):
    date = datetime.now(UTC) + timedelta(days=1 if allowed else -1)
    return Member(scope.account, scope.workspace, scope.course, name, date.isoformat())


@pytest.fixture
def classroom(tmp_path):
    store = ClassroomStore(tmp_path)
    roster = [student(STUDENT, "Synthetic Ada"), student(REMOVED, "Synthetic Bo")]
    store.set_synthetic_roster("class-one", "Synthetic Algebra", TEACHER, roster)
    store.set_synthetic_roster("class-two", "Synthetic Science", OTHER, [roster[1]])
    return store, roster


def review(store, revision=1):
    draft = store.view(TEACHER).draft
    assert draft.revision == revision
    return store.review(TEACHER, draft.revision, draft.digest)


def test_generic_effect_cannot_change_the_exact_worksheet_revision_or_use_scalar_json(classroom):
    store, _ = classroom
    store.save(TEACHER, 0, "Linear graphs", "Draw a linear graph.")
    accepted = review(store)
    draft = SimpleNamespace(
        operation="document.update", content=accepted.payload(), expected_version=1
    )
    assert classroom_draft_valid(draft)
    draft.expected_version = 2
    assert not classroom_draft_valid(draft)
    draft.content = "null"
    assert not classroom_draft_valid(draft)


def stage(store, reviewed):
    stage = store.stage(TEACHER, reviewed.id)
    parent, intent = str(uuid4()), str(uuid4())
    store.link_parent(stage.id, parent)
    store.link_intent(stage.id, parent, intent)
    return stage, parent, intent


def apply(store, creation, apply_id=None, permit=lambda: True):
    review, parent, intent = creation
    operation_id = apply_id or str(uuid4())
    return store.apply(
        "class-one",
        TEACHER.account,
        TEACHER.workspace,
        parent,
        intent,
        review.payload(),
        operation_id,
        permit,
        lambda: "original-receipt",
    )


def test_classroom_private_review_exact_audience_and_one_durable_share(classroom):
    store, _ = classroom
    assert store.view(STUDENT).shared is None
    store.save(TEACHER, 0, "Linear graphs", "Draw y = 2x + 1 for 0 to 5.")
    assert store.view(STUDENT).draft is None
    assert store.view(OTHER).draft is None
    with pytest.raises(ClassroomDenied):
        store.view(Scope(TEACHER.account, "ws_other", TEACHER.course, "teacher"))

    reviewed = review(store)
    assert reviewed.class_name == "Synthetic Algebra"
    assert reviewed.recipients == ("Synthetic Ada", "Synthetic Bo")
    assert store.view(STUDENT).shared is None

    creation = stage(store, reviewed)
    assert apply(store, creation, permit=lambda: False) is None
    assert store.view(STUDENT).shared is None
    operation = str(uuid4())
    assert apply(store, creation, operation) == "original-receipt"
    reopened = ClassroomStore(store.directory)
    assert apply(reopened, creation, operation) == "original-receipt"
    assert apply(reopened, creation) is None
    assert reopened.view(STUDENT).shared.title == "Linear graphs"
    with closing(reopened.connect()) as db:
        assert db.execute("SELECT count(*) FROM shares").fetchone()[0] == 1
    assert reopened.view(OTHER).shared is None


def test_changed_draft_or_roster_refuses_approval_and_removed_student_loses_access(classroom):
    store, roster = classroom
    store.save(TEACHER, 0, "Original", "Review this version.")
    initial = stage(store, review(store))
    store.save(TEACHER, 1, "Changed", "This version needs its own approval.")
    assert apply(store, initial) is None
    with pytest.raises(ClassroomConflict):
        store.stage(TEACHER, initial[0].id)
    edited = stage(store, review(store, revision=2))
    assert apply(store, edited) == "original-receipt"
    assert store.view(REMOVED, class_id="class-one").shared.title == "Changed"
    store.set_synthetic_roster("class-one", "Synthetic Algebra", TEACHER, roster[:1])
    assert apply(store, edited) is None
    with pytest.raises(ClassroomDenied):
        store.view(REMOVED, class_id="class-one")
    assert store.view(STUDENT).shared is None


def test_expired_consent_changed_assignment_and_no_evidence_fields(classroom):
    store, roster = classroom
    store.save(TEACHER, 0, "Safe projection", "Draw the graph.")
    initial = stage(store, review(store))
    store.set_synthetic_roster(
        "class-one",
        "Synthetic Algebra",
        TEACHER,
        [roster[0], student(REMOVED, "Synthetic Bo", allowed=False)],
    )
    assert apply(store, initial) is None
    with pytest.raises(ClassroomDenied):
        review(store)
    with pytest.raises(ClassroomDenied):
        store.view(REMOVED, class_id="class-one")
    store.set_synthetic_roster(
        "class-one", "Synthetic Algebra", Scope("u_new", "ws_new", "c_new", "teacher"), roster
    )
    assert apply(store, initial) is None
    with pytest.raises(ClassroomDenied):
        store.view(TEACHER)
    new_teacher = Scope("u_new", "ws_new", "c_new", "teacher")
    assert store.view(new_teacher).draft is None


def test_expired_unpublished_review_renews_and_published_review_keeps_receipt(
    classroom, monkeypatch
):
    from deeptutor.services import classroom as classroom_module

    store, _ = classroom
    clock = datetime.now(UTC)
    monkeypatch.setattr(classroom_module, "_now", lambda: clock)
    store.save(TEACHER, 0, "Renewable", "Draw the graph.")
    original = stage(store, review(store))
    clock += timedelta(minutes=21)
    assert store.view(TEACHER).review_expired is True
    assert store.view(TEACHER).reviewed is None
    renewed = stage(store, review(store))
    assert renewed[0].id != original[0].id
    assert renewed[0].worksheet == original[0].worksheet
    assert apply(store, original) is None
    assert apply(store, renewed) == "original-receipt"
    clock += timedelta(minutes=21)
    assert store.view(TEACHER).review_expired is False
    assert review(store).id == renewed[0].id


def test_receiver_rechecks_native_course_after_final_permit(classroom):
    store, _ = classroom
    active = True

    def archive_course():
        nonlocal active
        active = False
        return True

    guarded = ClassroomStore(store.directory, course_current=lambda *_: active)
    guarded.save(TEACHER, 0, "Current source", "Draw the graph.")
    creation = stage(guarded, review(guarded))
    assert apply(guarded, creation, permit=archive_course) is None
    with closing(guarded.connect()) as db:
        assert db.execute("SELECT count(*) FROM shares").fetchone()[0] == 0


@pytest.mark.asyncio
async def test_native_classroom_course_review_and_effect_after_restart(
    tmp_path,
    write_marker,
    write_registration,
    write_accounting,
    write_effects,
    monkeypatch,
    require_qualified_storage,
):
    import json

    from httpx import ASGITransport, AsyncClient

    from deeptutor.api.routers import courses
    from deeptutor.multi_user.paths import user_context
    from deeptutor.services.courses import get_course_service
    from deeptutor.services.responsibility.classroom_effect import CLASSROOM_TARGET, classroom_store
    from deeptutor.services.responsibility.effects_models import EffectPreparationEnvelope
    from deeptutor.services.workspace.context import workspace_context
    from tests.responsibility.conftest import accounting_file, effects_file, handoff_registration
    from tests.responsibility.test_effects_http import approve, command, eventually
    from tests.responsibility.test_handoff_http import qualified
    from tests.responsibility.test_handoff_owner import hello
    from tests.responsibility.test_http import evaluation_http

    qualified(require_qualified_storage)

    def configure(accounts):
        marker_path = write_marker(accounts)
        marker = json.loads(marker_path.read_text())
        registration = handoff_registration(marker)
        accounting = accounting_file(marker, registration)
        write_registration(marker_path, registration)
        write_accounting(marker_path, accounting)
        binding = effects_file(marker, registration, accounting)
        binding["targets"].append(
            {
                "account_id": accounts[0],
                "operation": "document.update",
                "target": CLASSROOM_TARGET,
                "audience": None,
            }
        )
        binding["synthetic_classroom"] = {"account_id": accounts[0], "class_id": "algebra"}
        write_effects(binding)
        return marker_path

    async with evaluation_http(
        tmp_path, configure, monkeypatch, roles=("teacher", "student", "teacher")
    ) as surface:
        assert surface.owner.effects_enabled, (await surface.client.get("availability")).text
        paths, scopes = [], []
        for user, name in zip(surface.users, ("Teacher view", "Learner view", "Other view")):
            with user_context(user), workspace_context(""):
                course = get_course_service().create(name=name)
            scopes.append(Scope(user.id, "", course.id, user.role))
            paths.append(f"/api/courses/{course.id}/classroom")
        access = surface.app.state.application_container.responsibility_access
        store = classroom_store(tmp_path, access=access)
        surface.app.state.application_container.classroom = store
        surface.app.include_router(courses.router, prefix="/api/courses")
        roster = [student(scopes[1], "Synthetic learner")]
        store.set_synthetic_roster("algebra", "Synthetic Algebra", scopes[0], roster)

        transport = ASGITransport(app=surface.app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            teacher, learner, stranger = surface.headers
            draft_command = {
                "action": "save",
                "revision": 0,
                "title": "Plot a line",
                "body": "Graph y = 2x + 1 for 0 to 5.",
            }
            response = await client.post(
                paths[0],
                headers=teacher,
                json=draft_command | {"learner_evidence": "This field is out of scope"},
            )
            assert response.status_code == 422
            response = await client.post(paths[0], headers=teacher, json=draft_command)
            assert response.status_code == 200, response.text
            draft = response.json()["draft"]
            assert (await client.get(paths[1], headers=learner)).json()["shared"] is None
            assert (await client.get(paths[0], headers=stranger)).status_code == 404

            async def stage_native(draft):
                response = await client.post(
                    paths[0],
                    headers=teacher,
                    json={
                        "action": "review",
                        "revision": draft["revision"],
                        "digest": draft["digest"],
                    },
                )
                assert response.status_code == 200, response.text
                review = response.json()["reviewed"]
                assert (review["class_name"], review["recipients"]) == (
                    "Synthetic Algebra",
                    ["Synthetic learner"],
                )
                response = await client.post(
                    paths[0],
                    headers=teacher,
                    json={
                        "action": "stage",
                        "review_id": review["id"],
                    },
                )
                assert response.status_code == 200, response.text
                staged = response.json()["reviewed"]
                parent, intent = staged["parent_id"], staged["intent_id"]
                assert parent and intent
                worker = await hello(surface.owner)
                claimed = await surface.owner.worker_effect_command(
                    worker,
                    EffectPreparationEnvelope(**command("claim", intent_id=intent, generation=1)),
                )
                assert claimed.outcome == "applied", claimed
                adopted = await surface.owner.worker_effect_command(
                    worker,
                    EffectPreparationEnvelope(
                        **command(
                            "propose",
                            intent_id=intent,
                            generation=1,
                            preparation_no=claimed.preparation_no,
                            fence=claimed.fence,
                            draft=claimed.draft.model_dump(mode="json"),
                            fixture_units=1,
                        )
                    ),
                )
                assert adopted.outcome == "applied", adopted
                prefix = f"responsibilities/{parent}"
                effect = prefix + "/effects/" + intent
                detail = (await surface.client.get(effect)).json()
                assert detail["action"]["payload"]["provider"] == "synthetic-classroom-v1"
                record = (await surface.client.get(prefix)).json()["record"]
                return effect, prefix + "/effect-commands", approve(record, detail)

            old_effect, old_commands, old_approval = await stage_native(draft)
            second = await client.post(
                paths[0],
                headers=teacher,
                json=draft_command
                | {
                    "revision": 1,
                    "body": "Graph y = 3x + 1 for 0 to 5.",
                },
            )
            assert second.status_code == 200, second.text
            assert (await surface.client.post(old_commands, json=old_approval)).status_code == 409
            assert (await surface.client.get(old_effect)).json()["action"] is None
            assert (await client.get(paths[1], headers=learner)).json()["shared"] is None

            def course_status(status):
                with user_context(surface.users[0]), workspace_context(""):
                    get_course_service().set_status(scopes[0].course, status)

            stale_effect, stale_commands, stale_approval = await stage_native(
                second.json()["draft"]
            )
            course_status("archived")
            assert (
                await surface.client.post(stale_commands, json=stale_approval)
            ).status_code == 409
            assert (await surface.client.get(stale_effect)).json()["action"] is None
            assert (await client.get(paths[1], headers=learner)).status_code == 404
            course_status("active")
            third = await client.post(
                paths[0],
                headers=teacher,
                json=draft_command
                | {
                    "revision": 2,
                    "body": "Graph y = 4x + 1 for 0 to 5.",
                },
            )
            assert third.status_code == 200, third.text
            effect, commands, approval = await stage_native(third.json()["draft"])
            result = await surface.client.post(commands, json=approval)
            assert result.status_code == 200, result.text
            settled = await eventually(
                surface.client,
                effect,
                lambda d: d["attempt"] and d["attempt"]["outcome"] == "succeeded",
            )
            assert settled["attempt"]["committed_effects"] == 1
            await surface.restart()
            repeated = (await surface.client.post(commands, json=approval)).json()
            assert repeated["duplicate"] is True
            received = await client.get(paths[1], headers=learner)
            assert received.status_code == 200, received.text
            assert received.json()["shared"] == third.json()["draft"]
            course_status("archived")
            assert (await client.get(paths[1], headers=learner)).status_code == 404
            assert (await surface.client.get(effect)).json()["action"] is None
            course_status("active")
            assert received.json()["draft"] is None and received.json()["reviewed"] is None

            moved = Member(
                "u_fixture", "", "new_course", "Synthetic replacement", roster[0].consent_until
            )
            store.set_synthetic_roster("algebra", "Synthetic Algebra", scopes[0], [moved])
            assert (await client.get(paths[1], headers=learner)).status_code == 404
            assert (await surface.client.get(effect)).json()["action"] is None
            with closing(store.connect()) as db:
                assert db.execute("SELECT count(*) FROM shares").fetchone()[0] == 1
