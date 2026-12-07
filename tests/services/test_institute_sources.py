from deeptutor.services.institute import InstituteStore
from deeptutor.services.institute_history import clear_unavailable_topics
from deeptutor.services.institute_sources import (
    outline_for,
    passages_for,
    prerequisite_hints,
    set_topic_locations,
)


def test_publisher_sections_bound_evidence_when_only_one_chapter_is_saved(tmp_path):
    toc = [
        (1, "Preface", 1),
        (1, "Contents", 3),
        (1, "Unit-I. Calculus", 14),
        (2, "1.1 Introduction", 14),
        (2, "1.1 Higher derivatives", 14),
        (3, "Exercise 1.1", 18),
        (2, "1.2 Product formula", 20),
        (2, "1.3 Homogeneous function", 30),
        (2, "1.4 Euler's theorem", 31),
        (3, "Answers to Objective Type Questions", 35),
        (1, "Unit-II. Matrices", 36),
        (1, "Unsolved Question Papers", 48),
        (1, "Index", 50),
    ]
    core = {
        "id": "core",
        "revision": 2,
        "material_id": "",
        "role": "core",
        "indexed": True,
        "title": "Calculus",
        "status": "ready",
        "outline": [dict(level=lvl, title=title, locator=loc) for lvl, title, loc in toc],
    }
    units = {
        14: "1.0 Introduction\nStart with the first order derivative.\n1.1 Higher derivatives\n"
        "Differentiate twice.\nCase I. When m is an integer, then apply the rule.",
        16: "1.1.1  Negative powers\nKeep the exponent negative.\n1.1.2  Find a solution.",
        20: "Find an unrelated sum.\n1.2 Product formula\nWe prove the rule by mathematical induction.",
        30: "1.3 Homogeneous function\nScaling all arguments scales the output by a power.",
        31: "1.4 Euler's theorem\nSuppose we have a homogeneous function.",
        36: "Matrix matrix matrix. Product formula is mentioned here as a distractor.",
    }
    with InstituteStore(tmp_path).connect(write=True) as db:
        db.executemany("INSERT INTO passages VALUES('core', ?, 0, ?)", units.items())
        first, second = rows = outline_for(core)
        assert (first["anchor"], second["anchor"]) == ("14", "36")
        assert first["topics"] == [title for level, title, _ in toc if level == 2][1:]
        prerequisite_hints(db, rows, core, [core])
        assert first["topic_prerequisites"]["1.2 Product formula"] == ["Mathematical induction"]
        assert first["topic_prerequisites"]["1.4 Euler's theorem"] == ["1.3 Homogeneous function"]
        first.update(id="one", core_id="core", source_revision=2)
        subject = {"materials": [core], "chapters": [first]}
        cites = passages_for(db, subject, first, "matrix", topic_title="1.2 Product formula")
        assert [c["anchor"] for c in cites] == ["20"]
        assert "unrelated sum" not in cites[0]["quote"]
        assert cites[0]["quote"] == units[20][cites[0]["offset"] :]
        manual = passages_for(db, subject, first, "matrix", topic_title="Teacher's custom topic")
        assert all(14 <= int(c["anchor"]) < 36 for c in manual)
        first["topics"] = [{"title": t} for t in [*first["topics"], "Teacher's custom topic"]]
        set_topic_locations(db, core, [first])
        assert [(t.get("source_start"), t.get("source_end")) for t in first["topics"]] == [
            (14, 17),
            (20, 29),
            (30, 30),
            (31, 34),
            (None, None),
        ]
        assert first["topics"][0]["concepts"] == [
            {"title": "When m is an integer", "evidence": "When m is an integer", "locator": 14},
            {"title": "Negative powers", "evidence": "1.1.1  Negative powers", "locator": 16},
        ]
        assert "concepts" not in first["topics"][-1]
        focus = passages_for(
            db,
            subject,
            first,
            "higher derivatives",
            topic_title="1.1 Higher derivatives",
            preferred_locator=16,
            preferred_title="Negative powers",
        )
        assert focus[0]["anchor"] == "16" and "Keep the exponent negative" in focus[0]["quote"]
        outside = passages_for(
            db,
            subject,
            first,
            "higher derivatives",
            topic_title="1.1 Higher derivatives",
            preferred_locator=36,
            preferred_title="Matrix",
        )
        assert all(14 <= int(c["anchor"]) < 18 for c in outside)
        for topic in first["topics"]:
            topic["prerequisites"] = []
        clear_unavailable_topics(subject, {"core"})
        assert not any(
            t.keys() & {"source_start", "source_end", "concepts"} for t in first["topics"]
        )


def test_review_adds_topics_and_preserves_saved_prerequisite_evidence(tmp_path):
    store = InstituteStore(tmp_path)
    setup = store.setup(
        dict(
            name="College",
            kind="college",
            cohort="One",
            curriculum="",
            programme="",
            subjects=["Math"],
        )
    )
    sid = setup["institutions"][0]["cohorts"][0]["subjects"][0]["id"]
    store.attach(
        sid,
        dict(
            role="core",
            title="Core",
            material_id="",
            edition="",
            url="",
            text="# Calculus\n## Product formula\nWe prove it by mathematical induction.\n## Sums\nAdd terms.",
        ),
    )
    old = store.chapters(
        sid,
        [
            dict(
                title="Calculus",
                topics=["Product formula", "Introduction"],
                anchor="1",
                prerequisites=[],
                topic_prerequisites={"Product formula": ["Counting"]},
            )
        ],
    )["subject"]["chapters"][0]
    with store.connect(write=True) as db:
        subject = store.subject(db, sid)
        for row in subject["materials"][0]["outline"]:
            row["level"] = 1  # Legacy text imports flattened Markdown heading levels.
        subject["chapters"][0]["topics"][0]["prerequisites"][0]["status"] = "demonstrated"
        store.save_subject(db, subject)
    review = store.outline(sid)
    assert [t["title"] for t in store.get(sid)["subject"]["chapters"][0]["topics"]] == [
        "Product formula",
        "Introduction",
    ]
    confirmed = store.chapters(sid, review["chapters"], review["source_revision"])["subject"][
        "chapters"
    ][0]
    assert confirmed["id"] == old["id"]
    assert [t["title"] for t in confirmed["topics"]] == ["Product formula", "Sums"]
    assert [(t["source_start"], t["source_end"]) for t in confirmed["topics"]] == [(2, 2), (3, 3)]
    topic = confirmed["topics"][0]
    assert topic["id"] == old["topics"][0]["id"]
    assert [(p["title"], p["status"]) for p in topic["prerequisites"]] == [
        ("Counting", "demonstrated"),
        ("Mathematical induction", "untested"),
    ]
