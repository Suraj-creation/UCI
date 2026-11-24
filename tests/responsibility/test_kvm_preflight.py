import pytest

from scripts.n8_kvm_preflight import PreflightError, validate_capabilities, verify_image

DOMAIN_ID = "51b58110-727a-43d6-b196-94e3cea6ce90"
DOMAIN = f"""<domain type="kvm" id="6">
  <uuid>{DOMAIN_ID}</uuid><os><type arch="x86_64">hvm</type></os>
  <memory unit="KiB">2097152</memory><vcpu>2</vcpu>
  <devices>
    <disk type="file" device="disk"><driver name="qemu" type="raw"/>
      <source file="/srv/aven/guest.raw"/><target dev="vda" bus="virtio"/><readonly/>
    </disk>
    <console type="pty"/>
  </devices>
  <seclabel type="dynamic" model="selinux" relabel="yes">
    <label>system_u:system_r:svirt_t:s0:c31,c552</label>
    <imagelabel>system_u:object_r:svirt_image_t:s0:c31,c552</imagelabel>
  </seclabel>
</domain>""".encode()


def test_live_domain_preflight_checks_the_named_disconnected_guest():
    from scripts.n8_kvm_preflight import validate_running_domain

    validate_running_domain(DOMAIN, DOMAIN_ID, "/srv/aven/guest.raw")


@pytest.mark.parametrize(
    "source,replacement",
    [
        (b'type="kvm" id="6"', b'type="qemu" id="6"'),
        (b' id="6"', b""),
        (b'virtio"/><readonly/>', b'virtio"/>'),
        (b"guest.raw", b"other.raw"),
        (b'<console type="pty"/>', b'<interface type="user"/>'),
        (b'<console type="pty"/>', b'<filesystem type="mount"/>'),
        (b'<console type="pty"/>', b'<hostdev mode="subsystem"/>'),
        (
            b'<console type="pty"/>',
            b'<input type="evdev"><source dev="/dev/input/event0"/></input>',
        ),
        (b'<console type="pty"/>', b'<graphics type="vnc" listen="0.0.0.0"/>'),
        (
            b'<console type="pty"/>',
            b'<qemu:commandline xmlns:qemu="http://libvirt.org/schemas/domain/qemu/1.0"/>',
        ),
        (b"<vcpu>2", b"<vcpu>4"),
        (b">2097152", b">2097153"),
        (b"<vcpu>2", b'<maxMemory slots="8" unit="KiB">8388608</maxMemory><vcpu>2'),
        (b"svirt_image_t:s0:c31,c552", b"svirt_image_t:s0:c32,c552"),
    ],
)
def test_running_domain_preflight_refuses_mismatched_boundary(source, replacement):
    from scripts.n8_kvm_preflight import validate_running_domain

    with pytest.raises(PreflightError):
        validate_running_domain(
            DOMAIN.replace(source, replacement), DOMAIN_ID, "/srv/aven/guest.raw"
        )


def capabilities(domain="kvm", security="selinux"):
    return f"""<capabilities><host><secmodel><model>{security}</model></secmodel></host>
    <guest><os_type>hvm</os_type><arch name="x86_64"><domain type="{domain}"/></arch></guest>
    </capabilities>""".encode()


def test_accepts_kvm_with_selinux_advertised():
    validate_capabilities(capabilities())


@pytest.mark.parametrize(
    "xml", [capabilities(domain="qemu"), capabilities(security="dac"), b"<invalid"]
)
def test_rejects_missing_requirements(xml):
    with pytest.raises(PreflightError):
        validate_capabilities(xml)


def test_verifies_an_independently_expected_image_digest(tmp_path):
    image = tmp_path / "guest.raw"
    image.write_bytes(b"hello")
    pin = "2cf24dba5fb0a30e26e83b2ac5b9e29e1b161e5c1fa7425e73043362938b9824"
    verify_image(image, pin)
    image.write_bytes(b"changed")
    with pytest.raises(PreflightError, match="digest"):
        verify_image(image, pin)
