"""The desktop bridge without Wine: which programs use it, the command that
runs them, and what it tells X11 and Wayland. tests/bridge.py runs it with Wine."""

import importlib.util
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from helpers import ROOT

sys.path.insert(0, str(ROOT / "files/system/usr/lib/medleyos"))
from launcher import bridge, desktop, windows  # noqa: E402

HELPER = ROOT / "files/system/usr/lib/medleyos/bridge/x11.py"
SPEC = importlib.util.spec_from_file_location("bridge_x11", HELPER)
x11 = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(x11)
wayland = sys.modules["wayland"]


class Case(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name)
        source = self.home / "source"
        source.mkdir()
        for name in (bridge.PROGRAM, bridge.HELPER, bridge.LIBRARY, *bridge.TESTS.values()):
            (source / name).write_bytes(name.encode())
        for module, values in (
                (bridge, {"SOURCE": source, "COPY": self.home / "copy", "OFF": self.home / "c/off",
                          "CHECKED": self.home / "s/checked.json"}),
                (windows, {"PREFIX": self.home / "bottles/MedleyOS", "ISOLATED": self.home / "isolated",
                           "EXCHANGE": self.home / "Windows"})):
            for name, value in values.items():
                self.patch(module, name, value)
        self.patch_environment("MEDLEYOS_BRIDGE", None)

    def patch(self, *arguments):
        patch = mock.patch.object(*arguments)
        patch.start()
        self.addCleanup(patch.stop)

    def patch_environment(self, name, value):
        patch = mock.patch.dict("os.environ", {name: value or ""})
        patch.start()
        self.addCleanup(patch.stop)

    def file(self, name, content):
        path = self.home / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
        return path


class Programs(Case):
    def test_names_in_the_program_or_its_libraries(self):
        self.assertTrue(bridge.draws_on_desktop(self.file("a/a.exe", b"MZ..WorkerW..")))
        self.assertFalse(bridge.draws_on_desktop(self.file("b/b.exe", b"MZ")))
        # As Rainmeter: the program is small and the code is in a library.
        program = self.file("c/c.exe", b"MZ")
        self.file("c/C.DLL", b"MZ" + "Progman".encode("utf-16-le"))
        self.assertTrue(bridge.draws_on_desktop(program))
        self.assertFalse(bridge.draws_on_desktop(self.file("d/empty.exe", b"")))
        self.assertFalse(bridge.draws_on_desktop(self.home / "missing.exe"))

    def test_other_programs_of_the_folder_do_not_count(self):
        self.file("Downloads/wallpaper.exe", b"Progman")
        self.assertFalse(bridge.draws_on_desktop(self.file("Downloads/other.exe", b"MZ")))

    def test_each_program_is_read_once(self):
        program = self.file("a/a.exe", b"SHAppBarMessage")
        self.assertTrue(bridge.draws_on_desktop(program))
        with mock.patch.object(bridge, "has_marks", side_effect=AssertionError):
            self.assertTrue(bridge.draws_on_desktop(program))
        program.write_bytes(b"an update without it")
        self.assertFalse(bridge.draws_on_desktop(program))

    def test_damaged_memory(self):
        program = self.file("a/a.exe", b"Progman")
        for text in ("", "[]", "{", '{"%s": 3}' % program):
            self.file("s/checked.json", text.encode())
            self.assertTrue(bridge.draws_on_desktop(program), text)

    def test_switch(self):
        program = self.file("a/a.exe", b"Progman")
        self.assertTrue(bridge.wanted(program))
        bridge.turn(False)
        self.assertFalse(bridge.wanted(program))
        self.patch_environment("MEDLEYOS_BRIDGE", "1")
        self.assertTrue(bridge.wanted(None))
        bridge.turn(True)
        self.patch_environment("MEDLEYOS_BRIDGE", "0")
        self.assertFalse(bridge.wanted(program))


class Command(Case):
    def start(self, *arguments, **options):
        with mock.patch.object(desktop, "run", return_value=(0, "")) as run:
            windows.start(*arguments, **options)
        return run.call_args.args[0]

    def test_without_the_bridge_nothing_changes(self):
        command = self.start(self.file("a/a.exe", b"MZ"), '/S "a b"')
        self.assertEqual(command[-11:], [
            windows.KEEP_OPEN, "sh", "bottles-cli", "run", "-b", "MedleyOS", "-e",
            str(self.home / "a/a.exe"), "--", "/S", "a b"])
        self.assertFalse(any("copy" in part for part in command))

    def test_with_the_bridge(self):
        program = self.file("bottles/MedleyOS/drive_c/Rain/Rain.exe", b"WorkerW")
        command = self.start(r"C:\Rain\Rain.exe", "-x")
        self.assertIn(f"--filesystem={self.home}/copy:ro", command)
        self.assertEqual(command[command.index("sh", 5) + 1:], [
            bridge.PIPE, f"{self.home}/copy/x11.py", "bottles-cli", "run", "-b", "MedleyOS",
            "-e", f"{self.home}/copy/medleyos-bridge.exe", "--", bridge.PIPE, r"C:\Rain\Rain.exe", "-x"])
        self.assertEqual((self.home / "copy/x11.py").read_bytes(), b"x11.py")
        # A file outside the bottle gets its path in the drive Z:.
        program = self.file("a/a.exe", b"WorkerW")
        self.assertIn("Z:" + str(program).replace("/", "\\"), self.start(program))

    def test_isolated_programs_reach_nothing_new(self):
        program = self.file("a/a.exe", b"WorkerW")
        windows.ISOLATED.touch()
        with mock.patch.object(bridge, "wanted", return_value=False):
            before = {part for part in self.start(program) if part.startswith("--filesystem")}
        after = {part for part in self.start(program) if part.startswith("--filesystem")}
        self.assertEqual(after - before, {f"--filesystem={self.home}/copy:ro"})

    def test_parts_of_wine_are_not_looked_at(self):
        self.file("bottles/MedleyOS/drive_c/windows/system32/msiexec.exe", b"SHAppBarMessage")
        self.assertNotIn(bridge.PIPE, self.start(windows.MSIEXEC, "/i x"))

    def test_new_version_of_the_bridge(self):
        bridge.prepare()
        (bridge.SOURCE / bridge.PROGRAM).write_bytes(b"new")
        self.assertEqual((bridge.prepare() / bridge.PROGRAM).read_bytes(), b"new")

    def test_script(self):
        subprocess.run(["sh", "-n", "-c", bridge.SCRIPT + windows.KEEP_OPEN], check=True)


