"""Seed the figure journeys' lessons into the fixture stack's throwaway home.

Run by ``scripts/e2e-fixture-stack.mjs --figures`` from the repository root with
DEEPTUTOR_HOME set; prints ``{"roles": session_id, "lanes": session_id}``.
The records come from the shared fixture, so the journey renders exactly what the
Python and TypeScript validators accept.
"""

import asyncio
import json
from pathlib import Path

from deeptutor.services.path_service import get_path_service
from deeptutor.services.session.sqlite_store import SQLiteSessionStore
from deeptutor.testing.figure_seed import seed_figure_lesson

LESSONS = {
    "roles": ("How does a plant make food?", "c5", "valid_steps_with_roles"),
    "lanes": ("How does a TCP handshake work?", "c8", "valid_lanes_steps_tcp"),
}


async def main() -> None:
    data = json.loads(Path("tests/fixtures/lesson_figure_cases.json").read_text(encoding="utf-8"))
    cases = {case["name"]: case for case in data["cases"]}
    store = SQLiteSessionStore(get_path_service().get_chat_history_db())
    out = {}
    for key, (prompt, content, case) in LESSONS.items():
        seeded = await seed_figure_lesson(
            store,
            user_text=prompt,
            assistant_text=data["contents"][content],
            figures=cases[case]["figures"],
            title=f"Figure journey: {key}",
        )
        out[key] = seeded["session_id"]
    print(json.dumps(out))


asyncio.run(main())
