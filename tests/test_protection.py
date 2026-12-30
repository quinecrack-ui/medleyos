"""medleyos-protection, without Btrfs: its commands are replaced by copies."""

import contextlib
import io
import shutil
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from helpers import BIN, load

protection = load(BIN / "medleyos-protection")


class CopiesTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.homes = Path(folder.name).resolve() / "home"
        (self.homes / "ana/Documents").mkdir(parents=True)
        (self.homes / "ana/Documents/a.txt").write_text("a")
        self.free = 50
        for target, name, value in (
                (protection, "HOMES", self.homes), (protection, "run", self.run_btrfs),
                (protection, "SETTINGS", self.homes.parent / "settings.json"),
                (protection, "SCHEDULE", self.homes.parent / "timer.d/schedule.conf"),
                (protection, "turned_on", lambda: True),
                (protection.shutil, "disk_usage",
                 lambda _path: mock.Mock(free=self.free, total=100))):
            patcher = mock.patch.object(target, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def run_btrfs(self, *command):
        match command:
            case ["btrfs", "subvolume", "snapshot", source, target]:
                shutil.copytree(source, target, symlinks=True,
                                ignore=shutil.ignore_patterns(".medleyos-copies"))
            case ["btrfs", "subvolume", "delete", path]:
                shutil.rmtree(path)
        return True

    def copy(self, days=0):
        protection.moment("")  # strptime needs the real strftime the first time
        name = time.strftime(protection.FORMAT, time.localtime(time.time() - days * 86400))
        with mock.patch.object(protection.time, "strftime", lambda _format: name):
            protection.make_copy()
        return protection.copies_folder() / name

    def test_leaves_out_the_games(self):
        big = self.homes / "ana/.var/app/com.valvesoftware.Steam/big"
        big.parent.mkdir(parents=True)
        big.touch()
        copy = self.copy()
        self.assertEqual((copy / "ana/Documents/a.txt").read_text(), "a")
        self.assertFalse((copy / "ana/.var/app/com.valvesoftware.Steam").exists())
        self.assertTrue(big.exists())

    def test_links_do_not_delete_the_files_of_others(self):
        eve = self.homes / "eve"
        steam = self.homes / "ana/.var/app/com.valvesoftware.Steam"
        steam.mkdir(parents=True)
        eve.mkdir()
        (eve / ".var").symlink_to(self.homes / "ana/.var")
        (eve / "Games").symlink_to(self.homes / "ana/Documents")
        (self.homes / "link").symlink_to(self.homes / "ana")
        self.copy()
        self.assertTrue(steam.is_dir())
        self.assertTrue((self.homes / "ana/Documents/a.txt").exists())

    def test_old_copies(self):
        recent = [self.copy(1).name, self.copy(6).name]
        self.copy(9)
        self.assertEqual(protection.all_copies()[:2], recent)
        self.copy()
        self.assertEqual(len(protection.all_copies()), 3)

    def test_full_disk_keeps_the_good_copies(self):
        kept = [self.copy(1).name, self.copy(6).name]
        self.free = 1
        with self.assertRaises(SystemExit), contextlib.redirect_stdout(io.StringIO()):
            self.copy()
        self.assertEqual(protection.all_copies(), kept)

    def test_settings(self):
        for values in ((5, 7, 5), (24, 0, 5), (24, 7, 90)):
            with self.assertRaises(SystemExit), contextlib.redirect_stdout(io.StringIO()):
                protection.change_settings(*values)
        for days in (1, 3, 5):
            self.copy(days)
        self.assertTrue(protection.is_time())
        protection.change_settings(48, 2, 20)
        self.assertFalse(protection.is_time())
        self.assertIn("OnCalendar=daily", protection.SCHEDULE.read_text())
        self.assertEqual(len(protection.all_copies()), 2)  # the newest ones stay
        self.free = 19
        self.assertFalse(protection.enough_space())

    def test_delete_by_hand(self):
        names = [self.copy(days).name for days in (1, 2, 3)]
        with self.assertRaises(SystemExit), contextlib.redirect_stdout(io.StringIO()):
            protection.delete_copies("../ana")
        protection.delete_copies(names[1])
        self.assertEqual(protection.all_copies(), [names[0], names[2]])
        protection.delete_copies("all")
        self.assertEqual(protection.all_copies(), [])
        self.assertTrue((self.homes / "ana/Documents/a.txt").exists())

    def test_only_opens_copies(self):
        self.copy()
        with mock.patch.object(Path, "home", lambda: Path("/home/ana")), \
                mock.patch.object(protection.subprocess, "Popen") as opened, \
                contextlib.redirect_stdout(io.StringIO()):
            protection.open_copy()
            self.assertEqual(opened.call_args[0][0][0], "xdg-open")
            with self.assertRaises(SystemExit):
                protection.open_copy("../../etc")
        with mock.patch.object(Path, "home", lambda: Path("/home/new")):
            self.assertEqual(protection.my_copies(), [])


if __name__ == "__main__":
    unittest.main()
