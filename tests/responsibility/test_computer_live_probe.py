"""Policy tests for the operator-only Scenario C read-only probe."""

from io import BytesIO
import socket
from types import SimpleNamespace

import pytest

from scripts import n8_readonly_probe as probe


@pytest.mark.parametrize("address", ["127.0.0.1", "169.254.169.254", "10.0.0.1", "::1", "ff02::1"])
def test_resolution_refuses_nonpublic_endpoints(address):
    family = socket.AF_INET6 if ":" in address else socket.AF_INET
    endpoint = (address, 443, 0, 0) if family == socket.AF_INET6 else (address, 443)
    answers = [(family, socket.SOCK_STREAM, socket.IPPROTO_TCP, "", endpoint)]
    with pytest.raises(probe.ProbeError, match="public"):
        probe._public_endpoint(answers)


def test_resolution_binds_the_validated_socket_address():
    endpoint = ("93.184.216.34", 443)
    answers = [(socket.AF_INET, socket.SOCK_STREAM, socket.IPPROTO_TCP, "", endpoint)]
    assert probe._public_endpoint(answers) == (socket.AF_INET, endpoint)


def test_redirect_is_refused_before_reading_the_body():
    reply = BytesIO(b"body")
    with pytest.raises(probe.ProbeError, match="HTTP 302"):
        probe._read_document(302, "text/html", "identity", reply)
    assert reply.tell() == 0


def test_body_limit_and_transfer_encoding():
    reply = BytesIO(b"x" * (probe.DOCUMENT_LIMIT + 2))
    with pytest.raises(probe.ProbeError, match="size"):
        probe._read_document(200, "text/html", "identity", reply)
    assert reply.tell() == probe.DOCUMENT_LIMIT + 1
    reply = BytesIO(b"encoded")
    with pytest.raises(probe.ProbeError, match="encoding"):
        probe._read_document(200, "text/html", "gzip", reply)
    assert reply.tell() == 0


def test_plain_text_transport_does_not_interpolate_html_or_code():
    payload = '</pre><script>throw new Error("executed")</script>\n'
    assert (
        probe._read_document(200, "text/html; charset=utf-8", "identity", BytesIO(payload.encode()))
        == payload
    )


def test_live_probe_supervises_the_worker_without_ambient_client_options(monkeypatch):
    monkeypatch.setenv("SystemRoot", "C:/Windows")
    monkeypatch.setenv("HTTPS_PROXY", "http://outside.invalid:1234")
    monkeypatch.setenv("CURL_HOME", "somewhere-credentialed")

    def run(args, **options):
        assert options["env"] == {"SystemRoot": "C:/Windows"}
        assert options["timeout"] == 12
        assert args[1:] == ["-m", "scripts.n8_readonly_probe", "--fetch-worker"]
        return SimpleNamespace(returncode=0, stdout=b"body")

    monkeypatch.setattr(probe.subprocess, "run", run)
    assert probe.fetch_example() == "body"


def test_worker_performs_one_anonymous_root_get(monkeypatch):
    calls = []

    class Response(BytesIO):
        status = 200

        def getheader(self, name, default):
            return "text/html" if name == "Content-Type" else default

    class Connection:
        def __init__(self, host, *, timeout, context):
            assert host == "example.com"
            assert timeout == 8 and context.check_hostname

        def request(self, method, path, *, headers):
            calls.append((method, path, headers))

        def getresponse(self):
            return Response(b"body")

        def close(self):
            pass

    monkeypatch.setattr(probe, "_ExampleConnection", Connection)
    assert probe._fetch_document() == "body"
    assert calls == [("GET", "/", {"Accept": "text/html", "Accept-Encoding": "identity"})]
