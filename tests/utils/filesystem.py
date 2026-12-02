import os
from pathlib import Path
import stat
import subprocess

import pytest


def create_test_link(link: Path, target: Path, *, directory: bool = False) -> None:
    if os.name == "nt" and directory:
        subprocess.run(
            ["cmd", "/d", "/c", "mklink", "/J", str(link), str(target)],
            check=True,
            capture_output=True,
        )
        return
    try:
        link.symlink_to(target, target_is_directory=directory)
    except OSError as error:
        if os.name == "nt" and error.winerror == 1314:
            pytest.skip("This Windows account lacks file symlink creation privilege")
        raise


def _windows_user_sid():
    import win32api
    import win32con
    import win32security as security

    token = security.OpenProcessToken(win32api.GetCurrentProcess(), win32con.TOKEN_QUERY)
    try:
        return security.GetTokenInformation(token, security.TokenUser)[0]
    finally:
        token.Close()


def restrict_fixture_directory(directory: Path) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    if os.name != "nt":
        directory.chmod(0o700)
        return
    import ntsecuritycon
    import win32security as security

    acl = security.ACL()
    acl.AddAccessAllowedAceEx(
        security.ACL_REVISION,
        security.CONTAINER_INHERIT_ACE | security.OBJECT_INHERIT_ACE,
        ntsecuritycon.FILE_ALL_ACCESS,
        _windows_user_sid(),
    )
    security.SetNamedSecurityInfo(
        str(directory),
        security.SE_FILE_OBJECT,
        security.DACL_SECURITY_INFORMATION | security.PROTECTED_DACL_SECURITY_INFORMATION,
        None,
        None,
        acl,
        None,
    )


def assert_private_file(path: Path) -> None:
    if os.name != "nt":
        assert stat.S_IMODE(path.stat().st_mode) == 0o600
        return
    import ntsecuritycon
    import win32security as security

    descriptor = security.GetNamedSecurityInfo(
        str(path), security.SE_FILE_OBJECT, security.DACL_SECURITY_INFORMATION
    )
    acl = descriptor.GetSecurityDescriptorDacl()
    assert acl is not None and acl.GetAceCount() == 1
    (kind, _), mask, sid = acl.GetAce(0)
    assert kind == security.ACCESS_ALLOWED_ACE_TYPE and sid == _windows_user_sid()
    assert mask & ntsecuritycon.FILE_READ_DATA and mask & ntsecuritycon.FILE_WRITE_DATA
