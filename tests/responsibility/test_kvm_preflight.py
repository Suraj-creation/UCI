import pytest

from scripts.n8_kvm_preflight import PreflightError, validate_capabilities, verify_image


def capabilities(domain="kvm", security="selinux"):
    return f"""<capabilities><host><secmodel><model>{security}</model></secmodel></host>
    <guest><os_type>hvm</os_type><arch name="x86_64"><domain type="{domain}"/></arch></guest>
    </capabilities>""".encode()


def test_accepts_kvm_with_selinux_advertised():
    validate_capabilities(capabilities())


@pytest.mark.parametrize("xml", [capabilities(domain="qemu"), capabilities(security="dac"), b"<invalid"])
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
