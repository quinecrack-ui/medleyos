#!/usr/bin/env python3
"""Makes medleyos-open the default application of the files that it opens.

Runs at image build time (BlueBuild script module). It adds the types of
org.medleyos.open.desktop to /etc/xdg/kde-mimeapps.list, which Plasma reads
before the lists of Fedora and after the choices of each user, updates the
databases of file types and applications, and checks the result.
"""

import configparser
import os
import subprocess
import sys
from pathlib import Path

ENTRY = "org.medleyos.open.desktop"
SHARE = Path("/usr/share")
LIST = Path("/etc/xdg/kde-mimeapps.list")


def read(path):
    config = configparser.ConfigParser(interpolation=None, strict=False, delimiters=("=",))
    config.optionxform = str  # keep the case of the keys
    config.read(path, encoding="utf-8")
    return config


def types(entry):
    return [t for t in read(entry)["Desktop Entry"]["MimeType"].split(";") if t]


def associate(path, entry, names):
    """Puts entry first in the default applications of some types."""
    config = read(path)
    if not config.has_section("Default Applications"):
        config.add_section("Default Applications")
    section = config["Default Applications"]
    for name in names:
        others = [e for e in section.get(name, "").split(";") if e and e != entry]
        section[name] = ";".join([entry, *others]) + ";"
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        config.write(handle, space_around_delimiters=False)
    path.chmod(0o644)


def main():
    names = types(SHARE / "applications" / ENTRY)
    associate(LIST, ENTRY, names)
    subprocess.run(["update-mime-database", str(SHARE / "mime")], check=True)
    subprocess.run(["update-desktop-database", str(SHARE / "applications")], check=True)
    environment = {**os.environ, "XDG_CURRENT_DESKTOP": "KDE", "LC_ALL": "C",
                   "XDG_CONFIG_DIRS": "/etc/xdg"}
    for name in names:
        output = subprocess.run(["gio", "mime", name], env=environment, capture_output=True,
                                text=True, check=False).stdout
        if ENTRY not in output.split("\n")[0]:
            sys.exit(f"{name} is not opened by {ENTRY}: {output}")
    print(f"{ENTRY} opens {len(names)} file types.")


if __name__ == "__main__":
    main()
