"""medleyos-discover: the icon theme that Discover gets for each theme in use."""

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from helpers import ROOT

SYSTEM = ROOT / "files/system/usr"
COMMAND = (SYSTEM / "libexec/medleyos-discover").read_text()


class DiscoverTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name)
        # The command, with the files of the repository instead of the system's.
        self.command = self.home / "medleyos-discover"
        self.command.write_text(COMMAND.replace("/usr/share/", f"{SYSTEM}/share/"))
        self.program("plasma-discover", 'echo "$XDG_CONFIG_DIRS"; printf "%s\\n" "$@"')

    def program(self, name, text):
        path = self.home / name
        path.write_text(f"#!/bin/sh\n{text}\n")
        path.chmod(0o755)

    def chosen_icons(self, inherits):
        theme = self.home / "data/icons/medleyos-apps"
        theme.mkdir(parents=True)
        (theme / "index.theme").write_text(f"[Icon Theme]\nInherits={inherits},hicolor\n")

    def open(self, theme, *arguments):
        self.program("kreadconfig6", f'echo "{theme}"')
        env = {"PATH": f"{self.home}:{os.environ['PATH']}", "HOME": str(self.home),
               "XDG_DATA_HOME": str(self.home / "data"), "XDG_CONFIG_DIRS": "/etc/xdg"}
        done = subprocess.run(["bash", self.command, *arguments], env=env, check=True,
                              capture_output=True, text=True)
        folders, *received = done.stdout.splitlines()
        self.assertEqual([word for word in received if word], list(arguments))
        return folders

    def original(self, name):
        folder = SYSTEM / "share/medleyos/discover" / name
        for file in ("plasma-discoverrc", "discoverrc"):
            self.assertEqual((folder / file).read_text().splitlines()[-2:],
                             ["[Icons]", f"Theme={name}"])
        return f"{folder}:/etc/xdg"

    def test_themes_of_medleyos(self):
        self.assertEqual(self.open("MedleyOS"), self.original("breeze-dark"))
        self.assertEqual(self.open("MedleyOS-Light"), self.original("breeze"))

    def test_chosen_icons(self):
        self.chosen_icons("MedleyOS-Light")
        self.assertEqual(self.open("medleyos-apps"), self.original("breeze"))

    def test_chosen_icons_over_breeze(self):
        self.chosen_icons("breeze-dark")
        self.assertEqual(self.open("medleyos-apps"), self.original("breeze-dark"))

    def test_other_themes_do_not_change(self):
        for theme in ("breeze", "Papirus", ""):
            self.assertEqual(self.open(theme), "/etc/xdg", theme)

    def test_chosen_icons_over_another_theme(self):
        self.chosen_icons("Papirus")
        self.assertEqual(self.open("medleyos-apps"), "/etc/xdg")

    def test_arguments(self):
        self.open("MedleyOS", "--mode", "update", "appstream://org.kde.krita a")


if __name__ == "__main__":
    unittest.main()
