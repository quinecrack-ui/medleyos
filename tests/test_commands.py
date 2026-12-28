"""Logic of medleyos-android, medleyos-winboat and medleyos-update-notify."""

import contextlib
import hashlib
import io
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from helpers import BIN, load

android = load(BIN / "medleyos-android")
winboat = load(BIN / "medleyos-winboat")
notify = load(BIN / "medleyos-update-notify")


class AndroidTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def graphics(self, *drivers):
        drm = self.folder / "drm"
        for number, driver in enumerate(drivers):
            target = self.folder / "drivers" / driver
            target.mkdir(parents=True, exist_ok=True)
            device = drm / f"renderD{128 + number}" / "device"
            device.mkdir(parents=True)
            (device / "driver").symlink_to(target)
        return drm

    def test_rendering(self):
        self.assertEqual(android.rendering(self.graphics("nvidia")), "software")
        self.assertEqual(android.rendering(self.folder / "missing"), "software")

    def test_rendering_in_a_virtual_machine(self):
        # What a QEMU virtual machine shows: the driver of the PCI device.
        self.assertEqual(android.rendering(self.graphics("virtio-pci")), "software")

    def test_rendering_with_two_cards(self):
        self.assertEqual(android.rendering(self.graphics("nvidia", "amdgpu")), "hardware")

    def test_software_rendering_is_added_and_removed(self):
        path = self.folder / "waydroid.cfg"
        path.write_text("[waydroid]\nsystem_ota = https://x/GAPPS.json\n\n"
                        "[properties]\npersist.waydroid.width = 50%\n")
        self.assertTrue(android.set_properties("software", path))
        self.assertFalse(android.set_properties("software", path))
        config = android.read_config(path)
        self.assertEqual(config["properties"]["ro.hardware.egl"], "swiftshader")
        self.assertEqual(config["properties"]["ro.hardware.gralloc"], "default")
        self.assertTrue(android.has_google(config))
        self.assertTrue(android.set_properties("hardware", path))
        self.assertEqual(dict(android.read_config(path)["properties"]),
                         {"persist.waydroid.width": "50%", "persist.waydroid.multi_windows": "true"})

    def test_a_choice_about_windows_is_kept(self):
        path = self.folder / "waydroid.cfg"
        path.write_text("[properties]\npersist.waydroid.multi_windows = false\n")
        self.assertFalse(android.set_properties("hardware", path))

    def test_a_repeated_line_does_not_lose_the_configuration(self):
        path = self.folder / "waydroid.cfg"
        path.write_text("[waydroid]\narch = x86_64\n\n[properties]\n"
                        + "ro.hardware.egl = swiftshader\n" * 2)
        self.assertTrue(android.set_properties("software", path))
        self.assertEqual(android.read_config(path)["waydroid"]["arch"], "x86_64")
        self.assertEqual(path.read_text().count("ro.hardware.egl"), 1)

    def test_progress(self):
        lines = [
            "[12:00:00] Downloading https://example.org/images/system/lineage/a-GAPPS.zip",
            "[Downloading]   0.0 MB/800.0 MB       0 kB/s(approx.) ",
            "[Downloading] 200.0 MB/800.0 MB     9.5 MB/s(approx.) ",
            "[Downloading] 201.0 MB/800.0 MB     9.5 MB/s(approx.) ",
            "[12:01:00] Validating system image",
            "[12:02:00] Downloading https://example.org/images/vendor/waydroid/b.zip",
            "[Downloading] 190.0 MB/190.0 MB     9.5 MB/s(approx.) ",
        ]
        output = io.StringIO()
        progress = android.Progress(machine=True)
        with contextlib.redirect_stdout(output):
            for line in lines:
                progress.feed(line)
        self.assertEqual(output.getvalue().split(), [
            "step=system", "progress=0", "progress=25", "step=vendor", "progress=100"])

    def run_setup(self, waydroid):
        """Runs setup with a stand-in for waydroid. Returns (exit code, output)."""
        programs = self.folder / "bin"
        programs.mkdir()
        for name, body in {"waydroid": waydroid, "systemctl": "", "restorecon": ""}.items():
            (programs / name).write_text(f"#!/bin/sh\n{body}\n")
            (programs / name).chmod(0o755)
        work = self.folder / "work"
        output, code = io.StringIO(), 0
        with mock.patch.multiple(android, WORK=work, CONFIG=work / "waydroid.cfg", FREE_SPACE=0,
                                 rendering=lambda: "hardware"), \
                mock.patch.dict(os.environ, PATH=f"{programs}:{os.environ['PATH']}",
                                WORK=str(work)), \
                contextlib.redirect_stdout(output):
            try:
                android.setup(google=False, machine=True)
            except SystemExit as stop:
                code = stop.code
        return code, output.getvalue().splitlines()

    def test_setup_gives_the_download_channels(self):
        # Fedora's package has no default channels. Without them, waydroid
        # shows this error, creates nothing and ends with exit code 0.
        code, lines = self.run_setup("""
case "$*" in
*"--system_channel https://"*"--vendor_channel https://"*)
    mkdir "$WORK/rootfs"; echo "[waydroid]" > "$WORK/waydroid.cfg" ;;
*) echo "[12:00:00] ERROR: You must provide 'System OTA' and 'Vendor OTA' URLs." ;;
esac""")
        self.assertEqual((code, lines), (0, ["step=configure"]))

    def test_setup_without_a_connection(self):
        code, lines = self.run_setup(
            'echo "[12:00:00] ERROR: Failed to get system OTA channel: https://x, error: -2"; exit 1')
        self.assertEqual(code, 1)
        self.assertIn("internet connection and try again", lines[-1])

    def test_setup_does_not_blame_the_connection_for_other_errors(self):
        for error in ['Binder node "binder" for waydroid not found',
                      "Failed to get system OTA channel: https://x, error: 522"]:
            self.assertFalse(android.is_connection_error(error))
        code, lines = self.run_setup("echo '[12:00:00] ERROR: Binder node not found'; exit 1")
        self.assertEqual(code, 1)
        self.assertEqual(lines[0], "detail=Binder node not found")
        self.assertIn("could not set up Android", lines[-1])


