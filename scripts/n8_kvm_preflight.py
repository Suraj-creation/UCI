"""Read-only prerequisite check. Passing is not Scenario C qualification."""

import argparse
from hashlib import file_digest
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
from xml.etree import ElementTree


class PreflightError(RuntimeError):
    pass


def validate_capabilities(raw):
    if len(raw) > 2 * 1024 * 1024 or b"<!DOCTYPE" in raw or b"<!ENTITY" in raw:
        raise PreflightError("unexpected libvirt capabilities document")
    try:
        capabilities = ElementTree.fromstring(raw)
    except ElementTree.ParseError as exc:
        raise PreflightError("invalid libvirt capabilities document") from exc
    if capabilities.tag != "capabilities" or capabilities.find(
        "./guest[os_type='hvm']/arch[@name='x86_64']/domain[@type='kvm']"
    ) is None:
        raise PreflightError("libvirt does not advertise x86_64 KVM")
    if not any(model.text == "selinux" for model in capabilities.findall("./host/secmodel/model")):
        raise PreflightError("libvirt does not advertise SELinux")


def verify_image(path, expected):
    if not re.fullmatch(r"[a-f0-9]{64}", expected):
        raise PreflightError("expected SHA-256 must be 64 lowercase hex characters")
    if not stat.S_ISREG(path.lstat().st_mode):
        raise PreflightError("image must be an ordinary file")
    with path.open("rb") as stream:
        if file_digest(stream, "sha256").hexdigest() != expected:
            raise PreflightError("guest image digest mismatch")


def check_host():
    if not sys.platform.startswith("linux"):
        raise PreflightError("run this on the dedicated Linux libvirt host")
    device = Path("/dev/kvm")
    if not device.exists() or not stat.S_ISCHR(device.stat().st_mode):
        raise PreflightError("the KVM character device is unavailable")
    enforce = Path("/sys/fs/selinux/enforce")
    if not enforce.is_file() or enforce.read_text().strip() != "1":
        raise PreflightError("SELinux enforcing mode is unavailable")
    virsh = shutil.which("virsh")
    if virsh is None:
        raise PreflightError("virsh is unavailable")
    result = subprocess.run(
        [virsh, "--readonly", "--connect", "qemu:///system", "capabilities"],
        env={"PATH": os.defpath, "LC_ALL": "C"}, capture_output=True, timeout=10, check=False,
    )
    if result.returncode:
        raise PreflightError("cannot read the local system libvirt capabilities")
    validate_capabilities(result.stdout)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path)
    parser.add_argument("--sha256", required=True, help="Expected checksum from a verified image manifest.")
    args = parser.parse_args()
    try:
        check_host()
        verify_image(args.image, args.sha256)
    except (PreflightError, OSError, subprocess.TimeoutExpired) as exc:
        parser.exit(1, f"Preflight refused: {exc}\n")
    print(json.dumps({"preflight": "passed", "image_sha256": args.sha256, "scenario_c_qualified": False}))


if __name__ == "__main__":
    main()
