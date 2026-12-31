"""medleyos-install-epic-launcher: the icon of the launcher in the menu."""

import subprocess
import tempfile
import unittest
from pathlib import Path

from helpers import BIN

# Answers to --appimage-extract as the AppImages do, from the folder "inside".
APPIMAGE = """#!/bin/bash
[ "$1" = --appimage-extract ] || exit 1
mkdir -p squashfs-root
cd "$INSIDE"
for file in $2; do
    [ -e "$file" ] || [ -L "$file" ] || continue
    cp -P --parents "$file" "$OLDPWD/squashfs-root/"
done
"""
CURL = """#!/bin/bash
while [ "$1" != -o ]; do shift; done
cp "$APPIMAGE_FILE" "$2"
"""
PNG = b"\x89PNG\r\n\x1a\n\0\0\0\rIHDR\0\0\0\1\0\0\0\1\x08\6\0\0\0\x1f\x15\xc4\x89"
OLD = "[Desktop Entry]\nName=Epic Games Launcher\nIcon=applications-games\n"


class EpicTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name)
        self.inside = self.home / "inside"
        self.inside.mkdir()
        self.data = self.home / "data"
        self.entry = self.data / "applications/epic-games-launcher.desktop"
        self.icon = self.data / "medleyos/icons/epic-games-launcher.png"
        self.program(self.home / "bin/curl", CURL)
        self.program(self.home / "appimage", APPIMAGE)

    def program(self, path, text):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        path.chmod(0o755)

    def with_icon(self):
        # Like the real one, with a link to a folder of another computer.
        (self.inside / "epic-games-launcher.png").write_bytes(PNG)
        (self.inside / ".DirIcon").symlink_to("/runner/egl/epic.AppDir/epic-games-launcher.png")
        entries = self.inside / "usr/share/applications"
        entries.mkdir(parents=True)
        (entries / "epic-games-launcher.desktop").write_text(
            "[Desktop Entry]\nStartupWMClass=EpicGamesLauncher\n")
        (self.inside / "epic-games-launcher.desktop").symlink_to(
            "usr/share/applications/epic-games-launcher.desktop")

    def installed(self, text=OLD):
        self.program(self.home / "Applications/EpicGamesLauncher.AppImage", APPIMAGE)
        self.entry.parent.mkdir(parents=True)
        self.entry.write_text(text)

    def run_command(self, *arguments):
        env = {"PATH": f"{self.home}/bin:/usr/bin:/bin", "HOME": str(self.home),
               "XDG_DATA_HOME": str(self.data), "INSIDE": str(self.inside),
               "APPIMAGE_FILE": str(self.home / "appimage")}
        subprocess.run(["bash", BIN / "medleyos-install-epic-launcher", *arguments],
                       env=env, check=True, capture_output=True, timeout=60)
        return self.entry.read_text().splitlines() if self.entry.exists() else None

    def test_install(self):
        self.with_icon()
        lines = self.run_command()
        self.assertIn(f"Icon={self.icon}", lines)
        self.assertIn("StartupWMClass=EpicGamesLauncher", lines)
        self.assertEqual(self.icon.read_bytes(), PNG)

    def test_install_without_an_icon_inside(self):
        lines = self.run_command()
        self.assertIn("Icon=applications-games", lines)
        self.assertFalse(self.icon.exists())

    def test_a_link_to_the_outside_is_not_followed(self):
        (self.home / "secret.png").write_bytes(PNG)
        (self.inside / ".DirIcon").symlink_to("../secret.png")
        self.assertIn("Icon=applications-games", self.run_command())

    def test_launcher_installed_before(self):
        self.with_icon()
        self.installed()
        lines = self.run_command("--icon")
        self.assertIn(f"Icon={self.icon}", lines)
        self.assertEqual(self.run_command("--icon"), lines)

    def test_a_chosen_icon_stays(self):
        self.with_icon()
        self.installed("[Desktop Entry]\nIcon=medleyos-app-1\nX-MedleyOS-Icon=applications-games\n")
        lines = self.run_command("--icon")
        self.assertIn("Icon=medleyos-app-1", lines)
        self.assertIn(f"X-MedleyOS-Icon={self.icon}", lines)

    def test_icon_without_a_launcher(self):
        self.assertIsNone(self.run_command("--icon"))


if __name__ == "__main__":
    unittest.main()