class WinboatTest(unittest.TestCase):
    def test_memory(self):
        self.assertAlmostEqual(winboat.memory_gb("MemTotal:       16777216 kB\nMemFree: 1 kB\n"), 16)
        self.assertEqual(winboat.memory_gb(""), 0)

    def test_download_gives_the_checksum_and_the_progress(self):
        content = b"x" * (3 * 1024 * 1024)
        response = io.BytesIO(content)
        response.headers = {"Content-Length": str(len(content))}
        target, seen = io.BytesIO(), []
        with mock.patch.object(winboat.urllib.request, "urlopen", return_value=response):
            checksum = winboat.download("https://example.org", target, seen.append)
        self.assertEqual(target.getvalue(), content)
        self.assertEqual(checksum, hashlib.sha256(content).hexdigest())
        self.assertEqual(seen, [33, 66, 100])

    def test_a_wrong_download_is_not_installed(self):
        with tempfile.TemporaryDirectory() as folder:
            appimage = Path(folder) / "Applications/WinBoat.AppImage"
            with mock.patch.object(winboat, "APPIMAGE", appimage), \
                    mock.patch.object(winboat, "download", return_value="0" * 64), \
                    contextlib.redirect_stdout(io.StringIO()), \
                    self.assertRaises(SystemExit):
                winboat.install(machine=True)
            self.assertEqual(list(appimage.parent.iterdir()), [])


class UpdateNotifyTest(unittest.TestCase):
    def test_only_when_there_is_an_update(self):
        now = 1_800_000_000
        for state in ("current", "ready", "installing", "unknown"):
            self.assertFalse(notify.should_notify({"state": state}, 0, now))
        self.assertFalse(notify.should_notify({}, 0, now))
        self.assertTrue(notify.should_notify({"state": "available"}, 0, now))
        self.assertTrue(notify.should_notify({"state": "available", "kept": "no"}, 0, now))
        # The user went back from that version.
        self.assertFalse(notify.should_notify({"state": "available", "kept": "yes"}, 0, now))

    def test_not_every_day(self):
        now, day = 1_800_000_000, 24 * 3600
        answer = {"state": "available"}
        self.assertFalse(notify.should_notify(answer, now - day, now))
        self.assertTrue(notify.should_notify(answer, now - 3 * day, now))
        # A clock that was wrong does not silence the notices for ever.
        self.assertTrue(notify.should_notify(answer, now + 365 * day, now))


if __name__ == "__main__":
    unittest.main()
