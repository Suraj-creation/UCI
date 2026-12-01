"""Independent disposable paired-device process with a deterministic crash cut."""

import json
import os
from pathlib import Path
import sys

from deeptutor.workers.paired_notes import PairedNotes, make_server

if __name__ == "__main__":
    settings_path = Path(sys.argv[1])
    private = settings_path.parent
    settings = json.loads(settings_path.read_text(encoding="utf-8"))
    device = PairedNotes(
        private,
        bytes.fromhex(settings["key"]),
        account=settings["account"],
        workspace=settings["workspace"],
        receiver=settings["receiver"],
    )

    def after_publish():
        marker = private / "abort-after-publish"
        if marker.exists():
            marker.unlink()
            os._exit(86)

    with make_server(device, settings.get("port", 0), after_publish=after_publish) as server:
        (private / "ready.json").write_text(json.dumps({"port": server.server_port}))
        server.serve_forever()
