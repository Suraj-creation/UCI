"""The qualified worksheet backend and its native capability policy."""

from hashlib import sha256
import logging

from .computer_browser import VERSION, clean_browser_step, run_browser_step
from .computer_config import QUALIFIED_IMAGE_DIGEST, QUALIFIED_WINDOWS_BUILD, prepare_computer_image
from .computer_models import ComputerRuntimeIdentity, ComputerRuntimeStatus
from .computer_sandbox import SandboxError
from .effects import canonical_json

log = logging.getLogger(__name__)

# Changes to the trusted recipe, execution flags, or isolation policy require
# new qualification evidence and a new policy version.
IDENTITY = ComputerRuntimeIdentity(
    runtime_id="windows_appcontainer_worksheet",
    browser_version=VERSION,
    windows_build=QUALIFIED_WINDOWS_BUILD,
    image_sha256=QUALIFIED_IMAGE_DIGEST,
    policy_version="closed_worksheet_v1",
    network_policy="sealed_fixture",
    qualified_capabilities=(
        "browser_semantic",
        "scoped_files",
        "owner_takeover",
        "stop_witness",
        "same_host_recovery",
        "artifact_export",
    ),
)
QUALIFICATION = sha256(canonical_json(IDENTITY.model_dump(mode="json"))).hexdigest()


def missing_capabilities(required):
    return tuple(sorted(set(required or ()) - set(IDENTITY.qualified_capabilities)))


def runtime_status(available):
    return ComputerRuntimeStatus(
        **IDENTITY.model_dump(), qualification=QUALIFICATION, available=available
    )


class WorksheetRuntime:
    """Forward execution needs the image pin. Reaping the original job does not."""

    def __init__(self, binding):
        self.binding = binding
        self.image = None
        try:
            self.image = prepare_computer_image(binding)
        except Exception as exc:
            log.warning("Worksheet runtime unavailable (%s)", type(exc).__name__)

    @property
    def available(self):
        return self.image is not None

    def execute(self, assignment, *, permit, cancelled):
        if not self.available:
            raise SandboxError("computer_runtime_unavailable")
        return run_browser_step(
            self.binding.executable,
            self.binding.scratch,
            assignment,
            permit=permit,
            cancelled=cancelled,
        )

    def reap(self, job_id):
        return clean_browser_step(self.binding.scratch, job_id)

    def close(self):
        if self.image is not None:
            self.image.close()
            self.image = None
