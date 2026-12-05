"""Closed stdio specialist. Proposes one folder from a source excerpt."""

import json
import re
import sys
import unicodedata


def folder_for(excerpt: str) -> str:
    if not isinstance(excerpt, str) or not 1 <= len(excerpt) <= 160:
        raise ValueError("Invalid excerpt")
    ascii_heading = unicodedata.normalize("NFKD", excerpt).encode("ascii", "ignore").decode()
    words = re.findall(r"[a-z0-9]+", ascii_heading.lower())
    return "-".join(words[:6])[:48].rstrip("-") or "course-notes"


def _deny_tools(event, _args):
    if event == "open" or event.startswith(("os.", "socket.", "subprocess.", "ctypes.", "shutil.")):
        raise PermissionError("This specialist may only propose a folder")


if __name__ == "__main__":
    sys.addaudithook(_deny_tools)
    request = json.loads(sys.stdin.buffer.read(2049))
    if set(request) != {"excerpt"}:
        raise ValueError("Invalid specialist input")
    sys.stdout.write(json.dumps(folder_for(request["excerpt"])))
