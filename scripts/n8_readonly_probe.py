"""Operator-only N8 probe: one read-only live GET, then offline browser inspection."""

import argparse
from contextlib import closing, contextmanager, nullcontext
from hashlib import sha256
import http.client
import ipaddress
import json
import os
from pathlib import Path
import shutil
import socket
import ssl
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
from uuid import uuid4

import certifi

from deeptutor.services.responsibility.computer_browser import _FLAGS, _Pipe
from deeptutor.services.responsibility.computer_config import QUALIFIED_IMAGE_DIGEST, image_digest
from deeptutor.services.responsibility.computer_sandbox import SandboxJob, grant_read

HOST = "example.com"
ORIGIN = "https://" + HOST
DOCUMENT_LIMIT = 8192
SOCKET_TIMEOUT = 8
SYNTHETIC_DOCUMENT = (
    '<script>throw new Error("executed")</script>\n<img src="https://outside.invalid/">'
)


class ProbeError(RuntimeError):
    pass


class CleanupUnconfirmed(ProbeError):
    pass


def _public_endpoint(answers):
    candidates = []
    for family, kind, protocol, _, address in answers:
        if family not in (socket.AF_INET, socket.AF_INET6) or kind != socket.SOCK_STREAM:
            raise ProbeError("resolution did not yield a public TCP endpoint")
        ip = ipaddress.ip_address(address[0])
        if (
            not ip.is_global
            or ip.is_multicast
            or getattr(ip, "ipv4_mapped", None)
            or address[1] != 443
        ):
            raise ProbeError("resolution did not yield a public HTTPS endpoint")
        candidates.append((family, address))
    if not candidates:
        raise ProbeError("no public HTTPS endpoint")
    return min(candidates, key=lambda pair: pair[0] != socket.AF_INET)


class _ExampleConnection(http.client.HTTPSConnection):
    def connect(self):
        family, address = _public_endpoint(socket.getaddrinfo(HOST, 443, type=socket.SOCK_STREAM))
        with closing(socket.socket(family, socket.SOCK_STREAM)) as transport:
            transport.settimeout(SOCKET_TIMEOUT)
            transport.connect(address)
            self.sock = self._context.wrap_socket(transport, server_hostname=HOST)


def _read_document(status, content_type, content_encoding, stream):
    if status != 200:
        raise ProbeError(f"unexpected HTTP {status}")
    if content_encoding.lower() != "identity":
        raise ProbeError("unsupported content encoding")
    if content_type.partition(";")[0].strip().lower() != "text/html":
        raise ProbeError("unexpected content type")
    payload = stream.read(DOCUMENT_LIMIT + 1)
    if not payload or len(payload) > DOCUMENT_LIMIT:
        raise ProbeError("document size outside probe envelope")
    return payload.decode("utf-8", errors="strict")


def _fetch_document():
    # OpenSSL uses only the packaged CA bundle. It has no online chain or
    # revocation lookup and this client never loads a client certificate.
    context = ssl.create_default_context(cafile=certifi.where())
    with closing(_ExampleConnection(HOST, timeout=SOCKET_TIMEOUT, context=context)) as client:
        client.request("GET", "/", headers={"Accept": "text/html", "Accept-Encoding": "identity"})
        with closing(client.getresponse()) as reply:
            return _read_document(
                reply.status,
                reply.getheader("Content-Type", ""),
                reply.getheader("Content-Encoding", "identity"),
                reply,
            )


def fetch_example():
    # Bound DNS, connection, and response together. The fetch process has no
    # ambient proxy, trust-path overrides or credentials in its environment.
    result = subprocess.run(
        [sys.executable, "-m", "scripts.n8_readonly_probe", "--fetch-worker"],
        cwd=Path(__file__).resolve().parents[1],
        env={"SystemRoot": os.environ["SystemRoot"]},
        capture_output=True,
        timeout=SOCKET_TIMEOUT + 4,
        check=False,
    )
    if result.returncode or not 0 < len(result.stdout) <= DOCUMENT_LIMIT:
        raise ProbeError("credential-free HTTPS request failed")
    return result.stdout.decode("utf-8", errors="strict")


