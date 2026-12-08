"""Authenticated Institute setup, source alignment, and chapter learning routes."""

from __future__ import annotations

from contextlib import contextmanager
import re
from typing import Annotated, Literal
from urllib.parse import quote

from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from deeptutor.reading import ReadingError
from deeptutor.services.institute import InstituteStore
from deeptutor.services.institute_export import (
    MEDIA_TYPES,
    ExportFormat,
    chapter_document,
    render_chapter,
)
from deeptutor.services.institute_sources import InstituteError
from deeptutor.services.institute_teaching import chapter_action

router = APIRouter()
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=180)]


class Input(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")


class Setup(Input):
    name: Name
    kind: Literal["school", "college", "other"]
    cohort: Name
    curriculum: str = Field("", max_length=200)
    programme: str = Field("", max_length=200)
    subjects: list[Name] = Field(min_length=1, max_length=80)


class Subject(Input):
    name: Name
    goal: str = Field("", max_length=1000)


class Material(Input):
    role: Literal["core", "reference", "syllabus"]
    title: Name
    edition: str = Field("", max_length=200)
    text: str = Field("", max_length=2_000_000)
    url: str = Field("", max_length=2048)
    material_id: str = Field("", max_length=160, pattern=r"^[a-zA-Z0-9_-]*$")


class Chapter(Input):
    topic_prerequisites: dict[Name, list[Name]] = Field(default_factory=dict, max_length=100)
    id: str | None = Field(None, max_length=80)
    title: Name
    topics: list[Name] = Field(default_factory=list, max_length=100)
    prerequisites: list[Name] = Field(default_factory=list, max_length=50)
    anchor: str = Field("", max_length=120)


class Outline(Input):
    source_revision: int | str | None = None
    chapters: list[Chapter] = Field(min_length=1, max_length=250)


class Action(Input):
    action: Literal[
        "teach",
        "continue",
        "question",
        "note",
        "practice",
        "answer",
        "skip",
        "correct",
        "mode",
        "seek",
    ]
    request_id: str = Field(min_length=1, max_length=128)
    expected_revision: int | None = Field(None, ge=0)
    text: str = Field("", max_length=5000)
    topic_id: str | None = Field(None, max_length=80)
    prerequisite_id: str | None = Field(None, max_length=80)
    block_id: str | None = Field(None, max_length=80)
    check_id: str | None = Field(None, max_length=80)
    selection: str = Field("", max_length=1600)
    source_question_id: str | None = Field(None, max_length=80)
    learning_action: (
        Literal["ask", "explain", "simplify", "example", "analogy", "derive"] | None
    ) = None
    mode: Literal["chat", "steps", "quiet", "interactive"] | None = None


@contextmanager
def institute_errors():
    try:
        yield
    except InstituteError as exc:
        raise HTTPException(exc.status, str(exc)) from exc
    except PermissionError as exc:
        raise HTTPException(403, str(exc)) from exc
    except ReadingError as exc:
        raise HTTPException(400, str(exc)) from exc


@router.get("")
def list_institutions():
    with institute_errors():
        return InstituteStore().index()


@router.post("")
def setup(payload: Setup):
    with institute_errors():
        return InstituteStore().setup(payload.model_dump())


@router.post("/cohorts/{cid}/activate")
def activate(cid: str):
    with institute_errors():
        return InstituteStore().activate(cid)


@router.post("/cohorts/{cid}/subjects")
def add_subject(cid: str, payload: Subject):
    with institute_errors():
        return InstituteStore().add_subject(cid, payload.model_dump())


@router.get("/subjects/{sid}")
def get_subject(sid: str):
    with institute_errors():
        return InstituteStore().get(sid)


@router.post("/subjects/{sid}/materials")
def attach(sid: str, payload: Material):
    with institute_errors():
        return InstituteStore().attach(sid, payload.model_dump())


@router.delete("/subjects/{sid}/materials/{source_id}")
def detach(sid: str, source_id: str):
    with institute_errors():
        return InstituteStore().detach(sid, source_id)


@router.get("/subjects/{sid}/coverage")
def get_coverage(sid: str):
    with institute_errors():
        return InstituteStore().coverage(sid)


@router.get("/subjects/{sid}/outline")
def get_outline(sid: str):
    with institute_errors():
        return InstituteStore().outline(sid)


@router.post("/subjects/{sid}/chapters")
def confirm_chapters(sid: str, payload: Outline):
    with institute_errors():
        return InstituteStore().chapters(
            sid, [row.model_dump() for row in payload.chapters], payload.source_revision
        )


@router.post("/subjects/{sid}/chapters/{cid}/open")
def open_chapter(sid: str, cid: str):
    with institute_errors():
        return InstituteStore().open(sid, cid)


@router.post("/subjects/{sid}/chapters/{cid}/actions")
async def act(sid: str, cid: str, payload: Action):
    with institute_errors():
        return await chapter_action(InstituteStore(), sid, cid, payload.model_dump())


@router.get(
    "/subjects/{sid}/chapters/{cid}/export/{format}",
    response_class=Response,
    responses={
        200: {
            "content": {
                media: {"schema": {"type": "string", "format": "binary"}}
                for media in MEDIA_TYPES.values()
            }
        }
    },
)
def export_chapter(sid: str, cid: str, format: ExportFormat):
    with institute_errors():
        document = chapter_document(InstituteStore(), sid, cid)
        filename = (
            (re.sub(r"[^\w.-]+", "-", document.title).strip(".-") or "chapter") + "." + format
        )
        return Response(
            content=render_chapter(document, format),
            media_type=MEDIA_TYPES[format],
            headers={
                "Content-Disposition": f"attachment; filename=\"chapter.{format}\"; filename*=UTF-8''{quote(filename, safe='')}",
                "Cache-Control": "private, no-store",
            },
        )
