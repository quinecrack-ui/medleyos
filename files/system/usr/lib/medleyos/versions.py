"""Version numbers of MedleyOS, such as "2.19". Used by the medleyos-* commands.

Each image has its number in /usr/lib/os-release, as MEDLEYOS_VERSION (see
docs/decisions.md, "Version numbers"). The images published before 2026-12-30
do not, and up to v3.1 it was badly written. old-versions.json gives the number
of all those, from the time at which each one was built.
"""

import datetime
import json
import re
from pathlib import Path

# This file is in usr/lib/medleyos, here and in the image.
OLD_VERSIONS = Path(__file__).resolve().parents[2] / "share/medleyos/old-versions.json"
# Not only at the start of a line: from v2.22 to v3.1 it follows the value of
# OSTREE_VERSION, without a line break between them.
NUMBER = re.compile(r"""MEDLEYOS_VERSION=["']?([0-9A-Za-z.-]+)["']?$""", re.MULTILINE)


def built_at(seconds):
    """Number of an old version, by its build time (seconds since 1970), or ""."""
    try:
        listed = json.loads(OLD_VERSIONS.read_text(encoding="utf-8"))["versions"]
    except (OSError, ValueError, KeyError):
        return ""
    # The start of a build can overlap with the end of the one before it.
    for number, start, end in reversed(listed):
        start, end = (datetime.datetime.fromisoformat(time).timestamp() for time in (start, end))
        if start <= seconds <= end:
            return number
    return ""


def installed_in(root):
    """Number of the version whose files are in a folder, or ""."""
    try:
        match = NUMBER.search((root / "usr/lib/os-release").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return ""
    return match.group(1) if match else ""
