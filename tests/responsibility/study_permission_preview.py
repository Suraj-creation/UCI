"""Run the ordinary AVEN API with one disposable family and synthetic G4 authority."""

import argparse
import asyncio
import json
import os
from pathlib import Path
import secrets
import tempfile
import time


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, required=True)
    args = parser.parse_args()
    home = Path(tempfile.mkdtemp(prefix="aven-guardian-preview-"))
    os.environ["DEEPTUTOR_HOME"] = str(home)
    os.environ["DEEPTUTOR_AUTH_ENABLED"] = "true"
    from deeptutor.services.config.runtime_settings import get_runtime_settings_service

    settings = get_runtime_settings_service()
    settings.save_auth({"enabled": True})
    settings.save_system(
        {
            **settings.load_system(),
            "learner_entitlements_enabled": True,
            "version_check_enabled": False,
        }
    )
    from deeptutor.multi_user import grants, guardians
    from deeptutor.multi_user.context import user_from_token_payload
    from deeptutor.multi_user.paths import user_context
    from deeptutor.multi_user.study_permissions import PURPOSE, StudyConsent
    from deeptutor.services import auth
    from deeptutor.services.path_service import get_path_service
    from deeptutor.services.practice.storage import PracticeStore
    from deeptutor.services.session.sqlite_store import SQLiteSessionStore
    from deeptutor.services.workspace.context import workspace_context

    if not auth.AUTH_ENABLED or auth.POCKETBASE_ENABLED or not auth.is_first_user():
        raise RuntimeError("Expected a new native authentication store")
    auth.add_user("bootstrap", secrets.token_urlsafe(32), role="admin")
    accounts = {}
    for name, preset in (("demo-guardian", "standard"), ("demo-learner", "learner")):
        password = secrets.token_urlsafe(24)
        auth.add_user(name, password, preset=preset)
        login = auth.authenticate(name, password)
        accounts[preset] = {"username": name, "password": password, "id": login.user_id}
    learner = accounts["learner"]["id"]
    grants.save_grant(learner, grants.learner_grant(learner))
    relationship = guardians.authorize_guardian(
        accounts["standard"]["id"], learner, {"manage_restrictions"}
    )
    consent = StudyConsent(
        "disposable-practice",
        "1",
        learner,
        "",
        relationship["id"],
        PURPOSE,
        "9-12",
        time.time() + 7 * 86400,
        "verified",
    )
    with user_context(user_from_token_payload(login)), workspace_context(""):
        path = get_path_service().get_chat_history_db()
        sessions = SQLiteSessionStore(path)

        async def seed():
            await sessions.ensure_notebook_session("demo-lesson", "Fractions")
            await sessions.upsert_notebook_entries(
                "demo-lesson",
                [
                    {
                        "question_id": "halves",
                        "question": "Which fraction equals one half?",
                        "question_type": "single_choice",
                        "options": {"A": "2/4", "B": "1/4"},
                        "correct_answer": "A",
                        "user_answer": "B",
                        "is_correct": False,
                        "source": "deep_question",
                    }
                ],
            )

        asyncio.run(seed())
        with PracticeStore(path).connect() as db:
            db.execute(
                "UPDATE practice_review_state SET due_at=?, first_wrong_at=?",
                (time.time() - 60, time.time() - 86400),
            )

    import uvicorn

    from deeptutor.api.main import app
    from deeptutor.app.container import get_application_container

    get_application_container().study_permissions.consent_reader = lambda *_: consent
    login_path = home / "demo-logins.json"
    login_path.write_text(json.dumps(accounts), encoding="utf-8")
    print(f"Disposable family login file: {login_path}", flush=True)
    uvicorn.run(app, host="127.0.0.1", port=args.port, access_log=False)


if __name__ == "__main__":
    main()
