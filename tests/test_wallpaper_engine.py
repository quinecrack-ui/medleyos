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

    def test_repairs_after_an_update(self):
        engine.add_script(self.install)
        self.index.write_bytes(PAGE)
        engine.repair(self.install)
        self.assertTrue(engine.has_script(self.install))
        engine.repair(None)

    def test_leaves_an_unknown_page_alone(self):
        self.index.write_bytes(b"<html></html>")
        with self.assertRaises(SystemExit):
            engine.add_script(self.install)
        self.assertEqual(self.index.read_bytes(), b"<html></html>")
        self.assertEqual(list((self.install / "ui/dist/scripts").iterdir()), [])

    def test_offers_it_once_and_only_without_the_script(self):
        offered = self.home / "state/offered"
        with mock.patch.object(engine, "OFFERED", offered), \
                mock.patch.object(engine, "notify", return_value="yes") as notify, \
                mock.patch.object(engine, "main") as enable:
            engine.offer(None)
            engine.add_script(self.install)
            engine.offer(self.install)
            notify.assert_not_called()
            engine.remove_script(self.install)
            engine.offer(self.install)
            engine.offer(self.install)
            enable.assert_called_once_with(["enable", "--machine"])

    def test_changes_nothing_without_a_yes(self):
        with mock.patch.object(engine, "OFFERED", self.home / "state/offered"), \
                mock.patch.object(engine, "notify", return_value=""), \
                mock.patch.object(engine, "main") as enable:
            engine.offer(self.install)
            enable.assert_not_called()

    def test_reads_the_choice(self):
        self.assertEqual(engine.read_choice(self.install), ("", ""))
        general = {"wallpaperconfig": None, "browser": {}}
        config = self.install / "config.json"
        config.write_text(json.dumps({"?": 1, "steamuser": {"general": general}}))
        self.assertEqual(engine.read_choice(self.install), ("steamuser", ""))
        general["browser"]["medleyosSelection"] = {"file": "Z:/a/project.mp4"}
        config.write_text(json.dumps({"steamuser": {"general": general}}))
        self.assertEqual(engine.read_choice(self.install), ("steamuser", "Z:/a/project.mp4"))


if __name__ == "__main__":
    unittest.main()
