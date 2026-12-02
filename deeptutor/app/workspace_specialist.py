"""A scoped course-file reader and a tool-free, read-only specialist assignment."""

from __future__ import annotations

import asyncio
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys

from deeptutor.app.study_review_source import StudySourceUnavailable
from deeptutor.multi_user.context import get_current_user_or_none
from deeptutor.services.workspace import get_content_workspace_service
from deeptutor.services.workspace.context import get_workspace_scope

WORK_KIND = "workspace_organization"
TITLE = "Course file organization proposal"
CRITERION = "Suggest a folder using a passage from the selected file."
SPECIALIST = {"profile_id": "workspace-specialist", "model_id": "course-file-v1"}
MAX_BYTES = 64 * 1024
_FILENAME = re.compile(r"[\w-][\w .()-]{0,116}\.(?:md|txt)", re.ASCII | re.IGNORECASE)
_DEVICE = re.compile(r"(?:CON|PRN|AUX|NUL|COM[0-9]|LPT[0-9])(?:\.|$)", re.I)


def allowed_filename(value: str) -> bool:
    return bool(_FILENAME.fullmatch(value) and not _DEVICE.match(value))


def _direct(info) -> bool:
    return not (stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400)


def read_file(root: Path, filename: str) -> tuple[str, str]:
    """Read a single bounded ordinary file through an identity-checked descriptor."""
    if not allowed_filename(filename) or not root.is_absolute():
        raise StudySourceUnavailable("withdrawn")
    path = root / filename
    try:
        if root.resolve(strict=True) != root:
            raise StudySourceUnavailable("withdrawn")
        parent = root.lstat()
        before = path.lstat()
        if not (
            _direct(parent)
            and stat.S_ISDIR(parent.st_mode)
            and _direct(before)
            and stat.S_ISREG(before.st_mode)
            and before.st_nlink == 1
            and 0 < before.st_size <= MAX_BYTES
        ):
            raise StudySourceUnavailable("withdrawn")
        flags = (
            os.O_RDONLY
            | getattr(os, "O_BINARY", 0)
            | getattr(os, "O_NOFOLLOW", 0)
            | getattr(os, "O_NONBLOCK", 0)
        )
        descriptor = os.open(path, flags)
        with closing(os.fdopen(descriptor, "rb")) as handle:
            opened = os.fstat(descriptor)
            if not os.path.samestat(before, opened) or opened.st_nlink != 1:
                raise StudySourceUnavailable("withdrawn")
            data = handle.read(MAX_BYTES + 1)
            after = path.lstat()
            if not (
                os.path.samestat(parent, root.lstat())
                and root.resolve(strict=True) == root
                and os.path.samestat(opened, after)
                and _direct(after)
                and after.st_nlink == 1
                and len(data) == before.st_size == after.st_size
                and before.st_mtime_ns == after.st_mtime_ns
            ):
                raise StudySourceUnavailable("withdrawn")
        contents = data.decode("utf-8-sig")
    except (FileNotFoundError, NotADirectoryError, IsADirectoryError, UnicodeDecodeError) as exc:
        raise StudySourceUnavailable("withdrawn") from exc
    except OSError as exc:
        raise StudySourceUnavailable() from exc
    lines = [line.strip() for line in contents.splitlines() if line.strip()]
    if not lines or "\x00" in contents:
        raise StudySourceUnavailable("withdrawn")
    excerpt = next((line for line in lines if line.startswith("# ")), lines[0])[:160]
    # A replacement with identical bytes is a new source. Include the open file's
    # identity alongside its digest so an old request cannot adopt the replacement.
    identity = json.dumps(
        [before.st_dev, before.st_ino, before.st_mtime_ns, hashlib.sha256(data).hexdigest()]
    )
    return hashlib.sha256(identity.encode()).hexdigest(), excerpt


def source_document(workspace: str, filename: str) -> dict:
    scope = get_workspace_scope()
    if (
        not workspace
        or get_current_user_or_none() is None
        or scope is None
        or scope.workspace_id != workspace
        or scope.archived
    ):
        raise StudySourceUnavailable()
    # Resolve the stored lexical root. A newly redirected registration cannot expand the grant.
    catalog = get_content_workspace_service()._catalog()
    registered = next((item for item in catalog if item["workspace_id"] == workspace), None)
    if not registered or registered.get("archived") or registered.get("kind") != "workspace":
        raise StudySourceUnavailable("withdrawn")
    root = Path(registered["path"])
    if root != scope.content_root:
        raise StudySourceUnavailable("withdrawn")
    digest, excerpt = read_file(root, filename)
    return {
        "digest": digest,
        "source_title": registered["display_name"],
        "source_label": filename,
        "messages": [{"id": 1, "text": excerpt}],
    }


async def proposed_result(filename: str, messages: list[dict]) -> dict:
    """The specialist receives one excerpt over stdin and receives no filesystem handle."""
    if not allowed_filename(filename) or len(messages) != 1 or messages[0].get("id") != 1:
        raise ValueError("Invalid proposal source")
    quote = messages[0]["text"]
    program = Path(__file__).resolve().parents[1] / "workers" / "course_file_specialist.py"
    completed = await asyncio.to_thread(
        subprocess.run,
        [sys.executable, "-I", "-S", "-B", str(program)],
        input=json.dumps({"excerpt": quote}).encode(),
        capture_output=True,
        cwd=program.parent,
        env={k: os.environ[k] for k in ("SYSTEMROOT", "WINDIR") if k in os.environ},
        check=True,
        timeout=5,
    )
    folder = json.loads(completed.stdout)
    if (
        not isinstance(folder, str)
        or re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", folder) is None
        or len(folder) > 48
    ):
        raise ValueError("Invalid proposal destination")
    destination = f"Topics/{folder}/{filename}"
    return {
        "recap": [
            {
                "text": f"Suggested location for {filename}: {destination}",
                "citations": [{"message_id": 1, "quote": quote}],
            }
        ],
        "questions": [],
        "worked_example": None,
        "checks": [
            {
                "criterion": CRITERION,
                "status": "met",
                "detail": "The proposed folder is based on the selected source passage.",
            }
        ],
    }