class Properties(unittest.TestCase):
    def test_strut(self):
        screen = (1920, 1080)
        # Under the top bar of Mosaic (40 pixels): both are reserved.
        self.assertEqual(x11.strut((0, 40, 1920, 30), x11.TOP, screen),
                         [0, 0, 70, 0, 0, 0, 0, 0, 0, 1919, 0, 0])
        self.assertEqual(x11.strut((0, 1000, 1920, 80), x11.BOTTOM, screen),
                         [0, 0, 0, 80, 0, 0, 0, 0, 0, 0, 0, 1919])
        self.assertEqual(x11.strut((0, 40, 50, 1000), x11.LEFT, screen),
                         [50, 0, 0, 0, 40, 1039, 0, 0, 0, 0, 0, 0])
        # In the second of two monitors.
        self.assertEqual(x11.strut((3790, 0, 50, 1080), x11.RIGHT, (3840, 1080)),
                         [0, 50, 0, 0, 0, 0, 0, 1079, 0, 0, 0, 0])

    def test_only_known_lines(self):
        fake = mock.Mock()
        fake.get.return_value = None
        bridge_x11 = x11.Bridge(fake)
        for line in (b"", b"bar", b"bar 1; ls 2", b"bar -1 2", b"bar 1 9", b"other 1", b"wallpaper 0x10",
                     b"wallpaper 99999999999"):
            bridge_x11.line(line)
        self.assertEqual(bridge_x11.windows, {})
        bridge_x11.line(b"wallpaper 16")
        self.assertEqual(bridge_x11.windows, {16: ("wallpaper", None)})
        fake.ignore_mouse.assert_called_once_with(16)
        bridge_x11.line(b"normal 16")
        self.assertEqual(bridge_x11.windows, {})

    def test_space_that_the_panels_leave(self):
        fake = mock.Mock(root=1)
        fake.size.return_value = (1920, 1080)
        fake.get_all.return_value = [0, 32, 1920, 1048] * 2
        with tempfile.TemporaryDirectory() as folder:
            area = Path(folder) / "pipe.area"
            bridge_x11 = x11.Bridge(fake, area=area)
            self.assertEqual(area.read_text(), "0 32 1920 1048 1920 1080")
            fake.get_all.return_value = [0, 0, 1920, 1080]
            bridge_x11.write_area()
            self.assertEqual(area.read_text(), "0 0 1920 1080 1920 1080")
            fake.get_all.return_value = []
            bridge_x11.write_area()
            self.assertEqual(os.listdir(folder), ["pipe.area"])

    def test_bar_next_to_a_panel_that_reserves_nothing(self):
        fake, compositor = mock.Mock(root=1), mock.Mock(outputs={5: (0, 0, 1920, 1080)}, bars={})
        fake.size.return_value, fake.place.return_value = (1920, 1080), (0, 32, 1920, 40)
        fake.get.return_value, fake.get_all.return_value = None, [0, 40, 1920, 1040]
        bridge_x11 = x11.Bridge(fake, compositor)
        bridge_x11.line(b"bar 16 1")
        bridge_x11.settle()
        compositor.extend.assert_called_once_with(16, 72, (1920, 1080))
        self.assertIsNone(bridge_x11.changed)  # and it waits without a limit
        # As it should be now, and then the panel starts to reserve its space.
        fake.get_all.return_value = [0, 72, 1920, 1008]
        bridge_x11.settle()
        compositor.extend.assert_called_once()
        fake.get_all.return_value = [0, 104, 1920, 976]
        bridge_x11.settle()
        compositor.extend.assert_called_with(16, 40, (1920, 1080))

    def test_space_in_wayland(self):
        two = {5: (0, 0, 1920, 1080), 6: (1920, 0, 1920, 1080)}
        self.assertEqual(wayland.space((0, 40, 1920, 30), x11.TOP, (3840, 1080), two), (5, 30))
        # The strut of X11 cannot say this: a bar between two screens.
        self.assertEqual(wayland.space((1920, 0, 50, 1080), x11.LEFT, (3840, 1080), two), (6, 50))
        # XWayland at twice the size.
        self.assertEqual(wayland.space((0, 0, 3840, 60), x11.TOP, (3840, 2160), {5: (0, 0, 1920, 1080)}), (5, 30))
        self.assertIsNone(wayland.space((0, 5000, 10, 10), x11.TOP, (3840, 1080), two))
        self.assertIsNone(wayland.space((0, 0, 10, 10), x11.TOP, (3840, 1080), {}))

    def test_message_of_wayland(self):
        # wl_registry.bind(7, "wl_output", 1, 9), with the padding of the text.
        self.assertEqual(wayland.message(2, 0, 7, "wl_output", 1, 9), bytes.fromhex(
            "02000000 00002400 07000000 0a000000 776c5f6f757470757400 0000 01000000 09000000"))


if __name__ == "__main__":
    unittest.main()
