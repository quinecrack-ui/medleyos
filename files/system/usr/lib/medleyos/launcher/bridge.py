"""The desktop bridge: Windows programs that draw on the desktop.

medleyos-bridge.exe (files/src/medleyos_bridge/) runs in Wine and makes the
windows of the Windows desktop. x11.py runs next to it, in the sandbox of
Bottles, and tells KWin what each window is (wayland.py reserves the space of
the bars). This module decides which programs
need them. See docs/decisions.md, "Desktop bridge".
"""

import json
import mmap
import os
import shutil
from pathlib import Path

from . import desktop

SOURCE = Path("/usr/lib/medleyos/bridge")
# Flatpak does not show /usr to a program, so it gets a copy. It is read-only
# for all of them: one that is isolated must not change what another one runs.
COPY = desktop.DATA / "medleyos/bridge"
PROGRAM, HELPER, LIBRARY = "medleyos-bridge.exe", "x11.py", "wayland.py"
TESTS = {"wallpaper": "test-wallpaper.exe", "bar": "test-bar.exe", "widget": "test-widget.exe"}

OFF = desktop.CONFIG / "medleyos/no-desktop-bridge"  # exists if the user turned it off
CHECKED = desktop.STATE / "desktop-bridge.json"      # programs already looked at

# Names of Windows that these programs have inside, as text of one or two bytes.
NAMES = ("Progman", "WorkerW", "SHAppBarMessage")
MARKS = [name.encode(encoding) for name in NAMES for encoding in ("ascii", "utf-16-le")]
LARGEST = 128 * 1024 * 1024  # bytes of a file; the larger ones are data
MOST = 256 * 1024 * 1024     # bytes in total, about 3 seconds in a hard disk

# In /tmp of the sandbox, which Flatpak shares between the programs of Bottles
# that are open, so each has its own.
PIPE = f"/tmp/medleyos-bridge-{os.getpid()}"
# Goes before KEEP_OPEN of windows.py. Everything ends with the sandbox.
SCRIPT = """rm -f "$1"
mkfifo "$1"
python3 -I "$2" "$1" &
shift 2
"""


def turned_on():
    return not OFF.exists()


def turn(on):
    if on:
        OFF.unlink(missing_ok=True)
    else:
        OFF.parent.mkdir(parents=True, exist_ok=True)
        OFF.touch()


def has_marks(path):
    try:
        with open(path, "rb") as file, mmap.mmap(file.fileno(), 0, access=mmap.ACCESS_READ) as data:
            return any(data.find(mark) >= 0 for mark in MARKS)
    except (OSError, ValueError):  # an empty file cannot be mapped
        return False


def draws_on_desktop(program):
    """Says if a program, or a library in its folder, has the names that the
    programs that draw on the desktop use. Reading them once is enough."""
    files, total = [], 0
    try:
        libraries = sorted(path for path in program.parent.iterdir() if path.suffix.lower() == ".dll")
        for path in [program, *libraries]:
            status = path.stat()
            if status.st_size <= LARGEST and total + status.st_size <= MOST:
                total += status.st_size
                files.append((path, status.st_mtime_ns))
    except OSError:
        return False
    stamp = [len(files), total, max((time for _path, time in files), default=0)]
    try:
        known = json.loads(CHECKED.read_text(encoding="utf-8"))
        if known[str(program)][0] == stamp:
            return known[str(program)][1]
    except (OSError, ValueError, KeyError, IndexError, TypeError):
        known = {}
    found = any(has_marks(path) for path, _time in files)
    if not isinstance(known, dict) or len(known) > 500:
        known = {}
    known[str(program)] = [stamp, found]
    CHECKED.parent.mkdir(parents=True, exist_ok=True)
    desktop.write(CHECKED, json.dumps(known))
    return found


def wanted(program):
    """program: the file on this computer, or None if it is not known.

    MEDLEYOS_BRIDGE=1 or 0 decides for one run, to find out what fails."""
    choice = os.environ.get("MEDLEYOS_BRIDGE")
    if choice in ("0", "1"):
        return choice == "1"
    return turned_on() and program is not None and draws_on_desktop(program)


def prepare():
    """Updates the copy that the sandbox sees, and returns its folder."""
    COPY.mkdir(parents=True, exist_ok=True)
    for name in (PROGRAM, HELPER, LIBRARY, *TESTS.values()):
        source, target = SOURCE / name, COPY / name
        if not target.is_file() or source.read_bytes() != target.read_bytes():
            new = target.with_suffix(".new")
            shutil.copyfile(source, new)
            new.replace(target)
    return COPY
