#!/usr/bin/env python3
"""Prints the number of the next version of MedleyOS.

Usage: git tag --list 'v*' | tools/next_version.py

It reads the tags of the published versions (v2.19) from its input. The rules
are in docs/decisions.md, "Version numbers":

- Up to phase 3, the first number is the phase (recipes/phase) and the second
  one goes up with every update, without a limit: 2.9, 2.10, ... 3.0.
- From phase 4 on, there are ten updates for each first number: 4.9, 5.0.
"""

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OLD_VERSIONS = ROOT / "files/system/usr/share/medleyos/old-versions.json"


def next_version(published, phase):
    """The version after the newest in a list of (first, second) numbers."""
    first, second = max(published)
    if first < phase and first < 4:
        return min(phase, 4), 0
    if first >= 4 and second >= 9:
        return first + 1, 0
    return first, second + 1


def main():
    if sys.argv[1:]:
        print(__doc__)
        sys.exit(0 if sys.argv[1:] in (["-h"], ["--help"]) else 2)
    old = json.loads(OLD_VERSIONS.read_text(encoding="utf-8"))["versions"]
    names = ["v" + number for number, _, _ in old] + sys.stdin.read().split()
    published = [tuple(map(int, match.groups())) for match in
                 (re.fullmatch(r"v(\d+)\.(\d+)", name) for name in names) if match]
    phase = int((ROOT / "recipes/phase").read_text(encoding="ascii"))
    print("{}.{}".format(*next_version(published, phase)))


if __name__ == "__main__":
    main()