def _permit(**_):
    # The operator process runs the probe outside the responsibility service.
    return nullcontext()


def close_browser(job):
    try:
        job.write(b'{"id":0,"method":"Browser.close"}\0')
        deadline = time.monotonic() + 0.75
        while job.active_processes() and time.monotonic() < deadline:
            time.sleep(0.025)
    except OSError:
        pass  # The job stop below remains the sole confirmation.


def stop_job(job):
    try:
        job.stop()
    except Exception as exc:
        raise CleanupUnconfirmed("job stop or scratch cleanup unconfirmed") from exc


def inspect_offline(executable, scratch_root, document):
    if not document or len(document.encode("utf-8")) > DOCUMENT_LIMIT:
        raise ProbeError("document size outside browser envelope")
    identity = uuid4()
    job = SandboxJob(scratch_root / identity.hex, identity)
    try:
        job.launch(
            executable,
            [*_FLAGS, "--user-data-dir=" + str(job.scratch / "profile")],
            b"",
            cdp=True,
            permit=_permit,
        )
        pipe = _Pipe(job, _permit, lambda: False)
        pipe.open()
        pipe.evaluate("document.body.replaceChildren(document.createElement('pre'))")
        for offset in range(0, len(document), 64):
            literal = json.dumps(document[offset : offset + 64], ensure_ascii=True)
            pipe.evaluate(f"void(document.querySelector('pre').textContent += {literal})")
        observed, element_count = pipe.evaluate(
            "(()=>{const pre=document.querySelector('pre');return [pre.textContent,pre.childElementCount]})()"
        )
        if element_count != 0 or observed != document:
            raise ProbeError("browser observation differs from GET body")
        close_browser(job)
        return sha256(observed.encode("utf-8")).hexdigest()
    finally:
        stop_job(job)


@contextmanager
def probe_workspace():
    temporary = TemporaryDirectory(prefix="aven-n8-probe-", delete=False)
    root = Path(temporary.name)
    retained = False
    try:
        yield root
    except CleanupUnconfirmed as exc:
        retained = True
        raise CleanupUnconfirmed(f"cleanup unconfirmed; staging retained at {root}") from exc
    finally:
        # Windows can keep installed image handles during process rundown.
        deadline = time.monotonic() + 4
        while not retained:
            try:
                temporary.cleanup()
                break
            except OSError as exc:
                if exc.winerror not in (5, 32) or time.monotonic() >= deadline:
                    raise
                time.sleep(0.05)


@contextmanager
def staged_browser():
    if os.name != "nt":
        raise ProbeError("the qualified Chromium AppContainer probe requires Windows")
    installed = Path(os.environ["LOCALAPPDATA"]) / (
        "ms-playwright/chromium_headless_shell-1200/chrome-headless-shell-win64"
    )
    if image_digest(installed, installed=True) != QUALIFIED_IMAGE_DIGEST:
        raise ProbeError("installed browser image does not match qualification")
    with probe_workspace() as root:
        image = root / "runtime"
        shutil.copytree(
            installed,
            image,
            ignore=lambda directory, _: {"debug.log"} if Path(directory) == installed else set(),
        )
        if image_digest(image) != QUALIFIED_IMAGE_DIGEST:
            raise ProbeError("staged browser image does not match qualification")
        grant_read(image)
        yield root, image / "chrome-headless-shell.exe"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--synthetic",
        action="store_true",
        help="Exercise inert rendering without making a live GET.",
    )
    mode.add_argument("--fetch-worker", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.fetch_worker:
        sys.stdout.buffer.write(_fetch_document().encode("utf-8"))
        return
    with staged_browser() as (root, executable):
        document = SYNTHETIC_DOCUMENT if args.synthetic else fetch_example()
        digest = inspect_offline(executable, root, document)
    print(
        json.dumps(
            {
                "origin": None if args.synthetic else ORIGIN,
                "method": None if args.synthetic else "GET",
                "synthetic": args.synthetic,
                "body_bytes": len(document.encode("utf-8")),
                "sha256": digest,
                "offline_chromium_match": True,
                "cleanup_confirmed": True,
            }
        )
    )


if __name__ == "__main__":
    main()
