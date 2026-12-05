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
from uuid import UUID
from xml.etree import ElementTree


class PreflightError(RuntimeError):
    pass


def _xml(raw):
    if len(raw) > 2 * 1024 * 1024 or b"\0" in raw or b"<!DOCTYPE" in raw or b"<!ENTITY" in raw:
        raise PreflightError("unexpected libvirt XML document")
    try:
        return ElementTree.fromstring(raw)
    except ElementTree.ParseError as exc:
        raise PreflightError("invalid libvirt XML document") from exc


def validate_capabilities(raw):
    capabilities = _xml(raw)
    if (
        capabilities.tag != "capabilities"
        or capabilities.find("./guest[os_type='hvm']/arch[@name='x86_64']/domain[@type='kvm']")
        is None
    ):
        raise PreflightError("libvirt does not advertise x86_64 KVM")
    if not any(model.text == "selinux" for model in capabilities.findall("./host/secmodel/model")):
        raise PreflightError("libvirt does not advertise SELinux")


def _bounded_decimal(value, ceiling):
    return re.fullmatch(r"[1-9][0-9]{0,8}", value) and int(value) <= ceiling


def validate_running_domain(raw, domain_id, image):
    """Check active XML for the disconnected, read-only bring-up guest."""
    domain = _xml(raw)
    if (
        domain.tag != "domain"
        or domain.get("type") != "kvm"
        or not _bounded_decimal(domain.get("id", ""), 999999999)
        or domain.findtext("uuid") != domain_id
        or domain.findtext("os/type[@arch='x86_64']") != "hvm"
    ):
        raise PreflightError("expected the named active x86_64 KVM guest")
    if any(element.tag.startswith("{") for element in domain.iter()):
        raise PreflightError("custom domain XML namespaces are outside the preflight policy")
    if any(
        domain.find(f"os/{name}") is not None for name in ("kernel", "initrd", "loader", "nvram")
    ):
        raise PreflightError("separate host boot inputs are outside the preflight policy")
    if (
        domain.find("maxMemory") is not None
        or not _bounded_decimal(domain.findtext("vcpu", ""), 2)
        or not _bounded_decimal(domain.findtext("memory[@unit='KiB']", ""), 2 * 1024 * 1024)
    ):
        raise PreflightError("guest exceeds or does not declare the vCPU and memory limits")

    security = domain.find("seclabel[@model='selinux'][@type='dynamic'][@relabel='yes']")
    process = re.fullmatch(
        r"[^:]+:[^:]+:svirt_t:(s0:c[0-9]+,c[0-9]+)",
        security.findtext("label", "") if security is not None else "",
    )
    if process is None or not re.fullmatch(
        r"[^:]+:[^:]+:svirt_image_t:" + re.escape(process[1]), security.findtext("imagelabel", "")
    ):
        raise PreflightError("matching dynamic sVirt process and image labels are required")

    devices = domain.find("devices")
    allowed = {
        "disk",
        "controller",
        "input",
        "video",
        "memballoon",
        "console",
        "serial",
        "emulator",
    }
    if devices is None or any(device.tag not in allowed for device in devices):
        raise PreflightError("guest has devices outside the disconnected preflight policy")
    if any(
        device.get("type") != "pty" for device in devices if device.tag in {"console", "serial"}
    ):
        raise PreflightError("only host-local PTY consoles are allowed")
    if any(
        device.get("type") not in {"mouse", "keyboard", "tablet"}
        or device.find("source") is not None
        for device in devices.findall("input")
    ):
        raise PreflightError("host input passthrough is outside the preflight policy")
    disks = devices.findall("disk")
    if len(disks) != 1:
        raise PreflightError("exactly one read-only boot disk is required")
    disk = disks[0]
    source = disk.find("source")
    if (
        disk.get("type") != "file"
        or disk.get("device") != "disk"
        or disk.find("driver[@name='qemu'][@type='raw']") is None
        or disk.find("readonly") is None
        or source is None
        or source.get("file") != image
        or source.attrib.keys() - {"file", "index"}
        or len(source)
        or any(child.tag in {"dataStore", "mirror", "shareable"} for child in disk)
        or any(child.attrib or len(child) for child in disk.findall("backingStore"))
    ):
        raise PreflightError("boot disk differs from the pinned read-only raw image")


def verify_image(path, expected):
    if not re.fullmatch(r"[a-f0-9]{64}", expected):
        raise PreflightError("expected SHA-256 must be 64 lowercase hex characters")
    if not stat.S_ISREG(path.lstat().st_mode):
        raise PreflightError("image must be an ordinary file")
    with path.open("rb") as stream:
        if file_digest(stream, "sha256").hexdigest() != expected:
            raise PreflightError("guest image digest mismatch")


def _inspect(virsh, *arguments):
    result = subprocess.run(
        [virsh, "--readonly", "--connect", "qemu:///system", *arguments],
        env={"PATH": os.defpath, "LC_ALL": "C"},
        capture_output=True,
        timeout=10,
        check=False,
    )
    if result.returncode:
        raise PreflightError("cannot read the requested local libvirt state")
    return result.stdout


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
    validate_capabilities(_inspect(virsh, "capabilities"))
    return virsh


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path)
    parser.add_argument(
        "--sha256", required=True, help="Expected checksum from a verified image manifest."
    )
    parser.add_argument(
        "--domain", type=UUID, help="Inspect the active disconnected guest with this UUID."
    )
    args = parser.parse_args()
    try:
        virsh = check_host()
        verify_image(args.image, args.sha256)
        if args.domain is not None:
            domain_id = str(args.domain)
            if _inspect(virsh, "domstate", domain_id).strip() != b"running":
                raise PreflightError("the named guest is not running")
            validate_running_domain(
                _inspect(virsh, "dumpxml", domain_id), domain_id, str(args.image.absolute())
            )
    except (PreflightError, OSError, subprocess.TimeoutExpired) as exc:
        parser.exit(1, f"Preflight refused: {exc}\n")
    result = {"preflight": "passed", "image_sha256": args.sha256, "scenario_c_qualified": False}
    if args.domain is not None:
        result["running_domain"] = str(args.domain)
    print(json.dumps(result))


if __name__ == "__main__":
    main()
