from contextlib import contextmanager
import os
from types import SimpleNamespace
from uuid import uuid4

from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
import pytest

from deeptutor.api.routers import study_reviews
from deeptutor.app import workspace_specialist as specialist
from deeptutor.app.study_review import StudyReviewService
from deeptutor.app.study_review_source import StudySourceUnavailable
from deeptutor.services.responsibility.ledger import CanonicalStudyReviewLedger
from deeptutor.services.responsibility.study_review_ledger import StudyReviewLedger


@pytest.mark.parametrize(
    "name", ["../course.md", "private/file.md", ".env", "CON.txt", "x.txt:other", "/etc/hosts"]
)
def test_source_cannot_name_another_directory_or_device(tmp_path, name):
    with pytest.raises(StudySourceUnavailable):
        specialist.read_file(tmp_path, name)


def test_source_refuses_hardlinked_files(tmp_path):
    outside = tmp_path / "outside.txt"
    outside.write_text("private note")
    folder = tmp_path / "course"
    folder.mkdir()
    os.link(outside, folder / "lesson.txt")
    with pytest.raises(StudySourceUnavailable):
        specialist.read_file(folder, "lesson.txt")


@pytest.mark.asyncio
async def test_private_proposal_replays_and_disappears_after_withdrawal(tmp_path, monkeypatch):
    workspace = "algebra"
    scope = ("learner-adult", workspace)
    course = tmp_path / "course"
    course.mkdir()
    filename = "triangles.md"
    contents = b"# Similar triangles\nThe angles correspond.\n"
    (course / filename).write_bytes(contents)
    current = SimpleNamespace(workspace_id=workspace, content_root=course, archived=False)
    monkeypatch.setattr(specialist, "get_workspace_scope", lambda: current)
    monkeypatch.setattr(
        specialist, "get_current_user_or_none", lambda: SimpleNamespace(id=scope[0])
    )
    row = dict(
        workspace_id=workspace,
        kind="workspace",
        archived=False,
        path=str(course),
        display_name="Algebra",
    )
    monkeypatch.setattr(
        specialist, "get_content_workspace_service", lambda: SimpleNamespace(_catalog=lambda: [row])
    )

    directory = tmp_path / "service"
    directory.mkdir()
    StudyReviewLedger(directory / "study-reviews-v1.sqlite3")
    CanonicalStudyReviewLedger.activate(directory)
    ledger = CanonicalStudyReviewLedger.open_active(directory)
    profile = SimpleNamespace(
        active=lambda: True,
        specialist_enabled=True,
        retention_days=1,
        member=lambda owner, selected: SimpleNamespace() if (owner, selected) == scope else None,
    )

    @contextmanager
    def authorize(owner, selected, *, write):
        assert (owner, selected) == scope
        yield current

    access = SimpleNamespace(
        current_account=authorize,
        current=lambda proof, write: authorize(proof.principal_id, proof.workspace_id, write=write),
    )
    owner = SimpleNamespace(study_review_ledger=lambda: ledger)

    def start_service():
        service = StudyReviewService(
            directory, owner, access, None, None, age_refused=lambda _: False
        )
        service.profile = lambda: profile
        service._incarnation = ledger.start_incarnation()
        return service

    container = SimpleNamespace(study_reviews=start_service())
    app = FastAPI()
    app.include_router(study_reviews.router)
    app.dependency_overrides[study_reviews.require_auth] = lambda: "synthetic"
    monkeypatch.setattr(study_reviews, "_container", lambda request: container)
    monkeypatch.setattr(
        study_reviews,
        "_capture",
        lambda request, payload: SimpleNamespace(
            principal_id=request.headers.get("x-fixture-user", scope[0]),
            workspace_id=request.query_params.get("dt_workspace", workspace),
        ),
    )
    endpoint = "/api/study-reviews"
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://synthetic") as client:
        preview = await client.post(endpoint + "/proposals/source", json={"filename": filename})
        assert preview.status_code == 200
        expected = preview.json()
        assert expected["workspace_name"] == "Algebra" and expected["workspace_id"] == workspace
        request = {
            "filename": filename,
            "source_revision": expected["source_revision"],
            "command_id": str(uuid4()),
        }
        admitted = await client.post(endpoint + "/proposals", json=request)
        assert admitted.status_code == 201
        identity = (admitted.json()["id"], admitted.json()["revision"])
        replay = await client.post(endpoint + "/proposals", json=request)
        assert (replay.json()["id"], replay.json()["revision"]) == identity
        mismatch = await client.post(
            endpoint + "/proposals", json={**request, "filename": "another.txt"}
        )
        assert mismatch.status_code == 409
        assert (
            await client.post(
                endpoint + "/proposals/source?dt_workspace=other", json={"filename": filename}
            )
        ).status_code == 404
        assert (
            await client.post(
                endpoint + "/proposals/source",
                headers={"x-fixture-user": "other"},
                json={"filename": filename},
            )
        ).status_code == 404

    container.study_reviews = start_service()
    record = ledger.claim({scope}, incarnation=container.study_reviews._incarnation)
    await container.study_reviews._work_body(record, ledger)
    ledger = CanonicalStudyReviewLedger.open_active(directory)
    container.study_reviews = start_service()
    route = f"{endpoint}/{identity[0]}?revision={identity[1]}&include_custody=true"
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://synthetic"
    ) as returning:
        response = await returning.get(route)
        view = response.json()["review"]
        assert view["status"] == "ready" and view["specialist"]
        assert view["source_revision"] == expected["source_revision"]
        proposal = view["result"]["recap"][0]
        assert f"Topics/similar-triangles/{filename}" in proposal["text"]
        assert proposal["citations"] == [{"message_id": 1, "quote": "# Similar triangles"}]
        assert (
            await returning.get(f"{endpoint}/{identity[0]}/download?revision=1")
        ).text.startswith("# Course file proposal")
        assert (
            list(course.iterdir()) == [course / filename]
            and (course / filename).read_bytes() == contents
        )
        profile.specialist_enabled = False
        assert (await returning.get(route)).json()["review"] is None
        profile.specialist_enabled = True
        (course / filename).write_text("A new source version")
        changed = await returning.get(route)
        assert (
            changed.json()["custody"]["state"] == "source_withdrawn"
            and changed.json()["review"] is None
        )
        assert "Similar triangles" not in changed.text
        assert (
            await returning.get(f"{endpoint}/{identity[0]}/download?revision=1")
        ).status_code == 404
        (course / filename).unlink()
        assert (await returning.get(route)).json()["review"] is None
        withdrawn_start = await returning.post(
            endpoint + "/proposals", json={**request, "command_id": str(uuid4())}
        )
        assert withdrawn_start.status_code == 409
