"""Seed synthetic conversations for the packaged Chat History search audit.

Every row goes through the native session store inside the owning workspace
scope. Nothing here calls a model or reads operator data.
"""

TERM = "quillfeather"
SHARED_SESSION = "shared-history-thread"
# Literal markup must reach the History row as text, never as markup.
MARKUP_MESSAGE = (
    "Kepler's second law: the quillfeather orbit sweeps <b>equal areas</b> "
    "in equal times, see [link](x) for the derivation."
)
FILLER = (
    "Unrelated follow-up number {n}: compare perihelion and aphelion speeds, "
    "then sketch the ellipse with both foci labelled and the semi-major axis marked."
)
DEVICES = ("desktop", "mobile")


async def _conversation(store, session_id, title, before, match_role, match_text, after):
    session = await store.create_session(title=title, session_id=session_id)
    for n in range(before):
        await store.add_message(session["id"], "user", FILLER.format(n=n))
    matched = await store.add_message(session["id"], match_role, match_text)
    for n in range(after):
        role = "assistant" if n % 2 else "user"
        await store.add_message(session["id"], role, FILLER.format(n=before + n))
    return dict(session_id=session["id"], title=title, message_id=matched)


async def seed_history_search(workspaces):
    from deeptutor.services.session.sqlite_store import get_sqlite_session_store
    from deeptutor.services.workspace.context import workspace_context

    first, second = workspaces
    with workspace_context(first):
        store = get_sqlite_session_store()
        orbit = await _conversation(
            store, SHARED_SESSION, "Orbit notes", 2, "assistant", MARKUP_MESSAGE, 14
        )
        archived = await _conversation(
            store,
            "archived-history-thread",
            "Archived lab digest",
            0,
            "user",
            "Please keep this quillfeather lab digest for later.",
            1,
        )
        await store.update_session_preferences(archived["session_id"], {"archived": True})
    with workspace_context(second):
        store = get_sqlite_session_store()
        revision = await _conversation(
            store,
            SHARED_SESSION,
            "Revision plan",
            3,
            "user",
            "Remind me what the quillfeather mnemonic stands for before the exam.",
            12,
        )
        # Deletion is permanent. Each browser project deletes its own row through History.
        deletable = {
            device: await _conversation(
                store,
                "delete-me-" + device,
                "Disposable " + device + " notes",
                0,
                "user",
                "Throwaway quillfeather note for the " + device + " deletion check.",
                0,
            )
            for device in DEVICES
        }
    return dict(
        term=TERM,
        markup=MARKUP_MESSAGE,
        shared_session=SHARED_SESSION,
        matches=[
            dict(orbit, workspace=first, role="assistant"),
            dict(revision, workspace=second, role="user"),
        ],
        archived=dict(archived, workspace=first),
        deletable={device: dict(row, workspace=second) for device, row in deletable.items()},
    )
