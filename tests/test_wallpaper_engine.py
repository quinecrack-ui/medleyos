"""Tests of medleyos-wallpaper-engine."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from helpers import BIN, load

engine = load(BIN / "medleyos-wallpaper-engine")

PAGE = f'<html>\r\n<body>{engine.ANCHOR}\r\n</body></html>'.encode()


class WallpaperEngineTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name)
        state = self.home / "state"
        state.mkdir()
        units = self.home / "units"
        for name, value in {
            "STATE": state, "OFF": state / "off", "APPLIED": state / "applied",
            "OFFERED": state / "offered", "CONFIG": units,
            "LIBRARY": units / "path.d/library.conf",
        }.items():
            self.patch(name, value)
        self.systemctl = self.patch("systemctl", mock.Mock())
        self.set_plasma = self.patch("set_plasma", mock.Mock(return_value=""))
        patcher = mock.patch.object(engine.time, "sleep")
        patcher.start()
        self.addCleanup(patcher.stop)
        self.library = self.home / "other disk"
        self.install = self.library / "steamapps/common/wallpaper_engine"
        (self.install / "ui/dist/scripts").mkdir(parents=True)
        self.index = self.install / "ui/dist/index.html"
        self.index.write_bytes(PAGE)
        steamapps = self.home / engine.STEAM_FOLDERS[0] / "steamapps"
        steamapps.mkdir(parents=True)
        (steamapps / "libraryfolders.vdf").write_text(
            f'"libraryfolders" {{ "1" {{ "path"  "{self.library}" }} }}'
        )

    def patch(self, name, value):
        patcher = mock.patch.object(engine, name, value)
        patcher.start()
        self.addCleanup(patcher.stop)
        return value

    def choose(self, file):
        general = {"wallpaperconfig": None, "browser": {"medleyosSelection": {"file": file}}}
        (self.install / "config.json").write_text(json.dumps({"steamuser": {"general": general}}))

    def test_finds_it_in_another_library(self):
        self.assertEqual(engine.find_install(self.home), self.install)

    def test_adds_the_script_once_and_restores_the_page(self):
        engine.add_script(self.install)
        engine.add_script(self.install)
        self.assertEqual(self.index.read_bytes().count(engine.TAG.encode()), 1)
        self.assertTrue(engine.has_script(self.install))
        engine.remove_script(self.install)
        self.assertEqual(self.index.read_bytes(), PAGE)
        self.assertFalse(engine.has_script(self.install))
        self.assertEqual(list((self.install / "ui/dist/scripts").iterdir()), [])

    def test_leaves_an_unknown_page_alone(self):
        self.index.write_bytes(b"<html></html>")
        with self.assertRaises(SystemExit):
            engine.add_script(self.install)
        self.assertEqual(self.index.read_bytes(), b"<html></html>")
        self.assertEqual(list((self.install / "ui/dist/scripts").iterdir()), [])

    def test_reads_the_choice(self):
        self.assertEqual(engine.read_choice(self.install), ("", ""))
        general = {"wallpaperconfig": None, "browser": {}}
        config = self.install / "config.json"
        config.write_text(json.dumps({"?": 1, "steamuser": {"general": general}}))
        self.assertEqual(engine.read_choice(self.install), ("steamuser", ""))
        general["browser"]["medleyosSelection"] = {"file": "Z:/a/project.mp4"}
        config.write_text(json.dumps({"steamuser": {"general": general}}))
        self.assertEqual(engine.read_choice(self.install), ("steamuser", "Z:/a/project.mp4"))

    def test_sync_adds_the_script_and_applies_each_new_choice_once(self):
        engine.sync(self.home)
        self.assertTrue(engine.has_script(self.install))
        self.set_plasma.assert_not_called()
        self.choose("S:/1/scene.pkg")
        engine.sync(self.home)
        engine.sync(self.home)
        self.set_plasma.assert_called_once_with("steamuser")
        self.choose("S:/2/a.mp4")
        engine.sync(self.home)
        self.assertEqual(self.set_plasma.call_count, 2)
        # An update of Steam restores the page. The choice is not a new one.
        self.index.write_bytes(PAGE)
        engine.sync(self.home)
        self.assertTrue(engine.has_script(self.install))
        self.assertEqual(self.set_plasma.call_count, 2)

    def test_sync_keeps_the_desktop_the_first_time(self):
        self.choose("S:/1/scene.pkg")
        engine.sync(self.home)
        self.set_plasma.assert_not_called()

    def test_sync_tries_again_if_plasma_fails(self):
        engine.sync(self.home)
        self.choose("S:/1/scene.pkg")
        self.set_plasma.return_value = "not running"
        with self.assertRaises(SystemExit):
            engine.sync(self.home)
        self.set_plasma.return_value = ""
        engine.sync(self.home)
        self.assertEqual(self.set_plasma.call_count, 2)

    def test_sync_sees_a_choice_made_while_it_runs(self):
        engine.sync(self.home)
        self.choose("S:/1/scene.pkg")
        files = iter(["S:/2/a.mp4"])

        def change(_profile):
            for file in files:
                self.choose(file)
            return ""

        self.set_plasma.side_effect = change
        engine.sync(self.home)
        self.assertEqual(engine.APPLIED.read_text(), "S:/2/a.mp4")

    def test_sync_without_wallpaper_engine(self):
        self.index.unlink()
        engine.sync(self.home)
        self.set_plasma.assert_not_called()
        self.systemctl.assert_not_called()

    def test_sync_ignores_an_unknown_page(self):
        self.index.write_bytes(b"<html></html>")
        engine.sync(self.home)
        self.assertEqual(self.index.read_bytes(), b"<html></html>")

    def test_watches_another_library(self):
        engine.sync(self.home)
        engine.sync(self.home)
        self.assertIn(f"PathChanged={self.install}/config.json\n", engine.LIBRARY.read_text())
        self.systemctl.assert_called_with("restart", engine.PATH_UNIT)
        self.assertEqual(self.systemctl.call_count, 2)
        engine.watch(None, self.home)
        self.assertFalse(engine.LIBRARY.exists())

    def test_a_no_to_the_old_notification_still_counts(self):
        engine.OFFERED.touch()
        engine.sync(self.home)
        self.assertFalse(engine.has_script(self.install))
        self.assertTrue(engine.OFF.exists())

    def test_disable_and_enable(self):
        self.choose("S:/1/scene.pkg")
        with mock.patch.object(engine.Path, "home", return_value=self.home), \
                mock.patch.object(engine.os, "geteuid", return_value=1000), \
                mock.patch("builtins.print"):
            engine.main(["disable"])
            self.set_plasma.assert_called_with("")
            engine.sync(self.home)
            self.assertFalse(engine.has_script(self.install))
            engine.main(["enable"])
        self.set_plasma.assert_called_with("steamuser")
        self.assertTrue(engine.has_script(self.install))


if __name__ == "__main__":
    unittest.main()
