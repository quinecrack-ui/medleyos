#!/usr/bin/env python3
"""Lets the "Image" wallpaper type of Plasma show Wallpaper Engine wallpapers.

It adds one item to main.qml and one setting to main.xml of org.kde.image. The
item is MedleyosLiveWallpaper.qml, in files/system, which explains the rest.
The build stops here if Plasma changes those files: find the new place for the
two texts below. Usage: add-live-wallpapers.py [FOLDER]
"""

import sys
from pathlib import Path

FOLDER = "/usr/share/plasma/wallpapers/org.kde.image"

CHANGES = {
    "contents/ui/main.qml": (
        '    Component.onDestruction: {\n        if (root.pluginName === "org.kde.slideshow") {\n',
        "    // Added by MedleyOS.\n"
        "    MedleyosLiveWallpaper {\n"
        "        anchors.fill: parent\n"
        "        wallpaperItem: root\n"
        "    }\n\n",
    ),
    "contents/config/main.xml": (
        '    <entry name="FillMode" type="int">\n',
        '    <entry name="MedleyosLive" type="String">\n'
        "      <label>Wallpaper Engine wallpaper, added by MedleyOS</label>\n"
        "      <default></default>\n"
        "    </entry>\n",
    ),
}


def main():
    folder = Path(sys.argv[1] if len(sys.argv) > 1 else FOLDER)
    for name, (anchor, added) in CHANGES.items():
        text = (folder / name).read_text("utf-8")
        if text.count(anchor) != 1:
            sys.exit(f"{folder / name} has changed. See the start of this script.")
        (folder / name).write_text(text.replace(anchor, added + anchor), "utf-8")
    if not (folder / "contents/ui/MedleyosLiveWallpaper.qml").is_file():
        sys.exit("MedleyosLiveWallpaper.qml is missing.")


if __name__ == "__main__":
    main()
