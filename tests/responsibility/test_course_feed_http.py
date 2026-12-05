import json

from httpx import ASGITransport, AsyncClient
import pytest

from deeptutor.api.routers import courses
from deeptutor.app.course_feed import check_subscribed_courses
from deeptutor.services.course_feed import CourseFeed
from tests.responsibility.test_http import evaluation_http


@pytest.mark.asyncio
async def test_native_course_connection_survives_close_and_refuses_foreign_account(
    tmp_path, monkeypatch, write_marker
):
    async with evaluation_http(tmp_path, write_marker, monkeypatch, mode="off") as surface:
        directory = tmp_path / "provider"
        directory.mkdir()
        container = surface.app.state.application_container
        container.course_feed = CourseFeed(directory)
        surface.app.include_router(courses.router, prefix="/api/courses")
        from deeptutor.multi_user.paths import user_context
        from deeptutor.services.courses import get_course_service
        from deeptutor.services.workspace.context import workspace_context

        with user_context(surface.users[0]), workspace_context(""):
            course = get_course_service().create(name="Feed test")
        target = "/api/courses/" + course.id + "/feed"
        binding = dict(
            owner_id=surface.users[0].id,
            workspace_id="",
            course_id=course.id,
            grant_id="g1",
            source_id="calc",
            origin="Calculus staff",
            state="active",
        )
        (directory / "grant.json").write_text(json.dumps(binding))
        (directory / "events.json").write_text(json.dumps({"source_id": "calc", "changes": []}))
        transport = ASGITransport(app=surface.app)
        async with AsyncClient(
            transport=transport, base_url="http://test", headers=surface.headers[0]
        ) as client:
            available = await client.get(target)
            assert available.status_code == 200, available.text
            first = available.json()
            assert first["status"] == "available"
            response = await client.post(
                target, json={"action": "connect", "binding": first["binding"], "generation": 0}
            )
            assert response.status_code == 200, response.text
        (directory / "events.json").write_text(
            json.dumps(
                {
                    "source_id": "calc",
                    "changes": [
                        {"item_id": "lab", "revision": 1, "title": "Bring the graph worksheet"}
                    ],
                }
            )
        )
        check_subscribed_courses(CourseFeed(directory), container.responsibility_access)
        async with AsyncClient(
            transport=transport, base_url="http://test", headers=surface.headers[0]
        ) as second:
            checked = (await second.get(target)).json()
            assert checked["status"] == "current"
            assert checked["alerts"][0]["title"] == "Bring the graph worksheet"
            assert (await second.get(target, headers=surface.headers[1])).status_code == 404
            tampered = await second.post(
                target,
                json={"action": "check", "generation": checked["generation"], "url": "other"},
            )
            assert tampered.status_code == 422
            (directory / "grant.json").write_text(json.dumps(dict(binding, state="revoked")))
            hidden = (await second.get(target)).json()
            assert hidden["status"] == "revoked" and not hidden["alerts"]
