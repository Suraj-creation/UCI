"""Safety checks for the disposable browser profile handoff probe."""

import os
from pathlib import Path
import shutil
import subprocess

import pytest

from scripts import n8_profile_probe as probe
from scripts.n8_readonly_probe import CleanupUnconfirmed, probe_workspace


def test_regular_profile_tree_is_bounded(tmp_path):
    profile = tmp_path / "profile"
    profile.mkdir()
    (profile / "Default").mkdir()
    (profile / "Default" / "Local State").write_bytes(b"fixture")
    probe.check_profile(profile)
    with (profile / "unexpected").open("wb") as stream:
        stream.truncate(probe.PROFILE_BYTES + 1)
    with pytest.raises(probe.ProbeError, match="profile size"):
        probe.check_profile(profile)


def test_profile_hardlink_is_refused_before_acl_transfer(tmp_path):
    private = tmp_path / "protected"
    private.write_bytes(b"fixture")
    profile = tmp_path / "profile"
    profile.mkdir()
    os.link(private, profile / "link")
    with pytest.raises(probe.ProbeError, match="unsafe profile entry"):
        probe.check_profile(profile)


def test_profile_link_is_refused_before_directory_descent(tmp_path):
    outside = tmp_path / "outside"
    outside.mkdir()
    profile = tmp_path / "profile"
    profile.mkdir()
    alias = profile / "junction"
    if os.name == "nt":
        command = Path(os.environ["SystemRoot"]) / "System32/cmd.exe"
        subprocess.run(
            [str(command), "/d", "/c", "mklink", "/j", str(alias), str(outside)],
            check=True,
            capture_output=True,
            timeout=5,
        )
    else:
        alias.symlink_to(outside, target_is_directory=True)
    with pytest.raises(probe.ProbeError, match="unsafe profile entry"):
        probe.check_profile(profile)


def test_unconfirmed_stop_retains_the_workspace():
    with pytest.raises(CleanupUnconfirmed, match="staging retained"):
        with probe_workspace() as root:
            (root / "profile").mkdir()
            raise CleanupUnconfirmed("synthetic stop failure")
    assert (root / "profile").is_dir()
    shutil.rmtree(root)
