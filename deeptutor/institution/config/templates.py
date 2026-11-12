"""Template files (B2): ``<template_id>@<semver>.yaml``, shipped in the code repo."""

from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
from pathlib import Path
from typing import Any

from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.engine import Connection
import yaml

from deeptutor.institution.db import tables
from deeptutor.institution.errors import ConfigInvalid

TEMPLATES_DIR = Path(__file__).resolve().parents[1] / "templates"
GATES = ("apply", "go_live")


@dataclass(frozen=True)
class Template:
    template_id: str
    version: str
    environment_kind: str
    labels: dict[str, str]
    node_labels: tuple[str, ...]
    max_depth: int
    slot_kinds: tuple[str, ...]
    facets: dict[str, list[Any] | None]
    facts: dict[str, str]
    content_hash: str
    rubric_slots: tuple[str, ...] = ()
    raw: dict[str, Any] = field(repr=False, default_factory=dict)

    @property
    def ref(self) -> str:
        return f"{self.template_id}@{self.version}"

    def facts_for(self, gate: str) -> list[str]:
        return sorted(k for k, g in self.facts.items() if g == gate)


def load_template(ref: str, *, extra_dirs: tuple[Path, ...] = ()) -> Template:
    for directory in (TEMPLATES_DIR, *extra_dirs):
        path = directory / f"{ref}.yaml"
        if path.is_file():
            return _parse(path)
    raise ConfigInvalid(f"unknown template {ref}", details=[{"code": "template.unknown", "message": ref}])


def _parse(path: Path) -> Template:
    text = path.read_text(encoding="utf-8")
    raw = yaml.safe_load(text)
    template_id, _, version = path.stem.partition("@")
    if raw.get("template_id") != template_id or str(raw.get("version")) != version:
        raise ConfigInvalid(f"template file {path.name} does not match its contents")
    facts = dict(raw.get("facts") or {})
    if any(gate not in GATES for gate in facts.values()):
        raise ConfigInvalid(f"template {path.name}: fact gates must be {GATES}")
    return Template(
        template_id=template_id,
        version=version,
        environment_kind=raw["environment_kind"],
        labels=dict(raw.get("labels") or {}),
        node_labels=tuple(raw["node_labels"]),
        max_depth=int(raw["max_depth"]),
        slot_kinds=tuple(raw["slot_kinds"]),
        facets=dict(raw.get("facets") or {}),
        facts=facts,
        content_hash=hashlib.sha256(text.encode()).hexdigest(),
        rubric_slots=tuple(raw.get("rubric_slots") or ()),
        raw=raw,
    )


def sync_catalog(conn: Connection, template: Template) -> None:
    stmt = pg_insert(tables.template_catalog).values(
        template_id=template.template_id, version=template.version,
        environment_kind=template.environment_kind, content_hash=template.content_hash,
    )
    conn.execute(stmt.on_conflict_do_update(
        index_elements=["template_id", "version"], set_={"content_hash": template.content_hash}
    ))
