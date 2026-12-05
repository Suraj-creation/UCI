"""Lifetime locks for a local Study Review generation change."""

from __future__ import annotations

from contextlib import ExitStack, contextmanager
import os
from pathlib import Path
import stat

from .arbitration import CONTROL, ControlBusy
from .study_review_errors import StudyReviewMaintenanceError


def is_indirect_review_path(path: Path) -> bool:
    """Recognize links and Windows reparse points without following them."""
    try:
        info = path.lstat()
    except FileNotFoundError:
        return False
    return stat.S_ISLNK(info.st_mode) or bool(getattr(info, "st_file_attributes", 0) & 0x400)


def lock_owner_file(path: Path):
    """Open and exclusively lock one owner's existing lock-file convention."""
    if is_indirect_review_path(path):
        raise OSError("indirect owner lock")
    handle = path.open("a+b", buffering=0)
    try:
        info = os.fstat(handle.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise OSError("unsafe owner lock")
        if os.name == "nt":
            import msvcrt

            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BaseException:
        handle.close()
        raise
    return handle


@contextmanager
def review_maintenance(directory: Path):
    """Exclude both owners and native control changes through the cut decision."""
    with ExitStack() as stack:
        try:
            if not directory.is_dir() or any(
                is_indirect_review_path(part) for part in (directory, *directory.parents)
            ):
                raise StudyReviewMaintenanceError("owner_unavailable")
            for name in ("owner.lock", "study-reviews.lock"):
                stack.enter_context(lock_owner_file(directory / name))
            stack.enter_context(CONTROL.source_update(blocking=False))
        except (OSError, ControlBusy):
            raise StudyReviewMaintenanceError("owner_busy") from None
        yield
