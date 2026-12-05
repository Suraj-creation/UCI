"""Handle-pinned Windows operations for one explicitly chosen disposable directory."""

from contextlib import ExitStack, contextmanager
import ctypes
from ctypes import wintypes
from hashlib import sha256
import os
from pathlib import Path

from deeptutor.responsibility_protocol.paired_copy import DESTINATION, MAX_BYTES, SOURCE


class FileRefusal(ValueError):
    pass


@contextmanager
def _windows_file_errors():
    from pywintypes import error as WinError

    try:
        yield
    except WinError as exc:
        code = exc.args[0]
        if code in (2, 3):
            raise FileNotFoundError(code, "device file missing") from None
        raise OSError(code, "device file operation refused") from None


def _open(path, *, directory, change_name=False):
    if os.name != "nt":
        raise FileRefusal("device_platform_unqualified")
    import win32con
    import win32file

    desired = 0x80 if directory else win32con.GENERIC_READ
    if change_name:
        desired |= win32con.DELETE
    with _windows_file_errors():
        return win32file.CreateFile(
            str(path),
            desired,
            1,  # share read only to pin directory names and prevent reparse changes
            None,
            3,
            0x00200000 | (0x02000000 if directory else 0),  # open the reparse point itself
            None,
        )


def _info(handle, *, directory, single_link=False):
    import win32file

    attrs, _, _, _, volume, size_hi, size_lo, links, idx_hi, idx_lo = (
        win32file.GetFileInformationByHandle(handle)
    )
    if bool(attrs & 0x10) != directory or attrs & (0x400 | 0x40) or (single_link and links != 1):
        raise FileRefusal("not_an_ordinary_directory_or_file")
    return f"{volume & 0xFFFFFFFF:08x}.{idx_hi & 0xFFFFFFFF:08x}{idx_lo & 0xFFFFFFFF:08x}", (
        size_hi << 32
    ) | size_lo


@contextmanager
def pinned_directory(path, *, lineage=False):
    path = Path(path).absolute()
    if (
        not path.drive
        or path.drive.startswith("\\\\")
        or any(
            name in {".", ".."} or name.endswith((" ", ".")) or ":" in name
            for name in path.parts[1:]
        )
    ):
        raise FileRefusal("ordinary_local_directory_required")
    import win32api

    with _windows_file_errors():
        filesystem = win32api.GetVolumeInformation(path.anchor)[-1]
    if filesystem != "NTFS":
        raise FileRefusal("device_filesystem_unqualified")
    with ExitStack() as handles:
        identities = []
        for part in (*reversed(path.parents), path):
            if part == Path(path.anchor):
                continue
            handle = _open(part, directory=True)
            handles.callback(handle.Close)
            identity, _ = _info(handle, directory=True)
            identities.append(identity)
        if not identities:
            raise FileRefusal("directory_must_not_be_drive_root")
        yield tuple(identities) if lineage else identities[-1]


@contextmanager
def pinned_notes(directory):
    import win32file

    handle = _open(directory / SOURCE, directory=False)
    try:
        file_id, size = _info(handle, directory=False, single_link=True)
        if size > MAX_BYTES:
            raise FileRefusal("notes_too_large")
        _, body = win32file.ReadFile(handle, size) if size else (0, b"")
        if len(body) != size:
            raise FileRefusal("notes_changed")
        yield file_id, sha256(body).hexdigest(), body
    finally:
        handle.Close()


def destination_state(directory, stage_id, digest):
    target = directory / DESTINATION
    try:
        handle = _open(target, directory=False)
    except FileNotFoundError:
        return "absent"
    try:
        import win32file

        file_id, size = _info(handle, directory=False, single_link=bool(stage_id))
        if file_id != stage_id or size > MAX_BYTES:
            return "occupied"
        _, body = win32file.ReadFile(handle, size) if size else (0, b"")
        return "published" if sha256(body).hexdigest() == digest else "occupied"
    finally:
        handle.Close()


def stage_body(private_directory, operation_id, body):
    path = private_directory / (operation_id + ".copy")
    with path.open("xb") as target:
        target.write(body)
        target.flush()
        os.fsync(target.fileno())
    handle = _open(path, directory=False)
    try:
        stage_id, _ = _info(handle, directory=False, single_link=True)
        return stage_id
    finally:
        handle.Close()


class _RenameInfo(ctypes.Structure):
    _fields_ = [
        ("replace", wintypes.DWORD),
        ("relative_to", wintypes.HANDLE),
        ("name_bytes", wintypes.DWORD),
        ("name", wintypes.WCHAR * 1),
    ]


def _set_file_information(handle, category, buffer):
    call = ctypes.WinDLL("kernel32", use_last_error=True).SetFileInformationByHandle
    call.argtypes = [wintypes.HANDLE, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD]
    call.restype = wintypes.BOOL
    if not call(int(handle), category, ctypes.byref(buffer), ctypes.sizeof(buffer)):
        raise ctypes.WinError(ctypes.get_last_error())


@contextmanager
def _verified_stage(private_directory, operation_id, file_id, digest):
    import win32file

    handle = _open(private_directory / (operation_id + ".copy"), directory=False, change_name=True)
    try:
        found, size = _info(handle, directory=False, single_link=True)
        if found != file_id or size > MAX_BYTES:
            raise FileRefusal("staging_file_changed")
        with _windows_file_errors():
            _, body = win32file.ReadFile(handle, size) if size else (0, b"")
        if len(body) != size or sha256(body).hexdigest() != digest:
            raise FileRefusal("staging_file_changed")
        yield handle
    finally:
        handle.Close()


def publish_once(private_directory, directory, operation_id, file_id, digest):
    import win32file

    with _verified_stage(private_directory, operation_id, file_id, digest) as handle:
        name = str(directory / DESTINATION).encode("utf-16-le")
        first = _RenameInfo.name.offset
        # The zero-initialized buffer sets ReplaceIfExists to false and selects
        # an absolute destination. Renaming by this handle preserves its ID.
        buffer = ctypes.create_string_buffer(first + len(name) + 2)
        _RenameInfo.from_buffer(buffer).name_bytes = len(name)
        buffer[first : first + len(name)] = name
        _set_file_information(handle, win32file.FileRenameInfo, buffer)


def discard_stage(private_directory, operation_id, file_id, digest):
    import win32file

    try:
        with _verified_stage(private_directory, operation_id, file_id, digest) as handle:
            # Delete by the verified handle. The grant directory is never
            # opened during staging cleanup.
            _set_file_information(handle, win32file.FileDispositionInfo, ctypes.c_ubyte(1))
    except (FileNotFoundError, FileRefusal):
        # The file was already published, already removed, or has a different
        # identity. A changed path is not permission to delete its new entry.
        pass
