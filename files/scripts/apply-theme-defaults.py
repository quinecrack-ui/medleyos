#!/usr/bin/env python3
"""Makes the MedleyOS theme the default for new users.

Runs at image build time (BlueBuild script module).

How it works: KDE reads its configuration in layers. First the system
folders (XDG_CONFIG_DIRS, usually /etc/xdg), then the user's own folder
(~/.config) on top. A new user has nothing in ~/.config, so they see what
is written here. Anything they change later is saved in their ~/.config and
takes precedence.

Fedora also keeps its own defaults in
/usr/share/kde-settings/kde-profile/default/xdg. If that folder exists, the
script writes there too, so that Fedora branding does not hide ours.

kwriteconfig6 (from KDE) is used instead of copying whole files, so that
values the base image already sets in those files are kept.
"""

import re
import subprocess
from pathlib import Path

LOOK_AND_FEEL = "org.medleyos.desktop"
COLOR_SCHEME_NAME = "MedleyOSDark"
COLOR_SCHEME_FILE = Path("/usr/share/color-schemes/MedleyOSDark.colors")
WALLPAPER_URL = "file:///usr/share/wallpapers/MedleyOSMosaic/"

TARGET_DIRS = [Path("/etc/xdg"),
               Path("/usr/share/kde-settings/kde-profile/default/xdg")]

# (file, [nested groups], key, value)
DEFAULTS = [
    ("kdeglobals", ["KDE"], "LookAndFeelPackage", LOOK_AND_FEEL),
    # Plasma can switch between a light and a dark global theme by time of
    # day (kded module lookandfeelautoswitcher). The base image points both
    # at Fedora's themes, and the switcher applies one of them before
    # plasmashell first starts, so the user gets Fedora's layout and
    # wallpaper instead of ours. MedleyOS has a single theme: point both at
    # it and turn automatic switching off.
    ("kdeglobals", ["KDE"], "DefaultLightLookAndFeel", LOOK_AND_FEEL),
    ("kdeglobals", ["KDE"], "DefaultDarkLookAndFeel", LOOK_AND_FEEL),
    ("kdeglobals", ["KDE"], "AutomaticLookAndFeel", "false"),
    ("kdeglobals", ["KDE"], "widgetStyle", "Breeze"),
    ("kdeglobals", ["General"], "ColorScheme", COLOR_SCHEME_NAME),
    ("kdeglobals", ["Icons"], "Theme", "MedleyOS"),
    ("kcminputrc", ["Mouse"], "cursorTheme", "breeze_cursors"),
    ("kwinrc", ["org.kde.kdecoration2"], "library", "org.medleyos.decoration"),
    ("kwinrc", ["org.kde.kdecoration2"], "theme", "MedleyOS"),
    # Window buttons like the tiles of the logo (build-mosaic.sh). KWin uses
    # Breeze if the image does not have them.
    # Close, minimize and maximize at the left. In KWin's letters, X, I and A.
    ("kwinrc", ["org.kde.kdecoration2"], "ButtonsOnLeft", "XIA"),
    ("kwinrc", ["org.kde.kdecoration2"], "ButtonsOnRight", ""),
    ("plasmarc", ["Theme"], "name", "default"),
    # Default wallpaper for desktops created after the first login
    # (for example, when another monitor is connected).
    ("plasmarc", ["Wallpapers"], "defaultWallpaperTheme", "MedleyOSMosaic"),
    ("kscreenlockerrc", ["Greeter", "Wallpaper", "org.kde.image", "General"],
     "Image", WALLPAPER_URL),
    ("ksplashrc", ["KSplash"], "Theme", "org.kde.Breeze"),
]


def write(directory, file_name, groups, key, value):
    command = ["kwriteconfig6", "--file", str(directory / file_name)]
    for group in groups:
        command += ["--group", group]
    command += ["--key", key, value]
    subprocess.run(command, check=True)


def color_scheme_entries():
    """Reads the .colors file and returns (groups, key, value) for each color.

    Plasma copies the scheme colors into kdeglobals; setting the scheme name
    alone is not enough. The color groups and [WM] are copied; the scheme's
    [General] and [KDE] groups are not needed.
    """
    entries = []
    groups = None
    for raw_line in COLOR_SCHEME_FILE.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("["):
            # "[Colors:Header][Inactive]" -> ["Colors:Header", "Inactive"]
            groups = re.findall(r"\[([^\]]+)\]", line)
            continue
        if groups is None or groups[0] in ("General", "KDE"):
            continue
        key, value = line.split("=", 1)
        entries.append((groups, key, value))
    return entries


def main():
    colors = color_scheme_entries()
    for directory in TARGET_DIRS:
        if not directory.is_dir():
            print(f"{directory} does not exist in this image; skipping")
            continue
        for file_name, groups, key, value in DEFAULTS:
            write(directory, file_name, groups, key, value)
        for groups, key, value in colors:
            write(directory, "kdeglobals", groups, key, value)
        # KConfig creates new files readable only by their owner (root at
        # build time). Users could not read them, and Plasma would silently
        # ignore them, so make every file written here world-readable.
        for file_name in {entry[0] for entry in DEFAULTS} | {"kdeglobals"}:
            path = directory / file_name
            if path.exists():
                path.chmod(0o644)
        print(f"MedleyOS theme written as default to {directory}")


if __name__ == "__main__":
    main()
