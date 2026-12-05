"""Operator pin for the fresh level-8 Windows evaluation."""

from contextlib import ExitStack
from dataclasses import dataclass
from hashlib import file_digest, sha256
import json
from pathlib import Path
import stat
import sys

from .computer_sandbox import (
    SandboxError,
    grant_read,
    lock_image_entry,
    native_amd64,
    ordinary_directory,
    supported,
)
from .effects import canonical_json

QUALIFIED_IMAGE_DIGEST = "d1c7405e677df7d81139d70b05c7bed19828e4beeb1f16db73426cb7fc598d15"
QUALIFIED_WINDOWS_BUILD = 26200


@dataclass(frozen=True, slots=True)
class ComputerBinding:
    digest: str
    store_id: str
    instance_id: str
    memory_digest: str
    executable: Path
    scratch: Path
    image_digest: str
    session_control: bool = False


def operator_values(store_id, instance_id, memory_digest, image_digest, *, session_control=False):
    return dict(
        profile="evaluation-v1-computer",
        store_id=store_id,
        instance_id=instance_id,
        memory_digest=memory_digest,
        image_digest=image_digest,
        **({"session_control": True} if session_control else {}),
    )


def image_digest(root, *, retain=None, installed=False):
    root = ordinary_directory(root)
    digest = sha256()
    count = total = 0
    pending = [root]
    if retain is not None:
        retain.callback(lock_image_entry(root, directory=True).Close)
    while pending:
        for path in sorted(pending.pop().iterdir()):
            if installed and path == root / "debug.log":
                continue
            count += 1
            metadata = path.lstat()
            if getattr(metadata, "st_file_attributes", 0) & 0x400 or count > 512:
                raise SandboxError("image_path_not_ordinary")
            if stat.S_ISDIR(metadata.st_mode):
                if retain is not None:
                    retain.callback(lock_image_entry(path, directory=True).Close)
                pending.append(path)
                continue
            total += metadata.st_size
            if (
                not stat.S_ISREG(metadata.st_mode)
                or metadata.st_nlink != 1
                or total > 512 * (1 << 20)
            ):
                raise SandboxError("invalid_image_entry")
            if retain is not None:
                retain.callback(lock_image_entry(path, directory=False).Close)
            with path.open("rb") as stream:
                digest.update(path.relative_to(root).as_posix().encode("utf-8") + b"\x00")
                digest.update(file_digest(stream, "sha256").digest())
    if not (root / "chrome-headless-shell.exe").is_file():
        raise SandboxError("missing_browser_image")
    return digest.hexdigest()


def verify_computer_image(binding):
    with ExitStack() as handles:
        root = binding.executable.parent
        handles.callback(lock_image_entry(root.parent, directory=True).Close)
        if image_digest(root, retain=handles) != binding.image_digest:
            raise SandboxError("browser_image_changed")
        return handles.pop_all()


def prepare_computer_image(binding):
    if (
        not supported()
        or not native_amd64()
        or sys.getwindowsversion().build != QUALIFIED_WINDOWS_BUILD
    ):
        raise SandboxError("computer_platform_unqualified")
    with verify_computer_image(binding) as handles:
        grant_read(binding.executable.parent)
        return handles.pop_all()


def read_computer(home, profile, memory):
    from .config import ProfileError, _finite, _qualify_operator_file, _unique

    path = _qualify_operator_file(home / "data/system/aven-computer/computer.json")
    if path is None:
        return None
    if memory is None:
        raise ProfileError("computer_requires_memory")
    if not supported() or sys.maxsize < 2**32 or sys.getwindowsversion().build < 22000:
        raise ProfileError("computer_platform_unavailable")
    try:
        root = ordinary_directory(path.parent)
        runtime, scratch = root / "runtime", ordinary_directory(root / "work")
        with path.open("rb") as stream:
            raw = stream.read(4097)
        if len(raw) > 4096:
            raise ValueError()
        payload = json.loads(raw, object_pairs_hook=_unique, parse_constant=_finite)
        digest = payload["image_digest"]
        if digest != QUALIFIED_IMAGE_DIGEST:
            raise ValueError()
        session_control = payload.get("session_control") is True
        expected = operator_values(
            profile.store_id,
            profile.authority.instance_id,
            memory.digest,
            digest,
            session_control=session_control,
        )
        if canonical_json(payload) != canonical_json(expected):
            raise ValueError()
    except (OSError, SandboxError, TypeError, ValueError, KeyError, RecursionError):
        raise ProfileError("invalid_computer_file") from None
    return ComputerBinding(
        sha256(canonical_json(expected)).hexdigest(),
        profile.store_id,
        profile.authority.instance_id,
        memory.digest,
        runtime / "chrome-headless-shell.exe",
        scratch,
        digest,
        session_control,
    )
