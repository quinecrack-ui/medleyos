"""medleyos-antivirus, with a false ClamAV. With the real one, if it is installed,
it uses signatures made here: nothing is downloaded and there are no viruses."""

import contextlib
import hashlib
import io
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from helpers import BIN, ROOT, load

antivirus = load(BIN / "medleyos-antivirus")
BAD = b"this text plays the part of a virus"


class AntivirusTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name).resolve() / "ana"
        data = self.home / ".local/share/medleyos/antivirus"
        self.notices, self.units = [], []
        view = mock.Mock()
        for target, name, value in (
                (antivirus, "HOME", self.home), (antivirus, "DATA", data),
                (antivirus, "SIGNATURES", data / "signatures"),
                (antivirus, "QUARANTINE", data / "quarantine"),
                (antivirus, "STATE", data / "state.json"), (antivirus, "LOCK", data / "scan.lock"),
                (antivirus, "MENU", self.home / "menu.desktop"),
                (antivirus, "CLAMD_CONFIG", data / "clamd.conf"),
                (antivirus, "SOCKET", self.home / "clamd.socket"),
                (antivirus, "MENU_SOURCE", ROOT / "files/system/usr/share/medleyos/antivirus-menu.desktop"),
                (antivirus, "UNITS", self.home / ".config/systemd/user"),
                (antivirus, "systemctl", lambda *a: self.units.append(a) or True),
                (antivirus, "_", str), (antivirus.desktop, "Progress", lambda _title: view),
                (antivirus.desktop, "notify", lambda *a, **k: self.notices.append(a))):
            self.patch(target, name, value)
        (data / "signatures").mkdir(parents=True)
        for name in ("main.cvd", "daily.cld"):
            (data / "signatures" / name).touch()

    def patch(self, target, name, value):
        patcher = mock.patch.object(target, name, value)
        patcher.start()
        self.addCleanup(patcher.stop)

    def file(self, name, content=b"good"):
        path = self.home / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
        return path

    def false_clamscan(self):
        """A program that prints the same as clamscan."""
        folder = self.home.parent / "bin"
        folder.mkdir()
        program = folder / "clamscan"
        program.write_text(f"""#!{sys.executable}
import sys
names = next(a for a in sys.argv if a.startswith("--file-list=")).split("=", 1)[1]
bad = 0
for name in open(names, encoding="utf-8", errors="surrogateescape").read().splitlines():
    try:
        found = {BAD!r} in open(name, "rb").read()
    except OSError:
        print(name + ": Can't open file")
        continue
    bad |= found
    sys.stdout.buffer.write((name + ": " + ("Test.Virus FOUND" if found else "OK") + "\\n").encode("utf-8", "surrogateescape"))
sys.exit(bad)
""")
        program.chmod(0o755)
        self.patch(os, "environ", os.environ | {"PATH": f"{folder}:{os.environ['PATH']}"})

    def scan(self, *names):
        with contextlib.redirect_stdout(io.StringIO()) as output:
            antivirus.scan_files(names)
        return output.getvalue()

    def fails(self, function, *arguments):
        with self.assertRaises(SystemExit), contextlib.redirect_stdout(io.StringIO()):
            function(*arguments)

    def found(self):
        return antivirus.read_state()["found"]

    def test_scan_a_folder(self):
        self.false_clamscan()
        bad = self.file("Downloads/a: b.exe", BAD)
        self.file("Downloads/ok")
        self.assertIn("progress=100", self.scan(self.home / "Downloads"))
        self.assertEqual([(e["path"], e["virus"], e["state"]) for e in self.found()],
                         [(str(bad), "Test.Virus", "found")])
        self.assertIn("Possible viruses", self.notices[0][0])
        # Again: the same file is once in the list.
        self.scan(bad)
        self.assertEqual(len(self.found()), 1)

    def test_strange_names(self):
        self.false_clamscan()
        self.file("d/with\nline", BAD)
        path = os.fsdecode(os.fsencode(self.home / "d") + b"/\xff.exe")
        Path(path).write_bytes(BAD)
        self.scan(self.home / "d")
        self.assertEqual([e["path"] for e in self.found()], [path])
        with contextlib.redirect_stdout(io.StringIO()) as output:
            antivirus.show_status(True)
        output.getvalue().encode()

    def test_quarantine_and_restore(self):
        self.false_clamscan()
        path = self.file("a.exe", BAD)
        path.chmod(0o755)
        self.scan(path)
        [entry] = self.found()
        antivirus.quarantine(entry["id"])
        self.assertFalse(path.exists())
        self.assertEqual((antivirus.QUARANTINE / entry["id"]).stat().st_mode & 0o777, 0)
        self.file("a.exe", b"another one")
        antivirus.restore(entry["id"])
        restored = self.home / "a (2).exe"
        self.assertEqual((restored.read_bytes(), restored.stat().st_mode & 0o777), (BAD, 0o755))
        self.scan(restored)  # what was restored is not reported again
        self.assertEqual(self.found(), [])

    def test_delete(self):
        self.false_clamscan()
        first, second = self.file("a.exe", BAD), self.file("b.exe", BAD)
        self.scan(first, second)
        one, two = self.found()
        antivirus.delete(one["id"])
        antivirus.quarantine(two["id"])
        antivirus.delete(two["id"])
        self.assertEqual((self.found(), first.exists(), second.exists()), ([], False, False))
        self.assertEqual(list(antivirus.QUARANTINE.iterdir()), [])

    def test_never_touches_a_file_that_changed(self):
        self.false_clamscan()
        path = self.file("a.exe", BAD)
        for change in (lambda: path.write_bytes(b"my work"),
                       lambda: (path.unlink(), path.symlink_to(self.file("b", BAD)))):
            path.write_bytes(BAD)
            self.scan(path)
            [entry] = self.found()
            change()
            self.fails(antivirus.delete, entry["id"])
            self.assertTrue(path.exists())
            self.assertEqual(self.found(), [])

    def test_home_leaves_out_games_and_video(self):
        for name in (".cache/a", ".var/app/x/cache/a", "film.MKV", "empty",
                     ".var/app/com.valvesoftware.Steam/a", ".local/share/medleyos/antivirus/a"):
            self.file(name, b"" if name == "empty" else b"x")
        self.file("Games/setup.exe")
        self.file(".var/app/x/data/a")
        (self.home / "link").symlink_to(self.home / "Games/setup.exe")
        self.assertEqual({os.path.relpath(p, self.home) for p in antivirus.files_in(self.home)},
                         {"Games/setup.exe", ".var/app/x/data/a"})
        self.assertEqual(list(antivirus.files_in(self.home, time.time() + 60)), [])

    def test_scheduled_scan_is_quiet_and_only_of_what_changed(self):
        self.false_clamscan()
        self.patch(antivirus, "wait_after_boot", lambda: None)
        self.file("a", b"x")
        seen = []
        scan = antivirus.run_clamav
        self.patch(antivirus, "run_clamav",
                   lambda files, progress: seen.append(len(files)) or scan(files, progress))
        with contextlib.redirect_stdout(io.StringIO()):
            antivirus.scheduled("scan")  # off: nothing
            antivirus.change_state(enabled=True)
            antivirus.scheduled("scan")
            antivirus.change_state(scanned=time.time() + 60)
            antivirus.scheduled("scan")  # nothing changed: ClamAV does not start
            antivirus.change_state(scanned_all=time.time() - antivirus.WEEK)
            antivirus.scheduled("scan")
        self.assertEqual((seen, self.notices), ([1, 1], []))

    def test_updates_every_few_days(self):
        self.patch(antivirus, "wait_after_boot", lambda: None)
        updates = []
        self.patch(antivirus, "update", lambda: updates.append(1))
        for days, expected in ((0, 0), (1, 0), (2, 1), (5, 2)):
            antivirus.change_state(enabled=True, update_days=2, updated=time.time() - days * 86400)
            antivirus.scheduled("update")
            self.assertEqual(len(updates), expected)

    def test_turn_on_and_off(self):
        self.patch(antivirus, "update", lambda: None)
        antivirus.enable()
        self.assertTrue(os.access(antivirus.MENU, os.X_OK))
        antivirus.schedule(scans=False, scan_time="21:05")
        self.assertIn(("disable", "--now", antivirus.SCAN_TIMER), self.units)
        antivirus.schedule(update_days=3, update_time="08:00")
        text = (antivirus.UNITS / f"{antivirus.UPDATE_TIMER}.d/schedule.conf").read_text()
        self.assertIn("OnCalendar=\nOnCalendar=*-*-* 08:00:00\n", text)
        self.fails(lambda: antivirus.schedule(scans=True, scan_time="25:00\nx"))
        antivirus.disable()
        self.assertFalse(antivirus.MENU.exists() or antivirus.SIGNATURES.exists())
        self.assertEqual(list(antivirus.UNITS.iterdir()), [])
        self.assertEqual(antivirus.read_state()["scan_time"], "21:05")

    def test_large_files_are_counted(self):
        self.false_clamscan()
        path = self.file("large")
        os.truncate(path, (antivirus.LARGEST + 1) * 1024 * 1024)
        self.scan(path)
        self.assertIn("could not be scanned", self.notices[0][1])

    def test_broken_clamav_is_not_no_viruses(self):
        self.patch(antivirus.subprocess, "Popen", mock.Mock(side_effect=OSError))
        self.fails(self.scan, self.file("a"))
        self.assertEqual(self.notices, [])

    @unittest.skipIf(not shutil.which("clamscan"), "not installed: clamscan")
    def test_real_clamav(self):
        for file in antivirus.SIGNATURES.iterdir():
            file.unlink()
        (antivirus.SIGNATURES / "test.hdb").write_text(
            f"{hashlib.md5(BAD).hexdigest()}:{len(BAD)}:Test.Virus\n")
        self.patch(antivirus, "has_signatures", lambda: True)
        bad = self.file("d/a: b.exe", BAD)
        self.file("d/ñ ok.txt")
        self.file("d/empty", b"")
        self.scan(self.home / "d")
        [entry] = self.found()
        self.assertEqual((entry["path"], entry["virus"]), (str(bad), "Test.Virus.UNOFFICIAL"))

    def test_clamd_only_runs_if_the_user_chooses_it(self):
        self.patch(antivirus, "update", lambda: None)
        antivirus.change_engine("clamd")
        self.assertEqual(self.units, [])  # the antivirus is off
        antivirus.enable()
        self.assertIn(("restart", antivirus.CLAMD), self.units)
        antivirus.change_engine("clamscan")
        self.assertEqual(self.units[-1], ("disable", "--now", antivirus.CLAMD))
        antivirus.change_engine("clamd")
        self.units.clear()
        antivirus.disable()
        self.assertIn(("disable", "--now", antivirus.CLAMD), self.units)

    def test_clamscan_does_the_work_while_clamd_is_not_ready(self):
        self.false_clamscan()
        antivirus.change_state(engine="clamd")
        self.scan(self.file("a.exe", BAD))
        self.assertEqual(len(self.found()), 1)

    def test_clamd_that_ends_in_the_middle_is_not_a_finished_scan(self):
        self.false_clamscan()
        program = self.home.parent / "bin/clamscan"
        program.rename(program.with_name("clamdscan"))
        ready = [True, False]
        self.patch(antivirus, "clamd_is_ready", lambda: ready.pop(0))
        antivirus.change_state(engine="clamd")
        self.fails(self.scan, self.file("a"))
        self.assertEqual(self.notices, [])

    @unittest.skipIf(not (shutil.which("clamd") and shutil.which("clamdscan")), "not installed: clamd")
    def test_real_clamd(self):
        for file in antivirus.SIGNATURES.iterdir():
            file.unlink()
        (antivirus.SIGNATURES / "test.hdb").write_text(
            f"{hashlib.md5(BAD).hexdigest()}:{len(BAD)}:Test.Virus\n")
        self.patch(antivirus, "has_signatures", lambda: True)
        self.patch(antivirus, "wait_after_boot", lambda _seconds: None)
        with mock.patch.object(os, "execvp") as start:
            antivirus.run_clamd()
        process = subprocess.Popen(start.call_args.args[1], stdout=subprocess.DEVNULL,
                                   stderr=subprocess.DEVNULL)
        self.addCleanup(process.wait)
        self.addCleanup(process.kill)
        deadline = time.time() + 30
        while not antivirus.clamd_is_ready() and time.time() < deadline:
            time.sleep(0.1)
        antivirus.change_state(engine="clamd")
        bad = self.file("d/a: b.exe", BAD)
        self.file("d/ñ ok.txt")
        self.file("d/empty", b"")
        closed = self.file("d/closed")
        closed.chmod(0)
        with mock.patch.object(antivirus.subprocess, "Popen", wraps=subprocess.Popen) as run:
            self.scan(self.home / "d")
        self.assertEqual(run.call_args.args[0][0], "clamdscan")
        [entry] = self.found()
        self.assertEqual((entry["path"], entry["virus"]), (str(bad), "Test.Virus.UNOFFICIAL"))


if __name__ == "__main__":
    unittest.main()
