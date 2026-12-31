"""The window buttons of Mosaic in the apps that draw their own."""

import json
import re
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ElementTree
from pathlib import Path
from unittest import mock

from helpers import BIN, ROOT, load

buttons = load(BIN / "medleyos-window-buttons")
SHARE = ROOT / "files/system" / str(buttons.SHARE).lstrip("/")


class WindowButtonsTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name)
        self.mosaic = True
        for name, value in (("HOME", self.home), ("CONFIG", self.home / ".config"), ("SHARE", SHARE),
                            ("STATE", self.home / "state/window-buttons.json"),
                            ("OVERRIDE", self.home / "flatpak/global"),
                            ("mosaic_decoration", lambda: self.mosaic)):
            patch = mock.patch.object(buttons, name, value)
            patch.start()
            self.addCleanup(patch.stop)

    def write(self, name, content):
        path = self.home / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path

    def files(self):
        return {str(path.relative_to(self.home)): path.read_text(encoding="utf-8")
                for path in self.home.rglob("*") if path.is_file() and "state" not in path.parts}

    def run_command(self, *arguments):
        with mock.patch.object(sys, "argv", ["medleyos-window-buttons", *arguments]), \
                mock.patch.object(buttons.os, "geteuid", return_value=1000):
            buttons.main()

    def add_profile(self, place, path="abc.default"):
        self.write(f"{place}/profiles.ini", f"[General]\nVersion=2\n\n[Profile0]\nName=x\nIsRelative=1\nPath={path}\n")
        (self.home / place / path).mkdir()
        return self.home / place / path

    def test_everything_is_undone_and_the_files_of_the_user_stay(self):
        zen = self.add_profile(".var/app/app.zen_browser.zen/.zen")
        self.add_profile(".var/app/org.mozilla.firefox/config/mozilla/firefox")
        (zen / "chrome").mkdir()
        (zen / "chrome/userChrome.css").write_text('@charset "utf-8";\n#nav-bar { color: red }\n')
        (zen / "user.js").write_text('user_pref("a", 1);')
        self.write(".config/gtk-4.0/gtk.css", "@import 'colors.css';\n")
        self.write("flatpak/global", "# mine\n[Context]\nsockets=!x11;\nfilesystems=xdg-config/gtk-3.0;~/Games;\n"
                                     "\n[Environment]\nA=b\n")
        before = self.files()

        self.run_command("sync")
        self.run_command("sync")
        after = self.files()
        chrome = (zen / "chrome/userChrome.css").read_text()
        self.assertTrue(chrome.startswith('@charset "utf-8";\n@import url("medleyos-window-buttons.css");'))
        self.assertEqual(chrome.count("@import"), 1)
        self.assertTrue(chrome.endswith("#nav-bar { color: red }\n"))
        self.assertIn(f'user_pref("{buttons.PREFERENCE}", true);', (zen / "user.js").read_text())
        self.assertIn("abc.default/chrome/medleyos-window-buttons.css", " ".join(after))
        self.assertTrue(after[".config/gtk-4.0/gtk.css"].endswith("@import 'colors.css';\n"))
        self.assertIn(".config/gtk-3.0/medleyos-window-buttons/tile-symbolic.svg", after)
        self.assertIn("filesystems=xdg-config/gtk-3.0;~/Games;xdg-config/gtk-4.0:ro;\n", after["flatpak/global"])

        self.mosaic = False
        self.run_command("sync")
        before[".var/app/app.zen_browser.zen/.zen/abc.default/user.js"] += "\n"
        self.assertEqual(self.files(), before)

    def test_leaves_nothing_in_a_clean_account(self):
        self.run_command("on")
        self.assertEqual((self.home / "flatpak/global").read_text(),
                         "[Context]\nfilesystems=xdg-config/gtk-3.0:ro;xdg-config/gtk-4.0:ro;\n")
        self.run_command("off")
        self.assertEqual(self.files(), {})
        self.run_command("sync")  # the choice stays with Mosaic on
        self.assertEqual(self.files(), {})
        self.assertEqual(json.loads(buttons.STATE.read_text()), {"buttons": "off"})

    def test_keeps_the_preference_of_the_user(self):
        mine = f'user_pref("{buttons.PREFERENCE}", false);\n'
        self.assertEqual(buttons.with_preference(mine), mine)

    def test_a_file_that_cannot_change_does_not_stop_the_rest(self):
        (self.home / ".config/gtk-3.0/gtk.css").mkdir(parents=True)
        with mock.patch("builtins.print"), self.assertRaises(SystemExit):
            self.run_command("sync")
        self.assertTrue((self.home / ".config/gtk-4.0/gtk.css").is_file())

    def test_the_style_sheets_find_their_drawings(self):
        for name in buttons.GTK:
            images = re.findall(r'url\("medleyos-window-buttons/([^"]+)"\)', (SHARE / f"{name}.css").read_text())
            self.assertEqual({SHARE / image for image in images}, set(SHARE.glob("*.svg")))
        for image in SHARE.glob("*.svg"):
            ElementTree.parse(image)

    def test_the_files_are_those_of_the_generator(self):
        generator = load(ROOT / "tools/generate_window_buttons.py")
        with tempfile.TemporaryDirectory() as folder:
            with mock.patch.object(generator, "OUT", Path(folder)):
                generator.main()
            result = subprocess.run(["diff", "-r", folder, str(SHARE)], capture_output=True, text=True, check=False)
        self.assertEqual(result.stdout, "")


if __name__ == "__main__":
    unittest.main()
