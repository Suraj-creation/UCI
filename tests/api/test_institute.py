"""Institute chapter identity, scope, source revisions, and independent evidence."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest

from deeptutor.api.routers import institute as api
from deeptutor.services import institute_teaching as teaching
from deeptutor.services.institute import InstituteStore

BASE = "/api/institute"


@pytest.fixture
def client(tmp_path, monkeypatch):
    app = FastAPI()
    app.include_router(api.router, prefix=BASE)
    from types import SimpleNamespace

    from deeptutor.services import session as sessions
    from deeptutor.services.config import runtime_settings
    from deeptutor.services.practice import institute as practice_bridge
    from deeptutor.services.session.sqlite_store import SQLiteSessionStore

    workspace = tmp_path / "workspace"
    root = workspace / "institute"
    bank = SQLiteSessionStore(tmp_path / "chat_history.db")
    monkeypatch.setattr(sessions, "get_sqlite_session_store", lambda: bank)
    monkeypatch.setattr(
        practice_bridge,
        "get_path_service",
        lambda: SimpleNamespace(
            get_workspace_dir=lambda: workspace, get_chat_history_db=lambda: bank.db_path
        ),
    )
    monkeypatch.setattr(api, "InstituteStore", lambda: InstituteStore(root))
    monkeypatch.setattr(
        runtime_settings, "lesson_flags", lambda: {"explorations": True, "selection_actions": True}
    )

    async def generate(action, topic, passages, packet):
        if action == "practice":
            assert packet["lesson"]
            return {
                "prompt": "Which quantity changes when the endpoint moves?",
                "choices": ["displacement", "mass", "temperature", "duration"],
                "key": "displacement",
                "solution": "The endpoint sets the change in position.",
                "kind": "application",
                "accuracy_review": "model_checked_v1",
            }
        if action == "question":
            return {"text": "Consider how the stated relationship applies in this example."}
        return {
            "text": "Use the relationship between the two quantities to compare a pair of cases.",
            "note": passages[0]["quote"].splitlines()[-1][:150],
        }

    monkeypatch.setattr(teaching, "generate", generate)
    return TestClient(app)


def setup(client, name="River", kind="school"):
    r = client.post(
        BASE, json={"name": name, "kind": kind, "cohort": "Year one", "subjects": ["Physics"]}
    )
    assert r.status_code == 200, r.text
    inst = next(i for i in r.json()["institutions"] if i["name"] == name)
    return inst["cohorts"][0]["subjects"][0]["id"]


def source(client, sid, title, text, role="core", edition=""):
    r = client.post(
        f"{BASE}/subjects/{sid}/materials",
        json={
            "title": title,
            "text": text,
            "role": role,
            "edition": edition,
        },
    )
    assert r.status_code == 200, r.text
    return r.json()["subject"]


def chapters(client, sid):
    base = f"{BASE}/subjects/{sid}"
    r = client.get(base + "/outline")
    assert r.status_code == 200, r.text
    rows = r.json()["chapters"]
    rows[0]["prerequisites"] = ["Direction"]
    r = client.post(base + "/chapters", json={"chapters": rows})
    assert r.status_code == 200, r.text
    return r.json()["subject"]["chapters"]


def test_setup_confirmation_switching_and_idempotent_checks(client):
    sid = setup(client)
    assert setup(client) == sid
    other = setup(client, "River College", "college")
    assert other != sid
    source(
        client,
        sid,
        "Field notes",
        "# Motion\nDisplacement measures directed change in position.\n"
        "# Time\nA time interval measures elapsed duration.",
    )
    source(client, sid, "Reference", "Displacement has direction and magnitude.", role="reference")
    assert client.get(f"{BASE}/subjects/{other}").json()["subject"]["materials"] == []
    first, second = chapters(client, sid)
    assert [c["id"] for c in chapters(client, sid)] == [first["id"], second["id"]]
    path = f"{BASE}/subjects/{sid}/chapters/"

    def open_(chapter):
        return client.post(path + chapter["id"] + "/open").json()["session"]

    def act(action, rid, **fields):
        return client.post(
            path + first["id"] + "/actions", json={"action": action, "request_id": rid, **fields}
        )

    session = open_(first)
    r = act("teach", "teach-one", expected_revision=0)
    assert r.status_code == 200, r.text
    lesson = r.json()["session"]
    assert lesson["blocks"][0]["citations"][0]["anchor"] == "1"
    assert lesson["blocks"][0]["citations"][0]["revision"]
    assert "Displacement measures" in lesson["notes"][0]["text"]
    assert lesson["completed"]
    assert act("teach", "teach-one", expected_revision=0).json()["session"] == lesson
    assert act("note", "bad-revision", expected_revision=0, text="Test").status_code == 409
    assert open_(second)["id"] != session["id"]
    assert act("practice", "stale").status_code == 409
    assert open_(first) == lesson
    q = act("question", "q", text="How is direction represented?").json()["session"]
    assert q["questions"][0]["block_id"] == lesson["blocks"][0]["id"]
    pre = first["topics"][0]["prerequisites"][0]["id"]
    assert (
        act(
            "teach", "teach-direction", topic_id=first["topics"][0]["id"], prerequisite_id=pre
        ).status_code
        == 200
    )
    check = act("practice", "check", prerequisite_id=pre).json()["session"]["pending_check"]
    assert "key" not in check
    answer = act("answer", "answer", text="displacement", check_id=check["id"])
    assert answer.status_code == 200, answer.text
    attempt = answer.json()["session"]["evidence"]
    assert len(attempt) == 1
    assert attempt[0]["correct"] and attempt[0]["kind"] == "application"
    assert (
        act("answer", "answer", text="displacement", check_id=check["id"]).json()["session"][
            "evidence"
        ]
        == attempt
    )
    assert act("answer", "again", text="displacement", check_id=check["id"]).status_code == 409
    assert (
        act("seek", "bookmark", block_id=lesson["blocks"][0]["id"]).json()["session"]["block_index"]
        == 0
    )


def test_reference_retrieval_and_edition_review(client):
    sid = setup(client)
    source(client, sid, "Signals", "Chapter 1 Signals\nSignals encode observations.", edition="1")
    for n in range(10):
        source(
            client,
            sid,
            f"Volume {n}",
            "Quasicrystals scatter light." if n == 9 else "Metals conduct.",
            role="reference",
        )
    first = chapters(client, sid)[0]
    path = f"{BASE}/subjects/{sid}/chapters/{first['id']}"
    client.post(path + "/open")
    r = client.post(
        path + "/actions", json={"action": "question", "request_id": "q", "text": "Quasicrystals?"}
    )
    assert [c["title"] for c in r.json()["session"]["questions"][0]["citations"]] == [
        "Signals",
        "Volume 9",
    ]
    source(
        client,
        sid,
        "Signals",
        "Chapter 1 Signals\nSignals encode observations and changes.",
        edition="2",
    )
    assert (
        client.post(path + "/actions", json={"action": "teach", "request_id": "new"}).status_code
        == 409
    )
    assert chapters(client, sid)[0]["id"] == first["id"]
    assert (
        client.post(path + "/actions", json={"action": "teach", "request_id": "retry"}).status_code
        == 200
    )


def test_source_policy_and_workspace_isolation(client, tmp_path, monkeypatch):
    sid = setup(client)

    def denied(*args, **kwargs):
        raise PermissionError("Upload disabled")

    monkeypatch.setattr("deeptutor.services.institute.assert_learning_material", denied)
    assert (
        client.post(
            f"{BASE}/subjects/{sid}/materials",
            json={
                "role": "core",
                "title": "Book",
                "text": "Private source",
            },
        ).status_code
        == 403
    )
    monkeypatch.setattr(
        api, "InstituteStore", lambda: InstituteStore(tmp_path / "another-workspace")
    )
    assert client.get(f"{BASE}/subjects/{sid}").status_code == 404
    assert client.get(BASE).json()["institutions"] == []


def test_added_topic_reopens_completed_chapter(client):
    sid = setup(client)
    source(client, sid, "Motion", "# Motion\nSpeed is a scalar. Velocity has direction.")
    first = chapters(client, sid)[0]
    path = f"{BASE}/subjects/{sid}/chapters/{first['id']}"
    client.post(path + "/open")
    assert client.post(path + "/actions", json={"action": "teach", "request_id": "1"}).json()[
        "session"
    ]["completed"]
    resp = client.post(
        f"{BASE}/subjects/{sid}/chapters",
        json={
            "chapters": [
                {
                    "id": first["id"],
                    "title": "Motion",
                    "topics": ["Motion", "Velocity"],
                    "anchor": "1",
                }
            ]
        },
    )
    assert resp.status_code == 200, resp.text
    resumed = client.post(path + "/open").json()["session"]
    assert not resumed["completed"] and len(resumed["blocks"]) == 1
    lesson = client.post(path + "/actions", json={"action": "teach", "request_id": "2"}).json()
    assert lesson["session"]["completed"] and len(lesson["session"]["blocks"]) == 2
    assert (
        lesson["session"]["blocks"][-1]["topic_id"]
        == lesson["subject"]["chapters"][0]["topics"][1]["id"]
    )


def test_pending_reader_reference_enters_active_lesson_after_ingestion(client, monkeypatch):
    from types import SimpleNamespace

    from deeptutor.services import institute_sources

    sid = setup(client)
    source(client, sid, "Core", "# Atoms\nAtoms contain a nucleus.")
    first = chapters(client, sid)[0]
    path = f"{BASE}/subjects/{sid}/chapters/{first['id']}"
    client.post(path + "/open")
    state = ["processing", 0]
    monkeypatch.setattr(institute_sources, "reader_state", lambda mid: tuple(state))
    reader = SimpleNamespace(
        outline=lambda mid: [], iter_units=lambda mid: [(1, "Isotopes differ in neutron count.")]
    )
    monkeypatch.setattr(institute_sources, "ReadingStore", lambda: reader)
    mat = client.post(
        f"{BASE}/subjects/{sid}/materials",
        json={"material_id": "rm_123456789abc", "role": "reference", "title": "Chemistry"},
    )
    assert mat.status_code == 200, mat.text
    assert mat.json()["subject"]["materials"][-1]["status"] == "processing"
    state[:] = ["ready", 1]
    r = client.post(
        path + "/actions",
        json={"action": "question", "request_id": "isotopes", "text": "How do isotopes differ?"},
    )
    assert r.status_code == 200, r.text
    citations = r.json()["session"]["questions"][-1]["citations"]
    assert citations[-1]["title"] == "Chemistry" and citations[-1]["revision"] == 1


def test_pending_check_cannot_credit_replaced_core(client):
    sid = setup(client)
    source(client, sid, "Edition one", "# Induction\nA flux change induces voltage.")
    first = chapters(client, sid)[0]
    path = f"{BASE}/subjects/{sid}/chapters/{first['id']}"
    client.post(path + "/open")
    assert (
        client.post(
            path + "/actions", json={"action": "teach", "request_id": "teach-first"}
        ).status_code
        == 200
    )
    check = client.post(path + "/actions", json={"action": "practice", "request_id": "old"}).json()[
        "session"
    ]["pending_check"]
    source(client, sid, "Edition two", "# Induction\nA changing flux induces a voltage.")
    failed = client.post(
        path + "/actions",
        json={
            "action": "answer",
            "request_id": "grade",
            "text": "voltage",
            "check_id": check["id"],
        },
    )
    assert failed.status_code == 409
    skipped = client.post(
        path + "/actions", json={"action": "skip", "request_id": "skip", "check_id": check["id"]}
    )
    assert skipped.status_code == 200, skipped.text
    assert skipped.json()["session"]["evidence"] == []


def test_explicit_source_prerequisites_and_per_topic_overrides(client):
    sid = setup(client)
    source(client, sid, "Logic", "# Proof\nPrerequisites: Sets, Logic\nProve each statement.")
    outline = client.get(f"{BASE}/subjects/{sid}/outline").json()["chapters"]
    assert outline[0]["prerequisites"] == ["Sets", "Logic"]
    outline[0].update(
        topics=["Contradiction", "Induction"],
        topic_prerequisites={"Induction": ["Natural numbers"]},
    )
    r = client.post(f"{BASE}/subjects/{sid}/chapters", json={"chapters": outline})
    a, b = r.json()["subject"]["chapters"][0]["topics"]
    assert [s["title"] for s in a["prerequisites"]] == ["Sets", "Logic"]
    assert [s["title"] for s in b["prerequisites"]] == ["Natural numbers"]


def test_removing_pending_prerequisite_releases_checkpoint(client):
    sid = setup(client)
    source(client, sid, "Motion", "# Motion\nDisplacement measures directed change.")
    first = chapters(client, sid)[0]
    path = f"{BASE}/subjects/{sid}/chapters/{first['id']}"
    client.post(path + "/open")
    pre = first["topics"][0]["prerequisites"][0]["id"]
    assert (
        client.post(
            path + "/actions",
            json={"action": "teach", "request_id": "teach-pre", "prerequisite_id": pre},
        ).status_code
        == 200
    )
    check = client.post(
        path + "/actions",
        json={"action": "practice", "request_id": "practice", "prerequisite_id": pre},
    )
    assert check.json()["session"]["pending_check"]["prerequisite_id"] == pre
    outline = [
        {
            "id": first["id"],
            "title": "Motion",
            "topics": ["Motion"],
            "topic_prerequisites": {"Motion": []},
        }
    ]
    assert (
        client.post(f"{BASE}/subjects/{sid}/chapters", json={"chapters": outline}).status_code
        == 200
    )
    resumed = client.post(path + "/open").json()["session"]
    assert resumed["pending_check"] is None and resumed["evidence"] == []
    assert (
        client.post(path + "/actions", json={"action": "teach", "request_id": "resume"}).status_code
        == 200
    )


def test_deleted_reader_withholds_only_its_dependent_history(client, monkeypatch):
    from types import SimpleNamespace

    from deeptutor.services import institute_sources

    sid = setup(client)
    source(client, sid, "Core", "# Waves\nWaves transport energy.")
    rows = [{"title": "Waves", "topics": ["Dispersion", "Amplitude"], "anchor": "1"}]
    chapter = client.post(f"{BASE}/subjects/{sid}/chapters", json={"chapters": rows}).json()[
        "subject"
    ]["chapters"][0]
    path = f"{BASE}/subjects/{sid}/chapters/{chapter['id']}"
    client.post(path + "/open")
    state = ["ready", 1]
    monkeypatch.setattr(institute_sources, "reader_state", lambda mid: tuple(state))
    reader = SimpleNamespace(
        outline=lambda mid: [],
        iter_units=lambda mid: [(1, "Dispersion reveals a private rainbow signature.")],
    )
    monkeypatch.setattr(institute_sources, "ReadingStore", lambda: reader)
    assert (
        client.post(
            f"{BASE}/subjects/{sid}/materials",
            json={"title": "Lab notes", "role": "reference", "material_id": "rm_123456789abc"},
        ).status_code
        == 200
    )
    a = client.post(path + "/actions", json={"action": "teach", "request_id": "A"}).json()[
        "session"
    ]
    assert len(a["blocks"][0]["citations"]) == 2
    q = client.post(
        path + "/actions",
        json={"action": "question", "request_id": "q", "text": "Explain dispersion"},
    ).json()["session"]
    assert q["questions"]
    b = client.post(path + "/actions", json={"action": "teach", "request_id": "B"}).json()[
        "session"
    ]
    assert len(b["blocks"][1]["citations"]) == 1
    state[:] = ["unavailable", 0]
    result = client.post(path + "/open")
    assert result.status_code == 200, result.text
    assert "private rainbow" not in result.text
    session = result.json()["session"]
    assert (
        session["blocks"][0]["unavailable"] and session["blocks"][0]["id"] == a["blocks"][0]["id"]
    )
    assert session["blocks"][1] == b["blocks"][1] and session["block_index"] == 1
    assert not session["questions"] and len(session["notes"]) == 1
    assert session["notes"][0]["text"] != session["blocks"][1]["text"]
    c = client.post(path + "/actions", json={"action": "practice", "request_id": "fresh"})
    assert c.status_code == 200, c.text
    assert all(
        cite["title"] == "Core" for cite in c.json()["session"]["pending_check"]["citations"]
    )


def test_reference_and_syllabus_alignment_are_bounded_review_candidates(client):
    sid = setup(client)
    source(client, sid, "Core", "# Motion\nDisplacement has direction.\n# Time\nClock intervals.")
    chapters(client, sid)
    source(
        client,
        sid,
        "Lab",
        "# Motion\nDisplacement lab.\n# Unrelated extension\nCloud ice.",
        role="reference",
    )
    source(
        client,
        sid,
        "Programme",
        "# Learning outcomes\nMeasure time using two clocks.",
        role="syllabus",
    )
    result = client.get(f"{BASE}/subjects/{sid}/coverage")
    assert result.status_code == 200, result.text
    lab, syllabus = result.json()["rows"]
    assert result.json()["method"] == "lexical_candidates"
    assert lab["matched_chapters"] == ["Motion"] and lab["unmapped_sections"] == [
        "Unrelated extension"
    ]
    assert lab["section_count"] == lab["reviewed_sections"] == 2
    assert lab["matches"][0]["basis"] == "heading"
    assert syllabus["matched_chapters"] == ["Time"] and syllabus["matches"][0]["basis"] == "excerpt"


def test_outline_token_identifies_core_even_with_identical_text(client):
    sid = setup(client)
    text = "# Current\nA current transports electric charge."
    source(client, sid, "Physics", text, edition="1")
    previous = client.get(f"{BASE}/subjects/{sid}/outline").json()
    source(client, sid, "Physics", text, edition="2")
    new = client.get(f"{BASE}/subjects/{sid}/outline").json()
    assert previous["source_revision"] != new["source_revision"]
    assert client.post(f"{BASE}/subjects/{sid}/chapters", json=previous).status_code == 409
    assert client.post(f"{BASE}/subjects/{sid}/chapters", json=new).status_code == 200


def test_late_reference_passage_survives_bounded_outline_preview(client):
    """Coverage preview is bounded; retrieval still reaches the final indexed section."""
    sid = setup(client)
    source(client, sid, "Core", "# Optics\nQuartz can separate two polarizations of light.")
    result = client.post(
        f"{BASE}/subjects/{sid}/chapters",
        json={"chapters": [{"title": "Optics", "anchor": "1", "topics": ["Birefringence"]}]},
    )
    assert result.status_code == 200
    cid = result.json()["subject"]["chapters"][0]["id"]
    for book in range(10):
        sections = [
            f"# Section {page}\nA general reading passage about instruments and quantities."
            for page in range(1, 901)
        ]
        if book == 9:
            sections[-1] = "# Crystal optics\nBirefringence separates polarizations in quartz."
        source(client, sid, f"Reference {book + 1}", "\n".join(sections), role="reference")
    report = client.get(f"{BASE}/subjects/{sid}/coverage").json()
    assert len(report["rows"]) == 10
    assert all(
        row["section_count"] == 900 and row["reviewed_sections"] == report["section_limit"]
        for row in report["rows"]
    )
    path = f"{BASE}/subjects/{sid}/chapters/{cid}"
    assert client.post(path + "/open").status_code == 200
    taught = client.post(
        path + "/actions", json={"action": "teach", "request_id": "late-reference"}
    )
    assert taught.status_code == 200, taught.text
    cites = taught.json()["session"]["blocks"][0]["citations"]
    assert any(cite["title"] == "Reference 10" and cite["anchor"] == "900" for cite in cites)


def test_practice_scopes_to_block_and_bank_rechecks_its_sources(client, monkeypatch):
    import asyncio

    from deeptutor.services.practice.storage import PracticeStore
    from deeptutor.services.session import get_sqlite_session_store

    sid = setup(client)
    source(client, sid, "Motion", "# Motion\nDisplacement measures directed change.")
    first = chapters(client, sid)[0]
    path = f"{BASE}/subjects/{sid}/chapters/{first['id']}"
    client.post(path + "/open")

    def act(action, rid, **fields):
        return client.post(path + "/actions", json={"action": action, "request_id": rid, **fields})

    assert act("practice", "early").status_code == 409
    block = act("teach", "teach").json()["session"]["blocks"][0]
    pre = first["topics"][0]["prerequisites"][0]["id"]
    assert act("practice", "wrong-target", prerequisite_id=pre).status_code == 409
    check = act("practice", "practice", block_id=block["id"]).json()["session"]["pending_check"]
    assert "solution" not in check and "key" not in check
    assert (
        act("answer", "unlisted", text="my free-text question", check_id=check["id"]).status_code
        == 422
    )
    result = act("answer", "answered", text="mass", check_id=check["id"]).json()["session"]
    evidence = result["evidence"][0]
    assert evidence["block_id"] == block["id"] and evidence["correct"] is False
    bank = get_sqlite_session_store()
    entry_id = evidence["practice_entry_id"]
    entry = asyncio.run(bank.get_notebook_entry(entry_id))
    assert entry["explanation"] in evidence["reason"]
    assert entry["section_id"] == block["id"] and entry["options"]["A"] == "displacement"
    practice = PracticeStore(bank.db_path)
    assert practice.overview("UTC")["mistakes"] == 1
    assert act("answer", "answered", text="mass", check_id=check["id"]).json()["session"] == result
    assert practice.overview("UTC")["total"] == 1

    monkeypatch.setattr(
        "deeptutor.services.practice.institute.allowed_reading_extensions", lambda: set()
    )
    assert not practice.is_visible(entry_id)
    assert asyncio.run(bank.get_notebook_entry(entry_id)) is None
    assert practice.overview("UTC")["total"] == 0


def test_clarification_uses_only_selected_block_dialogue(client, monkeypatch):
    sid = setup(client)
    source(client, sid, "Motion", "# Motion\nSpeed and displacement are different.")
    ch = chapters(client, sid)[0]
    path = f"{BASE}/subjects/{sid}/chapters/{ch['id']}"
    client.post(path + "/open")

    def act(action, rid, **fields):
        return client.post(
            path + "/actions", json={"action": action, "request_id": rid, **fields}
        ).json()["session"]

    main = act("teach", "learn")["blocks"][0]
    act("question", "first", text="How do I compare them?")
    pre = ch["topics"][0]["prerequisites"][0]["id"]
    act("teach", "other", topic_id=main["topic_id"], prerequisite_id=pre)
    act("question", "other-question", text="Discuss a different example")
    captured = {}

    async def generate(action, target, citations, packet):
        captured.update(packet)
        return {"text": "The earlier comparison used the same two positions."}

    monkeypatch.setattr(teaching, "generate", generate)
    act("question", "followup", text="Why did you say that?", block_id=main["id"])
    assert captured["lesson"] == main["text"]
    assert [turn["question"] for turn in captured["dialogue"]] == ["How do I compare them?"]


def test_chapter_practice_and_dialogue_follow_the_session(client, monkeypatch):
    sid = setup(client)
    source(client, sid, "Motion", "# Motion\nSpeed and displacement are different.")
    ch = chapters(client, sid)[0]
    path = f"{BASE}/subjects/{sid}/chapters/{ch['id']}"
    client.post(path + "/open")

    def act(action, rid, **fields):
        response = client.post(
            path + "/actions", json={"action": action, "request_id": rid, **fields}
        )
        assert response.status_code == 200, response.text
        return response.json()["session"]

    main = act("teach", "main")["blocks"][0]
    act("question", "q1", text="How are speed and displacement related?")
    pre = ch["topics"][0]["prerequisites"][0]["id"]
    follow = act("teach", "prerequisite", topic_id=main["topic_id"], prerequisite_id=pre)["blocks"][
        -1
    ]

    original = teaching.generate
    captured = {}

    async def spy(action, target, citations, packet):
        captured.clear()
        captured.update(packet)
        return await original(action, target, citations, packet)

    monkeypatch.setattr(teaching, "generate", spy)
    act("mode", "mode", mode="interactive")
    q = act("question", "q2", text="Can we try another example of that?")
    assert q["questions"][-1]["mode"] == "interactive"
    assert captured["mode"] == "interactive"
    assert captured["dialogue"] == []

    check = act("practice", "first-practice", text="session")["pending_check"]
    assert check["block_id"] == main["id"]
    assert captured["lesson"] == main["text"]
    assert "dialogue" not in captured
    act("answer", "graded", text="displacement", check_id=check["id"])
    check = act("practice", "next-practice", text="session")["pending_check"]
    assert check["block_id"] == follow["id"]
    assert captured["lesson"] == follow["text"]
    assert captured["focus"] != "apply"


def _open_motion_chapter(client, *, core=None):
    sid = setup(client)
    source(
        client,
        sid,
        "Motion",
        core
        or "# Motion\nSpeed compares the distance traveled with the time taken.\n"
        "Displacement measures how far and in which direction the endpoint moved.",
    )
    path = f"{BASE}/subjects/{sid}"
    response = client.post(
        path + "/chapters",
        json={
            "chapters": [{"title": "Motion", "topics": ["Speed", "Displacement"], "anchor": "1"}]
        },
    )
    assert response.status_code == 200, response.text
    chapter = response.json()["subject"]["chapters"][0]
    path += f"/chapters/{chapter['id']}"
    response = client.post(path + "/open")
    assert response.status_code == 200, response.text
    return path, chapter["topics"], response.json()


def _motion_action(client, path, action, request_id, *, status=200, **fields):
    response = client.post(
        path + "/actions", json={"action": action, "request_id": request_id, **fields}
    )
    assert response.status_code == status, response.text
    return response.json()


def test_continue_saves_one_part_and_uses_the_previous_parts_dialogue(client, monkeypatch):
    path, topics, opened = _open_motion_chapter(client)
    original = teaching.generate
    generated = []

    async def generate(action, topic, passages, packet):
        result = await original(action, topic, passages, packet)
        if action == "continue":
            generated.append(packet)
            result["text"] += f" Example {len(generated)}."
        return result

    monkeypatch.setattr(teaching, "generate", generate)

    def act(action, request_id, **fields):
        return _motion_action(client, path, action, request_id, **fields)

    assert opened["can_continue"] is True
    assert generated == []
    first = act("continue", "first", expected_revision=0)
    assert len(generated) == 1
    assert len(first["session"]["blocks"]) == 1
    first_block = first["session"]["blocks"][0]
    assert first_block["topic_id"] == topics[0]["id"]
    assert first_block["part"] == {"number": 1, "total": 3, "title": "First principles"}
    assert first["session"]["completed"] is False
    assert not first["subject"]["chapters"][0]["topics"][0].get("covered")
    assert first["can_continue"] is True
    assert act("continue", "first", expected_revision=0) == first
    assert len(generated) == 1
    check = act("practice", "early-practice")["session"]["pending_check"]
    practiced = act("answer", "early-answer", text="displacement", check_id=check["id"])
    practiced_topic = practiced["subject"]["chapters"][0]["topics"][0]
    assert practiced_topic["status"] == "studying" and not practiced_topic.get("covered")
    assert practiced["session"]["evidence"][-1]["correct"] is True

    question = "Why do we use the time taken?"
    asked = act("question", "question", text=question)
    assert asked["session"]["questions"][-1]["block_id"] == first_block["id"]
    reopened = client.post(path + "/open").json()
    assert reopened["session"] == asked["session"]
    second = act("continue", "second", expected_revision=reopened["session"]["revision"])
    second_block = second["session"]["blocks"][-1]
    assert second_block["part"] == {"number": 2, "total": 3, "title": "Worked example"}
    assert generated[-1]["previous_part"] == first_block["text"]
    assert generated[-1]["dialogue"] == [
        {"question": question, "answer": asked["session"]["questions"][-1]["answer"]}
    ]
    assert not second["subject"]["chapters"][0]["topics"][0].get("covered")
    act("seek", "revisit", block_id=first_block["id"])
    revisited = act("continue", "saved-second")
    assert revisited["session"]["blocks"] == second["session"]["blocks"]
    assert revisited["session"]["block_index"] == 1
    assert len(generated) == 2

    third = act("continue", "third")
    assert third["session"]["blocks"][-1]["part"]["number"] == 3
    assert third["subject"]["chapters"][0]["topics"][0]["covered"] is True
    assert not third["subject"]["chapters"][0]["topics"][1].get("covered")
    next_topic = act("continue", "next-topic")
    next_block = next_topic["session"]["blocks"][-1]
    assert next_block["topic_id"] == topics[1]["id"]
    assert next_block["part"]["number"] == 1
    assert len(generated) == 4


def test_continue_navigates_saved_legacy_lessons_and_can_start_a_guided_revisit(client):
    path, topics, _ = _open_motion_chapter(client)

    def act(action, request_id, **fields):
        return _motion_action(client, path, action, request_id, **fields)

    first = act("teach", "legacy-first")["session"]["blocks"][0]
    last = act("teach", "legacy-last")
    assert last["session"]["completed"] is True
    assert last["can_continue"] is False
    assert "part" not in last["session"]["blocks"][-1]
    act("seek", "legacy-back", block_id=first["id"])
    navigated = act("continue", "legacy-next")
    assert navigated["session"]["blocks"] == last["session"]["blocks"]
    assert navigated["session"]["block_index"] == 1

    started = act("continue", "guided-first", topic_id=topics[0]["id"])
    first_guided = started["session"]["blocks"][-1]
    assert first_guided["part"]["number"] == 1
    assert started["session"]["completed"] is True
    assert started["subject"]["chapters"][0]["topics"][0]["covered"] is True
    act("continue", "guided-second")
    third = act("continue", "guided-third")
    assert third["session"]["blocks"][-1]["part"]["number"] == 3
    advanced = act("continue", "guided-next-topic")
    assert advanced["session"]["blocks"][-1]["topic_id"] == topics[1]["id"]
    assert advanced["session"]["blocks"][-1]["part"]["number"] == 1
    reopened = act("continue", "guided-explicit-entry", topic_id=topics[0]["id"])
    assert reopened["session"]["blocks"] == advanced["session"]["blocks"]
    assert reopened["session"]["blocks"][reopened["session"]["block_index"]] == first_guided


def test_selection_actions_validate_the_saved_block_and_keep_threads_separate(client, monkeypatch):
    path, _, _ = _open_motion_chapter(client)
    monkeypatch.setattr(
        "deeptutor.services.session.selection_actions.available_selection_actions",
        lambda: ["explain", "simplify", "example", "analogy", "derive"],
    )
    lesson = (
        "**Distance traveled** and *time taken* give speed. The relation is $v = d/t$. "
        "The square of a measurement is $x^2$."
    )
    packets = []

    async def generate(action, target, citations, packet):
        if action == "question":
            packets.append(packet)
            if packet["question"] == "How do units cancel?":
                return {"text": "The relationship compares distance with elapsed time."}
            if packet["question"] == "What exactly does the clock measure?":
                return {"text": "The clock measures elapsed time in seconds."}
            return {"text": "Convert the units so the rate uses the requested time scale."}
        return {"text": lesson, "note": "Speed relates distance and time."}

    monkeypatch.setattr(teaching, "generate", generate)

    def act(action, request_id, **fields):
        return _motion_action(client, path, action, request_id, **fields)["session"]

    block = act("teach", "lesson")["blocks"][0]
    ordinary = act("question", "ordinary", text="How do units cancel?")["questions"][-1]
    choice = {
        "block_id": block["id"],
        "selection": "Distance traveled and time taken",
        "learning_action": "explain",
    }
    explained = act("question", "explain", mode="steps", **choice)
    assert explained["mode"] == "chat"
    assert explained["questions"][-1]["mode"] == "steps"
    assert explained["questions"][-1]["selection"] == choice["selection"]
    assert explained["questions"][-1]["learning_action"] == "explain"
    assert packets[-1]["dialogue"] == []

    act(
        "question", "example", **{**choice, "selection": "time taken", "learning_action": "example"}
    )
    assert packets[-1]["dialogue"] == []
    followed = act(
        "question",
        "selection-followup",
        **{**choice, "learning_action": "ask", "text": "Could I measure this in minutes?"},
    )
    assert followed["questions"][-1]["learning_action"] == "ask"
    assert len(packets[-1]["dialogue"]) == 1
    assert packets[-1]["dialogue"][0]["question"] == explained["questions"][-1]["text"]
    act("question", "ordinary-followup", text="Can you go over those units again?")
    assert [turn["question"] for turn in packets[-1]["dialogue"]] == ["How do units cancel?"]

    next_block = act("teach", "next-lesson")["blocks"][-1]
    act("question", "other-block", **{**choice, "block_id": next_block["id"]})
    assert packets[-1]["dialogue"] == []

    _motion_action(
        client,
        path,
        "question",
        "no-block",
        status=409,
        learning_action="explain",
        selection="Distance traveled",
    )
    _motion_action(
        client,
        path,
        "question",
        "fabricated-selection",
        status=422,
        **{**choice, "selection": "Private words that were never in this lesson"},
    )
    _motion_action(
        client,
        path,
        "question",
        "partial-formula",
        status=422,
        **{**choice, "learning_action": "derive", "selection": "$d/t$"},
    )
    act(
        "question",
        "complete-formula",
        **{**choice, "learning_action": "derive", "selection": "$v = d/t$"},
    )
    assert packets[-1]["selection"] == "$v = d/t$"
    act("question", "physics-glyph", **{**choice, "selection": "\u00b2"})
    assert packets[-1]["selection"] == "\u00b2"

    from_answer = {**choice, "selection": "elapsed time", "learning_action": "simplify"}
    from_answer_thread = act(
        "question", "saved-answer", **from_answer, source_question_id=ordinary["id"]
    )
    assert from_answer_thread["questions"][-1]["source_question_id"] == ordinary["id"]
    assert (
        packets[-1]["selection_source"] == "The relationship compares distance with elapsed time."
    )

    other_answer = act(
        "question",
        "other-answer",
        text="What exactly does the clock measure?",
        block_id=block["id"],
    )["questions"][-1]
    act("question", "second-answer-origin", **from_answer, source_question_id=other_answer["id"])
    assert packets[-1]["selection_source"] == "The clock measures elapsed time in seconds."
    assert packets[-1]["dialogue"] == []
    act("question", "back-to-first-answer", **from_answer, source_question_id=ordinary["id"])
    assert (
        packets[-1]["selection_source"] == "The relationship compares distance with elapsed time."
    )
    assert len(packets[-1]["dialogue"]) == 1
    _motion_action(
        client,
        path,
        "question",
        "answer-from-other-block",
        status=422,
        **{**from_answer, "block_id": next_block["id"]},
        source_question_id=ordinary["id"],
    )


def test_little_aven_keeps_a_whole_part_thread_without_presets(client, monkeypatch):
    path, _, _ = _open_motion_chapter(client)
    monkeypatch.setattr(
        "deeptutor.services.session.selection_actions.available_selection_actions", lambda: []
    )
    packets = []
    lesson = "Speed compares distance with time."

    async def generate(action, target, citations, packet):
        if action == "question":
            packets.append(packet)
            return {"text": "Compare the rate of travel in equal intervals."}
        return {"text": lesson, "note": "Speed is a rate."}

    monkeypatch.setattr(teaching, "generate", generate)
    taught = _motion_action(client, path, "teach", "teach")
    assert taught["selection_actions"] == []
    block_id = taught["session"]["blocks"][0]["id"]
    _motion_action(client, path, "question", "ordinary", block_id=block_id, text="Why a rate?")
    _motion_action(
        client,
        path,
        "question",
        "passage",
        block_id=block_id,
        text="Which distance?",
        selection="distance",
        learning_action="ask",
    )
    _motion_action(
        client,
        path,
        "question",
        "disabled-preset",
        status=403,
        block_id=block_id,
        selection="distance",
        learning_action="explain",
    )
    _motion_action(
        client,
        path,
        "question",
        "whole",
        block_id=block_id,
        text="Can you explain the whole idea?",
        learning_action="ask",
    )
    assert packets[-1]["dialogue"] == []
    answer = _motion_action(
        client,
        path,
        "question",
        "whole-followup",
        block_id=block_id,
        selection="",
        text="Can you give me a different way to think about it?",
        learning_action="ask",
    )
    assert answer["session"]["questions"][-1]["selection"] == ""
    assert [turn["question"] for turn in packets[-1]["dialogue"]] == [
        "Can you explain the whole idea?"
    ]


def test_continue_returns_to_an_earlier_unfinished_topic(client):
    path, topics, _ = _open_motion_chapter(client)

    def act(request_id, **fields):
        return _motion_action(client, path, "continue", request_id, **fields)

    act("start-last-topic", topic_id=topics[1]["id"])
    act("last-topic-example")
    final_part = act("last-topic-application")
    assert final_part["session"]["blocks"][-1]["topic_id"] == topics[1]["id"]
    assert final_part["session"]["completed"] is False
    assert final_part["can_continue"] is True
    earlier = act("earlier-topic")
    assert earlier["session"]["blocks"][-1]["topic_id"] == topics[0]["id"]
    assert earlier["session"]["blocks"][-1]["part"]["number"] == 1


def test_guided_parts_restart_on_the_current_confirmed_edition(client, monkeypatch):
    path, topics, _ = _open_motion_chapter(client)
    subject_path, chapter_id = path.split("/chapters/")
    original = teaching.generate
    calls = []

    async def generate(action, topic, citations, packet):
        calls.append(packet)
        return await original(action, topic, citations, packet)

    monkeypatch.setattr(teaching, "generate", generate)
    first = _motion_action(client, path, "continue", "old-edition")["session"]["blocks"][0]
    replacement = source(
        client,
        subject_path.split("/")[-1],
        "Motion, second edition",
        "# Motion\nSpeed measures the amount of distance traveled per unit time.",
        edition="Second",
    )
    _motion_action(client, path, "continue", "before-confirmation", status=409)
    response = client.post(
        subject_path + "/chapters",
        json={
            "chapters": [
                {
                    "id": chapter_id,
                    "title": "Motion",
                    "topics": [t["title"] for t in topics],
                    "anchor": "1",
                }
            ],
        },
    )
    assert response.status_code == 200, response.text

    result = _motion_action(client, path, "continue", "new-edition")
    old, fresh = result["session"]["blocks"]
    assert old["id"] == first["id"]
    assert fresh["part"]["number"] == 1 and fresh["topic_id"] == first["topic_id"]
    assert "previous_part" not in calls[-1]
    core_id = next(source["id"] for source in replacement["materials"] if source["role"] == "core")
    assert {citation["source_id"] for citation in fresh["citations"]} == {core_id}
